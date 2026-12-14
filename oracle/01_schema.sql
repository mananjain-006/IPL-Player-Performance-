-- IPL Player Performance: Oracle star schema (1 fact + 5 dimensions)
-- Run in SQL Developer / SQL*Plus / Oracle Live SQL, connected as your own user.
-- Needs Oracle 12c or newer (FETCH FIRST is used in the queries file).
--
-- Differences from the SQLite version (sql/schema.sql):
--   * No PRAGMA line (Oracle always enforces foreign keys).
--   * INTEGER/TEXT/REAL  ->  NUMBER / VARCHAR2 / NUMBER(4,1); dates are a real DATE type.
--   * Oracle treats an empty string as NULL, so blank text values load as NULL.
--   * Constraint names are short (older Oracle versions allow only 30 characters).
--   * Keys are loaded from the CSV files, so they are plain NUMBER primary keys, not IDENTITY.
--     (If you want auto keys, use:  NUMBER GENERATED ALWAYS AS IDENTITY  -- but then do not load key columns.)

-- Optional: drop old copies first (ignore "table does not exist" errors on a first run)
-- DROP TABLE fact_delivery PURGE;
-- DROP TABLE dim_match     PURGE;
-- DROP TABLE dim_player    PURGE;
-- DROP TABLE dim_team      PURGE;
-- DROP TABLE dim_venue     PURGE;
-- DROP TABLE dim_date      PURGE;

CREATE TABLE dim_date (
    date_key   NUMBER(8)    NOT NULL,                       -- YYYYMMDD
    full_date  DATE         NOT NULL,
    season     NUMBER(4)    NOT NULL,
    month_no   NUMBER(2)    NOT NULL,
    day_no     NUMBER(2)    NOT NULL,
    CONSTRAINT pk_dim_date  PRIMARY KEY (date_key),
    CONSTRAINT uq_dim_date  UNIQUE (full_date),
    CONSTRAINT ck_dd_season CHECK (season >= 2008),
    CONSTRAINT ck_dd_month  CHECK (month_no BETWEEN 1 AND 12),
    CONSTRAINT ck_dd_day    CHECK (day_no BETWEEN 1 AND 31)
);

CREATE TABLE dim_venue (
    venue_key   NUMBER         NOT NULL,
    venue_name  VARCHAR2(200)  NOT NULL,
    city        VARCHAR2(100)  NOT NULL,
    CONSTRAINT pk_dim_venue PRIMARY KEY (venue_key),
    CONSTRAINT uq_dim_venue UNIQUE (venue_name, city)
);

CREATE TABLE dim_team (
    team_key   NUMBER         NOT NULL,
    team_name  VARCHAR2(100)  NOT NULL,
    CONSTRAINT pk_dim_team PRIMARY KEY (team_key),
    CONSTRAINT uq_dim_team UNIQUE (team_name)
);

CREATE TABLE dim_player (
    player_key   NUMBER         NOT NULL,
    player_name  VARCHAR2(100)  NOT NULL,
    CONSTRAINT pk_dim_player PRIMARY KEY (player_key),
    CONSTRAINT uq_dim_player UNIQUE (player_name)
);

CREATE TABLE dim_match (
    match_id         NUMBER         NOT NULL,
    match_type       VARCHAR2(50)   NOT NULL,
    team1            VARCHAR2(100)  NOT NULL,
    team2            VARCHAR2(100)  NOT NULL,
    toss_winner      VARCHAR2(100)  NOT NULL,
    toss_decision    VARCHAR2(10)   NOT NULL,
    winner           VARCHAR2(100)  NOT NULL,
    result           VARCHAR2(20)   NOT NULL,
    result_margin    NUMBER,
    target_runs      NUMBER,
    target_overs     NUMBER(4,1),
    super_over       CHAR(1)        NOT NULL,
    method           VARCHAR2(20)   NOT NULL,
    player_of_match  VARCHAR2(100)  NOT NULL,
    umpire1          VARCHAR2(100),
    umpire2          VARCHAR2(100),
    CONSTRAINT pk_dim_match   PRIMARY KEY (match_id),
    CONSTRAINT ck_dm_toss     CHECK (toss_decision IN ('bat', 'field')),
    CONSTRAINT ck_dm_result   CHECK (result IN ('runs', 'wickets', 'tie', 'no result')),
    CONSTRAINT ck_dm_margin   CHECK (result_margin >= 0),
    CONSTRAINT ck_dm_target   CHECK (target_runs > 0),
    CONSTRAINT ck_dm_overs    CHECK (target_overs > 0 AND target_overs <= 20),
    CONSTRAINT ck_dm_super    CHECK (super_over IN ('Y', 'N')),
    CONSTRAINT ck_dm_teams    CHECK (team1 <> team2),
    CONSTRAINT ck_dm_tosswin  CHECK (toss_winner IN (team1, team2))
);

