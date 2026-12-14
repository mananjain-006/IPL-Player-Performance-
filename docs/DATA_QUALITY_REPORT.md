# Data Quality Report: IPL Player Performance Dashboard

**Data:** IPL Complete Dataset 2008-2024 (Kaggle, `matches.csv` and `deliveries.csv`), cleaned and loaded into a star schema.
**What was checked:** the final database (`ipl_star.db`, built by `run_pipeline.py`), which is the same data used in Power BI.

## 1. Result in one line

All 1,095 matches and 260,920 balls were kept. No row was deleted. Every database rule passes (integrity check `ok`, foreign key check: no violations), and the run totals reconcile.

## 2. Size and reconciliation

| Check | Result |
|---|---|
| Matches loaded | 1,095 (seasons 2008 to 2024, 17 seasons) |
| Ball-by-ball rows loaded | 260,920 |
| Total runs, all rows | 347,756 |
| Runs in Super Over rows | 286 (161 rows, 14 matches) |
| Runs used for KPIs (Super Overs excluded) | 347,470 (347,756 minus 286) |
| Matches with no ball data | 0 |
| Dimension sizes | 823 dates, 39 venues, 15 teams, 732 players |

## 3. Checks on the final data

| # | Check | Result | Status |
|---|---|---|---|
| 1 | Database integrity check | `ok` | Pass |
| 2 | Foreign keys (every ball points to a real match, date, venue, team, player) | No violations | Pass |
| 3 | Duplicate ball (same match, innings, over, ball) | 0 (enforced by a UNIQUE rule) | Pass |
| 4 | Total runs = batter runs + extra runs on every row | 0 mismatches (enforced by a CHECK rule) | Pass |
| 5 | A wicket always names the dismissed player | 0 wickets without a player | Pass |
| 6 | Wides and no-balls never counted as legal balls | 0 rows | Pass |
| 7 | Season equals the year of the match date | 0 mismatches | Pass |
| 8 | Toss winner and match winner played in the match | 0 mismatches | Pass |
| 9 | A batter never bowls to himself | 0 rows | Pass |
| 10 | Unknown city on a venue | 0 | Pass |
| 11 | Extra spaces in player names | 0 | Pass |
| 12 | Team names | 15 current names only (old names replaced) | Pass |

## 4. Issues found, and what was done

| Issue | Rows or items | Rule applied | Effect on KPIs |
|---|---|---|---|
| Old and variant team names | Standardised to 15 teams | Replaced with one current name per franchise | None after the fix |
| Same stadium written with two city names (Bangalore and Bengaluru) | Venues 41 reduced to 39 | Bangalore changed to Bengaluru; Dr DY Patil Sports Academy set to Navi Mumbai | Venue charts no longer split one stadium into two |
| Super Over deliveries (inning 3 to 6) | 161 rows, 286 runs, 14 matches | Kept in the database, flagged with `is_super_over = 1`, excluded from every KPI | Prevents extra runs and wickets in a normal match total |
| Overs without exactly six legal balls | 655 of 42,180 overs: 624 are the last over of an innings (chase finished or all out) | Kept, no change. These are normal | None |
| Overs with 5 legal balls in the middle of an innings | 4 overs | Kept and flagged for review | Negligible |
| Overs with 7 legal balls in the middle of an innings | 27 overs | Kept and flagged for review | Negligible (under 0.1% of overs) |
| Winner blank (no result) | 5 matches | Filled with `No winner` | Excluded from chasing win % |
| Player of the match blank | 5 matches | Filled with `Not awarded` | None |
| Result margin blank | 19 matches (14 ties, 5 no result) | Left blank: zero would be a false value | None |
| Target runs blank | 3 matches (all no result) | Left blank for the same reason | None |
| Rain-affected (Duckworth-Lewis) matches | 21 matches | Kept, marked `D/L` in `method` | Runs are real, but targets were revised |
| Matches with only one innings played | 3 (all no result) | Kept | Innings counts use real innings only |
| Fielder name blank | 251,566 rows (normal balls); 3,596 wickets | Left blank: bowled, lbw, caught and bowled, hit wicket and retirements need no fielder. 181 run outs have no fielder name | None. Fielding stats are not part of this project |

## 5. How the KPI rules handle tricky cases

| Case | Rule |
|---|---|
| Not-out innings | Batting average divides by dismissals only, not innings. A batter never dismissed has no average |
| Wide balls | Not a ball faced by the batter and not a legal ball for the bowler |
| Bowler wickets | Run out, retired hurt, retired out and obstructing the field are not credited to the bowler |
| Missing ball data | A season total is computed only from rows that exist. Nothing is estimated |
| Ranking ties | `RANK()` gives tied players the same rank, so a season list can show more than 10 names |
| Qualification | A batter needs 125 or more balls faced in a season. A bowler needs 120 or more legal balls |

## 6. Known limits (not errors)

- The data stops at the 2024 season.
- Matches played and innings batted differ (for example V Kohli: 252 matches, 244 innings), because the data cannot see matches where a player only fielded.
- Player names are initials plus surname as in the source. Two different players with the same written name would be merged into one, and the data cannot rule this out.
- Raw-file issue counts before cleaning were not recorded in this report. Section 3 and 4 describe the final data, which is what Power BI uses.
