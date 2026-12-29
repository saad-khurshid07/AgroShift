# Step 1 verification · 22 December 2026 PKT

The final run used the public city points below and cached, real NASA POWER responses fetched in this session. The AG daily point query used local solar time, JSON and five sequential four-year windows per city. First-day fixture bytes are in [the three-day response](../backend/tests/fixtures/power_faisalabad_20060101_03.json). Full archives remain in local PostgreSQL. No API credentials are needed for POWER.

| Public point | Mean temperature °C | POWER annual rain mm | PMD normal mm | Current / Water-saving / Soil-building scores |
|---|---:|---:|---:|---|
| Faisalabad 31.42000, 73.08000 | 26.04 | 505.2 | [381.2](https://worldweather.wmo.int/en/city.html?cityId=898) | 60.04 / 67.38 / 66.79 |
| Karachi 24.86070, 67.00110 | 26.18 | 283.0 | [176.0](https://worldweather.wmo.int/en/city.html?cityId=892) | 60.86 / 67.25 / 66.21 |
| Multan 30.15750, 71.52490 | 27.57 | 249.7 | [211.0](https://worldweather.wmo.int/en/city.html?cityId=899) | 57.78 / 65.90 / 65.55 |

Station values sum the 12 monthly means in the WMO World Weather Information Service tables supplied by the Pakistan Meteorological Department, 1981–2010. POWER covers 2006–2025 at grid scale. Dates, station footprint and methodology differ. Karachi has the largest relative discrepancy (+60.8%). A complete series measures coverage only. No bias correction or station equivalence is assumed. Check a co-period local gauge series before making accuracy claims. The lowest measured daily minimum in these downloads was −1.68°C, the largest daily maximum 51.44°C. No temperature-order violation or negative rain occurred.

## What was tested

- [Verification script](../scripts/verify_nasa.py) uses local Django REST Framework requests authenticated as the existing disposable provider-smoke@example.invalid user. It is restricted to DEBUG and a loopback PostgreSQL host. It creates/reuses the NASA verification farm and three public test fields, requests climate and forecast jobs, saves a Water-saving option, writes a demonstration watering event three days before the test and runs the scenarios. Run only on the development database. Authentication itself is exercised by the Chrome test.
- Demo assumptions are canal access, cotton/wheat starting in Kharif, previous mustard, water priority, eight high tiers, 4,800 mm cycle limit and unknown soil. These are explicit test inputs. No farmer observations, simulated provider data or personalized irrigation advice are implied.
- Each 20-year series has 240 monthly rows, 20 complete Kharif and 19 complete Rabi windows. All calendar years have zero missing days in each of nine fields. Current-season comparability stops on 16 December 2026. The date is separate from archive coverage. Each city has five KNN results, three labeled clusters, 3,081 feasible rotations, nonempty ranked lists and GA convergence traces. Small wet clusters in Faisalabad and Multan warrant caution. Historical tree paths were present for all flagged risks.
- The script checks field/snapshot identity, coverage counts against daily rows, monthly profile parity, all 11 crop calendars, wheat-sensitive stage evidence, saved plan order, PDF response, dashboard baseline, fixed What-If crop order, 12 rainfall ratios and changed ET. Open-Meteo gave seven days and complete three-day evaluations with no triggered alerts during this run. Do not infer that positive forecast alerts were observed. Boundary fixtures test triggered alerts.
- The local chat evidence builder returned matching rain, rotation, score, demand, contributions and forecast-clearance facts for all three fields. Gemini was not called. No verified soil sample exists for these verification fields. SoilGrids is independent of NASA. A previous combined job finished partial.
- Chrome exercised actual login, farm and field switching, forecast, three-plan comparison, restored inputs, all five algorithm disclosures, 20 heatmap rows, December wheat stage exposure, irrigation reference, alert state, Studio → What-If and archived → new location. One forced worker exit was recovered by the supervisor. Automated DB reconnect tests simulate connection loss and separately reclaim expired leases for both queues.
- Passed 37 pytest cases, Django checks, migration drift check, strict OpenAPI validation and Vite production build. No new production release or live farm trial.

## Repeat locally

Follow [setup](PLAN.md) and use one worker process. Run python scripts/supervise_worker.py from the repository root in a separate shell instead of run_data_worker when local supervision is wanted. The same backend environment is required. Do not run both commands. Then execute python scripts/verify_nasa.py. For the browser check use the Chrome and QA settings in [VERIFICATION.md](VERIFICATION.md), set ARCHIVE_RUN to an existing archived run UUID for the original demo field if available, and run node frontend/tests/power.cjs within the ten-minute forecast TTL. Sign in and choose NASA verification in the farm menu to inspect the saved results. The UUIDs below identify this database only. Refresh forecasts independently when expired.

## Captured output from the supervised run

```text
Faisalabad 2006-01-01 2025-12-31 7305 complete {'PS': 0, 'T2M': 0, 'RH2M': 0, 'WS2M': 0, 'T2M_MAX': 0, 'T2M_MIN': 0, 'GWETROOT': 0, 'PRECTOTCORR': 0, 'ALLSKY_SFC_SW_DWN': 0}
mean 26.04 C, range -1.68 to 51.14 C, rain 505.2 mm/yr vs station 381.2 (+32.5%)
last annual {'end': '2025-12-31', 'start': '2025-01-01', 'et0_mm': 1751.066, 'status': 'complete', 'rain_mm': 708.93, 'heat_days': 157, 'frost_days': 0, 'radiation_mj_m2': 6068.48, 'wheat_gdd_base0': 9638.6, 'heavy_days_above_p95': 6, 'longest_observed_dry_days': 86}
KNN through 2026-12-16 None [2024, 2011, 2018, 2015, 2007]
dry/normal/wet [10, 9, 1] valid 3081 scores [60.04, 67.38, 66.79] risk paths 63
What-If deltas [-1.17, -0.73, -0.49]
forecast 7 alerts ready 0 irrigation not_needed 3.36
PASS rotation-runs/fb0136d8-d3d1-4f1e-8600-a5ebca42ca0a
Karachi 2006-01-01 2025-12-31 7305 complete {'PS': 0, 'T2M': 0, 'RH2M': 0, 'WS2M': 0, 'T2M_MAX': 0, 'T2M_MIN': 0, 'GWETROOT': 0, 'PRECTOTCORR': 0, 'ALLSKY_SFC_SW_DWN': 0}
mean 26.18 C, range 6.75 to 40.7 C, rain 283.0 mm/yr vs station 176.0 (+60.8%)
last annual {'end': '2025-12-31', 'start': '2025-01-01', 'et0_mm': 1384.205, 'status': 'complete', 'rain_mm': 365.84, 'heat_days': 36, 'frost_days': 0, 'radiation_mj_m2': 7035.92, 'wheat_gdd_base0': 9825.69, 'heavy_days_above_p95': 3, 'longest_observed_dry_days': 137}
KNN through 2026-12-16 None [2011, 2018, 2023, 2014, 2024]
dry/normal/wet [6, 10, 4] valid 3081 scores [60.86, 67.25, 66.21] risk paths 12
What-If deltas [-1.34, -0.78, -0.49]
forecast 7 alerts ready 0 irrigation not_needed 6.74
PASS rotation-runs/d5e8ac58-8f83-4da4-b9a7-c77a6a920339
Multan 2006-01-01 2025-12-31 7305 complete {'PS': 0, 'T2M': 0, 'RH2M': 0, 'WS2M': 0, 'T2M_MAX': 0, 'T2M_MIN': 0, 'GWETROOT': 0, 'PRECTOTCORR': 0, 'ALLSKY_SFC_SW_DWN': 0}
mean 27.57 C, range 0.25 to 51.44 C, rain 249.7 mm/yr vs station 211.0 (+18.4%)
last annual {'end': '2025-12-31', 'start': '2025-01-01', 'et0_mm': 1921.472, 'status': 'complete', 'rain_mm': 273.02, 'heat_days': 203, 'frost_days': 0, 'radiation_mj_m2': 6507.31, 'wheat_gdd_base0': 10383.26, 'heavy_days_above_p95': 2, 'longest_observed_dry_days': 85}
KNN through 2026-12-16 None [2024, 2011, 2023, 2022, 2016]
dry/normal/wet [14, 5, 1] valid 3081 scores [57.78, 65.9, 65.55] risk paths 76
What-If deltas [-0.72, -0.43, -0.29]
forecast 7 alerts ready 0 irrigation not_needed 4.1899999999999995
PASS rotation-runs/5642ff28-3a8c-4159-9fe6-cb6023d5a837
```
