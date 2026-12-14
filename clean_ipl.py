"""Clean IPL data: data/raw -> data/clean. No rows are ever dropped.

Run: python clean_ipl.py     (in Colab: %run clean_ipl.py)
"""
from pathlib import Path

import pandas as pd

RAW, CLEAN = Path("data/raw"), Path("data/clean")
TEAMS = {
    "Delhi Daredevils": "Delhi Capitals",
    "Kings XI Punjab": "Punjab Kings",
    "Royal Challengers Bangalore": "Royal Challengers Bengaluru",
    "Rising Pune Supergiant": "Rising Pune Supergiants",
}
VENUES = {
    "M.Chinnaswamy Stadium": "M Chinnaswamy Stadium",
    "Feroz Shah Kotla": "Arun Jaitley Stadium",
    "Punjab Cricket Association Stadium": "Punjab Cricket Association IS Bindra Stadium",
}
CITIES = {"Dubai International Cricket Stadium": "Dubai", "Sharjah Cricket Stadium": "Sharjah"}

log_rows, flagged = [], []


def log(issue, rule, affected):
    """affected is a True/False column; its True values are counted."""
    log_rows.append({"issue": issue, "rule_applied": rule, "rows_affected": int(affected.sum())})


def flag(table, df, issue, rule, mask):
    """Log a problem and list the rows, without changing or removing them."""
    log(issue, rule, mask)
    for index, match_id in df.loc[mask, "match_id" if "match_id" in df else "id"].items():
        flagged.append({"table": table, "csv_line": index + 2, "match_id": match_id, "issue": issue})


def trim(table, df):
    changed = pd.Series(False, index=df.index)
    for col in df.columns:
        if not pd.api.types.is_numeric_dtype(df[col]):
            before = df[col]
            after = before.str.strip()
            changed |= before.notna() & (before != after)
            df[col] = after.mask(after == "")
    log(f"{table}: extra spaces", "Remove spaces at the start and end of text", changed)


def rename_teams(table, df, columns):
    log(f"{table}: old team names", "Replace old or variant team names with one current name",
        df[columns].isin(list(TEAMS)).any(axis=1))
    df[columns] = df[columns].replace(TEAMS)


def fill(df, column, value):
    log(f"matches: missing {column}", f"Fill blank {column} with '{value}'", df[column].isna())
    df[column] = df[column].fillna(value)


def clean_matches(m):
    flag("matches", m, "matches: exact duplicate rows", "Keep and flag for review", m.duplicated())
    flag("matches", m, "matches: repeated match id", "Keep and flag for review",
         m["id"].duplicated(keep=False))
    trim("matches", m)

    dates = pd.to_datetime(m["date"], format="mixed", errors="coerce")
    flag("matches", m, "matches: unreadable date", "Leave date blank and flag", dates.isna())
    year = dates.dt.year.astype("Int64").astype("string")
    log("matches: inconsistent season label", "Set season to the year of the match date",
        dates.notna() & (m["season"].astype("string") != year).fillna(True))
    m["season"] = year.fillna(m["season"].astype("string"))
    m["date"] = dates

    rename_teams("matches", m, ["team1", "team2", "toss_winner", "winner"])

    venue = m["venue"].str.split(",").str[0].str.strip().replace(VENUES)
    log("matches: venue name variants", "Remove text after a comma and apply standard venue names",
        m["venue"].notna() & (m["venue"] != venue))
    m["venue"] = venue

    known = m.dropna(subset=["city"]).drop_duplicates("venue").set_index("venue")["city"]
    lookup = m["venue"].map(known).fillna(m["venue"].map(CITIES))
    log("matches: missing city filled", "Fill blank city from the same venue or known venue list",
        m["city"].isna() & lookup.notna())
    m["city"] = m["city"].fillna(lookup)
    fill(m, "city", "Unknown")
    fill(m, "winner", "No winner")
    fill(m, "player_of_match", "Not awarded")
    fill(m, "method", "Normal")
    for col in ["result_margin", "target_runs", "target_overs"]:
        log(f"matches: missing {col}", "Keep blank because zero would be a false value", m[col].isna())

    flag("matches", m, "matches: invalid toss decision", "Keep and flag if not bat or field",
         ~m["toss_decision"].isin(["bat", "field"]))
    flag("matches", m, "matches: invalid winner", "Keep and flag if winner did not play",
         (m["winner"] != "No winner") & (m["winner"] != m["team1"]) & (m["winner"] != m["team2"]))
    return m.rename(columns={"id": "match_id", "date": "match_date"})


