PRAGMA foreign_keys = ON;

CREATE TABLE dim_date (
    date_key   INTEGER PRIMARY KEY,                 -- YYYYMMDD
    full_date  TEXT    NOT NULL UNIQUE CHECK (full_date = date(full_date)),
    season     INTEGER NOT NULL CHECK (season >= 2008),
    month_no   INTEGER NOT NULL CHECK (month_no BETWEEN 1 AND 12),
    day_no     INTEGER NOT NULL CHECK (day_no BETWEEN 1 AND 31)
);

CREATE TABLE dim_venue (
    venue_key  INTEGER PRIMARY KEY,
    venue_name TEXT NOT NULL,
    city       TEXT NOT NULL,
    UNIQUE (venue_name, city)
);

CREATE TABLE dim_team (
    team_key   INTEGER PRIMARY KEY,
    team_name  TEXT NOT NULL UNIQUE
);

CREATE TABLE dim_player (
    player_key  INTEGER PRIMARY KEY,
    player_name TEXT NOT NULL UNIQUE
);

CREATE TABLE dim_match (
    match_id        INTEGER PRIMARY KEY,
    match_type      TEXT NOT NULL,
    team1           TEXT NOT NULL,
    team2           TEXT NOT NULL,
    toss_winner     TEXT NOT NULL,
    toss_decision   TEXT NOT NULL CHECK (toss_decision IN ('bat', 'field')),
    winner          TEXT NOT NULL,
    result          TEXT NOT NULL CHECK (result IN ('runs', 'wickets', 'tie', 'no result')),
    result_margin   INTEGER CHECK (result_margin >= 0),
    target_runs     INTEGER CHECK (target_runs > 0),
    target_overs    REAL    CHECK (target_overs > 0 AND target_overs <= 20),
    super_over      TEXT NOT NULL CHECK (super_over IN ('Y', 'N')),
    method          TEXT NOT NULL,
    player_of_match TEXT NOT NULL,
    umpire1         TEXT,
    umpire2         TEXT,
    CHECK (team1 <> team2),
    CHECK (toss_winner IN (team1, team2))
);

CREATE TABLE fact_delivery (
    delivery_key         INTEGER PRIMARY KEY,
    match_id             INTEGER NOT NULL REFERENCES dim_match (match_id),
    date_key             INTEGER NOT NULL REFERENCES dim_date (date_key),
    venue_key            INTEGER NOT NULL REFERENCES dim_venue (venue_key),
    batting_team_key     INTEGER NOT NULL REFERENCES dim_team (team_key),
    bowling_team_key     INTEGER NOT NULL REFERENCES dim_team (team_key),
    batter_key           INTEGER NOT NULL REFERENCES dim_player (player_key),
    non_striker_key      INTEGER NOT NULL REFERENCES dim_player (player_key),
    bowler_key           INTEGER NOT NULL REFERENCES dim_player (player_key),
    player_dismissed_key INTEGER REFERENCES dim_player (player_key),
    inning               INTEGER NOT NULL CHECK (inning BETWEEN 1 AND 6),
    over_no              INTEGER NOT NULL CHECK (over_no BETWEEN 1 AND 20),
    ball_no              INTEGER NOT NULL CHECK (ball_no >= 1),
    batsman_runs         INTEGER NOT NULL CHECK (batsman_runs BETWEEN 0 AND 7),
    extra_runs           INTEGER NOT NULL CHECK (extra_runs >= 0),
    total_runs           INTEGER NOT NULL CHECK (total_runs >= 0),
    bowler_runs          INTEGER NOT NULL CHECK (bowler_runs >= 0),
    extras_type          TEXT CHECK (extras_type IN ('wides', 'noballs', 'byes', 'legbyes', 'penalty')),
    dismissal_kind       TEXT,
    fielder              TEXT,
    phase                TEXT NOT NULL CHECK (phase IN ('Powerplay', 'Middle', 'Death')),
    is_wicket            INTEGER NOT NULL CHECK (is_wicket IN (0, 1)),
    is_super_over        INTEGER NOT NULL CHECK (is_super_over IN (0, 1)),
    ball_faced           INTEGER NOT NULL CHECK (ball_faced IN (0, 1)),
    legal_ball           INTEGER NOT NULL CHECK (legal_ball IN (0, 1)),
    bowler_wicket        INTEGER NOT NULL CHECK (bowler_wicket IN (0, 1)),
    batter_out           INTEGER NOT NULL CHECK (batter_out IN (0, 1)),
    UNIQUE (match_id, inning, over_no, ball_no),
    CHECK (total_runs = batsman_runs + extra_runs),
    CHECK (bowler_runs <= total_runs),
    CHECK (batting_team_key <> bowling_team_key),
    CHECK (batter_key <> non_striker_key),
    CHECK (bowler_wicket <= is_wicket AND batter_out <= is_wicket),
    CHECK ((is_wicket = 1 AND player_dismissed_key IS NOT NULL)
        OR (is_wicket = 0 AND player_dismissed_key IS NULL))
);
