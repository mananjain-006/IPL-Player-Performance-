# IPL Player Performance Dashboard (2008 to 2024)

A data analytics project built for the HCL Career Shaper program. It turns ball-by-ball IPL data into a Power BI dashboard that shows how batters and bowlers performed, season by season.

**Tools:** Python (pandas), SQL (SQLite and Oracle), Power BI Desktop.

## The problem

Team staff and fans want to know who really performed, not just who has the biggest total. Raw ball-by-ball data cannot answer that directly. This project cleans the data, stores it in a star schema, defines each KPI clearly and presents the results in a dashboard with player cards, slicers and drill-down.

## Data

- Source: *IPL Complete Dataset 2008-2024* on Kaggle (`matches.csv`, 1,095 matches; `deliveries.csv`, 260,920 balls). Licence: Open Database, Database Contents.
- The raw files are not stored in this repository because of their size. Download them from Kaggle and place them in `data/raw/`.
- Data stops at the 2024 season.

## KPI rules

| KPI | Rule |
|---|---|
| Runs | Batter runs only. Super Overs excluded |
| Batting average | Runs / dismissals. Not-out innings do not count as dismissals |
| Strike rate | Runs / balls faced x 100. Wides are not balls faced |
| Economy | Runs conceded by the bowler / legal balls x 6 |
| Bowler wickets | Excludes run out, retired hurt, retired out, obstructing the field |
| Phases | Powerplay overs 1 to 6, Middle 7 to 15, Death 16 to 20 |
| Qualified | Batter 125+ balls in a season, bowler 120+ legal balls in a season |

## Headline results

| KPI | Value |
|---|---|
| Matches / seasons | 1,095 / 17 |
| Total runs | 347,470 |
| Average runs per innings | 158.88 |
| League strike rate / economy | 130.67 / 8.14 |
| Top run scorer | V Kohli, 8,004 (average 38.67, strike rate 131.97) |
| Top wicket taker | YS Chahal, 205 |

Full findings are in [docs/INSIGHTS_SUMMARY.md](docs/INSIGHTS_SUMMARY.md). The checks on the data are in [docs/DATA_QUALITY_REPORT.md](docs/DATA_QUALITY_REPORT.md).

## Dashboard pages (Power BI)

1. **Overview:** KPI cards (matches, total runs, strike rate, economy), slicers for season, team and venue, average runs per innings by season and by city.
2. **Players:** top 10 run scorers, top 10 wicket takers, qualified batters (average vs strike rate) and best economy.
3. **Phases:** strike rate and economy by phase, average runs by venue, and death-over economy by bowling team (three most expensive teams in red).
4. **Player Detail (drill-through, hidden):** right-click a player in a chart and choose Drill through to see that player's runs, average, strike rate, wickets, economy and runs by season.

## Data model (star schema)

One fact table (`fact_delivery`, one row per ball) and five dimensions: `dim_date`, `dim_venue`, `dim_team`, `dim_player`, `dim_match`. The diagram is in `docs/IPL_ER_Diagram.png`.
In Power BI, `dim_team` and `dim_player` each connect to the fact table more than once (batting and bowling team; batter, bowler, non-striker and dismissed player). One link is active, and the others are used in measures with `USERELATIONSHIP`.

## Repository layout

```
ipl-player-performance/
  README.md
  clean_ipl.py               cleans data/raw into data/clean (no row is ever dropped)
  run_pipeline.py            builds the SQLite database and runs the 7 queries
  compute_kpis.py            KPI numbers and 4 charts
  analysis/                  analysis_charts.py and charts/ (5 Python charts from the database)
  tests/                     test_ipl.py (24 automated tests)
  export_star_csv.py         exports the 6 tables to CSV for Power BI and Oracle
  sql/                       schema.sql, queries.sql        (SQLite)
  data/raw/                  matches.csv, deliveries.csv    (download from Kaggle, not committed)
  data/clean/                matches_clean.csv, deliveries_clean.csv
  data/star_csv/             the 6 star-schema tables as CSV (Power BI input)
  notebooks/                 ipl_cleaning.ipynb             (Colab notebook: clean, build, check)
  oracle/                    01_schema.sql, 02_load_data.py, 03_queries.sql, 04_views.sql
  powerbi/                   IPL Dashboard.pbix
  docs/                      DATA_QUALITY_REPORT.md, INSIGHTS_SUMMARY.md, IPL_Data_Dictionary.xlsx,
                             IPL_ER_Diagram.png, IPL_5_Player_Check.xlsx, 01_PROBLEM_AND_SYNOPSIS.md, 02_SRS.md, REPORT.md
  screenshots/               dashboard page images
```
The two Python scripts find their folders from their own location, so keep `run_pipeline.py` and `compute_kpis.py` in the main folder next to `sql/` and `data/`.

