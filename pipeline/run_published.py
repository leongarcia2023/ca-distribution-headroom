#!/usr/bin/env python3
"""Build a source-native planning-capacity inventory, independent of FERC/OSM estimates.

python pipeline/run_published.py --config manifest/CA.json --out data/published/CA
python pipeline/run_published.py --config manifest/CA.json --out data/published/CA --offline

Outputs are screening evidence, not firm service offers. No statewide MW sum is computed.
The CA adapters are explicit; extending to another utility requires its own semantic mapping.
"""
import argparse
import csv
import datetime as dt
import hashlib
import json
import math
import re
from collections import Counter, defaultdict
from pathlib import Path

import requests


class EvidenceError(ValueError):
    pass


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write_json(path, value):
    Path(path).write_text(json.dumps(value, indent=2, allow_nan=False) + "\n")


def get(url, **params):
    r = requests.get(url, params={"f": "json", **params}, timeout=90,
                     headers={"User-Agent": "headroom-published-pilot/1.0"})
    r.raise_for_status()
    result = r.json()
    if "error" in result:
        raise EvidenceError(f"{url}: {result['error']}")
    return result


def validate_rows(rows, meta):
    oid = meta["object_id_field"]
    actual = [row["attributes"][oid] for row in rows]
    expected = meta["object_ids"]
    if len(actual) != len(set(actual)) or set(actual) != set(expected):
        raise EvidenceError("Missing, duplicate or unexpected object IDs in source snapshot")
    if len(actual) != meta["count_reported"]:
        raise EvidenceError("Source row count disagrees with exact object-ID inventory")


def fetch(endpoint, dest, offline=False):
    """Exact ID inventory, complete batches, schema and checksums; no 98% tolerance."""
    dest.mkdir(parents=True, exist_ok=True)
    rp, mp, sp = (dest / name for name in ("rows.json", "meta.json", "schema.json"))
    if not offline:
        schema = get(endpoint)
        oid = schema.get("objectIdField") or next(
            f["name"] for f in schema["fields"] if f["type"] == "esriFieldTypeOID")
        listing = get(endpoint + "/query", where="1=1", returnIdsOnly="true")
        ids = sorted(listing["objectIds"] or [])
        count = get(endpoint + "/query", where="1=1", returnCountOnly="true")["count"]
        if not ids or len(ids) != len(set(ids)) or len(ids) != count:
            raise EvidenceError(f"Empty or inconsistent source ID inventory: {endpoint}")
        rows = []
        batch_size = min(200, schema.get("maxRecordCount", 200))
        for start in range(0, len(ids), batch_size):
            batch = get(endpoint + "/query", objectIds=",".join(map(str, ids[start:start+batch_size])),
                        outFields="*", returnGeometry="true", outSR=4326)
            if batch.get("exceededTransferLimit"):
                raise EvidenceError("Server truncated an object-ID batch")
            rows.extend(batch.get("features", []))
        # A changing population invalidates this harvest; do not silently combine revisions.
        after = get(endpoint + "/query", where="1=1", returnIdsOnly="true")
        schema_after = get(endpoint)
        if sorted(after["objectIds"] or []) != ids or schema_after.get("editingInfo") != schema.get("editingInfo"):
            raise EvidenceError("Source changed during harvest; rerun for a consistent snapshot")
        rows.sort(key=lambda row: row["attributes"][oid])
        meta = {"endpoint": endpoint, "object_id_field": oid, "object_ids": ids,
                "count_reported": count, "fetched_at": dt.datetime.now(dt.timezone.utc).isoformat(),
                "out_sr": 4326, "snapshot_limit": "In-place edits cannot be excluded when server omits editingInfo."}
        validate_rows(rows, meta)
        write_json(rp, rows)
        write_json(sp, schema)
        meta.update(rows_sha256=digest(rp), schema_sha256=digest(sp))
        write_json(mp, meta)
    meta = json.loads(mp.read_text())
    if meta["endpoint"] != endpoint or digest(rp) != meta["rows_sha256"] or digest(sp) != meta["schema_sha256"]:
        raise EvidenceError(f"Snapshot checksum or endpoint mismatch: {dest}")
    rows = json.loads(rp.read_text())
    validate_rows(rows, meta)
    return rows, meta


