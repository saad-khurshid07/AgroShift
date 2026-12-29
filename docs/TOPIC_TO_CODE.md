# SE-314L topic-to-code map

AgroShift · Final SE-314L implementation and demonstration guide. Run the PostgreSQL-backed tests from backend with `python -m pytest`. Start the data worker with `python manage.py run_data_worker`.

| Course topic | Implementation | API evidence | Verification |
|---|---|---|---|
| K-nearest neighbors | [knn.py](../backend/rotation/algorithms/knn.py) · [features.py](../backend/rotation/algorithms/features.py) | `results.trace.knn` carries observed-through date, coverage, scaler statistics, historical analogs, standardized Euclidean distances and observed weather counts. | [Algorithm tests](../backend/tests/test_ai_algorithms.py) manually calculate distances, check missing humidity and verify matching cross-year Rabi windows. |
| K-Means | [clustering.py](../backend/rotation/algorithms/clustering.py) | `results.trace.kmeans` carries named groups, unscaled centroids and k=2–5 silhouette, inertia, group sizes and stability when supportable. | [Algorithm tests](../backend/tests/test_ai_algorithms.py) check deterministic group membership and equal-rainfall ambiguity. |
| Decision tree | [alert_tree.py](../backend/rotation/algorithms/alert_tree.py) | Historical risks appear per variant. Forecast paths appear in `GET /api/v1/fields/{id}/alerts`. The tree viewer reads `GET /api/v1/alert-trees/android-alert-rules-v1`. | [Algorithm tests](../backend/tests/test_ai_algorithms.py) cover exact cutoffs, overlapping hazards, missing inputs and historical-only drought. Every fitted tree checks all finite training partitions against the rule function. |
| Breadth-first search | [search.py](../backend/rotation/algorithms/search.py) | `results.trace.bfs` shows visited and expanded nodes, valid leaves, prune reasons, eight water tiers and the whole-cycle cap. | [Algorithm tests](../backend/tests/test_ai_algorithms.py) compare BFS to a small independent Cartesian oracle and cover rolling soil-builder and inclusive cap boundaries. |
| Priority queue | [search.py](../backend/rotation/algorithms/search.py) · [scoring.py](../backend/rotation/algorithms/scoring.py) | `results.trace.heap` shows objective, top results and stable ties. Variant scores include weights, contributions and water demand. | [Algorithm tests](../backend/tests/test_ai_algorithms.py) compare heap order to an independent sorted reference and gate overall scores on weather evidence. |
| Genetic algorithm | [genetic.py](../backend/rotation/algorithms/genetic.py) | `results.trace.genetic` shows seeded genotype search, elite and mutation settings, rejected offspring, 51 convergence points for a full run and the gap to the exhaustive optimum. | [Algorithm tests](../backend/tests/test_ai_algorithms.py) verify deterministic outputs, elite monotonicity, operator activity and candidate feasibility. |

[Integration tests](../backend/tests/test_phase2_api.py) cover versioned asynchronous comparisons, ownership, source snapshot pinning and What-If runs that hold the recommended crop sequences fixed. Phase 3 renders these traces in [Insights.jsx](../frontend/src/Insights.jsx), [Alerts.jsx](../frontend/src/screens/Alerts.jsx) and [WhatIf.jsx](../frontend/src/screens/WhatIf.jsx). The Planner and Studio preserve the run and variant provenance used by each explanation.

## Reproduce the live Phase 2 smoke

1. Create a Faisalabad field near 31.42000° N, 73.08000° E and fetch its 20-year NASA POWER history.
2. Submit a Kharif-first run with the current pair cotton/wheat, previous crop mustard, canal or rainfed field access as appropriate, eight high tiers and a 4,800 mm cycle depth cap. Choose a recent completed local date for season-to-date observations.
3. Poll the returned run URL and inspect the 20-year archive, qualifying analog years, candidate counts and objective-specific traces. Confirm the reported observed-through date before interpreting the analogs.
4. Submit the +2 °C and −30% rainfall scenario against that run. Verify that crop IDs and the pinned archive stay the same while score and rainfall deltas change.
5. Queue `open_meteo` with the field data-jobs endpoint and fetch the three-day forecast alerts. Historical drought warnings remain in rotation results.

The live reference run used NASA's 2006–2025 archive and current-season observations through 2026-12-14. BFS enumerated 3,081 valid sequences. Three K-Means groups were retained for the course interpretation. The observed silhouette was approximately 0.327 for k=3 and 0.331 for k=2, and one group contained one year. Those diagnostics accompany the labels in the API.

