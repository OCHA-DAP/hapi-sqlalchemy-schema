# HAPI → Humanitarian Data Model mapping (test)

Registry: `OCHA-DAP/humanitarian-data-model` at `951dd7050cdac6edf6f4bd852d2c899eea7d061d` (no release tag yet).
Row counts are from a local full pipeline load (`hapi` database). Code: `src/hapi_schema/utils/hdm_mapping.py`.

Enable the test mode with `HDM_REGISTRY_PATH=<path to registry/vocabularies>`. Without it HAPI's enums are unchanged.

- The registry checkout must be at the pinned commit, otherwise importing `hapi_schema.utils.hdm` raises an error (another commit can change term codes and so the Postgres enum labels). Set `HDM_REGISTRY_SHA` to test against a different commit.
- `translate_rows` (`hdm_mapping.py`) translates rows to HDM codes and counts the ones that cannot be translated, by column, HAPI code and reason (no HDM term, unknown HAPI code, not in registry). The counts are the "doesn't map" list.

## sex (agreed: F, M, U, O, Z)

| HAPI | HDM | Match | Rows (population / refugees / returnees) |
|---|---|---|---|
| f | F | exact | 364,498 / 1,034,622 / 7,356 |
| m | M | exact | 364,487 / 1,034,622 / 7,356 |
| u, o | U, O | exact | 0 |
| x | none | none (non-binary left out 2026-11-10) | 0 |
| all | none | none (totals left out of the first version) | 369,711 / 172,437 / 1,226 |

`all` is 543,374 of 3,356,315 rows (16%).

### Where `gender` comes from upstream

The `f`, `m` and `all` values are created by the upstream scrapers, not by the sources, and hapi-pipelines copies them unchanged. A translation to HDM codes belongs in the scrapers to avoid mapping twice (source → HAPI → HDM).

| Theme | Scraper | Source header → HAPI value |
|---|---|---|
| refugees, returnees | `hdx-scraper-refugees-returnees` | `Female …` → `f`, `Male …` → `m`, bare `Total` → `all`. `Female Unknown` and `Male Unknown` columns are skipped. |
| population | `hdx-scraper-cod-population` | `F_…` → `f`, `M_…` → `m`, `T_…` → `all` (`_get_gender_and_age_range`) |

### UNHCR source (`demographics_residing_world.csv`, 2001–2025)

- Columns: `Female 0-4`, `5-11`, `12-17`, `18-59`, `60 or more`, `Unknown`, `Total`, the same for `Male`, and a bare `Total`.
- `Total` summed over all rows is about 1.60bn against about 0.91bn for `Female Total + Male Total` (all years and population types, including IDP, so a ratio and not a headcount). About 43% of `Total` has no sex split, for example an `STA` row in Egypt with `Total` 113 and both sex totals 0.
- Candidate for `all`: `U` (Unspecified) for the remainder `Total − Female Total − Male Total`. Not tested.
- `Unknown` columns are age-unknown within a sex, judging by the headers. UNHCR's definition pages do not describe them.

### COD-PS source (population)

Checked: the header line of the 325 CSV resources in the local `hapi` database, and the population sheet of the 13 xlsx resources, against the scraper's header matcher.

- Population columns are `F_`, `M_` or `T_` plus `TL`, an age range (`00_04`) or `…_plus`.
- 313 of 325 CSVs have all three prefixes. 12 resources in 5 datasets have only `T_` columns, so `all` is the only gender they can hold:
  - cod-ps-dji: adm0, adm1 (2009)
  - cod-ps-eri: adm0, adm1, adm2 (2001)
  - cod-ps-kgz: adm2 (2018)
  - cod-ps-mdg: adm0, adm1, adm2 (2018)
  - cod-ps-som: adm0, adm1, adm2
