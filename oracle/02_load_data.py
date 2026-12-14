"""Load the six star-schema CSV files into Oracle with python-oracledb.

Folder layout (keep these names):
    02_load_data.py
    star_csv/dim_date.csv, dim_venue.csv, dim_team.csv, dim_player.csv, dim_match.csv, fact_delivery.csv

Before running: run 01_schema.sql so the empty tables exist.

Check the files WITHOUT touching Oracle (no password needed):
    python 02_load_data.py --dry-run

Load for real:
    pip install oracledb pandas
    python 02_load_data.py --user YOUR_USER --password YOUR_PASSWORD --dsn localhost:1521/XEPDB1
    (the dsn is host:port/service_name; for Oracle XE it is usually localhost:1521/XEPDB1)

Load order matters: dimensions first, then the fact table, because of the foreign keys.
No rows are changed or dropped. Blank cells are loaded as NULL.
"""
import argparse
import sys
from pathlib import Path

import pandas as pd

BASE = Path(__file__).resolve().parent
FOLDER = BASE / "star_csv"
# (table, csv file, columns that hold dates)
TABLES = [
    ("dim_date", "dim_date.csv", ["full_date"]),
    ("dim_venue", "dim_venue.csv", []),
    ("dim_team", "dim_team.csv", []),
    ("dim_player", "dim_player.csv", []),
    ("dim_match", "dim_match.csv", []),
    ("fact_delivery", "fact_delivery.csv", []),
]
EXPECTED_ROWS = {"dim_date": 823, "dim_venue": 39, "dim_team": 15, "dim_player": 732,
                 "dim_match": 1095, "fact_delivery": 260920}
BATCH = 20000


def read_table(csv_name, date_columns):
    """Read one CSV. Return the column names and the rows as Python values (None for blank, datetime for dates)."""
    path = FOLDER / csv_name
    if not path.exists():
        sys.exit(f"Missing file: star_csv/{csv_name}")
    frame = pd.read_csv(path)
    for column in date_columns:
        frame[column] = pd.to_datetime(frame[column]).dt.to_pydatetime()
    frame = frame.astype(object).where(frame.notna(), None)
    # whole-number columns that pandas made floats because of blanks (e.g. result_margin) -> int
    for column in frame.columns:
        values = [v for v in frame[column] if v is not None]
        if values and all(isinstance(v, float) and v.is_integer() for v in values):
            frame[column] = [None if v is None else int(v) for v in frame[column]]
    return list(frame.columns), frame.values.tolist()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true", help="only read and check the CSV files")
    parser.add_argument("--user")
    parser.add_argument("--password")
    parser.add_argument("--dsn")
    args = parser.parse_args()

    prepared = {}
    for table, csv_name, date_columns in TABLES:
        columns, rows = read_table(csv_name, date_columns)
        prepared[table] = (columns, rows)
        flag = "ok" if len(rows) == EXPECTED_ROWS[table] else f"CHECK (expected {EXPECTED_ROWS[table]})"
        print(f"{table:<14}{len(rows):>9} rows  {flag}")

    if args.dry_run:
        print("Dry run finished. Nothing was sent to Oracle.")
        return
    if not (args.user and args.password and args.dsn):
        sys.exit("Give --user, --password and --dsn, or use --dry-run.")

    import oracledb  # imported here so --dry-run works without the package

    with oracledb.connect(user=args.user, password=args.password, dsn=args.dsn) as connection:
        cursor = connection.cursor()
        for table, _csv, _dates in TABLES:
            columns, rows = prepared[table]
            names = ",".join(columns)
            marks = ",".join(f":{i}" for i in range(1, len(columns) + 1))
            sql = f"INSERT INTO {table} ({names}) VALUES ({marks})"
            for start in range(0, len(rows), BATCH):
                cursor.executemany(sql, rows[start:start + BATCH])
            connection.commit()
            cursor.execute(f"SELECT COUNT(*) FROM {table}")
            count = cursor.fetchone()[0]
            print(f"{table:<14}{count:>9} rows in Oracle  {'ok' if count == len(rows) else 'MISMATCH'}")
        cursor.execute("SELECT SUM(total_runs) FROM fact_delivery")
        print("Total runs in Oracle (should be 347756 incl. Super Overs):", cursor.fetchone()[0])


if __name__ == "__main__":
    main()