def number(value, sentinels=()):
    if value is None or str(value).strip().upper() in {"", "NA", "N/A", "NONE", "NULL"}:
        return None
    try:
        n = float(value)
    except (TypeError, ValueError):
        raise EvidenceError(f"Unrecognized numeric value: {value!r}")
    if not math.isfinite(n):
        raise EvidenceError(f"Nonfinite number: {value!r}")
    return None if n in sentinels else n


def present(value):
    return value is not None and str(value).strip().upper() not in {"", "NA", "N/A", "NONE", "NULL"}


def coords(row):
    g = row.get("geometry") or {}
    x, y = g.get("x"), g.get("y")
    if x is None or y is None:
        return None, None
    if not (-180 <= x <= 180 and -90 <= y <= 90):
        raise EvidenceError("Geometry is not a valid WGS84 point")
    return x, y


def unique(rows, key):
    out = {}
    for row in rows:
        k = key(row)
        if k in out:
            raise EvidenceError(f"Duplicate source identity: {k}")
        out[k] = row
    return out


def base(config, utility, site, asset, name, asset_type, year, row, source):
    lon, lat = coords(row)
    return {"state": config["state"], "utility": utility, "utility_id": config["utility_ids"][utility],
            "site_id": f"{utility}:{site}", "asset_id": f"{utility}:{asset}",
            "station": name.strip(), "asset_type": asset_type, "forecast_year": year,
            "longitude": lon, "latitude": lat, "quantity": "published_planning_margin",
            "unit": "MW", "firm_capacity_established": False, "simultaneously_deliverable": False,
            "source_id": source, "source_url": config["sources"][source],
            "source_object_id": row["attributes"].get("OBJECTID", row["attributes"].get("objectid")),
            "rating_mw": None, "forecast_load_mw": None, "planning_margin_mw": None,
            "publication_date": None, "issues": [], "grid_needs": [], "needs_checked": False,
            "crosscheck": "not_available"}


def pge_records(config, data, years):
    needs = defaultdict(list)
    covered = set()
    for row in data["pge_needs"]:
        a = row["attributes"]
        covered.add(a["substationid"])
        # Any published need at the same site is carried, including other banks and feeders.
        if any(present(a.get(k)) for k in ("primarydriver", "distributionservicerequired", "anticipatedneeddate")):
            needs[a["substationid"]].append({k: a.get(k) for k in
                ("facilityid", "facilitytype", "primarydriver", "distributionservicerequired", "anticipatedneeddate")})
    banks = [r for r in data["pge_loading"] if r["attributes"]["facilitytype"] in {"BANK", "BANKGROUP"}]
    unique(banks, lambda r: r["attributes"]["idnumber"])
    records = []
    for row in banks:
        a = row["attributes"]
        for year in years:
            r = base(config, "PG&E", a["substationid"], a["idnumber"], a["substationname"],
                     a["facilitytype"], year, row, "pge_loading")
            rating, load = number(a["facilityratingmw"], (-99.99,)), number(a[f"facilityloadingmw{year}"], (-99.99,))
            r.update(asset_name=a["bankname"], rating_mw=rating, forecast_load_mw=load,
                     publication_date=a["last_update_on_map"],
                     rating_basis="normal_operating_rating; N-1 not established",
                     grid_needs=needs[a["substationid"]], needs_checked=a["substationid"] in covered,
                     calculation="facilityratingmw - facilityloadingmw[forecast_year]",
                     crosscheck="arithmetic_only")
            if rating is None or load is None:
                r["issues"].append("missing_or_sentinel_input")
            elif rating <= 0 or load < 0:
                r["issues"].append("nonpositive_rating_or_negative_load_requires_review")
                r["planning_margin_mw"] = round(rating - load, 6)
            else:
                r["planning_margin_mw"] = round(rating - load, 6)
            records.append(r)
    return records


