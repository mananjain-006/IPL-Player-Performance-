"""Build the SQLite star schema, load the cleaned CSVs and run every query.

Folder layout (keep these names):
    run_pipeline.py
    sql/schema.sql
    sql/queries.sql
    data/clean/matches_clean.csv
    data/clean/deliveries_clean.csv

Run:   python run_pipeline.py          (in Colab: %run run_pipeline.py)
Makes: output/ipl_star.db
       output/query_results/<query name>.csv   one CSV per query
Needs: pandas
"""
import re
import sqlite3
from pathlib import Path

import pandas as pd

BASE = Path(__file__).resolve().parent if "__file__" in globals() else Path.cwd()
SCHEMA = BASE / "sql" / "schema.sql"
QUERIES = BASE / "sql" / "queries.sql"
CLEAN = BASE / "data" / "clean"
OUTPUT = BASE / "output"
DATABASE = OUTPUT / "ipl_star.db"
RESULTS = OUTPUT / "query_results"


def stop(message, db=None):
    if db is not None:
        db.close()
    raise SystemExit(message)


def load(db, table, df):
    """Insert all rows. If a rule rejects any row, save the failures and stop."""
    columns = ",".join(df.columns)
    marks = ",".join("?" * len(df.columns))
    sql = f"INSERT INTO {table} ({columns}) VALUES ({marks})"
    rows = df.astype(object).where(df.notna(), None).values.tolist()
    try:
        db.executemany(sql, rows)
        db.commit()
        print(f"{table:<14}{len(rows):>9} rows")
        return
    except sqlite3.IntegrityError:
        db.rollback()
    failed = []                                   # find exactly which rows break a rule
    for number, row in enumerate(rows, 1):
        try:
            db.execute(sql, row)
        except sqlite3.IntegrityError as error:
            failed.append({**dict(zip(df.columns, row)), "row_number": number, "error": str(error)})
    db.rollback()
    OUTPUT.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(failed).to_csv(OUTPUT / "rejected_rows.csv", index=False)
    print(pd.DataFrame(failed)["error"].value_counts())
    stop(f"{table}: {len(failed)} rows failed a rule. See output/rejected_rows.csv", db)


def lookup(db, frame, columns, table, key, name):
    """Create a dimension from all distinct names; return a name -> key mapping."""
    names = sorted(pd.unique(frame[columns].stack().dropna()))
    mapping = {value: number for number, value in enumerate(names, 1)}
    load(db, table, pd.DataFrame({key: list(mapping.values()), name: list(mapping)}))
    return mapping


def build_database():
    for path in (SCHEMA, QUERIES, CLEAN / "matches_clean.csv", CLEAN / "deliveries_clean.csv"):
        if not path.exists():
            stop(f"Missing file: {path.relative_to(BASE)}")
    matches = pd.read_csv(CLEAN / "matches_clean.csv")
    balls = pd.read_csv(CLEAN / "deliveries_clean.csv")

    # Same stadium written with two city names -> one city name
    matches["city"] = matches["city"].replace({"Bangalore": "Bengaluru"})
    matches.loc[matches["venue"] == "Dr DY Patil Sports Academy", "city"] = "Navi Mumbai"

    OUTPUT.mkdir(parents=True, exist_ok=True)
    DATABASE.unlink(missing_ok=True)              # fresh database on every run
    db = sqlite3.connect(DATABASE)
    db.executescript(SCHEMA.read_text())

    date = pd.to_datetime(matches["match_date"])
    matches["date_key"] = date.dt.strftime("%Y%m%d").astype(int)
    dates = pd.DataFrame({
        "date_key": matches["date_key"], "full_date": date.dt.strftime("%Y-%m-%d"),
        "season": matches["season"], "month_no": date.dt.month, "day_no": date.dt.day,
    }).drop_duplicates()
    load(db, "dim_date", dates)

    venues = matches[["venue", "city"]].drop_duplicates().reset_index(drop=True)
    venues["venue_key"] = venues.index + 1
    load(db, "dim_venue", venues.rename(columns={"venue": "venue_name"}))
    matches = matches.merge(venues, on=["venue", "city"], how="left")

    teams = lookup(db, balls, ["batting_team", "bowling_team"], "dim_team", "team_key", "team_name")
    players = lookup(db, balls, ["batter", "non_striker", "bowler", "player_dismissed"],
                     "dim_player", "player_key", "player_name")
    load(db, "dim_match", matches[[
        "match_id", "match_type", "team1", "team2", "toss_winner", "toss_decision", "winner",
        "result", "result_margin", "target_runs", "target_overs", "super_over", "method",
        "player_of_match", "umpire1", "umpire2"]])

    fact = balls.merge(matches[["match_id", "date_key", "venue_key"]], on="match_id", how="left")
    if len(fact) != len(balls):
        stop("A match_id appears twice in matches_clean.csv", db)
    for column in ["batting_team", "bowling_team"]:
        fact[column + "_key"] = fact[column].map(teams).astype("Int64")
    for column in ["batter", "non_striker", "bowler", "player_dismissed"]:
        fact[column + "_key"] = fact[column].map(players).astype("Int64")
    for column in ["date_key", "venue_key"]:
        fact[column] = fact[column].astype("Int64")
    fact["delivery_key"] = range(1, len(fact) + 1)
    wanted = [row[1] for row in db.execute("PRAGMA table_info(fact_delivery)")]
    load(db, "fact_delivery", fact[wanted])

    count, runs = db.execute("SELECT COUNT(*), SUM(total_runs) FROM fact_delivery").fetchone()
    match_count = db.execute("SELECT COUNT(*) FROM dim_match").fetchone()[0]
    broken = db.execute("PRAGMA foreign_key_check").fetchall()
    print(f"\nMatches {match_count}, deliveries {count}, total runs {runs}")
    if not (match_count == len(matches) and count == len(balls)
            and runs == balls["total_runs"].sum() and not broken):
        stop("RECONCILIATION FAILED: counts or runs differ from the CSV files", db)
    print("RECONCILIATION PASSED")
    return db


def run_queries(db):
    """Run every '-- name:' block in sql/queries.sql and save one CSV per query."""
    RESULTS.mkdir(parents=True, exist_ok=True)
    parts = re.split(r"(?m)^-- name:\s*(\S+)\s*$", QUERIES.read_text())
    blocks = list(zip(parts[1::2], parts[2::2]))
    if not blocks:
        stop("No '-- name:' lines found in sql/queries.sql", db)
    print(f"\nRunning {len(blocks)} queries")
    summary = []
    for name, sql in blocks:
        try:
            result = pd.read_sql_query(sql.strip(), db)
        except Exception as error:               # show which query failed, then stop
            stop(f"Query {name} failed: {error}", db)
        result.to_csv(RESULTS / f"{name}.csv", index=False)
        summary.append({"query": name, "rows": len(result)})
        if result.empty:
            print(f"  WARNING: {name} returned no rows")
    print(pd.DataFrame(summary).to_string(index=False))
    print(f"\nCSV files saved in {RESULTS.relative_to(BASE)}")


if __name__ == "__main__":
    database = build_database()
    run_queries(database)
    database.close()
