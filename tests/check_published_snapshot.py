"""Re-derive exported arithmetic from raw snapshots without importing the producing code.

python tests/check_published_snapshot.py data/published/CA
This is a regression check, not an independent reviewer verdict.
"""
import csv
import hashlib
import json
import sys
from collections import defaultdict
from pathlib import Path


def check(root):
    root = Path(root)
    run = json.loads((root / "run.json").read_text())
    for name, expected in run["outputs"].items():
        assert hashlib.sha256((root/name).read_bytes()).hexdigest() == expected, name
    raw = {}
    for source, provenance in run["sources"].items():
        folder = root / "raw" / source
        for filename, key in [("rows.json", "rows_sha256"), ("schema.json", "schema_sha256"), ("meta.json", "meta_sha256")]:
            assert hashlib.sha256((folder/filename).read_bytes()).hexdigest() == provenance[key], (source, filename)
        rows = json.loads((folder/"rows.json").read_text())
        raw[source] = {str(r["attributes"].get("OBJECTID", r["attributes"].get("objectid"))): r["attributes"] for r in rows}
        assert len(rows) == len(raw[source]) == provenance["count_reported"]
    observations = list(csv.DictReader((root/"observations.csv").open()))
    grouped = defaultdict(list)
    for r in observations:
        a = raw[r["source_id"]][r["source_object_id"]]
        if r["source_id"] == "pge_loading":
            rating = a["facilityratingmw"]
            load = a["facilityloadingmw" + r["forecast_year"]]
            expected = None if rating in (None, -99.99) or load in (None, -99.99) else rating-load
        elif r["source_id"] == "sce_planning":
            expected = float(a["subst_capacity"])
        else:
            raise AssertionError("Unexpected source")
        if expected is None:
            assert r["planning_margin_mw"] == "", r["asset_id"]
        else:
            assert abs(float(r["planning_margin_mw"])-expected) < 1e-6, r["asset_id"]
        assert r["firm_capacity_established"] == "False"
        assert r["unit"] == "MW"
        grouped[r["asset_id"]].append(r)
    assets = {r["asset_id"]: r for r in csv.DictReader((root/"assets.csv").open())}
    for asset, rows in grouped.items():
        numbers = [float(r["planning_margin_mw"]) for r in rows if r["planning_margin_mw"]]
        if numbers:
            assert abs(float(assets[asset]["min_planning_margin_mw"])-min(numbers)) < 1e-6
    for file in root.glob("screen_*mw.csv"):
        rows = list(csv.DictReader(file.open()))
        assert len({r["site_id"] for r in rows}) == len(rows)
        for r in rows:
            records = grouped[r["asset_id"]]
            assert {int(x["forecast_year"]) for x in records} == set(range(int(r["horizon_start"]), int(r["horizon_end"])+1))
            assert all(x["planning_margin_mw"] and float(x["planning_margin_mw"]) >= float(r["required_margin_mw"]) for x in records)
            assert r["issues"] == "[]"
    print(f"PASS: hashes, {len(observations)} raw-to-output margins, {len(assets)} asset minima and all site screens")


if __name__ == "__main__":
    check(sys.argv[1])
