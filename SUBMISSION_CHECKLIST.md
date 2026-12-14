# Submission checklist: where each item is

| # | Required item | File or folder |
|---|---|---|
| 1 | Problem + synopsis | `docs/IPL_Synopsis.docx` (also `01_PROBLEM_AND_SYNOPSIS.md`) |
| 2 | SRS | `docs/IPL_SRS.docx` (also `02_SRS.md`) |
| 3 | Dataset | `data/star_csv/` (cleaned star tables), `data/README.md` (raw data source and download steps) |
| 4 | GitHub repo | this whole folder, pushed to GitHub (link: `[add link here]`) |
| 5 | Python cleaning | `notebooks/ipl_cleaning.ipynb`, `clean_ipl.py` and `run_pipeline.py` (builds the star schema from the cleaned files) |
| 6 | SQL schema + queries | `sql/schema.sql`, `sql/queries.sql`, `oracle/01_schema.sql` to `04_views.sql` |
| 7 | Python analysis / charts | `analysis/analysis_charts.py`, `analysis/charts/`, `compute_kpis.py` |
| 8 | Power BI (connected to the star CSVs) | `powerbi/IPL Dashboard.pbix`, `screenshots/` |
| 9 | Tests | `tests/test_ipl.py` (24 tests), 5-player check in `docs/IPL_5_Player_Check.xlsx` |
| 10 | README + report | `README.md`, `docs/IPL_Project_Report.docx` (Word report with cover page), `docs/REPORT.md`, `docs/DATA_QUALITY_REPORT.md`, `docs/INSIGHTS_SUMMARY.md` |

Still to add by you before submitting: run the notebook once in Colab with Run all and save it with its outputs (File, Download, .ipynb) over `notebooks/ipl_cleaning.ipynb`, `powerbi/IPL Dashboard.pbix`, the five screenshots in `screenshots/`, your name in `README.md`.

Also in `docs/`: `Declaration.pdf` (already signed; the editable copy is `Declaration.docx`).

Demo video: https://drive.google.com/drive/folders/18jwRfsW_QQYj4gwbvD9bEJ9nks3PLjWj?usp=sharing
