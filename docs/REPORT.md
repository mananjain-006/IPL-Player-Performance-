# Final Report: IPL Player Performance Dashboard

## 1. Summary
This project turns 260,920 ball-by-ball IPL records (2008 to 2024) into a tested star-schema database and a five-page Power BI dashboard. The main finding is that scoring has risen sharply: average runs per innings went from 155.2 in 2021 to 182.9 in 2024 (+27.7, about 18%). Death overs are the costliest phase for bowlers. Every figure follows written KPI rules, and five sample players match the official IPL records.

## 2. Data and cleaning
Source: Kaggle "IPL Complete Dataset (2008-2024)", 1,095 matches and 260,920 deliveries. The cleaning step standardises team, venue and player names, builds the date and season, flags Super Over rows (161 rows, 286 runs, 14 matches), and derives `ball_faced`, `legal_ball`, `bowler_wicket`, `batter_out` and `phase`. Full list of issues: `docs/DATA_QUALITY_REPORT.md`. Examples: 655 of 42,180 overs do not have six legal balls (624 are the last over of an innings), 19 matches have no result margin (14 ties and 5 no-results), 21 matches used Duckworth-Lewis.

## 3. Data model
One fact table (`fact_delivery`) and five dimensions (`dim_match`, `dim_player`, `dim_team`, `dim_venue`, `dim_date`), with primary keys, foreign keys and CHECK constraints (`docs/IPL_ER_Diagram.png`). The fact table has two team keys and three player keys, so the dashboard uses one active and several inactive relationships and picks the right one in each measure with `USERELATIONSHIP`.

## 4. KPI rules
See `README.md` and `docs/01_PROBLEM_AND_SYNOPSIS.md`. The ones that change the numbers most: average uses dismissals (not innings), strike rate ignores wides, economy uses legal balls, Super Overs are excluded, and wickets exclude run outs.

## 5. Results
| KPI (all seasons, no filter) | Value |
|---|---|
| Matches | 1,095 |
| Total runs | 347,470 |
| Average runs per innings | 158.88 |
| Strike rate | 130.67 |
| Economy | 8.14 |
| Boundary % / dot-ball % | 16.98 / 35.97 |
| Chasing team win % | 54.13 |
| Top scorer | V Kohli, 8,004 runs |
| Top wicket taker | YS Chahal, 205 wickets |

- **Phases:** Powerplay strike rate 122.66 and economy 7.68, Middle 123.74 and 7.66, Death 155.92 and 9.77.
- **Death-over economy, costliest teams:** Gujarat Lions 10.73, Lucknow Super Giants 10.61, Deccan Chargers 10.23.
- **Venues (20+ innings):** highest average runs per innings at Brabourne Stadium (172.3); lowest at Subrata Roy Sahara Stadium, Pune (141.5).
- **Form swings:** Kohli 973 runs in 2016 and 308 in 2017; Buttler 254 in 2021 and 863 in 2022.

More detail: `docs/INSIGHTS_SUMMARY.md`. Python charts: `analysis/charts/`.

## 6. Dashboard
Five pages: Overview, Players, Phases, Player Detail (drill-through from a player) and Players Trends (runs change against the previous season and a two-player comparison). Screenshots are in `screenshots/`.

## 7. Testing and verification
`tests/test_ipl.py` has 24 automated tests, all passing. They cover row counts, integrity and foreign keys, duplicate deliveries, the Super Over rule, not-out innings (average uses dismissals), five players against official records, ranking ties, wides and no-balls, irregular overs, the economy denominator, the bowler-wicket rule, phase boundaries and headline KPIs.

Five-player check against official IPL records (to 2024): runs match exactly for all five. Average and strike rate match to two decimals for Kohli, Dhawan, Sharma and Warner. For Raina the strike rate differs by 0.03 (4,043 balls here, 4,042 on the official page).

## 8. Limitations
- The Oracle scripts were not run on a live Oracle database. The views were tested on a SQLite copy.
- Fielding (catches, stumpings) is not analysed.
- Data ends with the 2024 season, so totals differ from official pages that include later seasons.

## 9. Conclusion and next steps
The pipeline gives repeatable, checked numbers, and the dashboard lets a viewer move from league level to a single player. Next steps: add 2025 data, add fielding, and run the Oracle scripts on a live server.