- All 13 xlsx resources (711 rows) have `F_`, `M_` and `T_` columns on their population sheet, so none is total-only. Egypt's `Adm1` sheet has only the three `F_TL`, `M_TL`, `T_TL` columns, and the others have the full age breakdown. The Palau and Tokelau files need `reset_dimensions()` in openpyxl read-only mode to show their headers.
- `T_TL` equals `F_TL + M_TL` (within ±1) in 264 of the 293 first data rows compared. Most differences are small (Pakistan +10,418, Nigeria −24,338, Paraguay +2,113). Two are large and look like source errors, not yet confirmed: Saint Lucia (`T_TL` 6,354, `F+M` 493) and Tonga (`T_TL` 301, `F+M` 100,209). Only the first row of each CSV was compared (xlsx not compared).
- So `T` is a separately published total, not a computed sum. A `U` remainder as for UNHCR would be rounding noise or an error here.
- Option for COD-PS: drop `T` where `F` and `M` exist and let consumers sum. The 12 total-only resources would have no representable sex value, and dropping `all` removes those datasets from HAPI entirely.
- Columns like `F_adulte`, `M_agee` and `T_TL_2009` do not match the scraper's pattern and never reach HAPI.

## population-group (proposed)

HAPI's codes are UNHCR's `Population Type` values, passed through unchanged by `hdx-scraper-refugees-returnees`. Definitions are from <https://www.unhcr.org/refugee-statistics/methodology/definition> and `/data-content`.