def clean_deliveries(b, match_ids):
    flag("deliveries", b, "deliveries: exact duplicate rows", "Keep and flag for review", b.duplicated())
    trim("deliveries", b)
    rename_teams("deliveries", b, ["batting_team", "bowling_team"])
    key = ["match_id", "inning", "over", "ball"]
    flag("deliveries", b, "deliveries: repeated ball key", "Keep and flag for review",
         b.duplicated(key, keep=False))
    flag("deliveries", b, "deliveries: unmatched match id", "Keep and flag for review",
         ~b["match_id"].isin(match_ids))
    required = key + ["batter", "bowler", "non_striker", "batsman_runs", "extra_runs", "total_runs"]
    flag("deliveries", b, "deliveries: missing required value", "Keep blank and flag",
         b[required].isna().any(axis=1))
    flag("deliveries", b, "deliveries: invalid batter runs", "Keep and flag if outside 0 to 7",
         b["batsman_runs"].notna() & ~b["batsman_runs"].between(0, 7))
    flag("deliveries", b, "deliveries: run total mismatch", "Flag if batter plus extra runs differs from total",
         b[["batsman_runs", "extra_runs", "total_runs"]].notna().all(axis=1)
         & (b["batsman_runs"] + b["extra_runs"] != b["total_runs"]))
    flag("deliveries", b, "deliveries: wicket mismatch", "Flag if wicket indicator and dismissed player disagree",
         (b["is_wicket"] == 1) != b["player_dismissed"].notna())
    for col in ["extras_type", "player_dismissed", "dismissal_kind", "fielder"]:
        log(f"deliveries: blank {col}", "Keep blank because the event may not apply", b[col].isna())

    extra = b["extras_type"].astype("string").str.lower().fillna("")
    kind = b["dismissal_kind"].astype("string").str.lower().fillna("")
    out = b["player_dismissed"].notna()

    super_over = b["inning"] > 2
    log("deliveries: Super Over", "Mark innings above 2 so statistics can exclude them", super_over)
    b["is_super_over"] = super_over.astype(int)
    b["ball_faced"] = (extra != "wides").astype(int)
    b["legal_ball"] = (~extra.isin(["wides", "noballs"])).astype(int)
    b["bowler_runs"] = b["batsman_runs"] + b["extra_runs"].where(extra.isin(["wides", "noballs"]), 0)
    not_bowler = ["run out", "retired hurt", "retired out", "obstructing the field"]
    b["bowler_wicket"] = (out & ~kind.isin(not_bowler)).astype(int)
    b["batter_out"] = (out & (kind != "retired hurt")).astype(int)

    zero_based = b["over"].min() == 0
    log("deliveries: over numbering", "Change overs numbered from 0 to start from 1",
        pd.Series(zero_based, index=b.index))
    if zero_based:
        b["over"] = b["over"] + 1
    flag("deliveries", b, "deliveries: invalid over number", "Keep and flag if outside 1 to 20",
         ~b["over"].between(1, 20))
    b["phase"] = pd.cut(b["over"], [0, 6, 15, 20], labels=["Powerplay", "Middle", "Death"])

    group = ["match_id", "inning", "over"]
    legal = b.groupby(group)["legal_ball"].transform("sum")
    last = b.groupby(["match_id", "inning"])["over"].transform("max")
    flag("deliveries", b, "deliveries: possible short over (delivery rows)",
         "Flag non-final overs with under 6 legal balls; add nothing",
         ~super_over & (legal < 6) & (b["over"] < last))
    return b.rename(columns={"over": "over_no", "ball": "ball_no"})


def main():
    matches = pd.read_csv(RAW / "matches.csv", dtype={"season": str})
    balls = pd.read_csv(RAW / "deliveries.csv")
    before = (len(matches), len(balls), balls["total_runs"].sum())

    matches = clean_matches(matches)
    balls = clean_deliveries(balls, matches["match_id"])

    after = (len(matches), len(balls), balls["total_runs"].sum())
    assert before == after, f"Rows or runs changed: {before} -> {after}"

    CLEAN.mkdir(parents=True, exist_ok=True)
    matches.to_csv(CLEAN / "matches_clean.csv", index=False)
    balls.to_csv(CLEAN / "deliveries_clean.csv", index=False)
    pd.DataFrame(log_rows).to_csv(CLEAN / "data_quality_log.csv", index=False)
    pd.DataFrame(flagged, columns=["table", "csv_line", "match_id", "issue"]).to_csv(
        CLEAN / "flagged_rows.csv", index=False)

    print(pd.DataFrame(log_rows)[["issue", "rows_affected"]].to_string(index=False))
    print(f"\nMatches {after[0]}, deliveries {after[1]}, total runs {after[2]}: nothing dropped.")


if __name__ == "__main__":
    main()
