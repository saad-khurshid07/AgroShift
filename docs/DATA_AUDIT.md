# AgroShift data audit · 22 December 2026 PKT

Step 0 is read-only. No queue restart, field edits, migrations, new fixtures or provider credentials. Tests below describe observed state rather than a successful new end-to-end run.

## Why the planner contradicts itself

The live demo planner showed “Historical climate is required” above an existing three-way comparison whose NASA disclosure said “Complete coverage”. Both statements refer to different locations. The demo field with ID prefix c8d8c5 has moved since its archive and run were created. Verified by comparing field_location with the stored run inputs, the original public point and the two DatasetLink keys. The current coordinates are omitted for privacy.

| Evidence at inspection | Effect and proposed correction |
|---|---|
| backend/climate/jobs.py uses the exact decimal latitude and longitude strings plus provider, version and historical end year. Both demo links match the old Faisalabad point, neither matches the current point. A second field has a matching NASA link. | backend/climate/views.py FieldData correctly omits mismatches, and rotation/views.py linked_snapshot rejects them. New runs require history (409). Keep this protection. Report location_changed explicitly, preserve historical runs and offer a refresh for the new location. Never silently move the field back. |
| backend/coreui/views.py DashboardView selects the latest completed baseline by field ID. screens/Planner.jsx checks field ID but not coordinates, period or snapshot. WhatIf.jsx also checks field ID. | The old comparison survives an edit. Show pinned location, dates and run ID. Default only to a matching baseline. Mark older links as archived in Studio, What-If, reports and Planner. Restore the form from the selected run or mark edits as a draft. |
| The local run_data_worker.err ends in django.db.utils.OperationalError, connection timeout expired. The launched worker PID was gone. PostgreSQL, Django and Vite responded. Three climate jobs were queued across two fields, two with NASA and soil and one forecast. The demo historical job targets the old point. The current forecast request had zero attempts. | The first exception is observed. The underlying reason for the DB timeout is unknown. The worker polls both queues, so new comparisons and What-If can stall even with cached history. Add recoverable DB reconnect/backoff, supervision, lease recovery tests, heartbeat and bounded waiting diagnostics. Supersede obsolete requests before fetching. A restart alone cannot fetch history for a location without a current request. |
| The old Open-Meteo link expired 20 December at 21:30 UTC. No SoilGrids link on the demo. Dashboard showed a forecast refresh prompt. | Forecast alerts and irrigation cannot be inferred from archive completeness. Show independent states, dates, last error and retry actions per provider. No fresh soil or forecast retrieval was performed. |
| Dashboard.jsx queues NASA and soil together. A successful provider may be linked while another retries. The UI reloads sources at terminal job status and tracks the submitted job in local state. Planner.jsx has no direct refresh action. | Surface partial success immediately, resume jobs after navigation, explain queued versus stale versus wrong point. Do not wait for soil to expose climate. Show missing data and model eligibility separately. |

## POWER probe and storage

