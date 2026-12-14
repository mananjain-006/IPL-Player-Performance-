"""Python analysis: reads output/ipl_star.db and saves 5 charts in analysis/charts/.

Run:  python analysis/analysis_charts.py      (needs pandas and matplotlib)
"""
import sqlite3
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

BASE = Path(__file__).resolve().parents[1]
OUT = Path(__file__).resolve().parent / "charts"
OUT.mkdir(exist_ok=True)
NAVY, ORANGE, GREY, RED = "#1B3A6B", "#F28C28", "#9AA5B1", "#D64550"
db = sqlite3.connect(BASE / "output" / "ipl_star.db")


def q(sql):
    return pd.read_sql_query(sql, db)


def finish(fig, ax, title, xlabel, ylabel, name):
    ax.set_title(title, loc="left", fontsize=13, fontweight="bold")
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    fig.tight_layout()
    fig.savefig(OUT / name, dpi=150, facecolor="white")
    plt.close(fig)


# 1. Scoring trend: average runs per innings by season
d = q("""SELECT d.season, ROUND(1.0*SUM(f.total_runs)/COUNT(DISTINCT f.match_id||'-'||f.inning),1) AS avg_runs
         FROM fact_delivery f JOIN dim_date d ON d.date_key=f.date_key
         WHERE f.is_super_over=0 GROUP BY d.season ORDER BY d.season""")
fig, ax = plt.subplots(figsize=(8, 4.5))
ax.plot(d.season, d.avg_runs, color=NAVY, marker="o", linewidth=2)
ax.annotate(f"{d.avg_runs.iloc[-1]:.0f}", (d.season.iloc[-1], d.avg_runs.iloc[-1]), textcoords="offset points", xytext=(0, 8), ha="center")
finish(fig, ax, "Average runs per innings by season", "Season", "Runs per innings", "01_scoring_trend.png")

# 2. Top 10 run scorers (all seasons)
d = q("""SELECT p.player_name, SUM(f.batsman_runs) runs FROM fact_delivery f
         JOIN dim_player p ON p.player_key=f.batter_key WHERE f.is_super_over=0
         GROUP BY 1 ORDER BY runs DESC LIMIT 10""").iloc[::-1]
fig, ax = plt.subplots(figsize=(8, 4.5))
bars = ax.barh(d.player_name, d.runs, color=NAVY)
ax.bar_label(bars, fmt="{:,.0f}", padding=3)
finish(fig, ax, "Top 10 run scorers, 2008-2024", "Runs", "", "02_top_run_scorers.png")

# 3. Top 10 wicket takers (bowler wickets only)
d = q("""SELECT p.player_name, SUM(f.bowler_wicket) w FROM fact_delivery f
         JOIN dim_player p ON p.player_key=f.bowler_key WHERE f.is_super_over=0
         GROUP BY 1 ORDER BY w DESC LIMIT 10""").iloc[::-1]
fig, ax = plt.subplots(figsize=(8, 4.5))
bars = ax.barh(d.player_name, d.w, color=ORANGE)
ax.bar_label(bars, padding=3)
finish(fig, ax, "Top 10 wicket takers, 2008-2024", "Wickets", "", "03_top_wicket_takers.png")

# 4. Strike rate and economy by phase
d = q("""SELECT phase,
         ROUND(100.0*SUM(batsman_runs)/SUM(ball_faced),1) sr,
         ROUND(6.0*SUM(bowler_runs)/SUM(legal_ball),2) econ
         FROM fact_delivery WHERE is_super_over=0 GROUP BY phase""")
d["o"] = d.phase.map({"Powerplay": 1, "Middle": 2, "Death": 3})
d = d.sort_values("o")
fig, (a1, a2) = plt.subplots(1, 2, figsize=(9, 4))
b = a1.bar(d.phase, d.sr, color=NAVY); a1.bar_label(b, padding=2)
b = a2.bar(d.phase, d.econ, color=[GREY, GREY, RED]); a2.bar_label(b, padding=2)
a1.set_title("Strike rate by phase", loc="left", fontweight="bold")
a2.set_title("Economy by phase", loc="left", fontweight="bold")
for a in (a1, a2):
    for s in ("top", "right"):
        a.spines[s].set_visible(False)
fig.tight_layout(); fig.savefig(OUT / "04_phase_sr_economy.png", dpi=150, facecolor="white"); plt.close(fig)

# 5. Death-over economy by team (3 costliest in red)
d = q("""SELECT t.team_name, ROUND(6.0*SUM(f.bowler_runs)/SUM(f.legal_ball),2) econ
         FROM fact_delivery f JOIN dim_team t ON t.team_key=f.bowling_team_key
         WHERE f.is_super_over=0 AND f.phase='Death'
         GROUP BY 1 HAVING SUM(f.legal_ball)>=600 ORDER BY econ""")
colors = [GREY] * (len(d) - 3) + [RED] * 3
fig, ax = plt.subplots(figsize=(8, 5))
bars = ax.barh(d.team_name, d.econ, color=colors)
ax.bar_label(bars, fmt="{:.2f}", padding=3)
finish(fig, ax, "Death-over economy by team (red = 3 costliest)", "Runs per over", "", "05_death_economy_by_team.png")
print("Saved 5 charts in", OUT)
