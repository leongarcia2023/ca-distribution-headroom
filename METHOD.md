# Method

## What the screen asks

Where do published utility planning data justify asking a utility about a new electricity load? The horizon is 2026 to 2030. A 20 MW inquiry needs at least 25 MW of published planning margin in every year; a 5 MW inquiry needs 6.25 MW. The 1.25 multiplier is a screening assumption. It is not an engineering reserve criterion or evidence of firm service.

## Selection

For each bank, take its lowest margin over the five years. For each site, choose one qualifying bank. This is `max_asset(min_year(margin))`. It never adds banks together and never picks a different bank in each forecast year. Site identities can still need utility confirmation: PG&E sites use PG&E's published station ID, and SCE sites are inferred by removing the voltage pair from a bank name.

## Margins

**PG&E:** `facilityratingmw - facilityloadingmw[year]`, both in MW, from DRP compliance layer 31. The [GRIP user guide](https://www.pge.com/assets/pge/docs/about/doing-business-with-pge/pge-grip-user-guide.pdf) (pp. 11, 13) describes normal operating ratings and forecast bank loading. The pipeline holds the one published rating constant over the five years. It does not infer an N-1 rating.

**SCE:** keep `subst_capacity` from the planning-assumptions table (GNA layer 5), negative values included. Check it against `fac_load_limit - cumulative_demand` when SCE discloses both terms, and compare it with the GNA map field for the same bank and year, accepting a map zero where the table reports a negative margin. The [SCE GNA methodology](https://docs.cpuc.ca.gov/PublishedDocs/Efile/G000/M541/K492/541492933.PDF) (Appendix A, p. 42) explains projected demand versus planned loading limit. The 2026 table is the numerical source; the 2024 methodology gives context, not proof of its contingency assumptions.

## Placeholders and held banks

PG&E publishes `-99.99` and SCE publishes `-9999` in place of some values. The pipeline treats both as unavailable, records that policy in `manifest/CA.json`, and never subtracts them. Their exact meaning to the publisher still needs confirmation. Other negative loads stay in the inventory but are held for review. A published SCE margin stays usable when SCE withholds its components, and the `components_withheld` flag travels with it.

A bank with any of these issues is held for data review and never screened:

| Issue | Meaning |
|---|---|
| `missing_or_sentinel_input` | a placeholder or missing input value |
| `missing_margin_in_horizon` | no margin for at least one year |
| `nonpositive_rating_or_negative_load_requires_review` | a rating at or below zero, or a negative load |
| `negative_component_requires_review` | a negative SCE component |
| `missing_location` | no coordinates |
| `needs_coverage_unknown` | grid-need coverage could not be confirmed |
| `incomplete_forecast_horizon` | the forecast years do not cover 2026 to 2030 |

In the September 9 run this held 183 banks: 177 PG&E banks with placeholders (`missing_or_sentinel_input` and `missing_margin_in_horizon`), one PG&E bank with a negative load, and five SCE banks with a negative component.

## Grid needs

The pipeline keeps published grid needs for review. A PG&E flag includes needs on other assets at the same site; an SCE flag includes bank records at the inferred site. A flag can concern voltage, another year or an adjoining feeder. It does not cancel the margin, and its absence is not engineering clearance. Missing need coverage holds a bank for review.

## Files a run writes

- `observations.csv`: one bank-year record with source URL, object ID, publication date, forecast year, unit, arithmetic, coordinates, grid-need evidence and issues.
- `assets.csv`: one record per bank or bank group, including banks held out of screening.
- `coverage_gaps.csv`: banks named in a supporting layer but absent from the capacity tables.
- `screen_5mw.csv`, `screen_20mw.csv` and matching GeoJSON: one selected bank per site.
- `summary.json`: counts, including flagged sites.
- `run.json`: code, configuration, raw snapshot metadata and output hashes.
- `raw/<source>/`: the downloaded records, schema and metadata, hashed in `run.json`.

## Provenance

Each fetch enumerates object IDs and requires exact coverage with no duplicates. A final ID check catches membership changes during the download, and the pipeline checks edit metadata where a layer has it. A layer without edit metadata can change values in place without that check noticing, so a run is not a transactional snapshot. `--offline` rebuilds from the saved raw records after verifying their hashes and object IDs.

The pipeline deletes `run.json` at the start of a rerun and writes it only after success. Treat CSVs in a folder without `run.json` as stale. `tests/check_published_snapshot.py` re-derives every exported margin from the raw records without importing the pipeline.

## What the screen does not establish

The outputs do not establish feeder deliverability, upstream network capacity under simultaneous connections, queue reservations, N-1 service, hourly flexibility, land availability, connection cost or tariff eligibility. The pipeline does not add bank margins into a statewide total, convert MVA to MW, or claim a statistical accuracy for the utility forecasts.

## Tests

`python -m unittest discover -s tests -v` covers missing sentinels, nonfinite numbers, negative loads, exact object-ID coverage, snapshot tampering, conflicting bank identities, missing geometry, incomplete forecast horizons, station deduplication, shared-bank arithmetic, cross-source contradictions, zero floors and MVA/MW confusion. The authors wrote these regression checks; they are not an independent review.

## Adding a utility

Before adding SDG&E or a municipal utility, establish its asset key, voltage or asset level, measurement definition, units, publication date, forecast horizon, missing-value encodings and source coverage. Add real representative fixtures and failure tests.