def sce_records(config, data, years):
    locations = defaultdict(list)
    for row in data["sce_locations"]:
        locations[row["attributes"]["substation_name"]].append(row)
    publication = sorted({str(r["attributes"]["fgdb_date"]) for r in data["sce_publication"]
                          if str(r["attributes"].get("extract_name", "")).upper() == "GNA"})
    if len(publication) != 1:
        raise EvidenceError("SCE publication date is absent or ambiguous")
    selected = [r for r in data["sce_planning"] if int(r["attributes"]["year_value"]) in years]
    unique(selected, lambda r: (r["attributes"]["substation_name"], r["attributes"]["year_value"]))
    records = []
    for row in selected:
        a = row["attributes"]
        bank = a["substation_name"].strip()
        site = re.sub(r"\s+\d+(?:\.\d+)?/\d+(?:\.\d+)?$", "", bank)
        year = int(a["year_value"])
        r = base(config, "SCE", site, bank, site, "VOLTAGE_BANK", year, row, "sce_planning")
        rating = number(a["fac_load_limit"], (-9999,))
        load = number(a["cumulative_demand"], (-9999,))
        margin = number(a["subst_capacity"], (-9999,))
        r.update(asset_name=bank, rating_mw=rating, forecast_load_mw=load,
                 planning_margin_mw=margin, publication_date=publication[0],
                 rating_basis="published_facility_load_limit; N-1 not established",
                 calculation="published subst_capacity; checked against fac_load_limit - cumulative_demand")
        if margin is None:
            r["issues"].append("missing_published_margin")
        if rating is not None and load is not None and margin is not None:
            if abs((rating-load)-margin) > 0.011:
                raise EvidenceError(f"SCE component arithmetic disagrees: {bank}, {year}")
            r["crosscheck"] = "published_margin_matches_components"
            if rating < 0 or load < 0:
                r["issues"].append("negative_component_requires_review")
        else:
            r["crosscheck"] = "components_withheld"
        locs = locations.get(bank, [])
        points = {coords(loc) for loc in locs} - {(None, None)}
        if len(points) > 1:
            raise EvidenceError(f"Conflicting source coordinates: {bank}")
        if points:
            r["longitude"], r["latitude"] = next(iter(points))
        r["location_source_url"] = config["sources"]["sce_locations"]
        r["location_object_ids"] = [loc["attributes"]["objectid"] for loc in locs]
        r["needs_checked"] = bool(locs)
        for loc in locs:
            la = loc["attributes"]
            if present(la.get("grid_need")) or present(la.get("deficiency_year")):
                r["grid_needs"].append({k: la.get(k) for k in
                    ("gna_id", "grid_need", "deficiency_year", "note")})
        # Geometry layer repeats a bank for each grid need; compare distinct non-null values.
        field = f"subst_capacity_y{year - int(config['start_year']) + 1}"
        # Layer base year must agree with config; a rolled-forward source needs a reviewed config.
        if any(int(loc["attributes"]["year"]) != config["start_year"] for loc in locs):
            raise EvidenceError("SCE source forecast base year changed")
        mapped = {number(loc["attributes"][field]) for loc in locs} - {None}
        if len(mapped) > 1:
            raise EvidenceError(f"Conflicting map capacity for {bank}, {year}")
        if mapped and margin is not None:
            value = next(iter(mapped))
            if abs(value-margin) > 0.011 and not (value == 0 and margin < 0):
                raise EvidenceError(f"SCE map/table mismatch: {bank}, {year}")
            r["map_crosscheck"] = "zero_floor" if value == 0 and margin < 0 else "matches"
        else:
            r["map_crosscheck"] = "not_available"
        records.append(r)
    return records


