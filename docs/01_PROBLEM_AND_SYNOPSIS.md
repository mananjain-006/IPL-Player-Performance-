# Problem Statement and Synopsis

**Project:** IPL / Cricket Player Performance Dashboard
**Program:** HCL Career Shaper, Data Analyst track (B.Tech Data Analytics, 2nd year)

## 1. Problem statement
Fans, analysts and team staff look at IPL players through a few headline numbers (runs, wickets). Those numbers hide how a player scored (strike rate), how consistently (average), in which phase of the innings, and how that changed from season to season. Ball-by-ball data exists, but it is a quarter of a million raw rows with irregular overs, Super Overs, wides, run outs and not-out innings. Counting these wrongly gives wrong averages and wrong rankings.

The project builds one clean, tested data model and one dashboard that answer the same questions the same way every time.

## 2. Objectives
1. Clean the raw IPL data and record every data-quality issue found.
2. Load it into a star schema with keys and constraints (SQLite, with equivalent Oracle scripts).
3. Define each KPI once, with written rules, and compute it in SQL and in Power BI.
4. Show player cards, season top performers, phase analysis and a two-player comparison in Power BI.
5. Prove the numbers are right: automated tests and a check of five players against official IPL records.

## 3. Scope
**In scope:** IPL matches 2008 to 2024, batting and bowling KPIs, season, team, venue and phase views, two-player comparison.
**Out of scope:** fielding and catches analysis, live data, predictions, player auctions and prices.

## 4. Data
Kaggle "IPL Complete Dataset (2008-2024)": `matches.csv` (1,095 rows) and `deliveries.csv` (260,920 rows).

## 5. KPI rules (the agreed definitions)
| KPI | Rule |
|---|---|
| Runs | Bat runs only, Super Overs excluded |
| Batting average | Runs / dismissals (not-out innings do not count as dismissals) |
| Strike rate | Runs / balls faced x 100; wides are not balls faced |
| Economy | Runs conceded by the bowler / legal balls x 6 |
| Bowler wickets | Run out, retired hurt/out and obstructing the field do not count |
| Phases | Powerplay overs 1-6, Middle 7-15, Death 16-20 |
| Qualification | At least 125 balls (batters) or 120 legal balls (bowlers) per season |

## 6. Method
Cleaning in Python (pandas) -> star schema in SQL -> seven business queries and views -> Python charts -> Power BI dashboard (5 pages) -> tests and verification -> documentation.

## 7. Deliverables
Cleaning notebook and script, SQL (SQLite and Oracle), Python analysis and charts, Power BI file with screenshots, data-quality report, insights summary, tests, README, this synopsis, the SRS and the final report.

## 8. Tools
Python 3, pandas, matplotlib, pytest, SQLite, Oracle SQL, Power BI Desktop, GitHub.

## 9. Expected outcome
A dashboard where a user picks a season, team, venue or player and sees correct runs, average, strike rate, wickets and economy, with every figure traceable to a rule above.
