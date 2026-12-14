"""Compute IPL KPIs from the cleaned data, save reports/kpis.json and 4 PNG charts.

Run:    python compute_kpis.py            (in Colab: %run compute_kpis.py)
Needs:  data/clean/matches_clean.csv and data/clean/deliveries_clean.csv
        (made by clean_ipl.py), plus pandas and matplotlib.
Makes:  reports/kpis.json
        reports/chart1_monthly_trend.png
        reports/chart2_by_city.png
        reports/chart3_by_phase.png
        reports/chart4_problem_area.png
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")                       # draw to files, no screen needed
import matplotlib.pyplot as plt
import pandas as pd

BASE = Path(__file__).resolve().parent if "__file__" in globals() else Path.cwd()
CLEAN = BASE / "data" / "clean"
REPORTS = BASE / "reports"
REPORTS.mkdir(exist_ok=True)

# ----- Assumptions (change here if your trainer says otherwise) -----
MIN_BALLS = 125          # a batter needs 125+ balls in a season to be "qualified" (my suggestion)
MIN_LEGAL_BALLS = 120    # a bowler needs 20+ overs in a season to be "qualified" (my suggestion)
MIN_MONTH_INNINGS = 10   # months with fewer than 10 innings (5 matches) are left off chart 1: too few to trust
MIN_TEAM_BALLS = 1500    # a team needs 1500+ death-over balls bowled to appear in chart 4
# Super Overs are excluded from every KPI and chart (they are tie-breakers, not normal innings).
# "Region" in the brief is taken to be the match CITY, because the IPL data has no region field.
# "Category" is taken to be the over PHASE (Powerplay, Middle, Death), the only category in the data.
# "Problem area" is taken to be bowling in the death overs, where runs leak the fastest.
# Boundary % counts deliveries where the batter was credited 4 or 6 runs. A 4 run by running is rare, so ignored.
# A dot ball is a legal delivery with zero total runs (no runs, no extras).

plt.rcParams["font.family"] = "DejaVu Sans"   # same font on every computer, so titles fit the same way
BLUE, GREY, RED = "#257de0", "#9c9c9c", "#ec4647"   # default chart palette: series blue, neutral, alert red
TEXT, SOFT = "#191919", "#666666"

matches = pd.read_csv(CLEAN / "matches_clean.csv", parse_dates=["match_date"])
balls = pd.read_csv(CLEAN / "deliveries_clean.csv")
balls = balls[balls["is_super_over"] == 0].copy()
matches = matches[matches["match_id"].isin(balls["match_id"])].copy()
matches["city"] = matches["city"].replace({"Bangalore": "Bengaluru"})   # same city, two spellings

# ---------- KPIs ----------
legal = balls[balls["legal_ball"] == 1]
innings = balls.groupby(["match_id", "inning"])["total_runs"].sum()
first_innings = innings.xs(1, level="inning")
runs_by_batter = balls.groupby("batter")["batsman_runs"].sum().sort_values(ascending=False)
wickets_by_bowler = balls.groupby("bowler")["bowler_wicket"].sum().sort_values(ascending=False)

# Chasing win %: team batting second won. Matches with no winner (ties, no result) are left out.
second = balls[balls["inning"] == 2].groupby("match_id")["batting_team"].first()
decided = matches[matches["winner"] != "No winner"].set_index("match_id")
chase = decided.join(second.rename("chasing_team"), how="inner")
chasing_win_pct = (chase["winner"] == chase["chasing_team"]).mean() * 100

kpis = {
    "matches": int(matches["match_id"].nunique()),
    "seasons": int(matches["season"].nunique()),
    "deliveries": int(len(balls)),
    "total_runs": int(balls["total_runs"].sum()),
    "avg_runs_per_innings": round(float(innings.mean()), 2),
    "avg_first_innings_score": round(float(first_innings.mean()), 2),
    "league_strike_rate": round(balls["batsman_runs"].sum() * 100 / balls["ball_faced"].sum(), 2),
    "league_economy": round(balls["bowler_runs"].sum() * 6 / balls["legal_ball"].sum(), 2),
    "boundary_pct_of_balls_faced": round(balls["batsman_runs"].isin([4, 6]).sum() * 100 / balls["ball_faced"].sum(), 2),
    "dot_ball_pct": round(((legal["total_runs"] == 0).mean()) * 100, 2),
    "wickets_per_match": round(float(balls["bowler_wicket"].sum() / matches["match_id"].nunique()), 2),
    "chasing_win_pct": round(float(chasing_win_pct), 2),
    "top_run_scorer": {"player": runs_by_batter.index[0], "runs": int(runs_by_batter.iloc[0])},
    "top_wicket_taker": {"player": wickets_by_bowler.index[0], "wickets": int(wickets_by_bowler.iloc[0])},
}
(REPORTS / "kpis.json").write_text(json.dumps(kpis, indent=2), encoding="utf-8")
print(json.dumps(kpis, indent=2))


# ---------- Charts ----------
def style(ax, title, xlabel, ylabel):
    ax.set_title(title, fontsize=13, fontweight="bold", color=TEXT, loc="left")
    ax.set_xlabel(xlabel, color=SOFT)
    ax.set_ylabel(ylabel, color=SOFT)
    ax.tick_params(colors=SOFT)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color("#cccccc")
    ax.grid(axis="y", color="#e5e5e5", linewidth=0.8)
    ax.set_axisbelow(True)


def save(fig, name):
    fig.tight_layout()
    fig.savefig(REPORTS / name, dpi=150, facecolor="white")
    plt.close(fig)


def bar_labels(ax, bars, fmt="{:.1f}"):
    for bar in bars:
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height(), fmt.format(bar.get_height()),
                ha="center", va="bottom", fontsize=9, color=TEXT)


# 1. Monthly trend: average runs per innings in each calendar month (IPL runs March to June).
#    The line breaks between seasons because there are no matches in the other months.
per_innings = innings.rename("runs").reset_index().merge(
    matches[["match_id", "match_date"]], on="match_id")
per_innings["month"] = per_innings["match_date"].dt.to_period("M").dt.to_timestamp()
month_stats = per_innings.groupby("month")["runs"].agg(["mean", "size"])
monthly = month_stats.loc[month_stats["size"] >= MIN_MONTH_INNINGS, "mean"]
monthly = monthly.reindex(pd.date_range(monthly.index.min(), monthly.index.max(), freq="MS"))   # blank months break the line
fig, ax = plt.subplots(figsize=(10, 4.8))
ax.plot(monthly.index, monthly.values, color=BLUE, linewidth=2, marker="o", markersize=5)
style(ax, "Average runs per innings by month", "Month (IPL seasons, 2008 onwards)", "Average runs per innings")
save(fig, "chart1_monthly_trend.png")

# 2. By region: average runs per innings in the 10 cities with the most matches.
city_runs = per_innings.merge(matches[["match_id", "city"]], on="match_id")
by_city = city_runs.groupby("city")["runs"].agg(["mean", "size"])
top_cities = matches["city"].value_counts().head(10).index
by_city = by_city.loc[top_cities].sort_values("mean")
fig, ax = plt.subplots(figsize=(10, 5.5))
bars = ax.barh(by_city.index, by_city["mean"], color=BLUE, height=0.6)
for bar in bars:
    ax.text(bar.get_width() + 0.5, bar.get_y() + bar.get_height() / 2, f"{bar.get_width():.1f}",
            va="center", fontsize=9, color=TEXT)
style(ax, "Average runs per innings by city (10 busiest cities)", "Average runs per innings", "City")
ax.grid(axis="y", visible=False)
ax.grid(axis="x", color="#e5e5e5", linewidth=0.8)
save(fig, "chart2_by_city.png")

# 3. By category: runs per over in each phase.
phase = balls.groupby("phase").agg(runs=("total_runs", "sum"), legal=("legal_ball", "sum"))
phase["runs_per_over"] = phase["runs"] * 6 / phase["legal"]
phase = phase.loc[["Powerplay", "Middle", "Death"]]
fig, ax = plt.subplots(figsize=(8, 5))
bars = ax.bar(phase.index, phase["runs_per_over"], color=BLUE, width=0.55)
bar_labels(ax, bars, "{:.2f}")
style(ax, "Runs per over by phase of the innings", "Phase (Powerplay 1-6, Middle 7-15, Death 16-20)", "Runs per over")
save(fig, "chart3_by_phase.png")

# 4. Problem area: death-over economy by bowling team. The 3 most expensive teams are highlighted.
death = balls[balls["phase"] == "Death"].groupby("bowling_team").agg(
    runs=("bowler_runs", "sum"), legal=("legal_ball", "sum"))
death = death[death["legal"] >= MIN_TEAM_BALLS]
death["economy"] = death["runs"] * 6 / death["legal"]
death = death.sort_values("economy")
colors = [RED if i >= len(death) - 3 else GREY for i in range(len(death))]
fig, ax = plt.subplots(figsize=(10, 6))
bars = ax.barh(death.index, death["economy"], color=colors, height=0.6)
for bar in bars:
    ax.text(bar.get_width() + 0.05, bar.get_y() + bar.get_height() / 2, f"{bar.get_width():.2f}",
            va="center", fontsize=9, color=TEXT)
style(ax, "Problem area: death-over economy by bowling team",
      "Runs conceded per over in overs 16-20 (3 most expensive in red)", "Bowling team")
ax.grid(axis="y", visible=False)
ax.grid(axis="x", color="#e5e5e5", linewidth=0.8)
save(fig, "chart4_problem_area.png")

print("\nSaved reports/kpis.json and 4 PNG charts in", REPORTS)
