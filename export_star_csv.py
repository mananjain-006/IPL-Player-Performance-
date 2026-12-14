"""Export the six star-schema tables from output/ipl_star.db to CSV files for Power BI and Oracle.

Run after run_pipeline.py:
    python export_star_csv.py

Needs: output/ipl_star.db
Makes: output/star_csv/dim_date.csv, dim_venue.csv, dim_team.csv, dim_player.csv, dim_match.csv, fact_delivery.csv
Blank database values are written as blank cells.
"""
import sqlite3
from pathlib import Path

import pandas as pd

BASE = Path(__file__).resolve().parent if "__file__" in globals() else Path.cwd()
DATABASE = BASE / "output" / "ipl_star.db"
TARGET = BASE / "output" / "star_csv"
ORDER = {  # same row order as the keys, so the files are the same every run
    "dim_date": "date_key",
    "dim_venue": "venue_key",
    "dim_team": "team_key",
    "dim_player": "player_key",
    "dim_match": "match_id",
    "fact_delivery": "delivery_key",
}

if not DATABASE.exists():
    raise SystemExit("Missing output/ipl_star.db. Run run_pipeline.py first.")

TARGET.mkdir(parents=True, exist_ok=True)
with sqlite3.connect(DATABASE) as db:
    for table, key in ORDER.items():
        frame = pd.read_sql_query(f"SELECT * FROM {table} ORDER BY {key}", db)
        frame.to_csv(TARGET / f"{table}.csv", index=False)
        print(f"{table:<14}{len(frame):>9} rows")
print("Saved CSV files in", TARGET)