| HAPI / UNHCR | HDM | Match | Rows in HAPI | In UNHCR source file |
|---|---|---|---|---|
| REF Refugee | REFUGEE | exact (UNHCR's refugee population includes people in refugee-like situations) | 1,190,683 | yes |
| ROC Refugee-like situation | REFUGEE_LIKE | exact | 0 | no |
| ASY Asylum-seeker | ASYLUM_SEEKER | exact | 1,012,479 | yes |
| OIP Other people in need of international protection | INTERNATIONAL_PROTECTION | exact | 1,976 | yes |
| IDP | IDP | exact | 0 (not in refugees or returnees) | yes |
| IOC IDP-like situation | IDP | parent (UNHCR counts them inside IDPs) | 0 | no |
| OOC Other groups or persons of concern | OTHER_OF_CONCERN | exact | 35,217 | yes |
| HST Host community | HOST_COMMUNITY_FAMILY | close (child of RESIDENT_HOST) | 1,326 | yes |
| RET Returned refugees | REFUGEE_RETURNEE | exact (decided 2026-12-01) | 11,349 | yes |
| RDP Returned IDPs | IDP_RETURNEE | exact | 4,589 | yes |
| STA Stateless | undecided (statelessness is its own list) | undecided | 0 | yes, 2,094 rows, origin code `STA`, skipped by the scraper |
| RST Resettled, NAT Naturalized | none | none (solutions flows, not population groups) | 0 | no |
| RRI | undecided | not defined on UNHCR's pages | 0 | no |
| all | none | none (total) | 0 | n/a |

Notes:
- UNHCR defines refugees as including people in refugee-like situations, and IDPs as including people in IDP-like situations. HDM has `REFUGEE_LIKE` as a separate term and no IDP-like term. UNHCR's statistics team is still working through how refugees and asylum-seekers sit in the list (2026-12-01 notes).
- UNHCR counts people with undetermined nationality as stateless in some countries, and does not report people at risk of statelessness under `STA`.
- UNHCR rounds numbers below 5 to the nearest multiple of 5, so totals are approximations.

## statelessness (proposed) and unit-of-measurement (proposed)

- `STA` would become `STATELESS` in a new `statelessness` column. Other rows get `UNSPECIFIED`, and `NOT_STATELESS` only when the source says so (HDXDSYS-3041, 2026-12-08; pending governance confirmation). The test fills `UNSPECIFIED` on refugees and returnees rows.
- **Bug in current HAPI (HDXPIPE-227):** rows with origin or asylum code `STA` (stateless) or `UKN` (various/unknown) never reach HAPI. HAPI's docs say stateless persons are included (`hdx-hapi/docs/data_usage_guides/affected_people.md` lists `STA` among the refugees population groups), and `STA` is in the scraper's allow-list and the schema enum.
  - UNHCR uses both as non-standard country codes ("STA for Stateless", "UKN for Various/unknown", per its data-content page). Row counts in the source file (all years and types):

    | Code | As origin | As asylum |
    |---|---|---|
    | `STA` | 3,810 (2,094 have `Population Type = STA`; the rest include `REF` 950, `ASY` 659, `OOC` 105) | 2 |
    | `UKN` | 2,651 (mostly `REF`, `ASY`, `OOC`, `HST`) | 11 |

  - `hdx-scraper-refugees-returnees` checks origin and asylum codes against HAPI's countries. Neither code is one (the local `location` table has neither), so the row is marked with an error ("Could not find iso code").
  - hapi-pipelines skips rows with an error (`hapi_subcategory_uploader.py`), and the local `refugees` table has no rows with either code.
  - The scraper's own test fixture (`tests/fixtures/hdx_hapi_returnees_global.csv`) has rows with origin `STA` and the error "Non matching country code(s) STA". `UKN` was found by counting source rows only. The scraper itself was not run.
  - Fixing it means a scraper change to accept both codes, plus a rule for the origin and asylum location columns in HAPI (neither code is an ISO3 country).
  - Proposed handling (HDXPIPE-227, 2026-12-08): `STA` as origin becomes an empty origin with `STATELESS`; `UKN` as origin becomes an empty origin with `UNSPECIFIED`; a real country keeps its code with `UNSPECIFIED`. The 13 rows with `STA` or `UKN` as asylum (all returnees, 614 people) are skipped and logged.
- Only `STA` matters for statelessness. Even once the rows come through, UNHCR's `STA` population type does not say whether the people are displaced, and HDM splits stateless people between `statelessness = STATELESS` and the `STATELESS_NON_DISPLACED` population group. The population group for those rows is undecided: UNHCR is being asked whether `STA` covers only non-displaced stateless people, in which case it maps to `STATELESS_NON_DISPLACED` (HDXDSYS-3041).
- `unit_of_measurement` is added as a nullable column on population, refugees and returnees (and their `_vat` tables). `INDIVIDUALS` is the only sensible value and is not populated yet. Leaving it empty is fine for the test, including for the six subcategories with no matching unit (HDXDSYS-3041).

## Scope across the 13 HAPI subcategories

Working assumptions: the "13 indicators" are the 13 HAPI subcategories, and `statelessness` and `unit_of_measurement` are meant to be real columns. Only the four named vocabularies are considered. The unit column in the table is a proposal from the column names, not checked against the data.

| Subcategory | sex | population-group | statelessness | unit-of-measurement |
|---|---|---|---|---|
| baseline-population | `gender` | no column | no | `INDIVIDUALS` |
| refugees-persons-of-concern | `gender` | `population_group` | yes | `INDIVIDUALS` |
| returnees | `gender` | `population_group` | yes | `INDIVIDUALS` |
| food-security | no column | no column | no | `INDIVIDUALS` (`population_in_phase`); the fraction column is a ratio |
| humanitarian-needs | no column | no column (`population_status` is a different list) | no | `INDIVIDUALS` (`population`) |
| idps | no column | no column | no | `INDIVIDUALS` (`population`) |
| conflict-events | no column | no column | no | no single term (`events` counts events, `fatalities` counts people) |
| food-prices | no column | no column | no | no term (`unit` is free text such as a weight, per price) |
| funding | no column | no column | no | no term (amounts in USD) |
| national-risk | no column | no column | no | no term (scores) |
| operational-presence | no column | no column | no | no measure column |
| poverty-rate | no column | no column | no | no term (ratios and indices) |
| hazards-rainfall | no column | no column | no | no term (millimetres, percentages) |

- Only three subcategories carry `gender` or `population_group`, so sex, population group and statelessness affect those three.
- `unit_of_measurement` is a candidate for the four population-count subcategories (`INDIVIDUALS`) beyond the three tables already changed. Food-security, humanitarian-needs and idps have no column yet.
- Six subcategories measure something the six units can't describe (events, prices, money, scores, ratios, rainfall). It is unclear whether a unit column on those should be null or whether HDM needs more terms.
- Unclear whether `unit_of_measurement` should describe the unit of one value column, because food-security and conflict-events have several value columns per row with different units.

## Location codes (country)

Out of scope for the four vocabularies, recorded because the UNHCR rows need them.

- HDM `country` (proposed) has 249 ISO 3166 codes. It has no term for `UKN` (UNHCR "Various/unknown") or `STA` (UNHCR "Stateless", used as a country of origin).
- Neither is a statelessness value. For example, Germany 2001: `REF`, origin `UKN`, Total 879,000. The code says nothing about statelessness. The row may mix people with known nationalities and some stateless people, or the origin may simply be unrecorded. UNHCR doesn't record statelessness on `REF` rows, so the source can't tell us which. `UNSPECIFIED` (statelessness "not known, not recorded or not given") is a different concept from an unknown country.
- For now both become an empty origin (see HDXPIPE-227). Whether HDM `country` needs a term for various or unknown origin is a separate question for the governance group, since it currently uses only ISO 3166-1 alpha-3 codes.

## Findings from running the test suite in HDM mode

- Gender and population-group enum values change case and spelling, so a fresh database is needed.
- Dropping `all` rows removes a district's only sample row, and the data-availability view then no longer lists it (`test_population_availability`).
- Row count of `all` rows lost: 543,374 gender totals (16%).
- Result with the registry at the pinned commit: 135 passed, 1 skipped, 1 xfailed. The skip is `test_no_new_columns_by_default` (default mode only). The xfail is `test_population_availability`, above.
- `UNSPECIFIED` is a term in the registry's statelessness list (`STATELESS`, `NOT_STATELESS`, `UNSPECIFIED`). Sample rows filled with it load into `refugees`, `returnees` and their `_vat` tables.
- `INDIVIDUALS` is a term in the registry's unit-of-measurement list (the others are `HOUSEHOLDS`, `COMMUNITIES`, `SETTLEMENTS`, `FACILITIES`, `GEOGRAPHICAL_AREAS`).

## Open questions

Assumed for now: the 13 indicators are the 13 HAPI subcategories, and `statelessness` and `unit_of_measurement` are real columns.

### How should totals (`all`) be represented?
- HDM has no total term for sex or population group (`X` and `ALL` were dropped from sex on 2026-11-10; SDMX follow-up pending).
- HAPI `all` rows are publishers' totals: 369,711 / 172,437 / 1,226 rows in population / refugees / returnees.
- Options: drop the rows, set the column to null, or keep a HAPI-only extension.
- Twelve COD-PS resources (dji, eri, kgz, mdg, som) have only `T_*` columns, so dropping `all` removes their only data.

### Which population group does `STA` map to?
- Open with UNHCR: if it only covers stateless people who aren't displaced, it maps to `STATELESS_NON_DISPLACED`.
- HDM splits stateless people between `statelessness = STATELESS` and the `STATELESS_NON_DISPLACED` population group.
- UNHCR's `STA` population type doesn't say whether the people are displaced. HAPI has no group for displaced stateless people.
- Unclear whether `STA` rows map to `STATELESS_NON_DISPLACED`, to a displaced group, or to a null group with `STATELESS` only.

### How should parent and child population-group terms be chosen?
- HDM children sum to their parent, so each HAPI value maps to a parent or a child.
- Examples: `IOC` (IDP-like) maps to the parent `IDP`; `HST` maps to `HOST_COMMUNITY_FAMILY`, a child of `RESIDENT_HOST`.
- A general rule is needed.
- `RET` (returned refugees) maps to `REFUGEE_RETURNEE`. `RETURNEE_ABROAD` is for returnees who were not refugees or whose refugee status is unknown (UNICEF proposed renaming it `RETURNEE_DISPLACED_ABROAD` on 2026-12-01). The UNHCR source doesn't show whether any `RET` rows are people of unknown refugee status.

### What happens to `RRI`?
- Undefined on UNHCR's pages and absent from HDM. Zero rows in HAPI today.

### What fills `statelessness` for non-`STA` rows?
- Proposed: `UNSPECIFIED`, and `NOT_STATELESS` only when the source says so. A known origin doesn't imply non-stateless (Rohingya refugees have Myanmar as origin). Governance group to confirm.
- UNHCR doesn't record statelessness on `REF` rows and IOM doesn't collect it.
- `UKN` (unknown origin) doesn't answer this: it is a gap in the country dimension (see Location codes).

### How should `UKN` and `STA` be handled as country codes?
- HDM `country` has neither, and HAPI skips these rows today (HDXPIPE-227).
- Needs a term in the country vocabulary and a rule for HAPI's origin and asylum location columns.

### Which subcategories get `unit_of_measurement`, and with what value?
- `INDIVIDUALS` fits the population-count subcategories. Six subcategories (events, prices, money, scores, ratios, rainfall) have no matching term.
- Unclear whether the unit is null there or HDM needs more terms, and how it applies where a table has several value columns.

### Process
- Max's UN80 geodata package: not yet found (the `fastgeoapi` link doesn't appear related). The registry is read from a local clone via `HDM_REGISTRY_PATH`.
- Running the pipeline needs edits in `hapi-pipelines`, which has been read-only so far.
- P-codes are set aside.