def screen_assets(records, years):
    grouped = defaultdict(list)
    for row in records:
        grouped[row["asset_id"]].append(row)
    assets = []
    for asset, rows in sorted(grouped.items()):
        unique(rows, lambda r: r["forecast_year"])
        issues = sorted({issue for r in rows for issue in r["issues"]})
        if {r["forecast_year"] for r in rows} != set(years):
            issues.append("incomplete_forecast_horizon")
        if any(r["planning_margin_mw"] is None for r in rows):
            issues.append("missing_margin_in_horizon")
        if any(r["latitude"] is None for r in rows):
            issues.append("missing_location")
        if any(not r["needs_checked"] for r in rows):
            issues.append("needs_coverage_unknown")
        numeric = [r for r in rows if r["planning_margin_mw"] is not None]
        deciding = min(numeric, key=lambda r: (r["planning_margin_mw"], r["forecast_year"])) if numeric else rows[0]
        r = {**deciding, "horizon_start": min(years), "horizon_end": max(years),
             "min_planning_margin_mw": deciding["planning_margin_mw"],
             "limiting_forecast_year": deciding["forecast_year"], "issues": sorted(set(issues)),
             "record_count": len(rows)}
        r["crosschecks_in_horizon"] = dict(Counter(x["crosscheck"] for x in rows))
        needs = {json.dumps(n, sort_keys=True) for x in rows for n in x["grid_needs"]}
        r["grid_needs"] = [json.loads(n) for n in sorted(needs)]
        r["grid_need_flag"] = bool(needs)
        r["screen_status"] = "hold_for_data_review" if issues else "planning_screen_only"
        assets.append(r)
    return assets


def shortlist(assets, site_mw, margin):
    # max_asset(min_year(margin)): the same bank must work throughout the horizon.
    # No bank summation, no switching to a different bank in each year.
    by_site = defaultdict(list)
    for r in assets:
        if r["screen_status"] == "planning_screen_only" and r["min_planning_margin_mw"] >= site_mw * margin:
            by_site[r["site_id"]].append(r)
    out = []
    for site, rows in sorted(by_site.items()):
        best = max(rows, key=lambda r: (r["min_planning_margin_mw"], r["asset_id"]))
        # Carry site-level flags even when another qualifying bank supplies the margin.
        site_assets = [r for r in assets if r["site_id"] == site]
        needs = {json.dumps(n, sort_keys=True) for r in site_assets for n in r["grid_needs"]}
        flags = bool(needs)
        out.append({**best, "site_mw": site_mw, "required_margin_mw": site_mw * margin,
                    "qualifying_assets_at_site": len(rows), "site_grid_need_flag": flags,
                    "site_grid_needs": [json.loads(n) for n in sorted(needs)],
                    "follow_up": "Review published grid needs first" if flags else "Ask utility about firm service and connection path"})
    return out


def write_csv(path, rows):
    fields = list(dict.fromkeys(k for row in rows for k in row)) or ["site_id"]
    with Path(path).open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            writer.writerow({k: json.dumps(v, sort_keys=True) if isinstance(v, (list, dict)) else v
                             for k, v in row.items()})


def coverage_gaps(data):
    """Keep assets named by supporting layers but absent from the capacity tables visible."""
    gaps = {}
    pge_ids = {r["attributes"]["idnumber"] for r in data["pge_loading"]}
    sce_names = {r["attributes"]["substation_name"] for r in data["sce_planning"]}
    for source, utility in (("pge_needs", "PG&E"), ("sce_locations", "SCE")):
        for row in data[source]:
            a = row["attributes"]
            if utility == "PG&E":
                asset, station = a["facilityid"], a["substationname"]
                missing = a["facilitytype"] in {"BANK", "BANKGROUP"} and asset not in pge_ids
            else:
                asset = station = a["substation_name"]
                missing = asset not in sce_names
            if missing:
                lon, lat = coords(row)
                gaps[(utility, asset)] = {"utility": utility, "asset": asset, "station": station,
                    "longitude": lon, "latitude": lat, "source_id": source,
                    "issue": "asset_named_in_supporting_layer_but_no_primary_capacity_record",
                    "planning_margin_mw": None, "screen_status": "hold_for_data_review"}
    return list(gaps.values())


