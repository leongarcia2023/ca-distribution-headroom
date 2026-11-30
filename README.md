# Can California's grid handle the next wave of electrification?

A distribution headroom analysis of PG&E and SCE substation banks, 2026 to 2030.

Diego Garcia, León Garcia and Dandi Hardy. ENERGY 276 final project, Department of Energy Science & Engineering, Stanford Doerr School of Sustainability.

**Research question:** How much untapped distribution capacity exists across California, and where is it located?

We test every substation bank that PG&E and SCE publish against a new 5 MW load and a new 20 MW load. The final poster is [poster/energy276_poster.pdf](poster/energy276_poster.pdf).

![PG&E and SCE sites by screen result](figures/fig_map.png)

## Results

We downloaded the data on September 9, 2026 (Pacific time). PG&E's layers were updated August 21, 2026, and SCE's file is dated August 27, 2026.

| | PG&E | SCE | Both |
|---|---:|---:|---:|
| Banks | 1,236 | 804 | 2,040 |
| Sites | 690 | 725 | 1,415 |
| Sites with a published grid need | 433 | 176 | |
| Sites that pass the 5 MW screen (6.25 MW of margin) | 222 (32%) | 316 (44%) | 538 |
| Sites that pass the 20 MW screen (25 MW of margin) | 18 (2.6%) | 94 (13%) | 112 |

- Of the 112 sites that pass at 20 MW, 33 carry a published grid need, including 17 of PG&E's 18. Paradise, at 40 MW, is the one PG&E site without one.
- About half of the 112 sit in the Los Angeles basin and the Inland Empire: 53 to 60, depending on whether you count the Antelope and Victor valleys.
- SCE holds 11 of the 15 largest site margins, which run from 59 to 128 MW. Garnet and Devers lead at 123 to 128 MW.
- PG&E's four largest 20 MW sites are bank groups in San Francisco and Oakland, at 89 to 110 MW. A fifth Oakland group passes at 38 MW. All five carry published grid needs.
- We hold 183 banks for data review and never screen them: 177 PG&E banks carry the `-99.99` placeholder, one PG&E bank has a negative load, and five SCE banks have a negative component.
- 172 SCE banks publish a margin but withhold its components (`-9999`). We keep the margin and flag it.
- 39 SCE banks appear on SCE's location layer with no capacity record. They are listed in `coverage_gaps.csv` and never screened.

We report site counts and no statewide total, because bank margins are not simultaneously deliverable and cannot be added.

## The screen

A site passes for a new load of S MW if one of its banks keeps at least 1.25 × S MW of published margin in every year from 2026 to 2030. That is 6.25 MW for a 5 MW load and 25 MW for a 20 MW load. The code calls this `max_asset(min_year(margin))`: the same bank must carry the load in every year, and banks are never added together. The 1.25 factor is a screening assumption.

- **PG&E margin:** normal operating rating minus forecast bank load, `facilityratingmw - facilityloadingmw[year]` (GRIP user guide, pp. 11, 13). It is not an N-1 rating.
- **SCE margin:** published remaining capacity, `subst_capacity`, checked against `fac_load_limit - cumulative_demand` wherever SCE discloses both.

[METHOD.md](METHOD.md) has the full rules, the placeholder policy and what the screen does not establish.

## Limits

- This is published planning data, not an interconnection study. A site that passes still needs the utility to confirm feeder room, N-1 service, queue position and connection cost.
- A published grid need can concern voltage, another year or an adjoining feeder. It does not cancel the margin, and its absence is not clearance.
- The snapshot keeps one row per bank, with that bank's lowest margin over 2026 to 2030. The per-year values and the raw utility records from September 9 are not in this repository, so `tests/check_published_snapshot.py` runs only on a fresh pipeline run. A fresh run reflects whatever the utilities publish on the day you run it.
- Six SCE banks plot outside the base map's California outline at the coordinates SCE publishes: two on the Long Beach port waterfront, where the coastline is coarse, two in Nevada and two on the Colorado River near Parker. Only one, Navy Mole in Long Beach, passes a screen (5 MW).

## Reproduce

Tested with Python 3.13.

    pip install -r requirements.txt

Redraw the six poster figures from the snapshot, then check all 42 poster numbers against it:

    python plots/make_figures.py
    python plots/verify_numbers.py

Run the 17 regression tests. They need no network.

    python -m unittest discover -s tests -v

Rerun the pipeline against the utilities' live layers, check its arithmetic against the raw records it saves, and plot the new run:

    python pipeline/run_published.py --config manifest/CA.json --out data/published/CA
    python tests/check_published_snapshot.py data/published/CA
    HEADROOM_DATA=data/published/CA python plots/make_figures.py

Adding `--offline` to the first command rebuilds a run folder from its saved raw records after checking their hashes. Plotting a new run overwrites `figures/`, and `git checkout figures` restores the poster versions. `verify_numbers.py` checks the poster's numbers, so it will fail on a new run once the utilities republish.

## Figures

`plots/make_figures.py` draws all six into `figures/` at print size (200 dpi) in AV Hershey Complex Medium:

- `fig_schematic.png`, `fig_pipeline.png`: the Background and Methods diagrams
- `fig_coverage.png`: most banks carry a usable margin for all five years
- `fig_survival.png`: more SCE sites than PG&E sites clear both screens
- `fig_topsites.png`: SCE holds 11 of the 15 largest margins
- `fig_map.png`: every site by screen result

## Layout

    pipeline/run_published.py   downloads the PG&E and SCE layers and writes the screens
    manifest/CA.json            sources, horizon, site sizes and the 1.25 factor
    data/snapshot_2026-09-09/   bank-level results from the September 9 run, used for the poster
    plots/                      figure scripts, the plot style and verify_numbers.py
    figures/                    the six poster figures
    tests/                      regression tests and the raw-to-output checker
    assets/                     font and base-map files for the figures
    poster/                     the final poster as a PDF

## Sources

- PG&E, DRP compliance layers [31 (bank loading)](https://services2.arcgis.com/mJaJSax0KPHoCNB6/arcgis/rest/services/DRPComplianceRelProd/FeatureServer/31) and [28 (grid needs)](https://services2.arcgis.com/mJaJSax0KPHoCNB6/arcgis/rest/services/DRPComplianceRelProd/FeatureServer/28), updated August 21, 2026.
- PG&E, [Grid Resource Integration Portal user guide](https://www.pge.com/assets/pge/docs/about/doing-business-with-pge/pge-grip-user-guide.pdf), pp. 11, 13.
- SCE, DRPEP Grid Needs Assessment layers [1 (substation locations)](https://drpep.sce.com/arcgis_server/rest/services/Hosted/GNA_Layer/FeatureServer/1), [4 (publication date)](https://drpep.sce.com/arcgis_server/rest/services/Hosted/GNA_Layer/FeatureServer/4) and [5 (planning assumptions)](https://drpep.sce.com/arcgis_server/rest/services/Hosted/GNA_Layer/FeatureServer/5), file dated August 27, 2026.
- SCE, [2024 Grid Needs Assessment, Appendix A, p. 42](https://docs.cpuc.ca.gov/PublishedDocs/Efile/G000/M541/K492/541492933.PDF) (CPUC filing).
- Base map: [Natural Earth](https://www.naturalearthdata.com), public domain. Font: see [assets/README.md](assets/README.md).

## Acknowledgements

We thank the ENERGY 276 teaching team, and PG&E and SCE for publishing their planning data.
