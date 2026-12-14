# Software Requirements Specification (SRS)
IPL Player Performance Dashboard, version 1.0

## 1. Introduction
**Purpose.** This document states what the IPL Player Performance system must do.
**Intended readers.** Trainer and evaluators of the HCL Career Shaper program, and anyone who maintains the project.
**Scope.** A data pipeline (clean, load, query, test) and a five-page Power BI dashboard on IPL seasons 2008 to 2024.

## 2. Overall description
- **Users:** a cricket analyst or fan who opens the dashboard and filters it. A developer who rebuilds the database from the raw CSV files.
- **Environment:** Python 3 with pandas and matplotlib, SQLite (built in), Oracle (optional), Power BI Desktop on Windows.
- **Data source:** Kaggle IPL Complete Dataset 2008-2024. No live data.
- **Assumptions:** the raw CSV files have the Kaggle column names. Super Overs are separate from the 20-over innings.
- **Constraints:** Power BI Desktop runs only on Windows. The Oracle scripts were not run on a live Oracle database.

## 3. Functional requirements
| ID | Requirement |
|---|---|
| FR1 | The system shall clean `matches.csv` and `deliveries.csv` and write `matches_clean.csv` and `deliveries_clean.csv`. |
| FR2 | The system shall log data-quality issues (nulls, irregular overs, missing result values) in the data-quality report. |
| FR3 | The system shall build a star schema with one fact table and five dimension tables, with primary keys, foreign keys and CHECK constraints. |
| FR4 | The system shall flag Super Over rows and exclude them from every KPI. |
| FR5 | The system shall compute runs, batting average, strike rate, boundary %, dot-ball %, wickets, economy, wickets per match and chasing win % using the KPI rules. |
| FR6 | The system shall rank players per season, and players with equal values shall share a rank. |
| FR7 | The system shall provide seven SQL queries and five SQL views, in SQLite and in Oracle syntax. |
| FR8 | The dashboard shall have these pages: Overview, Players, Phases, Player Detail (drill-through), Players Trends. |
| FR9 | The dashboard shall offer slicers for Season, Team, Venue and Player. |
| FR10 | The dashboard shall show a two-player comparison and each player's runs change against the previous season. |
| FR11 | The system shall provide automated tests that can be run with one command. |

## 4. Non-functional requirements
| ID | Requirement |
|---|---|
| NFR1 | Accuracy: runs, average and strike rate of five sample players must match the official IPL record (runs exact, average and strike rate within 0.01). One known gap of 0.03 in one strike rate is documented. |
| NFR2 | Integrity: database integrity check passes and there are no foreign-key violations. |
| NFR3 | Performance: the pipeline builds the database and runs all queries on a normal laptop without special hardware. |
| NFR4 | Usability: charts have plain titles that state the unit and the filter, and the slicers work without any setup by the viewer. |
| NFR5 | Portability: scripts find their folders from their own location. No absolute paths. |
| NFR6 | Maintainability: each KPI rule is written once in the README and in the SQL comments. |

## 5. Data requirements
Six tables: `fact_delivery` (260,920 rows), `dim_match` (1,095), `dim_player` (732), `dim_team` (15), `dim_venue` (39), `dim_date` (823). The ER diagram is `docs/IPL_ER_Diagram.png` and the column meanings are in `docs/IPL_Data_Dictionary.xlsx`.

## 6. External interfaces
- Input: two CSV files. Output: SQLite database, CSV files, PNG charts, Power BI file.
- Power BI reads the six star CSV files (or the Oracle views).

## 7. Acceptance criteria
1. `python run_pipeline.py` builds the database without error.
2. `python -m pytest tests -v` passes all tests.
3. Dashboard headline cards show 1,095 matches, 347,470 runs, strike rate 130.67 and economy 8.14 when no filter is set.
4. V Kohli shows 8,004 runs, average 38.67 and strike rate 131.97.

## 8. Traceability
FR1-FR2 -> notebook, `DATA_QUALITY_REPORT.md`. FR3-FR4 -> `sql/schema.sql`. FR5-FR7 -> `sql/queries.sql`, `oracle/`. FR8-FR10 -> `powerbi/`, `screenshots/`. FR11 and NFR1-NFR2 -> `tests/test_ipl.py`.