[Daily point service](https://power.larc.nasa.gov/docs/services/api/temporal/daily/) · [Parameter viewer](https://power.larc.nasa.gov/parameters/). A real public demo request returned HTTP 200. This is a short parity check, not a new 20-year pull.

```text
https://power.larc.nasa.gov/api/temporal/daily/point?parameters=T2M%2CT2M_MAX%2CT2M_MIN%2CPRECTOTCORR%2CGWETROOT%2CRH2M%2CALLSKY_SFC_SW_DWN%2CWS2M%2CPS&community=AG&latitude=31.42&longitude=73.08&start=20060101&end=20060103&format=JSON&time-standard=LST
```

Observed response excerpts, with other keys omitted

```json
{"type":"Feature","geometry":{"type":"Point","coordinates":[73.08,31.42,182.92]},"properties":{"parameter":{"T2M":{"20060101":13.73,"20060102":11.0,"20060103":9.23},"T2M_MAX":{"20060101":19.91,"20060102":18.16,"20060103":17.37},"T2M_MIN":{"20060101":8.99,"20060102":6.78,"20060103":3.21}}},"header":{"fill_value":-999.0}}
```

Reported units were C for T2M, T2M_MAX and T2M_MIN, mm/day for PRECTOTCORR, 1 for GWETROOT, % for RH2M, MJ/m^2/day for ALLSKY_SFC_SW_DWN, m/s for WS2M and kPa for PS. First-day temperatures match the local normalized archive. No incorrect units or unhandled −999 observed in this probe. These observations do not validate every possible unit spelling or parameter availability. Check the official catalog for native resolution, topsoil and ET candidates before changing field definitions.

backend/climate/providers.py nasa_history uses five four-year windows (2006–09 through 2022–25 for this audit), AG, LST, JSON. nasa_windows reads date-keyed columns and metadata, handles the declared sentinel, rejects values ≤ −998.5, invalid numbers and inverted temperature triples, and enumerates missing dates. kWh/m²/day converts by 3.6, MJ stays unchanged. Missing unit metadata skips a column. Unexpected units can turn a whole series into nulls without a specific diagnostic. Archive confidence uses aggregate fractions. The normalized demo archive contains 7,305 days, 2006-01-01 to 2025-12-31, all nine fractions 1.0. First-day rainfall 1.19 mm and solar 1.91 MJ/m²/day. It was fetched 20 December 2026 and expires 19 January 2027 UTC. This cache is populated. A ready snapshot does not prove every downstream window is usable.

Snapshots store normalized daily data, aggregate coverage and source units in PostgreSQL. TTL is 30 days for history and soil and 10 minutes for forecast. Requests have timeouts and jobs allow three attempts. No raw response archive, persistent canonical per-year feature table, full year-by-variable gap report or proven common 0.5° grid. Keep field identity precise. Verify provider-specific cell equivalence before sharing caches. Never round soil or forecast locations using a POWER grid.

## Feature lineage

Paths below are relative to backend. The saved baseline and scenario are previous successful runs. A fresh calculation at the moved field is unverified.

| Feature | Reads from | Audit finding |
|---|---|---|
| Rotation ranking | rotation/jobs.py → pinned Snapshot.payload.daily → algorithms/features.py → engine.baseline → scoring, search and genetic modules | Saved run with 4,800 mm cap has 3,081 feasible sequences. Water limits and family rules prune independently of climate. Scores use monthly profile and crop traits. |
| KNN | rotation/jobs.current_frame, archive plus recent snapshot, aligned season windows in features.py and knn.py | Stored baseline ready. Yesterday is the default cutoff. Recent provider lag can exclude features independently of complete calendar years. Expose actual common dates. |
| K-Means | clustering.py annual vectors over aligned days | Existing three rainfall groups and diagnostics. Show excluded years and centroid ambiguity. Annual groups are not crop yields. |
| Historical tree and heatmap | alert_tree.py history_alerts with stage and monthly profile, ClimateReport.jsx historical_months | Historical exposure only. 90% monthly coverage gate, heat >35 or >40°C, frost ≤0°C, extreme rain above reference 95th percentile. Dry flag marks months touched by ≥10 consecutive days below 1 mm. Not a longest-spell measure. |
| Forecast and three-day tree | coreui DashboardView and rotation/views.forecast_response → fresh Open-Meteo days | Separate 7-day forecast and 3-day warnings. No forecast drought. Current demo unavailable. |
| Irrigation | coreui/views.py IrrigationView and coreui/water.py, Open-Meteo ET/rain, saved water settings and watering date | Operational estimate depends on current weather. Add clearly separated NASA seasonal context only. |
| What-If | rotation/engine.what_if, original archive and baseline sequences | Saved +2°C and −30% rainfall scenario ready. Recheck shifted ET, month-level deltas and immutable inputs in Step 1. |
| Guide and timeline | screens/Guide.jsx /crops, calendar and plan steps | No location-specific climate suitability join in the Guide. Show catalog versus measured stress separately. |
| Studio | screens/Studio.jsx templates and saved run IDs → What-If | Stress link reuses run evidence. A template alone is not a field calculation. Require explicit evaluation before displaying suitability. |
| Chat | chat/service.py linked evidence, latest baseline for matching archive, forecast and soil | Provider selects known facts. Early chemical/injection checks exist. No complete farming-only preclassification or dedicated localized off-topic redirect. |

## Android reference and limits

Read-only source root is the supplied agroshift_ai-main folder. README.md, docs/PROJECT_CONTEXT.md and docs/How Data Works.md distinguish historical climate, operational weather and watering. Under core-data/src/main/java/com/agroshift/core/data, NasaPowerClient.java requests T2M, T2M_MAX, T2M_MIN, PRECTOTCORR and GWETROOT. The web adds ML inputs. Under core-domain/src/main/java/com/agroshift/core/domain, engine/Crop.java contains traits and water demand, engine/RotationScorer.java uses ET/deficit and a heat tolerance cutoff of 4, and water/IrrigationAdvisor.java uses 0.8 effective rain. Do not port missing-to-zero behavior. feature-market/.../MarketFragment.java links to AMIS and totals recorded sales. No defensible crop yield per acre located in the inspected catalog. Income scores are not yield data.

See PLAN.md for acceptance gates. The raw JSON fixture, three-city verification script, parameter-by-parameter catalog reconciliation and end-to-end rerun belong to Step 1 after approval.

## Resolution · 22 December 2026

This is the original pre-fix audit. See [Step 1 verification](STEP1_VERIFICATION.md), CONTEXT D27–29 and PLAN Step 1 for the implemented behavior, preserved archive and live results.
