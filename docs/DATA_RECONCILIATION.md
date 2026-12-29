# Data reconciliation · before and after · 27 December 2026

Step 0 findings are retained below. [After remediation](#after-remediation--27-december-2026) documents the approved fixes and offline verification.

**Decision requested — retain the existing data.** No measured difference justifies an overwrite. Seven absent metadata or derived fields were found in older local snapshots. Render cannot serve as an independent climate comparator based on the inspected code. The investigation does not establish a root cause for every reported feature failure.

[Source and endpoint inventory](BACKEND_REFERENCE.md) · [Read-only comparison](../scripts/reconcile_data.py) · [Pinned branch](https://github.com/abdulrehman688/agroshift_ai/tree/2295128ccce2ccd021c3fbfc536af77dd1542f87) · [Official POWER daily point](https://power.larc.nasa.gov/docs/services/api/temporal/daily/)

## Summary

| Item | Reference source | Web copy or observation | Status | Recommendation |
|---|---|---|---|---|
| Crops | Android Crop.java and stage calendars | 11 crops, 35 stages, season lists, all catalog traits including water, family, hazards and tolerance | match | Keep |
| Plans | PlanStudio.java + RotationPlan.java | 25 pairs, alfalfa and two named alternatives, 59 steps across 28 templates | match | Keep typical dates and adjusted sow dates distinct |
| Catalog persistence | Same Java records | Django fixture 39 rows, local farms_crop 11 and farms_plantemplate 28 | match | No re-seeding |
| Rule inputs | AlertEngine, DangerAlert, IrrigationAdvisor | All three thresholds.json sections | match | Preserve historical versus forecast distinction |
| Goal, component and penalty weights | FarmGoal and RotationScorer | All six top-level scoring.json fields | match | Retain weights |
| What-If | ClimateScenario.java | Four scenarios 0/0, +2 °C, −30% rain and combined | match | Keep |
| Original strings | Android English and Urdu XML | 77 and 76 seed strings | match | Retain |
| Web UI strings | Separate namespaces and translations | en/ur 562 each, pa/sd/ps/skr/bal 403 each including glossary | unverified | No one-to-one Android source for the web dictionary. Keep native review open |
| Water tiers and constrained search | No equivalent Render API | Rabi 450/500/700 and Kharif 500/650/1200 mm. Farmer cycle cap, eight seasons, one builder per sliding four, mungbean/chickpea/berseem, no adjacent same family | unverified | Approved web rules. Eligibility lists agree with source crop needs. Do not replace with Android templates |
| Coordinates | Android AnalysisRepository rounds both axes to 0.5° | Web requests precise field location | mismatch | Keep precise field coordinates. No observed impact on the five shared daily fields in the sampled years |
| Official POWER 2006–09 | 3 points × 1,461 days × 9 fields | 39,447 distinct date/field/location comparisons, zero differences. Also matched the three-day Faisalabad fixture, 27 cells | match | No change |
| Android-form POWER queries | Same four years at 3 rounded points × 5 fields | 21,915 paired values match exact points. Default returned LST | match | Preserve request identity for reproducibility |
| Extended archive | Saved NASA responses in 27 snapshots | 796,059 raw-to-daily comparisons including missing observations | match | Internal consistency only. No new independent check of 2010–2025 or recent 2026 values |
| Recent gaps | 403 raw −999 across 15 captures with raw windows | Corresponding nulls. 433 daily nulls including 30 additional nulls in legacy snapshot 2 | missing | Do not impute. Show actual last usable day for each field |
| Derived cache | Local periods-1 recomputation | Nine existing feature tables match. Older 5, 6, 7 have no table | missing | Use linked successors 8, 9, 10. Preserve older snapshots |
| Provenance | Expected location and original source windows | Both absent for IDs 1 and 2 | missing | Leave unverified. Never infer by a matching temperature or city name |
| Live deployment | GET /v1/health expects JSON | 502 HTML after retry. GET /v3/api-docs and /swagger-ui/index.html returned 404 JSON | unverified | Check service health and deployed revision before relying on it |
| Render climate data | No weather route, data file or climate DB code in backend | No deployed observations available to compare | unverified | Identify another service or a device export if one exists |
| Neon | Only aggregate usage SQL in ServerQuota.java | No remote connection or inspection | unverified | No access needed for known tables. Separate approval before any remote database command |

## Material differences and consequences

1. **Locations.** Android lat/lon versus web lat/lon are Faisalabad (31.5, 73.0) vs (31.42000, 73.08000), Karachi (25.0, 67.0) vs (24.86070, 67.00110), Multan (30.0, 71.5) vs (30.15750, 71.52490). NASA geometry reports longitude first and reduced precision. A separate local field named Faisalabad is linked to snapshot 19 at (32.56026, 71.51845). Its link matches its saved coordinates but its name is ambiguous. Confirm the intended marker before any edit. The audit uses coordinates, never a city-name join. Nearby or similar names are separate records.
2. **API contract.** Android NasaPowerClient.java requests five variables. Web backend/climate/providers.py adds RH2M, ALLSKY_SFC_SW_DWN, WS2M and PS, explicitly requests LST and retains daily values. Android uses T2M dates and NaN for missing values. Web uses a complete calendar and null. Both treat values ≤−998.5 as absent. All sampled solar metadata was MJ/m²/day. No kWh conversion was applied to captures. Stored web code accepts specified kWh units with factor 3.6. Android saves Room climate_profiles by grid and scenario. Web backend/climate/jobs.py caches NASA snapshots for 30 days with raw windows and links. Repeated captures 5/8, 6/9 and 7/10 have identical daily rows across all 20 years. No deletions.
3. **Scoring deliberately differs.** Android RotationScorer.java considers the final-to-first transition and maps certain missing stress inputs to zero via nanToZero. Web backend/rotation/algorithms/scoring.py uses seven forward adjacencies for eight slots and withholds unsupported water/climate scores. Shared inputs include goal weights 3/5/2, climate mean of water and soil, equipment penalty ceiling 10, water and erosion weights 40/30/30, family weights 65/35. Task 8 comparison.py adds independent evidence requirements. Regional SOC anchors are absent and income requires a compatible saved estimate. Neither missing item is cured by importing NASA temperatures. No scoring changes approved.
4. **Coverage affects downstream availability.** The first recent three-city captures (13,15,17) request through 2026-12-21. Solar ends Dec 16 and T2M Dec 18. In 34 solar ends Dec 19 and T2M Dec 21 against Dec 24 requested. Web knn.py truncates to the last common complete day, then checks the comparable windows. The monthly feature code uses 90% coverage and five contributing years where applicable. The final Nov 2025–Apr 2026 Rabi season crosses the archive boundary. This is expected, not proof of an extraction error. Review dates and coverage before changing confidence logic.
5. **Different feature sources.** The Android 35/40 °C heat thresholds, ≤0 °C frost day, 10-day dry spell and Hargreaves ET₀ convention agree with web features.py. Latitude remains an ET₀ input even if daily temperatures match. Forecast DangerAlert uses 2/0 °C frost, 42/45 °C heat, 30/60 mm rain at ≥50%, and 40/60 km/h wind. Irrigation uses 80% effective rain at ≥60%, three days, 15 mm cap on the useful-rain threshold and soil limits 25/45/50/55/40 mm. Forecast inputs, manual watering, prices, crop photographs and view state have separate dependencies. Historical drought remains historical. No live production inference, alert, irrigation or profit parity claim follows from seed equality.
6. **Language and service scope.** Render chat accepts en/ur/pa/sd/skr, while web chat and the Android Lens prompt include ps and bal too. Render chat consumes caller analysis and returns a single JSON result. The web app uses its own authenticated streaming service. Render chat and Lens would consume quota, so neither POST was invoked. No authentication challenge was observed on GET.

## Method and limits

Use Python with the existing project dependencies, local POSTGRES_USER and POSTGRES_DB environment variables and the local-only PostgreSQL listener. Run from the project root with `python scripts/reconcile_data.py --source <pinned-source-root> --captures <capture-directory>`. The script prints Markdown and performs no external fetch or data mutation. It reads the pinned Java and XML paths, versioned seeds, Django fixture, local catalog tables and climate snapshot/link tables. It recomputes period tables in memory only. This is a consistency test against the current implementation rather than an independent ML validation. No changes to applications, migrations, database rows or seed files. No credential material in captures.

The input sources are pinned to the commit in BACKEND_REFERENCE. The manifest identifies 4718fec3c367f19a9312100ca8b367f326852ad7. The supplied local Android files matched the new branch Git blob IDs for the listed extraction inputs. A separate GitHub tree request for the original commit returned HTTP 403. Historical commit parity is unverified. This does not affect the direct seed comparisons against the accessible branch. The temporary capture restriction from Step 0 was resolved under D50. Use the permanent fixtures in backend/tests/fixtures/reference for --captures.

Numeric comparisons use absolute tolerance 0.000001 and zero relative tolerance. No rounding of daily observations. Geometry tolerance 0.000501° accounts for three-decimal provider display. UTF-8 decoding is strict with optional BOM. JSON duplicate keys fail parsing. Array order, dated daily row order, key coverage, XML order and fixture IDs are checked. SQL rows compare by key, JSON object order has no significance. JSONB cannot recover original lexical order or duplicate keys already discarded before storage. Daily range flags use −100 to 75 °C and min ≤ mean ≤ max, nonnegative rain, solar and wind, humidity 0–100%, root wetness 0–1 and positive pressure. These checks do not validate every physically possible outlier. Current archive values showed no range flags. Fill counts refer to repeated snapshot observations, not unique missing dates. Raw windows are stored JSON, not wire-byte archives.

## Machine results

- en 562 interface entries (separate keys)
- ur 562 interface entries (separate keys)
- pa 403 interface entries (separate keys)
- sd 403 interface entries (separate keys)
- ps 403 interface entries (separate keys)
- skr 403 interface entries (separate keys)
- bal 403 interface entries (separate keys)

Growth stages 35 · template slots 59

### Captured public GET evidence

- Faisalabad 2026-12-27T16:29:46.858797+00:00 200 <https://power.larc.nasa.gov/api/temporal/daily/point?parameters=T2M,T2M_MAX,T2M_MIN,PRECTOTCORR,GWETROOT,RH2M,ALLSKY_SFC_SW_DWN,WS2M,PS&community=AG&latitude=31.42000&longitude=73.08000&start=20060101&end=20091231&format=JSON&time-standard=LST> 189d2ef28d66eb8b08211cd36f59b5b115465446bba4fff41a8f1a4540133720
- health 2026-12-27T16:30:13.323173+00:00 502 <https://agroshift-api.onrender.com/v1/health> 92637118bd93df1b39e25cf81aac6049a0966874b020506e3dce45f8b3d068ad
- Karachi 2026-12-27T16:29:49.208022+00:00 200 <https://power.larc.nasa.gov/api/temporal/daily/point?parameters=T2M,T2M_MAX,T2M_MIN,PRECTOTCORR,GWETROOT,RH2M,ALLSKY_SFC_SW_DWN,WS2M,PS&community=AG&latitude=24.86070&longitude=67.00110&start=20060101&end=20091231&format=JSON&time-standard=LST> fb0a1f02d588cbcb75f932a54adf75de1f5ae6176611c775891844f32862a458
- mobile-Faisalabad 2026-12-27T16:33:54.036513+00:00 200 <https://power.larc.nasa.gov/api/temporal/daily/point?parameters=T2M,T2M_MAX,T2M_MIN,PRECTOTCORR,GWETROOT&community=AG&latitude=31.5&longitude=73.0&start=20060101&end=20091231&format=JSON> b6471065ba13ed88d404e9259d2ab34a6c38a6c61c52de68574c6217b804d501
- mobile-Karachi 2026-12-27T16:33:55.457469+00:00 200 <https://power.larc.nasa.gov/api/temporal/daily/point?parameters=T2M,T2M_MAX,T2M_MIN,PRECTOTCORR,GWETROOT&community=AG&latitude=25.0&longitude=67.0&start=20060101&end=20091231&format=JSON> 5b75458588bf1c04188cd6f27e256e332b9b83cf613da14966afda1d305e4970
- mobile-Multan 2026-12-27T16:33:56.752641+00:00 200 <https://power.larc.nasa.gov/api/temporal/daily/point?parameters=T2M,T2M_MAX,T2M_MIN,PRECTOTCORR,GWETROOT&community=AG&latitude=30.0&longitude=71.5&start=20060101&end=20091231&format=JSON> 8abbdb35613bbf51114820f6b873ce74d1e16a307621263654c6b00d86aeb58d
- Multan 2026-12-27T16:29:51.457418+00:00 200 <https://power.larc.nasa.gov/api/temporal/daily/point?parameters=T2M,T2M_MAX,T2M_MIN,PRECTOTCORR,GWETROOT,RH2M,ALLSKY_SFC_SW_DWN,WS2M,PS&community=AG&latitude=30.15750&longitude=71.52490&start=20060101&end=20091231&format=JSON&time-standard=LST> 74233c89553a7ee1707967911aaa3067a8e909b3b5c282d2255aee4f72559f2b
- openapi 2026-12-27T16:31:37.605673+00:00 404 <https://agroshift-api.onrender.com/v3/api-docs> 46dc9f89386e69b3e6ed92e0b8fbcd0e289965d2d321c06a6e4f1ee2f70f33c6
- swagger 2026-12-27T16:31:37.934456+00:00 404 <https://agroshift-api.onrender.com/swagger-ui/index.html> a5392a4279b7ba834dd8935da979826b6168a3c0fdc2dccf35c8588319e9ac37
- Faisalabad 20060101 [('T2M', 13.73), ('T2M_MAX', 19.91), ('T2M_MIN', 8.99), ('PRECTOTCORR', 1.19), ('GWETROOT', 0.33), ('RH2M', 38.32), ('ALLSKY_SFC_SW_DWN', 1.91), ('WS2M', 2.39), ('PS', 99.53)]
- Karachi 20060101 [('T2M', 19.32), ('T2M_MAX', 22.63), ('T2M_MIN', 14.78), ('PRECTOTCORR', 0.0), ('GWETROOT', 0.47), ('RH2M', 56.69), ('ALLSKY_SFC_SW_DWN', 14.09), ('WS2M', 3.36), ('PS', 100.96)]
- Multan 20060101 [('T2M', 11.49), ('T2M_MAX', 16.09), ('T2M_MIN', 6.88), ('PRECTOTCORR', 0.37), ('GWETROOT', 0.4), ('RH2M', 54.57), ('ALLSKY_SFC_SW_DWN', 4.94), ('WS2M', 3.59), ('PS', 100.3)]

### Repeated local captures and last usable days

- 5 8 equal daily rows True
- 6 9 equal daily rows True
- 7 10 equal daily rows True
- 2 last solar 2026-12-14 last T2M 2026-12-17 requested end 2026-12-20
- 13 last solar 2026-12-16 last T2M 2026-12-18 requested end 2026-12-21
- 15 last solar 2026-12-16 last T2M 2026-12-18 requested end 2026-12-21
- 17 last solar 2026-12-16 last T2M 2026-12-18 requested end 2026-12-21
- 21 last solar 2026-12-16 last T2M 2026-12-18 requested end 2026-12-21
- 22 last solar 2026-12-16 last T2M 2026-12-18 requested end 2026-12-21
- 23 last solar 2026-12-19 last T2M 2026-12-21 requested end 2026-12-23
- 26 last solar 2026-12-19 last T2M 2026-12-21 requested end 2026-12-23
- 30 last solar 2026-12-19 last T2M 2026-12-21 requested end 2026-12-23
- 33 last solar 2026-12-19 last T2M 2026-12-21 requested end 2026-12-23
- 34 last solar 2026-12-19 last T2M 2026-12-21 requested end 2026-12-24
- 35 last solar 2026-12-19 last T2M 2026-12-21 requested end 2026-12-24
- 36 last solar 2026-12-19 last T2M 2026-12-21 requested end 2026-12-24
- 39 last solar 2026-12-19 last T2M 2026-12-21 requested end 2026-12-24
- 40 last solar 2026-12-19 last T2M 2026-12-21 requested end 2026-12-24
- 41 last solar 2026-12-19 last T2M 2026-12-21 requested end 2026-12-24

### Snapshot results

Snapshot | Period | Days | Raw windows | Fresh cells | Differences | Range flags
---|---|---:|---:|---:|---:|---:
1 | 2006-01-01 – 2025-12-31 | 7305 | 0 | 0 | 2 | 0
2 | 2026-11-01 – 2026-12-20 | 50 | 0 | 0 | 2 | 0
5 | 2006-01-01 – 2025-12-31 | 7305 | 5 | 13149 | 1 | 0
6 | 2006-01-01 – 2025-12-31 | 7305 | 5 | 13149 | 1 | 0
7 | 2006-01-01 – 2025-12-31 | 7305 | 5 | 13149 | 1 | 0
8 | 2006-01-01 – 2025-12-31 | 7305 | 5 | 13149 | 0 | 0
9 | 2006-01-01 – 2025-12-31 | 7305 | 5 | 13149 | 0 | 0
10 | 2006-01-01 – 2025-12-31 | 7305 | 5 | 13149 | 0 | 0
12 | 2006-01-01 – 2025-12-31 | 7305 | 5 | 0 | 0 | 0
13 | 2026-11-01 – 2026-12-21 | 51 | 1 | 0 | 0 | 0
15 | 2026-11-01 – 2026-12-21 | 51 | 1 | 0 | 0 | 0
17 | 2026-11-01 – 2026-12-21 | 51 | 1 | 0 | 0 | 0
19 | 2006-01-01 – 2025-12-31 | 7305 | 5 | 0 | 0 | 0
21 | 2026-11-01 – 2026-12-21 | 51 | 1 | 0 | 0 | 0
22 | 2026-11-01 – 2026-12-21 | 51 | 1 | 0 | 0 | 0
23 | 2026-11-01 – 2026-12-23 | 53 | 1 | 0 | 0 | 0
24 | 2006-01-01 – 2025-12-31 | 7305 | 5 | 0 | 0 | 0
26 | 2026-11-01 – 2026-12-23 | 53 | 1 | 0 | 0 | 0
28 | 2006-01-01 – 2025-12-31 | 7305 | 5 | 0 | 0 | 0
30 | 2026-11-01 – 2026-12-23 | 53 | 1 | 0 | 0 | 0
31 | 2006-01-01 – 2025-12-31 | 7305 | 5 | 0 | 0 | 0
33 | 2026-11-01 – 2026-12-23 | 53 | 1 | 0 | 0 | 0
34 | 2026-11-01 – 2026-12-24 | 54 | 1 | 0 | 0 | 0
35 | 2026-11-01 – 2026-12-24 | 54 | 1 | 0 | 0 | 0
36 | 2026-11-01 – 2026-12-24 | 54 | 1 | 0 | 0 | 0
37 | 2006-01-01 – 2025-12-31 | 7305 | 5 | 0 | 0 | 0
39 | 2026-11-01 – 2026-12-24 | 54 | 1 | 0 | 0 | 0
40 | 2026-11-01 – 2026-12-24 | 54 | 1 | 0 | 0 | 0
41 | 2026-11-01 – 2026-12-24 | 54 | 1 | 0 | 0 | 0

Rows include repeated snapshots. Raw absent, fill and null counts exclude legacy rows lacking raw evidence.

Provider | Field | Unit | Total days | Legacy | Raw absent | Raw −999 | Raw null | Daily null
---|---|---|---:|---:|---:|---:|---:|---:
nasa_power | T2M | C | 94965 | 7305 | 0 | 0 | 0 | 0
nasa_power | T2M_MAX | C | 94965 | 7305 | 0 | 0 | 0 | 0
nasa_power | T2M_MIN | C | 94965 | 7305 | 0 | 0 | 0 | 0
nasa_power | PRECTOTCORR | mm/day | 94965 | 7305 | 0 | 0 | 0 | 0
nasa_power | GWETROOT | 1 | 94965 | 7305 | 0 | 0 | 0 | 0
nasa_power | RH2M | % | 94965 | 7305 | 0 | 0 | 0 | 0
nasa_power | ALLSKY_SFC_SW_DWN | MJ/m^2/day | 94965 | 7305 | 0 | 0 | 0 | 0
nasa_power | WS2M | m/s | 94965 | 7305 | 0 | 0 | 0 | 0
nasa_power | PS | kPa | 94965 | 7305 | 0 | 0 | 0 | 0
nasa_recent | T2M | C | 841 | 50 | 0 | 41 | 0 | 44
nasa_recent | T2M_MAX | C | 841 | 50 | 0 | 41 | 0 | 44
nasa_recent | T2M_MIN | C | 841 | 50 | 0 | 41 | 0 | 44
nasa_recent | PRECTOTCORR | mm/day | 841 | 50 | 0 | 41 | 0 | 44
nasa_recent | GWETROOT | 1 | 841 | 50 | 0 | 41 | 0 | 44
nasa_recent | RH2M | % | 841 | 50 | 0 | 41 | 0 | 44
nasa_recent | ALLSKY_SFC_SW_DWN | MJ/m^2/day | 841 | 50 | 0 | 75 | 0 | 81
nasa_recent | WS2M | m/s | 841 | 50 | 0 | 41 | 0 | 44
nasa_recent | PS | kPa | 841 | 50 | 0 | 41 | 0 | 44

### Local link consistency

- 8 linked
- 8 linked
- 9 linked
- 10 linked
- 19 linked
- 24 linked
- 31 linked
- 37 linked

### Direct comparisons

Reference → local | Reference count | Local count | Differences
---|---:|---:|---:
Crop.java → crops.json | 11 | 11 | 0
PlanStudio + RotationPlan → templates.json | 28 | 28 | 0
values/strings.xml → en.json | 77 | 77 | 0
values-ur/strings.xml → ur.json | 76 | 76 | 0
AlertEngine + DangerAlert + IrrigationAdvisor → thresholds.json | 3 | 3 | 0
ClimateScenario → scenarios.json | 4 | 4 | 0
FarmGoal + RotationScorer → scoring.json | 6 | 6 | 0
Java → agroshift_catalog_v1.json | 39 | 39 | 0
Java → farms_crop | 11 | 11 | 0
Java → farms_plantemplate | 28 | 28 | 0
mobile-Faisalabad POWER → exact point | 5 | 5 | 0
mobile-Karachi POWER → exact point | 5 | 5 | 0
mobile-Multan POWER → exact point | 5 | 5 | 0
NASA Faisalabad → fixture T2M | 3 | 3 | 0
NASA Faisalabad → fixture T2M_MAX | 3 | 3 | 0
NASA Faisalabad → fixture T2M_MIN | 3 | 3 | 0
NASA Faisalabad → fixture PRECTOTCORR | 3 | 3 | 0
NASA Faisalabad → fixture GWETROOT | 3 | 3 | 0
NASA Faisalabad → fixture RH2M | 3 | 3 | 0
NASA Faisalabad → fixture ALLSKY_SFC_SW_DWN | 3 | 3 | 0
NASA Faisalabad → fixture WS2M | 3 | 3 | 0
NASA Faisalabad → fixture PS | 3 | 3 | 0
climate_snapshot 8 recomputed periods → feature_table | 5 | 5 | 0
climate_snapshot 9 recomputed periods → feature_table | 5 | 5 | 0
climate_snapshot 10 recomputed periods → feature_table | 5 | 5 | 0
climate_snapshot 12 recomputed periods → feature_table | 5 | 5 | 0
climate_snapshot 19 recomputed periods → feature_table | 5 | 5 | 0
climate_snapshot 24 recomputed periods → feature_table | 5 | 5 | 0
climate_snapshot 28 recomputed periods → feature_table | 5 | 5 | 0
climate_snapshot 31 recomputed periods → feature_table | 5 | 5 | 0
climate_snapshot 37 recomputed periods → feature_table | 5 | 5 | 0

### Field differences 7 

- climate_snapshot 1 location reference 'coordinates required for provenance' local `<absent>`
- climate_snapshot 1 raw_windows reference 'provider evidence required for verification' local `<absent>`
- climate_snapshot 2 location reference 'coordinates required for provenance' local `<absent>`
- climate_snapshot 2 raw_windows reference 'provider evidence required for verification' local `<absent>`
- climate_snapshot 5 feature_table reference 'expected' local `<absent>`
- climate_snapshot 6 feature_table reference 'expected' local `<absent>`
- climate_snapshot 7 feature_table reference 'expected' local `<absent>`

No field-level numeric, text, unit or date mismatches were detected in the directly comparable rows. The seven entries above identify missing verification or cache fields against the current web format. The legacy records have no asserted remote value.

## After remediation · 27 December 2026

**No agricultural import was necessary.** D50 authorized preserving the nine GET captures in [backend/tests/fixtures/reference](../backend/tests/fixtures/reference/). Each .raw body has a JSON sidecar. The six successful NASA captures and three Render failure responses retain their Step 0 status, URL, UTC receipt time and SHA-256. No remote credentials, edits to field markers, regeneration of observed values, production database writes or Neon connection.

| Dataset | Before | After | Outcome |
|---|---:|---:|---|
| Permanent public captures | 0 | 9 pairs | 18 files, 1,240,447 bytes. Hash, timestamp, URL and status verified |
| Catalog and plans | 11 + 28 | 11 + 28 | Same values and order in the seed and fixture checks |
| History daily rows across 13 snapshots | 94,965 | 94,965 | Same counts, coverage and values against available raw evidence |
| Recent daily rows across 16 snapshots | 841 | 841 | 403 recorded raw fill values, 433 daily nulls including the legacy gaps |
| Cached historical period tables | 9 | 9 | Nine matched. Recovery computes absent tables on read without rewriting legacy rows |
| Missing legacy fields | 7 | 7 | No invented provenance for 1/2 or backfill of 5/6/7 |
| Direct POWER comparisons | 39,447 + 21,915 | 39,447 + 21,915 | Zero numeric differences on the same 2006–09 captures |
| Translation rows per interface | 562 / 403 | 565 / 406 | Three added labels per locale. Original Android seeds remain unchanged |

The comparator ran again with the permanent fixtures. Only seven UI dictionary count lines differed from the before output. All per-parameter counts above apply to both runs. Original data retention means earlier gaps are still visible in the database audit. A successful read fallback does not prove missing provider metadata.

### Offline three-city replay

[Regression suite](../backend/tests/test_nasa_reference.py) uses local read-only evidence and separate Django test transactions. Replay date 22 December 2026, requested analog cutoff 21 December, last common complete observation 16 December. Pinned history spans 2006–2025. All three have 20 complete calendar years, 19 complete Rabi seasons, 11 crop exposure calendars, five KNN neighbors, three K-Means groups, completed BFS, both heaps and genetic curves. Historical risk counts are per crop stage across all three variants and include repeated events. All returned decision paths.

| City | History / recent / forecast IDs | Usable KNN days | Dry / normal / wet years | Current / Water-saving / Soil-building scores | Historical risk paths | What-If score changes |
|---|---|---|---|---|---:|---|
| Faisalabad | 8 / 13 / 14 | 46/51 | 10 / 9 / 1 | 60.04 / 67.38 / 66.79 | 63 | −1.17 / −0.73 / −0.49 |
| Karachi | 9 / 15 / 16 | 45/51 | 6 / 10 / 4 | 60.86 / 67.25 / 66.21 | 12 | −1.34 / −0.78 / −0.49 |
| Multan | 10 / 17 / 18 | 46/51 | 14 / 5 / 1 | 57.78 / 65.90 / 65.55 | 76 | −0.72 / −0.43 / −0.29 |

These are original search scores. A scored Current sequence may still violate constraints. Test settings were canal water, cotton/wheat, previous mustard, high seasonal tiers, 4,800 mm cycle cap and water priority. The What-If run preserved the sequences and applied +2 °C and −30% rainfall across 12 months. The separate comparison returned a winner only after the test explicitly set the unavailable soil and income weights to zero. Missing soil-carbon anchors remain unresolved.

| City | Open-Meteo depletion (mm) | Wheat test net PKR, pessimistic / expected / optimistic |
|---|---:|---|
| Faisalabad | 6.69 | 22,831.23 / 22,831.23 / 24,569.55 |
| Karachi | 13.62 | 23,854.14 / 23,899.77 / 24,178.14 |
| Multan | 7.98 | 22,942.80 / 23,290.71 / 24,843.65 |

Irrigation used the stored forecast with a test watering date five days earlier and the default soil setting. All three returned not_needed. Three-day forecast checks produced no warnings. These are replay outcomes only. NASA provides historical irrigation context. Manual economics for the test were one acre, 1,200 kg/acre, PKR 70/kg, PKR 60,000/acre cost and sensitivity 0.5. Nothing was saved as a farmer estimate. The repeated Faisalabad endpoint is a genuine tie.

### Regression procedure

Set the existing local database environment in the development runtime. From backend run `python -m pytest -q` for portable tests. With `AGROSHIFT_REPLAY_LOCAL=1` the same suite includes three additional tests against the listed local snapshot IDs using loopback read-only SQL. Only disposable test copies receive simulated missing tables and mismatched coordinates. The checks exercise API responses, field reports and existing-run coverage without persisting a new ranking. From frontend run `node --test tests/*.test.mjs` and `npm run build`. The [rendered badge test](../frontend/tests/nasa-coverage.test.mjs) covers all seven locales. This was an offline replay, not an end-to-end check of live upstream availability.