CREATE TABLE fact_delivery (
    delivery_key          NUMBER(10)    NOT NULL,
    match_id              NUMBER        NOT NULL,
    date_key              NUMBER(8)     NOT NULL,
    venue_key             NUMBER        NOT NULL,
    batting_team_key      NUMBER        NOT NULL,
    bowling_team_key      NUMBER        NOT NULL,
    batter_key            NUMBER        NOT NULL,
    non_striker_key       NUMBER        NOT NULL,
    bowler_key            NUMBER        NOT NULL,
    player_dismissed_key  NUMBER,
    inning                NUMBER(1)     NOT NULL,
    over_no               NUMBER(2)     NOT NULL,
    ball_no               NUMBER(2)     NOT NULL,
    batsman_runs          NUMBER(1)     NOT NULL,
    extra_runs            NUMBER(2)     NOT NULL,
    total_runs            NUMBER(2)     NOT NULL,
    bowler_runs           NUMBER(2)     NOT NULL,
    extras_type           VARCHAR2(20),
    dismissal_kind        VARCHAR2(30),
    fielder               VARCHAR2(200),
    phase                 VARCHAR2(10)  NOT NULL,
    is_wicket             NUMBER(1)     NOT NULL,
    is_super_over         NUMBER(1)     NOT NULL,
    ball_faced            NUMBER(1)     NOT NULL,
    legal_ball            NUMBER(1)     NOT NULL,
    bowler_wicket         NUMBER(1)     NOT NULL,
    batter_out            NUMBER(1)     NOT NULL,
    CONSTRAINT pk_fact_delivery PRIMARY KEY (delivery_key),
    CONSTRAINT uq_fact_ball     UNIQUE (match_id, inning, over_no, ball_no),
    CONSTRAINT fk_fd_match   FOREIGN KEY (match_id)             REFERENCES dim_match  (match_id),
    CONSTRAINT fk_fd_date    FOREIGN KEY (date_key)             REFERENCES dim_date   (date_key),
    CONSTRAINT fk_fd_venue   FOREIGN KEY (venue_key)            REFERENCES dim_venue  (venue_key),
    CONSTRAINT fk_fd_batteam FOREIGN KEY (batting_team_key)     REFERENCES dim_team   (team_key),
    CONSTRAINT fk_fd_bowlteam FOREIGN KEY (bowling_team_key)    REFERENCES dim_team   (team_key),
    CONSTRAINT fk_fd_batter  FOREIGN KEY (batter_key)           REFERENCES dim_player (player_key),
    CONSTRAINT fk_fd_nonstr  FOREIGN KEY (non_striker_key)      REFERENCES dim_player (player_key),
    CONSTRAINT fk_fd_bowler  FOREIGN KEY (bowler_key)           REFERENCES dim_player (player_key),
    CONSTRAINT fk_fd_dismiss FOREIGN KEY (player_dismissed_key) REFERENCES dim_player (player_key),
    CONSTRAINT ck_fd_inning  CHECK (inning BETWEEN 1 AND 6),
    CONSTRAINT ck_fd_over    CHECK (over_no BETWEEN 1 AND 20),
    CONSTRAINT ck_fd_ball    CHECK (ball_no >= 1),
    CONSTRAINT ck_fd_bruns   CHECK (batsman_runs BETWEEN 0 AND 7),
    CONSTRAINT ck_fd_extra   CHECK (extra_runs >= 0),
    CONSTRAINT ck_fd_total   CHECK (total_runs >= 0),
    CONSTRAINT ck_fd_bowlrun CHECK (bowler_runs >= 0),
    CONSTRAINT ck_fd_extype  CHECK (extras_type IN ('wides', 'noballs', 'byes', 'legbyes', 'penalty')),
    CONSTRAINT ck_fd_phase   CHECK (phase IN ('Powerplay', 'Middle', 'Death')),
    CONSTRAINT ck_fd_wicket  CHECK (is_wicket IN (0, 1)),
    CONSTRAINT ck_fd_super   CHECK (is_super_over IN (0, 1)),
    CONSTRAINT ck_fd_faced   CHECK (ball_faced IN (0, 1)),
    CONSTRAINT ck_fd_legal   CHECK (legal_ball IN (0, 1)),
    CONSTRAINT ck_fd_bwick   CHECK (bowler_wicket IN (0, 1)),
    CONSTRAINT ck_fd_bout    CHECK (batter_out IN (0, 1)),
    CONSTRAINT ck_fd_sum     CHECK (total_runs = batsman_runs + extra_runs),
    CONSTRAINT ck_fd_bowlmax CHECK (bowler_runs <= total_runs),
    CONSTRAINT ck_fd_teams   CHECK (batting_team_key <> bowling_team_key),
    CONSTRAINT ck_fd_players CHECK (batter_key <> non_striker_key),
    CONSTRAINT ck_fd_wk      CHECK (bowler_wicket <= is_wicket AND batter_out <= is_wicket),
    CONSTRAINT ck_fd_dism    CHECK ((is_wicket = 1 AND player_dismissed_key IS NOT NULL)
                                 OR (is_wicket = 0 AND player_dismissed_key IS NULL))
);

-- Indexes on the foreign keys help joins and Power BI DirectQuery (Oracle does not create these itself)
CREATE INDEX ix_fd_date    ON fact_delivery (date_key);
CREATE INDEX ix_fd_venue   ON fact_delivery (venue_key);
CREATE INDEX ix_fd_batter  ON fact_delivery (batter_key);
CREATE INDEX ix_fd_bowler  ON fact_delivery (bowler_key);
CREATE INDEX ix_fd_dismiss ON fact_delivery (player_dismissed_key);
CREATE INDEX ix_fd_batteam ON fact_delivery (batting_team_key);
CREATE INDEX ix_fd_bowlteam ON fact_delivery (bowling_team_key);
