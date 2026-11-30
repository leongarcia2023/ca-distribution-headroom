"""Bank- and site-level California data for the poster figures.

Reads assets.csv and coverage_gaps.csv in the format written by pipeline/run_published.py.
By default it reads the committed September 9, 2026 snapshot. To plot a fresh pipeline run:

    HEADROOM_DATA=data/published/CA python plots/make_figures.py

The screen follows the pipeline's rule, max_asset(min_year(margin)): a site passes for a load of
S MW if one usable bank keeps at least 1.25 x S MW in every forecast year. Banks are never added.
"""
import collections
import csv
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT = ROOT / "data" / "snapshot_2026-09-09"
FOLDER = Path(os.environ.get("HEADROOM_DATA", SNAPSHOT))
if not FOLDER.is_absolute():
    FOLDER = ROOT / FOLDER
MARGIN = 1.25


def _num(x):
    return float(x) if x not in ("", None) else None


def _bank(r):
    checks = json.loads(r["crosschecks_in_horizon"] or "{}")
    if "components_withheld" in checks:
        comp = "withheld"
    elif checks.get("published_margin_matches_components"):
        comp = "match"
    else:
        comp = "arithmetic"
    issues = json.loads(r["issues"] or "[]")
    return {"utility": r["utility"], "site": r["site_id"], "asset_id": r["asset_id"],
            "station": r["station"], "lat": _num(r["latitude"]), "lon": _num(r["longitude"]),
            "margin": _num(r["min_planning_margin_mw"]), "issues": issues,
            "grid_need": r["grid_need_flag"] == "True", "components": comp,
            "usable": r["screen_status"] == "planning_screen_only" and _num(r["min_planning_margin_mw"]) is not None}


BANKS = [_bank(r) for r in csv.DictReader(open(FOLDER / "assets.csv", newline=""))]
GAPS = list(csv.DictReader(open(FOLDER / "coverage_gaps.csv", newline="")))


def screen(site_mw, k=MARGIN):
    """One best qualifying bank per site, with the site-level grid-need flag."""
    need = site_mw * k
    by_site = collections.defaultdict(list)
    for a in BANKS:
        if a["usable"] and a["margin"] >= need:
            by_site[a["site"]].append(a)
    flag = collections.defaultdict(bool)
    for a in BANKS:
        flag[a["site"]] |= a["grid_need"]
    out = []
    for site, rows in sorted(by_site.items()):
        best = max(rows, key=lambda r: (r["margin"], r["asset_id"]))
        out.append({**best, "site_flag": flag[site], "n_qual": len(rows), "need": need})
    return out


S5 = screen(5)
S20 = screen(20)
S5_IDS = {r["site"] for r in S5}
S20_IDS = {r["site"] for r in S20}


def sites():
    """One row per utility site: best usable bank margin (None if no usable bank), coordinates,
    screen results and the site-level grid-need flag."""
    by = collections.defaultdict(list)
    for a in BANKS:
        by[a["site"]].append(a)
    out = []
    for s, rows in by.items():
        ok = [r for r in rows if r["usable"]]
        best = max(ok, key=lambda r: (r["margin"], r["asset_id"])) if ok else None
        ref = best or rows[0]
        out.append({"site": s, "utility": rows[0]["utility"], "station": ref["station"],
                    "lat": ref["lat"], "lon": ref["lon"],
                    "best": best["margin"] if best else None,
                    "flag": any(r["grid_need"] for r in rows),
                    "s5": s in S5_IDS, "s20": s in S20_IDS, "n_banks": len(rows)})
    return out


if __name__ == "__main__":
    S = sites()
    print(f"{len(BANKS)} banks at {len(S)} sites, {len(GAPS)} map-only banks ({FOLDER})")
    for u in ("PG&E", "SCE"):
        U = [r for r in S if r["utility"] == u]
        print(f"{u}: {len(U)} sites, {sum(r['s5'] for r in U)} pass 5 MW, {sum(r['s20'] for r in U)} pass 20 MW")
    print(f"20 MW sites with a published grid need: {sum(r['site_flag'] for r in S20)} of {len(S20)}")
