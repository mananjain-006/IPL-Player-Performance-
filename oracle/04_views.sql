-- IPL Player Performance: reporting views for ORACLE (12c or newer)
-- Power BI can connect to these views instead of the raw tables. Each view already excludes
-- Super Overs (is_super_over = 0) and keeps the same KPI rules as the project:
--   batting average = runs / dismissals     strike rate = runs / balls faced * 100
--   economy = runs conceded by the bowler / legal balls * 6   (bowler wickets exclude run outs)
--   qualified batter = 125+ balls in the season, qualified bowler = 120+ legal balls in the season
-- Run this file after 01_schema.sql and after the data is loaded.

CREATE OR REPLACE VIEW vw_player_season_batting AS
WITH bat AS (
    SELECT d.season, p.player_name,
           SUM(f.batsman_runs) AS runs,
           SUM(f.ball_faced)   AS balls_faced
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
)
SELECT b.season, b.player_name, b.runs, b.balls_faced,
       COALESCE(o.dismissals, 0)                                         AS dismissals,
       ROUND(b.runs * 1.0 / NULLIF(o.dismissals, 0), 2)                  AS batting_avg,
       ROUND(b.runs * 100.0 / NULLIF(b.balls_faced, 0), 2)               AS strike_rate,
       CASE WHEN b.balls_faced >= 125 THEN 'Y' ELSE 'N' END              AS qualified
FROM bat b
LEFT JOIN outs o ON o.season = b.season AND o.player_name = b.player_name;

CREATE OR REPLACE VIEW vw_player_season_bowling AS
SELECT d.season, p.player_name,
       SUM(f.legal_ball)                                                  AS legal_balls,
       SUM(f.bowler_runs)                                                 AS runs_conceded,
       SUM(f.bowler_wicket)                                               AS wickets,
       ROUND(SUM(f.bowler_runs) * 6.0 / NULLIF(SUM(f.legal_ball), 0), 2)  AS economy,
       CASE WHEN SUM(f.legal_ball) >= 120 THEN 'Y' ELSE 'N' END           AS qualified
FROM fact_delivery f
JOIN dim_date   d ON d.date_key   = f.date_key
JOIN dim_player p ON p.player_key = f.bowler_key
WHERE f.is_super_over = 0
GROUP BY d.season, p.player_name;

CREATE OR REPLACE VIEW vw_phase_summary AS
SELECT d.season, f.phase,
       CASE f.phase WHEN 'Powerplay' THEN 1
                    WHEN 'Middle'    THEN 2
                    ELSE 3 END                                                       AS phase_order,
       SUM(f.batsman_runs)                                                           AS batter_runs,
       SUM(f.ball_faced)                                                             AS balls_faced,
       ROUND(SUM(f.batsman_runs) * 100.0 / NULLIF(SUM(f.ball_faced), 0), 2)          AS strike_rate,
       ROUND(SUM(f.bowler_runs) * 6.0 / NULLIF(SUM(f.legal_ball), 0), 2)             AS economy
FROM fact_delivery f
JOIN dim_date d ON d.date_key = f.date_key
WHERE f.is_super_over = 0
GROUP BY d.season, f.phase;

CREATE OR REPLACE VIEW vw_team_death_economy AS
SELECT d.season, t.team_name                                                         AS bowling_team,
       SUM(f.legal_ball)                                                             AS legal_balls,
       SUM(f.bowler_runs)                                                            AS runs_conceded,
       ROUND(SUM(f.bowler_runs) * 6.0 / NULLIF(SUM(f.legal_ball), 0), 2)             AS death_economy
FROM fact_delivery f
JOIN dim_date d ON d.date_key = f.date_key
JOIN dim_team t ON t.team_key = f.bowling_team_key
WHERE f.is_super_over = 0 AND f.phase = 'Death'
GROUP BY d.season, t.team_name;

CREATE OR REPLACE VIEW vw_venue_summary AS
SELECT v.venue_name, v.city,
       COUNT(DISTINCT f.match_id)                                                    AS matches,
       COUNT(DISTINCT f.match_id || '-' || f.inning)                                 AS innings,
       SUM(f.total_runs)                                                             AS total_runs,
       ROUND(SUM(f.total_runs) * 1.0 / COUNT(DISTINCT f.match_id || '-' || f.inning), 2) AS avg_runs_per_innings
FROM fact_delivery f
JOIN dim_venue v ON v.venue_key = f.venue_key
WHERE f.is_super_over = 0
GROUP BY v.venue_name, v.city;
