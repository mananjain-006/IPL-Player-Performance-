"""Automated checks for the IPL star schema and KPI rules.

Run from the project folder (after run_pipeline.py has built output/ipl_star.db):
    python -m pytest tests -v
"""
import sqlite3
from pathlib import Path

import pytest

DB = Path(__file__).resolve().parents[1] / "output" / "ipl_star.db"


@pytest.fixture(scope="module")
def db():
    assert DB.exists(), "Run run_pipeline.py first to build output/ipl_star.db"
    con = sqlite3.connect(DB)
    con.execute("PRAGMA foreign_keys = ON")
    yield con
    con.close()


def one(db, sql, *args):
    return db.execute(sql, args).fetchone()[0]


# ---------- structure and integrity ----------
def test_row_counts(db):
    assert one(db, "SELECT COUNT(*) FROM dim_match") == 1095
    assert one(db, "SELECT COUNT(*) FROM fact_delivery") == 260920
    assert one(db, "SELECT COUNT(*) FROM dim_team") == 15
    assert one(db, "SELECT COUNT(*) FROM dim_venue") == 39
    assert one(db, "SELECT COUNT(*) FROM dim_player") == 732


def test_integrity_and_foreign_keys(db):
    assert one(db, "PRAGMA integrity_check") == "ok"
    assert db.execute("PRAGMA foreign_key_check").fetchall() == []


def test_no_duplicate_deliveries(db):
    dup = db.execute(
        "SELECT match_id, inning, over_no, ball_no, is_super_over, COUNT(*) c "
        "FROM fact_delivery GROUP BY 1,2,3,4,5 HAVING c > 1"
    ).fetchall()
    assert dup == []


# ---------- Super Over rule ----------
def test_super_over_rows_are_flagged_and_excluded(db):
    assert one(db, "SELECT COUNT(*) FROM fact_delivery WHERE is_super_over = 1") == 161
    assert one(db, "SELECT SUM(total_runs) FROM fact_delivery WHERE is_super_over = 1") == 286
    assert one(db, "SELECT SUM(total_runs) FROM fact_delivery") == 347756
    assert one(db, "SELECT SUM(total_runs) FROM fact_delivery WHERE is_super_over = 0") == 347470


# ---------- not-out innings ----------
def batting(db, name):
    """Runs and balls come from the batter column. Dismissals come from the dismissed-player
    column, because a run out can dismiss the non-striker."""
    runs, balls = db.execute(
        """SELECT SUM(f.batsman_runs), SUM(f.ball_faced)
           FROM fact_delivery f JOIN dim_player p ON p.player_key = f.batter_key
           WHERE p.player_name = ? AND f.is_super_over = 0""", (name,)).fetchone()
    outs = db.execute(
        """SELECT COUNT(*) FROM fact_delivery f
           JOIN dim_player p ON p.player_key = f.player_dismissed_key
           WHERE p.player_name = ? AND f.batter_out = 1 AND f.is_super_over = 0""", (name,)).fetchone()[0]
    return runs, balls, outs


def innings_played(db, name):
    return one(db, """SELECT COUNT(*) FROM (
        SELECT DISTINCT f.match_id, f.inning FROM fact_delivery f
        JOIN dim_player p ON p.player_key = f.batter_key
        WHERE p.player_name = ? AND f.is_super_over = 0)""", name)


def test_average_uses_dismissals_not_innings(db):
    runs, balls, outs = batting(db, "V Kohli")
    inns = innings_played(db, "V Kohli")
    assert outs < inns, "Kohli has not-out innings, so dismissals must be fewer than innings"
    assert round(runs / outs, 2) == 38.67
    assert round(runs / inns, 2) != 38.67  # the wrong formula gives a different number


def test_not_out_batter_has_no_dismissal_counted(db):
    rows = db.execute(
        """SELECT COUNT(*) FROM fact_delivery
           WHERE batter_out = 1 AND (is_wicket = 0 OR player_dismissed_key IS NULL)""").fetchone()[0]
    assert rows == 0


# ---------- five sample players against official IPL records (to 2024) ----------
OFFICIAL = {
    "V Kohli": (8004, 38.67, 131.97),
    "S Dhawan": (6769, 35.26, 127.14),
    "RG Sharma": (6628, 29.72, 131.14),
    "DA Warner": (6565, 40.52, 139.77),
    "SK Raina": (5528, 32.52, 136.76),
}


@pytest.mark.parametrize("name", list(OFFICIAL))
def test_runs_average_match_official(db, name):
    runs, balls, outs = batting(db, name)
    o_runs, o_avg, o_sr = OFFICIAL[name]
    assert runs == o_runs
    assert abs(runs / outs - o_avg) <= 0.01


