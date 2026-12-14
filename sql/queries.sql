-- IPL Player Performance: 7 business queries (SQLite)
-- Run order and file names come from the "-- name:" lines. Keep one query per block.
-- Every season figure excludes Super Overs (is_super_over = 0).
--
-- ORACLE DIFFERENCES (marked again as "-- ORACLE:" where they apply):
--   1. LIMIT n            -> FETCH FIRST n ROWS ONLY
--   2. Table aliases      -> no AS keyword (already written this way, so it works in both)
--   3. NULL ordering      -> Oracle puts NULLs first in DESC order; SQLite puts them last
--   4. Division           -> SQLite truncates integer / integer; Oracle does not (we use 1.0 * to be safe)
--   5. Trailing ";"       -> fine in SQL Developer; remove it when running from python-oracledb
--   6. Column types       -> see schema.sql notes (NUMBER, VARCHAR2, DATE, IDENTITY keys)
-- LAG, RANK, CASE, CTEs (WITH), COALESCE, ROUND and ABS work the same in both.

-- name: q01_top10_run_scorers_by_season
-- Business question 1: Who are the top 10 run scorers in each season?
WITH bat AS (
    SELECT d.season, p.player_name,
           SUM(f.batsman_runs) AS runs,
           SUM(f.ball_faced)   AS balls
    FROM fact_delivery f
    JOIN dim_date   d ON d.date_key   = f.date_key
    JOIN dim_player p ON p.player_key = f.batter_key
    WHERE f.is_super_over = 0
    GROUP BY d.season, p.player_name
)
SELECT season, player_name, runs, balls,
       ROUND(runs * 100.0 / NULLIF(balls, 0), 2) AS strike_rate,
       rnk
FROM (
    SELECT bat.*, RANK() OVER (PARTITION BY season ORDER BY runs DESC) AS rnk
    FROM bat
)
WHERE rnk <= 10          -- tied players share a rank, so a season can list more than 10
ORDER BY season, rnk, player_name;

-- name: q02_top10_wicket_takers_by_season
-- Business question 2: Who are the top 10 wicket takers in each season?
WITH bowl AS (
    SELECT d.season, p.player_name,
           SUM(f.bowler_wicket) AS wickets,
           SUM(f.bowler_runs)   AS runs_conceded,
           SUM(f.legal_ball)    AS legal_balls
    FROM fact_delivery f
    JOIN dim_date   d ON d.date_key   = f.date_key
    JOIN dim_player p ON p.player_key = f.bowler_key
    WHERE f.is_super_over = 0
    GROUP BY d.season, p.player_name
)
SELECT season, player_name, wickets,
       ROUND(runs_conceded * 6.0 / NULLIF(legal_balls, 0), 2) AS economy,
       rnk
FROM (
    SELECT bowl.*, RANK() OVER (PARTITION BY season ORDER BY wickets DESC) AS rnk
    FROM bowl
)
WHERE rnk <= 10
ORDER BY season, rnk, player_name;

-- name: q03_best_batting_average_and_strike_rate
-- Business questions 3 and 4: Which qualified batters (125+ balls in a season)
-- have the highest batting average, and how fast do they score? Top 5 per season.
WITH bat AS (
    SELECT d.season, p.player_name,
           SUM(f.batsman_runs) AS runs,
           SUM(f.ball_faced)   AS balls
    FROM fact_delivery f
    JOIN dim_date   d ON d.date_key   = f.date_key
    JOIN dim_player p ON p.player_key = f.batter_key
    WHERE f.is_super_over = 0
    GROUP BY d.season, p.player_name
),
outs AS (
    SELECT d.season, p.player_name, COUNT(*) AS dismissals
    FROM fact_delivery f
    JOIN dim_date   d ON d.date_key   = f.date_key
    JOIN dim_player p ON p.player_key = f.player_dismissed_key
    WHERE f.is_super_over = 0 AND f.batter_out = 1
    GROUP BY d.season, p.player_name
),
stats AS (
    SELECT b.season, b.player_name, b.runs, b.balls, o.dismissals,
           ROUND(b.runs * 1.0 / o.dismissals, 2)   AS batting_avg,
           ROUND(b.runs * 100.0 / b.balls, 2)      AS strike_rate
    FROM bat b
    JOIN outs o ON o.season = b.season AND o.player_name = b.player_name   -- inner join: a batter with no dismissal has no average
    WHERE b.balls >= 125
)
SELECT season, player_name, runs, balls, dismissals, batting_avg, strike_rate,
       CASE WHEN strike_rate >= 150 THEN 'Aggressive'
            WHEN strike_rate >= 130 THEN 'Strong'
            ELSE 'Steady' END AS scoring_style,
       rnk
FROM (
    SELECT stats.*, RANK() OVER (PARTITION BY season ORDER BY batting_avg DESC) AS rnk
    FROM stats
)
WHERE rnk <= 5
ORDER BY season, rnk, player_name;

-- name: q04_best_bowling_economy
-- Business question 5: Which qualified bowlers (20+ overs = 120 legal balls in a season)
-- have the best economy rate? Top 5 per season.
WITH bowl AS (
    SELECT d.season, p.player_name,
           SUM(f.bowler_runs)   AS runs_conceded,
           SUM(f.legal_ball)    AS legal_balls,
           SUM(f.bowler_wicket) AS wickets
    FROM fact_delivery f
    JOIN dim_date   d ON d.date_key   = f.date_key
    JOIN dim_player p ON p.player_key = f.bowler_key
    WHERE f.is_super_over = 0
    GROUP BY d.season, p.player_name
    HAVING SUM(f.legal_ball) >= 120
),
stats AS (
    SELECT bowl.*, ROUND(runs_conceded * 6.0 / legal_balls, 2) AS economy
    FROM bowl
)
SELECT season, player_name, legal_balls, runs_conceded, wickets, economy,
       CASE WHEN economy < 7   THEN 'Excellent'
            WHEN economy < 8.5 THEN 'Good'
            ELSE 'Expensive' END AS economy_band,
       rnk
