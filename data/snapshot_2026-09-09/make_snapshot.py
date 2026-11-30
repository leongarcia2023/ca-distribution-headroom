#!/usr/bin/env python3
"""Rebuild this folder's assets.csv and coverage_gaps.csv from the full September 9, 2026 run.

This is a provenance record. You do not need to run it: the two CSVs it writes are committed.

Inputs, both from the authors' full run (not public; SHA-256 hashes in README.md):
  INVENTORY   gzipped CSV, one row per bank with its lowest 2026 to 2030 margin
  LINKS       CSV that maps each bank record to its site

python data/snapshot_2026-09-09/make_snapshot.py INVENTORY LINKS

The California rows come from the published-capacity run retrieved on 2026-09-10 00:56 UTC
(September 9, 2026, Pacific time). The inventory keeps one row per bank with its lowest
2026 to 2030 margin; it does not carry the per-year values.
"""
import csv
import gzip
import json
import sys
from pathlib import Path

ISSUES = {"missing_or_sentinel_input", "missing_margin_in_horizon",
          "nonpositive_rating_or_negative_load_requires_review", "negative_component_requires_review",
          "missing_location", "needs_coverage_unknown", "incomplete_forecast_horizon"}
OUT = Path(__file__).resolve().parent


def main(inventory, links):
    csv.field_size_limit(sys.maxsize)
    site = {}
    for r in csv.DictReader(open(links, newline="")):
        if r["source_id"].startswith("ca_"):
            site[r["measurement_id"]] = r["station_id"].removeprefix("ca:")
    assets, gaps = [], []
    for r in csv.DictReader(gzip.open(inventory, "rt", newline="")):
        if r["state"] != "CA":
            continue
        flags = set(json.loads(r["flags"] or "[]"))
        lat = float(r["latitude"]) if r["latitude"] else None
        lon = float(r["longitude"]) if r["longitude"] else None
        if r["source_id"] in ("ca_pge_loading", "ca_sce_planning"):
            raw = json.loads(r["raw_published_values"] or "{}")
            issues = sorted(flags & ISSUES)
            assets.append({
                "utility": r["utility"], "site_id": site[r["record_id"]], "asset_id": r["asset_id"],
                "station": r["station_name"], "latitude": lat, "longitude": lon,
                "min_planning_margin_mw": float(r["capacity_mw"]) if r["capacity_mw"] else None,
                "horizon_start": 2026, "horizon_end": 2030, "issues": issues,
                "grid_need_flag": "published_grid_need" in flags,
                "crosschecks_in_horizon": raw.get("crosschecks_in_horizon", {}),
                "screen_status": "hold_for_data_review" if issues else "planning_screen_only",
                "published_date": r["published_date"], "retrieved_at": r["retrieved_at"],
                "source_url": r["source_url"]})
        elif r["source_id"] == "ca_sce_locations_only":
            gaps.append({
                "utility": r["utility"], "asset": r["asset_id"], "station": r["station_name"],
                "longitude": lon, "latitude": lat, "source_id": "sce_locations",
                "issue": "asset_named_in_supporting_layer_but_no_primary_capacity_record",
                "planning_margin_mw": None, "screen_status": "hold_for_data_review",
                "retrieved_at": r["retrieved_at"]})
    write(OUT / "assets.csv", sorted(assets, key=lambda a: a["asset_id"]))
    write(OUT / "coverage_gaps.csv", sorted(gaps, key=lambda g: g["asset"]))
    print(f"{len(assets)} banks, {len({a['site_id'] for a in assets})} sites, {len(gaps)} map-only banks")


def write(path, rows):
    """Same encoding as pipeline/run_published.py: JSON for lists and dicts, blank for missing."""
    fields = list(dict.fromkeys(k for row in rows for k in row))
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for row in rows:
            w.writerow({k: json.dumps(v, sort_keys=True) if isinstance(v, (list, dict)) else ("" if v is None else v)
                        for k, v in row.items()})


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
