# Data

| Folder | What it holds |
|---|---|
| `raw/` | `matches.csv` and `deliveries.csv` from the Kaggle dataset "IPL Complete Dataset (2008-2024)". Not committed (large). Download them from Kaggle and place them here. Licence: Open Database, Database Contents. |
| `clean/` | `matches_clean.csv` and `deliveries_clean.csv`, the output of the cleaning notebook. Input of `run_pipeline.py`. |
| `star_csv/` | The six tables of the star schema as CSV, ready for Power BI or Oracle: `fact_delivery` (260,920 rows), `dim_match` (1,095), `dim_player` (732), `dim_team` (15), `dim_venue` (39), `dim_date` (823). Made by `export_star_csv.py`. |

Raw size: 1,095 matches and 260,920 ball-by-ball rows, seasons 2008 to 2024.
Column meanings are in `docs/IPL_Data_Dictionary.xlsx`.