def build(config_path, out, offline=False):
    config = json.loads(config_path.read_text())
    if config["state"] != "CA" or config["unit"] != "MW" or config["quantity"] != "published_planning_margin" or config["firm_capacity_established"]:
        raise EvidenceError("Unsupported source semantics; a reviewed adapter is required")
    years = list(range(config["start_year"], config["end_year"] + 1))
    if not years or config["screen_margin"] < 1 or any(s <= 0 for s in config["site_sizes_mw"]):
        raise EvidenceError("Invalid screening horizon, sizes or margin")
    out.mkdir(parents=True, exist_ok=True)
    # A failed rerun must not leave a successful run marker beside stale outputs.
    (out / "run.json").unlink(missing_ok=True)
    data, provenance = {}, {}
    for name, endpoint in config["sources"].items():
        data[name], meta = fetch(endpoint, out / "raw" / name, offline)
        provenance[name] = {k: meta[k] for k in ("endpoint", "fetched_at", "rows_sha256", "schema_sha256", "count_reported")}
        provenance[name]["meta_sha256"] = digest(out / "raw" / name / "meta.json")
        print(f"{name}: {len(data[name])} exact, unique source rows", flush=True)
    records = pge_records(config, data, years) + sce_records(config, data, years)
    assets = screen_assets(records, years)
    gaps = coverage_gaps(data)
    write_csv(out / "observations.csv", records)
    write_csv(out / "assets.csv", assets)
    write_csv(out / "coverage_gaps.csv", gaps)
    summary = {"quantity": config["quantity"], "firm_capacity_established": False,
               "horizon": [min(years), max(years)], "statewide_deliverable_mw": None,
               "aggregation_policy": "One best asset per site; no capacity sums across sites, banks or utilities.",
               "assets_by_utility": dict(Counter(r["utility"] for r in assets)),
               "sites_by_utility": {u: len({r['site_id'] for r in assets if r['utility'] == u}) for u in config["utility_ids"]},
               "held_assets": dict(Counter(r["utility"] for r in assets if r["issues"])),
               "additional_assets_without_capacity_records": dict(Counter(r["utility"] for r in gaps)),
               "issues": dict(Counter(i for r in assets for i in r["issues"])),
               "component_checks": dict(Counter(r["crosscheck"] for r in records)), "screens": {}}
    products = ["observations.csv", "assets.csv", "coverage_gaps.csv", "summary.json"]
    for size in config["site_sizes_mw"]:
        rows = shortlist(assets, size, config["screen_margin"])
        name = f"screen_{size:g}mw"
        write_csv(out / f"{name}.csv", rows)
        write_json(out / f"{name}.geojson", {"type": "FeatureCollection", "features": [
            {"type": "Feature", "geometry": {"type": "Point", "coordinates": [r["longitude"], r["latitude"]]},
             "properties": r} for r in rows]})
        summary["screens"][str(size)] = {"sites": len(rows), "by_utility": dict(Counter(r["utility"] for r in rows)),
            "with_published_grid_need": sum(r["site_grid_need_flag"] for r in rows),
            "without_published_grid_need_by_utility": dict(Counter(r["utility"] for r in rows if not r["site_grid_need_flag"]))}
        products += [f"{name}.csv", f"{name}.geojson"]
    write_json(out / "summary.json", summary)
    write_json(out / "run.json", {"status": "complete", "code_sha256": digest(__file__),
        "config_sha256": digest(config_path), "offline_rebuild": offline, "sources": provenance,
        "outputs": {name: digest(out / name) for name in products},
        "limitations": ["Engineering screening only; no firm-capacity or interconnection certification.",
                        "PG&E uses one published rating across the selected forecast years.",
                        "SCE physical sites inferred by removing the voltage suffix; utility identity within CA only.",
                        "Grid-need flags may describe other years or assets; flagged sites are retained for review.",
                        "No feeder delivery, upstream simultaneity, queue reservation, land or tariff eligibility established."]})
    print(json.dumps(summary, indent=2))
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--offline", action="store_true")
    args = parser.parse_args()
    build(args.config, args.out, args.offline)