## How to run it

**1. Clean the data.** Put `matches.csv` and `deliveries.csv` in `data/raw/`, then run `python clean_ipl.py` (or open `notebooks/ipl_cleaning.ipynb` in Google Colab and choose Run all, which does steps 1 to 3 and the checks). It writes `matches_clean.csv`, `deliveries_clean.csv`, `data_quality_log.csv` and `flagged_rows.csv` to `data/clean/`.

**2. Build the database and the 7 queries (SQLite).**
```
pip install pandas
python run_pipeline.py
```
This creates `output/ipl_star.db` and one CSV per query in `output/query_results/`. It also checks that the row count (260,920) and total runs (347,756 including Super Overs) match.

**3. Compute the KPIs and charts.**
```
python compute_kpis.py
```
This writes `reports/kpis.json` and four PNG charts.

**3b. Python analysis charts and tests.**
```
pip install matplotlib pytest
python analysis/analysis_charts.py
python -m pytest tests -v
```
The first command writes five charts to `analysis/charts/`. The second runs 24 tests against `output/ipl_star.db`; all should pass.

**4. Export the tables for Power BI.**
```
python export_star_csv.py
```
This writes six CSV files to `output/star_csv/`.

**5. Oracle version (optional).** Copy `output/star_csv/` into the `oracle/` folder. In SQL Developer run `oracle/01_schema.sql`. Then load the data:
```
pip install oracledb pandas
python oracle/02_load_data.py --dry-run
python oracle/02_load_data.py --user YOUR_USER --password YOUR_PASSWORD --dsn localhost:1521/XEPDB1
```
`--dry-run` checks the CSV files without touching Oracle. After the load, run `03_queries.sql` and `04_views.sql`.
Note: the Oracle scripts were written to match the SQLite version. The views were tested on the SQLite copy of the data and the loader's dry run passes, but they have not been run on an Oracle database yet. Run them once on your own Oracle and fix anything your version reports.

**6. Open the dashboard.** Open `powerbi/IPL Dashboard.pbix` in Power BI Desktop (Windows). If it asks for the data, point it to the CSV files in `output/star_csv/`.

## Checks done

- Database integrity check passes and no foreign key is broken.
- Rows loaded equal rows cleaned (260,920 balls, 1,095 matches), and run totals reconcile.
- Power BI card values match the SQL and Python results (for example 1,095 matches, 347,470 runs, 130.67 strike rate, 8.14 economy).
- Five sample players (V Kohli, S Dhawan, RG Sharma, DA Warner, SK Raina) were checked against the official IPL career records up to the 2024 season. Runs match exactly for all five, and average and strike rate match to two decimals for four of them. For SK Raina the strike rate differs by 0.03 (136.73 here against 136.76 officially) because this data has 4,043 balls faced and the official page shows 4,042. The full table is in `docs/IPL_5_Player_Check.xlsx`.

## Known limits

- Data ends in 2024. Fielding is not analysed.
- Small-sample teams and venues (under about 30 innings) should be read with care.
- The reason behind a trend (for example the rise in scoring after 2021) is not in the data.

## Author

Manan Jain (Roll no. 2500320100676), B.Tech 2nd year, ABES Engineering College, Ghaziabad. HCL Career Shaper program, Data Analyst Project.
Demo video: https://drive.google.com/drive/folders/18jwRfsW_QQYj4gwbvD9bEJ9nks3PLjWj?usp=sharing