FROM (
    SELECT stats.*, RANK() OVER (PARTITION BY season ORDER BY economy ASC) AS rnk
    FROM stats
)
WHERE rnk <= 5
ORDER BY season, rnk, player_name;

-- name: q05_performance_by_phase
-- Business question 8: How does scoring and bowling differ between powerplay,
-- middle overs and death overs? League-wide, by season.
SELECT d.season, f.phase,
       CASE f.phase WHEN 'Powerplay' THEN 1
                    WHEN 'Middle'    THEN 2
                    ELSE 3 END                                            AS phase_order,
       SUM(f.batsman_runs)                                                AS batter_runs,
       SUM(f.ball_faced)                                                  AS balls_faced,
       ROUND(SUM(f.batsman_runs) * 100.0 / NULLIF(SUM(f.ball_faced), 0), 2) AS strike_rate,
       SUM(f.batter_out)                                                  AS dismissals,
       ROUND(SUM(f.bowler_runs) * 6.0 / NULLIF(SUM(f.legal_ball), 0), 2)  AS economy
FROM fact_delivery f
JOIN dim_date d ON d.date_key = f.date_key
WHERE f.is_super_over = 0
GROUP BY d.season, f.phase
ORDER BY d.season, phase_order;

-- name: q06_players_improved_or_declined
-- Business question 7: Which players improved or declined most compared with the previous season?
-- Uses LAG. Only consecutive seasons are compared, and both seasons need 200+ runs.
WITH bat AS (
    SELECT d.season, p.player_name, SUM(f.batsman_runs) AS runs
    FROM fact_delivery f
    JOIN dim_date   d ON d.date_key   = f.date_key
    JOIN dim_player p ON p.player_key = f.batter_key
    WHERE f.is_super_over = 0
    GROUP BY d.season, p.player_name
),
with_prev AS (
    SELECT season, player_name, runs,
           LAG(season) OVER (PARTITION BY player_name ORDER BY season) AS prev_season,
           LAG(runs)   OVER (PARTITION BY player_name ORDER BY season) AS prev_runs
    FROM bat
)
SELECT season, player_name, prev_runs, runs,
       runs - prev_runs AS runs_change,
       CASE WHEN runs - prev_runs >= 100  THEN 'Big improvement'
            WHEN runs - prev_runs > 0     THEN 'Improved'
            WHEN runs - prev_runs <= -100 THEN 'Big decline'
            WHEN runs - prev_runs < 0     THEN 'Declined'
            ELSE 'Same' END AS trend
FROM with_prev
WHERE prev_season = season - 1
  AND runs >= 200 AND prev_runs >= 200
ORDER BY ABS(runs - prev_runs) DESC, season, player_name
LIMIT 40;                -- ORACLE: replace with  FETCH FIRST 40 ROWS ONLY  (and keep it before the semicolon)

-- name: q07_compare_two_players
-- Business question 10: How do two selected players compare? Career totals, all seasons.
-- To compare other players, change the two names in all three IN (...) lists.
WITH bat AS (
    SELECT p.player_name, SUM(f.batsman_runs) AS runs, SUM(f.ball_faced) AS balls
    FROM fact_delivery f
    JOIN dim_player p ON p.player_key = f.batter_key
    WHERE f.is_super_over = 0 AND p.player_name IN ('V Kohli', 'RG Sharma')
    GROUP BY p.player_name
),
outs AS (
    SELECT p.player_name, COUNT(*) AS dismissals
    FROM fact_delivery f
    JOIN dim_player p ON p.player_key = f.player_dismissed_key
    WHERE f.is_super_over = 0 AND f.batter_out = 1 AND p.player_name IN ('V Kohli', 'RG Sharma')
    GROUP BY p.player_name
),
bowl AS (
    SELECT p.player_name, SUM(f.bowler_wicket) AS wickets,
           SUM(f.bowler_runs) AS runs_conceded, SUM(f.legal_ball) AS legal_balls
    FROM fact_delivery f
    JOIN dim_player p ON p.player_key = f.bowler_key
    WHERE f.is_super_over = 0 AND p.player_name IN ('V Kohli', 'RG Sharma')
    GROUP BY p.player_name
)
SELECT b.player_name,
       b.runs, b.balls, o.dismissals,
       ROUND(b.runs * 1.0 / NULLIF(o.dismissals, 0), 2)           AS batting_avg,
       ROUND(b.runs * 100.0 / NULLIF(b.balls, 0), 2)              AS strike_rate,
       COALESCE(w.wickets, 0)                                     AS wickets,                -- ORACLE: COALESCE works unchanged
       ROUND(w.runs_conceded * 6.0 / NULLIF(w.legal_balls, 0), 2) AS economy,
       CASE WHEN COALESCE(w.wickets, 0) >= 50 THEN 'All-rounder'
            ELSE 'Batter' END                                     AS role_estimate
FROM bat b
LEFT JOIN outs o ON o.player_name = b.player_name
LEFT JOIN bowl w ON w.player_name = b.player_name
ORDER BY b.runs DESC;
