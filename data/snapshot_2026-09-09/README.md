# Snapshot: September 9, 2026

The poster's numbers come from the two CSVs in this folder, and `plots/data.py` reads them by default.

- `assets.csv`: 2,040 rows, one per PG&E or SCE bank or bank group, with its lowest published margin over 2026 to 2030. It uses the pipeline's `assets.csv` columns and encoding (JSON for lists and dicts, blank for missing), without the per-year detail.
- `coverage_gaps.csv`: 39 SCE banks named on the GNA location layer (layer 1) with no capacity record.

The utilities' layers were downloaded at 2026-09-10 00:56 UTC, which is September 9, 2026 in California. PG&E's layers were updated August 21, 2026; SCE's file is dated August 27, 2026.

## assets.csv columns

| Column | Meaning |
|---|---|
| `utility` | `PG&E` or `SCE` |
| `site_id` | utility plus PG&E station ID or SCE inferred site name, such as `PG&E:01201` or `SCE:Navy Mole` |
| `asset_id` | utility plus bank or bank-group ID |
| `station` | published substation or bank-group name |
| `latitude`, `longitude` | published location, decimal degrees |
| `min_planning_margin_mw` | lowest published margin over 2026 to 2030, MW; blank when no year has a value (177 PG&E banks) |
| `horizon_start`, `horizon_end` | 2026 and 2030 |
| `issues` | JSON list of reasons the bank is held (see `METHOD.md`); `[]` when screened |
| `grid_need_flag` | `True` when a published grid need is attached to the bank |
| `crosschecks_in_horizon` | JSON count of years by check: `arithmetic_only` (PG&E), `published_margin_matches_components` or `components_withheld` (SCE) |
| `screen_status` | `planning_screen_only` (1,857 banks, screened) or `hold_for_data_review` (183) |
| `published_date` | the utility's publication date |
| `retrieved_at` | download time, UTC |
| `source_url` | the ArcGIS layer the record came from |

## What is missing

The per-year margins and the raw utility records. The full run kept them, but the files this snapshot was cut from keep one row per bank. So you cannot rebuild this snapshot with `pipeline/run_published.py --offline` or check it with `tests/check_published_snapshot.py`; both need a run folder with `raw/`.

## Provenance

`make_snapshot.py` cut these files from two outputs of the authors' full September 9 run, which are not public. Rerunning it on those inputs reproduces both CSVs byte for byte.

| File | Bytes | SHA-256 |
|---|---:|---|
| bank inventory (input, gzipped CSV) | 5,232,810 | `7df9de698609b1b963d49d8be52ede8dfaf34a37cb1013d187812c5f4f6f46ca` |
| measurement links (input, CSV) | 7,362,288 | `77034d9a8e3027219c7ac0dd8f2189a6c946a6a13f8b63a671de58bda243b2b6` |
| `assets.csv` | 633,762 | `b58af9a26a3e1d42539bf992b8e36f9ce70d12f93e650d9c8ac5eefeb53d2040` |
| `coverage_gaps.csv` | 8,257 | `bab5020e5d97536a3d32dbf878312e3e0a83e4699698344c64b5dfdf8115e633` |
