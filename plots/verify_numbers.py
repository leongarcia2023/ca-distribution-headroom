#!/usr/bin/env python3
"""Re-derive every number printed on the poster from the snapshot CSVs.

Written separately from the plotting code (it imports nothing from plots/), so a mistake in the
figure scripts cannot hide here. Exits nonzero if any check fails.

python plots/verify_numbers.py
"""
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SNAP = ROOT / "data" / "snapshot_2026-09-09"
rows = list(csv.DictReader(open(SNAP / "assets.csv", newline="")))
gaps = list(csv.DictReader(open(SNAP / "coverage_gaps.csv", newline="")))
results = []


def check(label, got, want):
    results.append(got == want)
    print(("PASS" if got == want else "FAIL"), f"{label}: {got} (poster: {want})")


def margin(r):
    return float(r["min_planning_margin_mw"]) if r["min_planning_margin_mw"] else None


def issues(r):
    return set(json.loads(r["issues"]))


def checks(r):
    return json.loads(r["crosschecks_in_horizon"])


usable = [r for r in rows if r["screen_status"] == "planning_screen_only" and margin(r) is not None]
pge = [r for r in rows if r["utility"] == "PG&E"]
sce = [r for r in rows if r["utility"] == "SCE"]
sites = defaultdict(set)
for r in rows:
    sites[r["utility"]].add(r["site_id"])

check("banks", len(rows), 2040)
check("PG&E banks", len(pge), 1236)
check("SCE banks", len(sce), 804)
check("sites", len(sites["PG&E"]) + len(sites["SCE"]), 1415)
check("PG&E sites", len(sites["PG&E"]), 690)
check("SCE sites", len(sites["SCE"]), 725)
check("bank-years", 5 * len(rows), 10200)
check("banks held for review", len(rows) - len(usable), 183)
check("PG&E -99.99 placeholder", sum("missing_or_sentinel_input" in issues(r) for r in pge), 177)
check("PG&E negative load", sum("nonpositive_rating_or_negative_load_requires_review" in issues(r) for r in pge), 1)
check("PG&E usable", sum(r in usable for r in pge), 1058)
check("SCE margin equals limit minus demand, usable",
      sum(r in usable and "components_withheld" not in checks(r) for r in sce), 627)
check("SCE components withheld", sum("components_withheld" in checks(r) for r in sce), 172)
check("SCE negative component", sum("negative_component_requires_review" in issues(r) for r in sce), 5)
check("SCE map-only banks", len(gaps), 39)

need = defaultdict(bool)
for r in rows:
    need[r["site_id"]] |= r["grid_need_flag"] == "True"
check("PG&E grid-need sites", sum(need[s] for s in sites["PG&E"]), 433)
check("SCE grid-need sites", sum(need[s] for s in sites["SCE"]), 176)

best, name, where = {}, {}, {}
for r in usable:
    s = r["site_id"]
    if s not in best or margin(r) > best[s]:
        best[s], name[s], where[s] = margin(r), (r["utility"], r["station"]), (float(r["longitude"]), float(r["latitude"]))


def passes(s, mw):
    return best.get(s, float("-inf")) >= mw


for size, req, total, by in ((5, 6.25, 538, {"PG&E": 222, "SCE": 316}), (20, 25.0, 112, {"PG&E": 18, "SCE": 94})):
    check(f"{size} MW screen", sum(passes(s, req) for u in sites for s in sites[u]), total)
    for u in by:
        check(f"  {u}", sum(passes(s, req) for s in sites[u]), by[u])
p20 = [s for u in sites for s in sites[u] if passes(s, 25)]
check("20 MW sites with a published grid need", sum(need[s] for s in p20), 33)
check("20 MW sites without one", sum(not need[s] for s in p20), 79)
check("PG&E 20 MW sites with a published grid need", sum(need[s] for s in sites["PG&E"] if passes(s, 25)), 17)
check("6.25 to 25 MW", sum(passes(s, 6.25) and not passes(s, 25) for u in sites for s in sites[u]), 426)
check("under 6.25 MW or no usable value", sum(not passes(s, 6.25) for u in sites for s in sites[u]), 877)


def share(u, mw):
    return 100 * sum(passes(s, mw) for s in sites[u]) / len(sites[u])


check("SCE share at 6.25 MW, %", round(share("SCE", 6.25)), 44)
check("PG&E share at 6.25 MW, %", round(share("PG&E", 6.25)), 32)
check("SCE share at 25 MW, %", round(share("SCE", 25)), 13)
check("PG&E share at 25 MW, %", round(share("PG&E", 25), 1), 2.6)
check("PG&E off the left edge (under 1 MW), %", round(100 - share("PG&E", 1)), 39)
check("SCE off the left edge (under 1 MW), %", round(100 - share("SCE", 1)), 32)

top = sorted(p20, key=lambda s: -best[s])[:15]
check("SCE sites in the top 15", sum(name[s][0] == "SCE" for s in top), 11)
check("top 15 margins, MW", [round(best[s]) for s in top], [128, 123, 110, 109, 101, 99, 89, 82, 77, 74, 73, 72, 65, 63, 59])
groups = [s for s in p20 if name[s][0] == "PG&E" and "GROUP" in name[s][1]
          and 37.7 < where[s][1] < 37.9 and where[s][0] < -122.2]
check("SF and Oakland bank groups: range, flags, count", (round(min(best[s] for s in groups)), round(max(best[s] for s in groups)),
      all(need[s] for s in groups), len(groups)), (38, 110, True, 5))
check("PG&E 20 MW site with no published grid need", ([name[s][1] for s in p20 if name[s][0] == "PG&E" and not need[s]],
      round(max(best[s] for s in p20 if name[s][1] == "PARADISE"))), (["PARADISE"], 40))
gd = [best[s] for s in p20 if name[s][1] in ("Garnet", "Devers")]
check("Garnet and Devers range, MW", (round(min(gd)), round(max(gd))), (123, 128))
core = sum(where[s][1] < 34.3 and -118.95 <= where[s][0] <= -116.9 for s in p20)
wide = sum(where[s][1] < 34.62 and -118.95 <= where[s][0] <= -116.9 for s in p20)
print(f"INFO 20 MW sites in the Los Angeles basin and Inland Empire: {core} (valleys only) to {wide} "
      "(with the Antelope and Victor valleys) of 112")
check("'about half of the 112' holds for both boundaries", 0.4 <= core / 112 and wide / 112 <= 0.6, True)
check("publication dates", sorted({(r["utility"], r["published_date"][:10]) for r in rows}),
      [("PG&E", "08/21/2026"), ("SCE", "08-27-2026")])
check("retrieved (UTC, = Sept 9 Pacific)", max(r["retrieved_at"] for r in rows)[:10], "2026-09-10")

print(f"\n{sum(results)} of {len(results)} checks pass")
sys.exit(0 if all(results) else 1)