## Demonstrate the reasoning

Open Rotation planner → How this works on a completed comparison. Expand each section. Inspect the same run through GET /api/v1/rotation-runs/{id}. All trace paths in the table above are relative to this response. Keep the run ID with screenshots so the report and UI describe the same inputs.

| Question for the viva | Demonstration and interpretation |
|---|---|
| Why did these seasons match? | Expand K-nearest neighbors. Show k = 5, the common observation window, seven standardized features, fitted scaler, distances and weather outcomes. Distance is similarity in weather, never yield probability. Identify one match by its season start year on the heatmap. |
| Is three clusters optimal? | Expand K-Means. Compare centroid rainfall and silhouette diagnostics. Dry, normal and wet are relative to this field. The reference example favors two slightly by silhouette. A singleton cluster deserves caution. |
| What triggered a warning? | In Alerts, inspect a forecast decision path and its tree if available. Otherwise use a historical risk in the planner. Compare an observed value against its threshold and follow the matching branch. Rule fidelity measures agreement with supplied rules, not accuracy against observed losses. |
| Which options did the search reject? | Expand BFS and priority queue. Explain FIFO prefix expansion, family exclusions, alternating seasons, each rolling four-season soil-builder window and the cycle cap. Compare visited nodes, valid sequences and scored leaves. Missing climate evidence can exclude an otherwise feasible leaf. |
| Why do two scores differ? | Compare the common score contributions on the selected card with the goal-specific heap score. Weights depend on priorities. Compare actual crop order and water demand before claiming a saving. |
| Did evolution beat exhaustive search? | Open Genetic algorithm convergence and its accessible table. Population is capped at 40, initialized with up to eight heap leaders and seeded samples. Tournament size 3, crossover 0.8, mutation 0.15, two elites, seed 314 and 50 generations. The optimum is seeded. A flat best line and zero gap are expected. Inspect mean fitness, diversity and rejected offspring. This is not evidence of independent discovery or a speedup. |
| What changes in What-If? | Hold the sequence fixed. Compare baseline and perturbed rain, scores and evidence. A scenario is a sensitivity test. Download the original baseline PDF from the planner. |

## Supporting implementation and test evidence

| Demonstration | Source | Verification |
|---|---|---|
| Tenant isolation, field setup, provider caching and quality | [Farm API](../backend/farms/views.py), [provider normalization](../backend/climate/providers.py), [jobs](../backend/climate/jobs.py) | [Field API](../backend/tests/test_phase1_api.py), [provider tests](../backend/tests/test_providers.py) |
| Approved constraints and scenario evaluation | [Water tiers](../data/seeds/v1/water-tiers.json), [engine](../backend/rotation/engine.py), [planner](../frontend/src/screens/Planner.jsx) | [Engine API](../backend/tests/test_phase2_api.py), [algorithm boundaries](../backend/tests/test_ai_algorithms.py) |
| Irrigation, canal reminders, saved plans and alerts | [Water calculations](../backend/coreui/water.py), [notifications](../backend/coreui/notifications.py), [Studio](../frontend/src/screens/Studio.jsx) | [Core UI API tests](../backend/tests/test_phase3_ui_api.py) |
| Grounded language interface | [Evidence selection](../backend/chat/provider.py), [guardrails](../backend/chat/service.py), [chat screen](../frontend/src/screens/Chat.jsx) | [Chat tests](../backend/tests/test_chat.py). Gemini selects fact IDs. The local algorithms compute the results. |
| Records, manual prices, report and heatmap | [Records](../backend/records/views.py), [PDF](../backend/rotation/report.py), [climate table](../frontend/src/screens/ClimateReport.jsx) | [Bookkeeping and PDF tests](../backend/tests/test_phase5.py), [browser audit](../frontend/tests/audit.cjs) |
| Weighted decision support, climate analogs and cluster stress | [Comparison](../backend/rotation/algorithms/comparison.py), [Planner UI](../frontend/src/Comparison.jsx) | [Metrics and API](../backend/tests/test_comparison.py), [Chrome walkthrough](../frontend/tests/comparison.cjs) |
| Bilingual navigation and keyboard access | [Workspace](../frontend/src/main.jsx), [map](../frontend/src/FieldMap.jsx), [styles](../frontend/src/styles.css) | [Verification procedure and limits](VERIFICATION.md) |

For missing evidence, demonstrate the unavailable state. Do not fabricate an alert, provider result or improved genetic score. Consult a local agricultural expert before acting on the planner.