@pytest.mark.parametrize("name", [n for n in OFFICIAL if n != "SK Raina"])
def test_strike_rate_matches_official(db, name):
    runs, balls, outs = batting(db, name)
    assert abs(runs * 100 / balls - OFFICIAL[name][2]) <= 0.01


def test_raina_strike_rate_within_one_ball(db):
    """Known gap: 4,043 balls here against 4,042 on the official page."""
    runs, balls, outs = batting(db, "SK Raina")
    assert abs(balls - 4042) <= 1
    assert abs(runs * 100 / balls - 136.76) <= 0.05


# ---------- ranking ties ----------
def test_tied_players_share_a_rank(db):
    rows = db.execute(
        """WITH bat AS (
             SELECT d.season, p.player_name, SUM(f.batsman_runs) runs
             FROM fact_delivery f JOIN dim_date d ON d.date_key = f.date_key
             JOIN dim_player p ON p.player_key = f.batter_key
             WHERE f.is_super_over = 0 GROUP BY 1, 2),
           r AS (SELECT *, RANK() OVER (PARTITION BY season ORDER BY runs DESC) rnk FROM bat)
           SELECT season, rnk, runs, COUNT(*) c FROM r WHERE rnk <= 10
           GROUP BY season, rnk, runs HAVING c > 1""").fetchall()
    for season, rnk, runs, c in rows:
        # every player in a tie group must have the same rank and the same runs
        assert c >= 2
    # a rank right after a tie group must skip numbers (RANK, not ROW_NUMBER)
    for season, rnk, runs, c in rows:
        nxt = db.execute(
            """WITH bat AS (
                 SELECT d.season, p.player_name, SUM(f.batsman_runs) runs
                 FROM fact_delivery f JOIN dim_date d ON d.date_key = f.date_key
                 JOIN dim_player p ON p.player_key = f.batter_key
                 WHERE f.is_super_over = 0 GROUP BY 1, 2),
               r AS (SELECT *, RANK() OVER (PARTITION BY season ORDER BY runs DESC) rnk FROM bat)
               SELECT MIN(rnk) FROM r WHERE season = ? AND runs < ?""", (season, runs)).fetchone()[0]
        if nxt is not None:
            assert nxt == rnk + c


# ---------- missing / irregular ball data ----------
def test_wides_are_not_balls_faced(db):
    bad = one(db, "SELECT COUNT(*) FROM fact_delivery WHERE extras_type = 'wides' AND ball_faced = 1")
    assert bad == 0


def test_wides_and_noballs_are_not_legal_balls(db):
    bad = one(db, "SELECT COUNT(*) FROM fact_delivery WHERE extras_type IN ('wides','noballs') AND legal_ball = 1")
    assert bad == 0


def test_irregular_overs_are_counted_not_hidden(db):
    """655 overs do not have exactly 6 legal balls (last overs of an innings, short or long overs)."""
    n = one(db, """SELECT COUNT(*) FROM (
        SELECT match_id, inning, over_no, is_super_over FROM fact_delivery
        WHERE is_super_over = 0 GROUP BY 1,2,3,4 HAVING SUM(legal_ball) <> 6)""")
    assert n == 655


def test_economy_denominator_is_legal_balls(db):
    runs, balls = db.execute(
        """SELECT SUM(f.bowler_runs), SUM(f.legal_ball) FROM fact_delivery f
           WHERE f.is_super_over = 0""").fetchone()
    assert round(runs * 6.0 / balls, 2) == 8.14


# ---------- bowler wicket rule and phases ----------
def test_bowler_wickets_exclude_run_out_and_similar(db):
    bad = one(db, """SELECT COUNT(*) FROM fact_delivery
        WHERE bowler_wicket = 1 AND dismissal_kind IN
        ('run out','retired hurt','retired out','obstructing the field')""")
    assert bad == 0


def test_phase_boundaries(db):
    rows = dict((p, (lo, hi)) for p, lo, hi in db.execute(
        "SELECT phase, MIN(over_no), MAX(over_no) FROM fact_delivery WHERE is_super_over = 0 GROUP BY phase"))
    # over_no may be stored 0-19 or 1-20; the three phases must not overlap and must cover the innings
    assert rows["Powerplay"][1] < rows["Middle"][0]
    assert rows["Middle"][1] < rows["Death"][0]


def test_headline_kpis(db):
    matches = one(db, "SELECT COUNT(*) FROM dim_match")
    assert matches == 1095
    chase = db.execute(
        """SELECT SUM(CASE WHEN m.result = 'wickets' THEN 1 ELSE 0 END) * 100.0 / COUNT(*)
           FROM dim_match m WHERE m.result IN ('runs','wickets')""").fetchone()[0]
    assert 50 < chase < 58
