# AgroShift delivery plan

## GitHub and Vercel publication · 2026-12-30 · In progress

- Done · Reviewed current deployment needs and provider documentation. User selected free services only. See [deployment preparation](DEPLOYMENT.md).
- Done · Initialized local Git `main`, expanded secret/runtime exclusions and added README and line-ending rules. Initial source commit 06ea5e9 prepared and scanned.
- Done · Publication preflight checked 776 candidates (132.2 MiB), finding no configured secret values, recognized credential patterns, private environment files or files at/above 100 MiB. Verified backend/.env and .runtime are ignored. This is a narrow automated check; review the final staged diff before push. Preserve verified data locally; publish only source, permitted assets, seed catalogs and reference fixtures.
- Done · GitHub CLI authorization and public repository `https://github.com/saad-khurshid07/AgroShift`. `main` and README verified through API; initial push connection recovered using HTTP/1.1.
- Done · User's 380-file folder drop still used `backend/Dockerfile.worker`. Corrected Django API root `backend/`, worker root `.` and entrypoint `Dockerfile.worker`. Local path and ignore checks passed. Published commit cf10b8c and verified `main` and `vercel.json` through GitHub API. Fresh Vercel build still needs verification.
- Done · Vercel log inspected directly. Exact build error is `Set DJANGO_SECRET_KEY.` and project variables were empty before setup; no guess remains about the immediate failure.
- Done · User approved Neon terms and free-tier setup. Created `neon-copper-engine` in `iad1`, disabled optional Better Auth/Realtime, and connected its generated `POSTGRES_*` values to the AgroShift Production environment only. Existing mobile/Render database remains separate.
- Done · Adapt Django settings to Neon’s generated `POSTGRES_DATABASE` and `POSTGRES_PG*` variables; focused regression test and Django settings check passed.
- Done · Configure the approved generated `DJANGO_SECRET_KEY`, exact host/CSRF, TLS and trusted-proxy settings as Vercel secrets/config. No credential is in Git or chat.
- Done · Live login failure traced to missing `accounts_user`. Worker startup now applies migrations and loads the catalog; commit `32d6b10` pushed and Vercel deployment is Ready. CSRF returned HTTP 200; a same-origin nonexistent-account login now returns expected HTTP 401 `invalid_credentials` instead of HTTP 500.
- Done · Runtime logs showed missing seed JSON and generated-host validation. Deployed `2e2e4dc` with a byte-for-byte backend mirror of canonical seeds and exact Vercel host/CSRF support. Three focused tests and Django system check passed. Live Crop Guide, Planner, Dashboard and Alerts now load; a forecast job completed. Corrected the Faisalabad demo coordinates to `31.42000, 73.08000` and queued its climate refresh.
- In progress · Records and Market load; What-If shows its correct prerequisite until a comparison exists. Chat screen loads but live response needs a Vercel Gemini provider key. Verify Field Intelligence report/PDF and run a comparison with farmer-entered crop history. SoilGrids remains unavailable and is labeled honestly. No test-created account was added.
- Done · Local folder and GitHub `main` are synchronized at `2e2e4dc` before this docs-only closeout. The local machine-specific launcher/runtime/database are not included in Git; a fresh clone needs its own dependencies and database as described in README.
- Done · Updated deployment status in CONTEXT, PLAN and DEPLOYMENT after the Ready build and live login check. The existing free worker limits still apply.
- Changed · Database initialization is performed on worker startup because production environment secrets cannot be pulled locally: run `migrate --noinput`, load `agroshift_catalog_v1`, then execute the existing queue consumer. See CONTEXT D57 and DEPLOYMENT.md.

## Interaction repairs and performance · 2026-12-28

- Done · D51 diagnosis and local repairs: missing worker, geocoder contact, WhatIf formatter, baseline gating and automatic climate preparation. `scripts/start_local.ps1` starts the installed local services including the worker. Local environment uses the approved public project URL for geocoder identification.
- Done · Real Faisalabad Run comparison, Alerts → What-If → Apply scenario, and place lookup/selection verified in Chrome. Missing-history status was intercepted for one browser response; real queued job and comparison completed. Existing verified observations preserved.
- Done · Smaller same-photo WebP hero (47.6%), lazy Planner timeline, memoized result panels, Motion-value counters, offscreen rendering containment, passive shared glass scrolling state and cleanup, and corrected restoration observer lifetime. Layout, spring interactions, chart reveals and reduced-motion behavior retained.
- Done · Twenty frontend regression tests and production build passed. Screenshot: [repaired Planner](screenshots/review-fixes-planner.png). See CONTEXT D51 for sample method and memory figures.
- In progress · Sustained 60 FPS target: final development-browser scroll repeats 46.05/49.10 FPS, p95 33.4/33.5 ms. Earlier samples reached 57.69 FPS, but the variance prevents claiming sustained 60 FPS or a controlled overall gain. Main JS bundle remains 623.24 kB (194.16 kB gzip). Production/device GPU profiling, longer memory runs and cross-browser validation remain necessary; no redesign or animation removal is proposed without evidence.

## NASA remediation · 2026-12-27 · Done

- Done · D50 authorizes durable reference captures. Nine response hashes, timestamps and request URLs checked against Step 0.
- Done · Implemented coordinate and time guards, read-only period recovery, new and saved run coverage, field report and confidence display. See CONTEXT D50 and the [three-city verification report](DATA_RECONCILIATION.md).
- Done · Replayed stored Faisalabad, Karachi and Multan data in disposable test transactions. Exercised annual/seasonal summaries, crop exposure, KNN, K-Means, alert trees, search, genetic refinement, What-If, comparison, irrigation, field report and manual profit cases. Verified 46, 45 and 46 usable days out of 51 respectively. No observed values filled or edited.
- Done · 124 Django tests including all three opt-in replays, Django check, strict OpenAPI and 20 frontend tests passed. Production build passed with main chunk advisory at 621.67 kB (193.58 kB gzip). No new browser or live provider test claimed.
- Done · Reconciliation reproduced the same seven legacy gaps. Only locale counts changed in the comparator output. No data import was warranted.
- Blocked · Changing or relabeling the second Faisalabad point requires owner confirmation. Retain both. Live Render parity remains unverified. A new data source, soil carbon benchmarks, schema or model changes need separate review.

## Data reconciliation · Step 0 reported · 2026-12-27

- Done · D49. [All 23 backend files and endpoint contracts](BACKEND_REFERENCE.md). Render code handles AI and quota counters. Android modules supply climate logic. No direct Neon access or POST requests.
- Done · [Before report](DATA_RECONCILIATION.md) and [read-only comparator](../scripts/reconcile_data.py). Checked 11 crops, 35 stages, 28 templates, translations, thresholds, scoring inputs, fixtures, PostgreSQL tables and 29 snapshots. No numeric drift in 39,447 exact-point observations or 21,915 shared rounded-point values for 2006–09. All nine existing feature tables reproduced.
- Done · Logged 403 recent fill values, seven legacy missing fields, two fields with the same name, differing coordinate and scoring conventions, and unverified web additions. Keep the existing values. Confirm the intended Faisalabad marker before any edit.
- Blocked · Live climate parity. Render health 502 after retry and two documentation GETs 404. No NASA endpoint identified. A different climate service or device export would be needed to test independent deployed values. No evidence justifies Neon access now.
- Done · Step 0 fixture hold resolved by D50. Six NASA and three Render response bodies and metadata preserved permanently.
- Done · Approved follow-up above. No production Neon writes. Separate approval remains required for any remote database command.

**Planning documents · Done. Decisions captured. Phase 0 · Done. Phase 1 · Done. Phase 2 · Done. Phase 3 · Done. Phase 4 · Done. Phase 5 · Done. Phase 6 · Done. Human and deployment review remains. Overhaul Step 0 · Done. Step 1 · Done. Step 2 · Done and approved. Step 3 · Done, physical validation pending. Step 4 · Done. Step 5 · Done. Step 6 · Automated QA done, manual validation pending. E1 · Done. E2 · Done, human review pending. Round 3 · Task 8 done, human review pending.** Implementation starts only after explicit approval naming the phase. To start each session or phase, reread CONTEXT.md and PLAN.md and confirm the current state in one or two lines. Update both docs whenever a related implementation or decision changes. Before a material scope, stack, schema, algorithm or timeline change, report impact on files, phases, tests, schema, API and UI and wait for approval. Capture approvals and resolved questions in the decision log, retain superseded decisions and append dated entries. Flag and reconcile drift before completing any phase. Finish each session with all relevant task statuses current and request approval at each phase boundary.

## Architecture and folders

Backend paths are backend/config, accounts, farms, climate (including soil), rotation/algorithms, coreui (including water and reminders), chat, records (including Market) and tests. Relative paths after backend/config are under backend. React lives in frontend/src with lazy screens, locales and shared components. Browser QA lives in frontend/tests. Canonical inputs are under data/seeds/v1. Serve UI and API same-origin. Vite proxies /api in development.

```mermaid
flowchart LR
  UI[React Vite Leaflet Recharts] --> API[Django DRF]
  API --> DB[(PostgreSQL)]
  API --> LLM[Swappable LLM adapter]
  API --> W[Weather and geocoding adapters]
  Job[Lease-based job worker] --> DB
  Job --> NASA[NASA POWER]
  Job --> Soil[SoilGrids]
  Job --> AI[Versioned AI and domain services]
  Reminders[Canal reminder worker] --> DB
  Reminders --> Push[Web push]
  Tiles[OSM and Esri imagery if permitted] --> UI
```

## Phase 1 local setup

Use Python 3.12+, Node 22+ and a configured PostgreSQL database. From the workspace root, install backend and frontend dependencies.

```powershell
python -m pip install -r backend/requirements.txt
npm --prefix frontend ci
```

Set `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST` and `POSTGRES_PORT` for your PostgreSQL database in each backend process environment. Set `DJANGO_DEBUG=1` for local development only. Set `AGROSHIFT_CONTACT_EMAIL` to enable Nominatim place search. Keep `AGROSHIFT_ENABLE_ESRI_IMAGERY` unset unless deployment permission and attribution are confirmed. Set a private `DJANGO_SECRET_KEY` and appropriate hosts and CSRF origins for deployment.

From the backend directory, apply migrations and load the source catalog. Start the API and worker in separate shells with the same environment.

```powershell
python manage.py migrate
python manage.py loaddata agroshift_catalog_v1
python manage.py runserver
python manage.py run_data_worker
```

From the workspace root, run `npm --prefix frontend run dev` and open the Vite URL. The API serves OpenAPI at `/api/v1/schema` and interactive docs at `/api/v1/docs`. Run `python -m pytest` from backend against a PostgreSQL role that can create a test database. The worker requires PostgreSQL row and advisory locks.

Shipped endpoints are auth, farm/field CRUD, map configuration, place search, field data and job submission/polling. The rest of the endpoint table is the approved roadmap. Data requests are opt-in from a saved field and report queued, running, partial, ready or failed status. The worker can publish NASA results while SoilGrids is unavailable and will retry eligible source failures.

## Phase 2 handoff

The existing data worker also leases rotation and scenario calculations. Apply the new migration before starting the worker. The authenticated API now includes these engine paths.

| Action | Contract |
|---|---|
| Start comparison | POST /fields/{id}/rotation-runs with `season_water_tiers` of length eight and a positive `cycle_water_cap_mm`. Optional inputs include `current` (two alternating IDs or eight), `start_season`, `previous_crop`, `priorities`, `soil`, and `analogs_through`. It returns 202 with `poll_url`. Fetch historical NASA data first if it returns 409. |
| Read comparison | GET /rotation-runs/{id} returns queued, running, ready, partial or failed, plus `results.variants`, `results.trace`, monthly data and source provenance once computed. |
| Stress-test saved options | POST /rotation-runs/{id}/what-if accepts temperature 0 or +2 °C and rainfall 0 or −30%. It returns a pollable run that keeps the baseline crop sequences and reports score deltas and `results.rain_chart`. |
| Refresh forecast and inspect risks | POST /fields/{id}/data-jobs with `{"sources":["open_meteo"]}` and poll its Phase 1 job. GET /fields/{id}/alerts evaluates forecast heat, frost, heavy rain and wind. Historical drought is in each variant's historical risks. GET /alert-trees/android-alert-rules-v1 returns the verified decision trees. |

The [course topic map](TOPIC_TO_CODE.md) links each module, test and trace. Phase 3 uses these traces in the How this works panels, forecast acknowledgements and visible confidence views. The live engine verification used a 4,800 mm cycle cap with eight high tier slots at the Faisalabad test point. It returned 3,081 valid rotations and five analogs, and both genetic searches matched the corresponding exhaustive optimum. All 18 backend tests passed on PostgreSQL.

## Phase 3 handoff

The core UI consumes the Phase 2 APIs. Run the usual data worker and load the versioned catalog fixture following the local setup above. Apply the coreui migration to enable favorites, forecast acknowledgments, water settings and subscription storage.

| UI workflow | Core UI API |
|---|---|
| Dashboard and forecasts | GET /fields/{id}/dashboard. Submit `open_meteo` to POST /fields/{id}/data-jobs to refresh real weather. |
| Catalog and Studio | GET /crops, /crops/{slug} and /plan-templates. GET/POST /fields/{id}/saved-plans and PATCH/DELETE /saved-plans/{id}. A save references a completed rotation run and variant kind. |
| Search and language | GET /search?q=… searches the signed-in user's farms and fields plus crop records. PATCH /auth/me persists the interface locale. |
| Acknowledgments | GET /fields/{id}/alerts returns current forecast warning IDs. POST /fields/{id}/alerts/{alert_id}/ack acknowledges a warning for the signed-in user's field. |
| Water and canal | GET/PATCH /fields/{id}/water, POST /fields/{id}/watering-events and GET /fields/{id}/irrigation. The forecast refresh also updates the daily water balance inputs. |
| Browser reminders | GET/POST /push-subscriptions and DELETE /push-subscriptions/{id}. Configure `AGROSHIFT_WEB_PUSH_PUBLIC_KEY` as the browser-compatible Base64URL public key, `AGROSHIFT_WEB_PUSH_PRIVATE_KEY` as the server-side PEM path, and `AGROSHIFT_CONTACT_EMAIL`. Serve over HTTPS or loopback and run `python manage.py run_canal_reminders` separately from the data worker. |

QA verified the live NASA and Open-Meteo planner flow, confidence and algorithm panels, same-sequence What-If, Studio favorites/comparison, map placement/GPS, crop slider, watering, forecast alerts, search and locale at 360, 768 and 1440 px. Axe reported zero WCAG-tagged violations in the five exercised states. The 22 PostgreSQL tests cover tenant isolation, warning acknowledgement, water/date boundaries and mocked Web Push delivery. Live remote Push verification awaits deployment config. The approved PDF rotation report and climate-risk heatmap remain in Phase 5.

## Phase 4 handoff

Run Django migrate for chat.0001_initial. Set GEMINI_API_KEY only on the backend and optionally GEMINI_MODEL (default gemini-3.1-flash-lite). Keep reverse proxy buffering off for SSE. A missing key returns a localized offline message. Live relevance and provider availability need a configured key. No live field data was sent to Gemini in testing.

backend/chat/models.py stores Conversation (field, variant, created, UUID) and Message (one question and reply, language, status, citations, created, request UUID unique per conversation). Owner checks follow field → farm → owner. Delete cascades to messages. backend/chat/views.py implements history and CSRF-protected writes. Replay the same request UUID to retrieve the same result. A conflicting or active request yields 409. Pending turns older than two minutes become errors on history retrieval or replay. Delivery uses 24-character delta events, citations and a final done record with ready, refused, missing, offline or error status. Rate limit to 6 new turns per minute and 60 per day per account via PostgreSQL history and an additional per-worker cache guard. For multi-worker deployment use shared cache to retain limits across deletions.

Verification passed with 30 PostgreSQL tests including backend/tests/test_chat.py, Django checks, migration drift, strict OpenAPI validation and Vite production build. Verified real Faisalabad evidence projection and mocked Gemini transport, invalid citations, refusals in four languages, timeout, CSRF, tenant isolation, quota and replay after partial delivery. Chrome tested offline streaming, Urdu RTL reply, resume, deletion, clipboard and simulated speech controls. Axe reported no violations in exercised screens at 360, 768 and 1440 px. Physical microphone, installed voices, translation review and live Gemini quality remain unverified. Phase 5 requires explicit approval.

## Phase 5 handoff

Install backend/requirements.txt and run Django migrate for records.0001_initial. No new provider credentials. #records and #market share a lazy Ledger screen. POST a price via the field records route with type price, date, description, amount and unit. GET market lists quotes. Update or delete via the individual records route. Summary returns sales, costs, profit as fixed two-decimal strings and currency PKR. Authentication, CSRF and owner boundaries follow Phase 1.

The planner offers an English PDF via the authorized report route. A pending, failed or scenario run returns 409. The historical table consumes existing historical_months, trace.knn and trace.kmeans data. No new climate pull or model change. See CONTEXT Phase 5 for thresholds and visual bands.

Done · 33 PostgreSQL tests including backend/tests/test_phase5.py, Django checks, migration drift, strict OpenAPI and Vite build passed. Checked the rendered real Faisalabad A4 report using PDFium and verified text extraction on a partial fixture. Chrome exercised temporary sale and price creation/removal, sales bars, a 20-row heatmap, metric switch and PDF download. English and Urdu views fit 360, 768 and 1440 px. Mobile axe scans of the three screens reported no violations. Draft Urdu still needs human review. Phase 6 awaits explicit approval.

## Phase 6 handoff

Done · [Course mapping and demonstration](TOPIC_TO_CODE.md) and [verification and deployment](VERIFICATION.md) are current. The browser audit covers 13 workspace routes, both UI languages, 360/768/1440 px, keyboard access, ARIA snapshots, expanded algorithm sections and reduced motion. All 80 scans passed after the marker fix. Backend tests passed 33/33 and Vite produced the production assets. Strict deployment checks have two hosting-specific warnings with redirect and short HSTS enabled. See the verification record for manual and external checks. See the new audit track below for proposed work after the original delivery.

## Implemented database contract

```mermaid
erDiagram
  USER ||--o{ FARM : owns
  USER ||--o{ PUSH_SUBSCRIPTION : authorizes
  FARM ||--o{ FIELD : contains
  FIELD ||--o{ DATASET_LINK : references
  SNAPSHOT ||--o{ DATASET_LINK : supplies
  FIELD ||--o{ JOB : requests
  FIELD ||--o{ ROTATION_RUN : compares
  SNAPSHOT ||--o{ ROTATION_RUN : archive
  SNAPSHOT o|--o{ ROTATION_RUN : recent
  ROTATION_RUN o|--o{ ROTATION_RUN : baseline
  ROTATION_RUN ||--o{ SAVED_PLAN : pins
  FIELD ||--o{ SAVED_PLAN : saves
  FIELD ||--o{ ALERT_ACKNOWLEDGEMENT : acknowledges
  FIELD ||--o{ FARM_RECORD : logs
  FIELD ||--o| WATER_SETTINGS : configures
  FIELD ||--o{ WATER_EVENT : records
  WATER_SETTINGS ||--o{ REMINDER_DELIVERY : schedules
  PUSH_SUBSCRIPTION ||--o{ REMINDER_DELIVERY : receives
  FIELD ||--o{ CONVERSATION : grounds
  CONVERSATION ||--o{ MESSAGE : stores
```

Farm ownership scopes field data. Field.current_crops is JSON. Crop and PlanTemplate are standalone catalog tables. ProviderGate and PlaceCache support external requests. DatasetLink maps field and source to a shared Snapshot. Climate Job and RotationRun have independent leases. RotationRun stores inputs, scenario, variants, steps and explanation traces in JSON and links to the pinned snapshots. SavedPlan points to a run and variant. Forecast alerts are derived, with acknowledgements persisted. FarmRecord uses PKR decimals. A Message stores one question, language, answer, citations, request identifier and status. See each phase handoff for details.

## API v1 examples

Examples are abbreviated shapes with placeholder IDs. See /api/v1/schema for serializer contracts. Authenticated writes use session CSRF. Non-owned identifiers return 404. Lists and histories are currently unpaginated. Validation errors use field arrays or detail. Domain failures may return a code or an unavailable status. Provenance and confidence vary by evidence type.

| Method and path under /api/v1 | Request → response |
|---|---|
| GET /schema, /docs, /auth/csrf | Empty → schema, UI or CSRF cookie respectively |
| POST /auth/signup, /auth/login | {"email":"farmer@example.org","password":"example-only"} → 201/200 {"id":"u1","locale":"en"} plus session cookie |
| GET/PATCH /auth/me; POST /auth/logout | PATCH {"locale":"ur"} → {"id":"u1","locale":"ur"}; logout 204 |
| GET/POST /farms; GET/PATCH/DELETE /farms/{id} | {"name":"Home farm","timezone":"Asia/Karachi"} → {"id":"f1","name":"Home farm"} |
| GET/POST /farms/{id}/fields; GET/PATCH/DELETE /fields/{id} | {"name":"East field","latitude":31.4,"longitude":73.1,"water_access":"canal"} → {"id":"x1","farm":"f1"}. Field PATCH supports current_crops. Priorities belong to a rotation run. |
| GET /map-config; GET /places?q=Faisalabad; GET /search?q=wheat | → {"results":[]} using tenant-filtered search, Nominatim explicit submit, caching and provider limits |
| POST /fields/{id}/data-jobs; GET /jobs/{id} | {"sources":["nasa_power","soilgrids"]} → 202 {"id":"j1","status":"queued"}; poll returns progress, stale-source flags and safe retry information |
| GET /fields/{id}/data, /fields/{id}/dashboard | → Data returns nasa_power, soilgrids, open_meteo. Dashboard includes field, season, forecast and latest_rotation_run. |
| POST /fields/{id}/rotation-runs; GET /rotation-runs/{id} | {"current":["cotton","wheat"],"priorities":["water"],"seasons":8,"season_water_tiers":["low","medium","high","medium","low","medium","high","medium"],"cycle_water_cap_mm":3600} → 202 job; completed result includes {"variants":[],"trace":{"knn":{},"kmeans":{},"bfs":{},"heap":{},"genetic":{}}} |
| GET /rotation-runs/{id}/report.pdf | → authorized PDF with pinned run, source, confidence and rationale |
| POST /rotation-runs/{id}/what-if | {"temperature_delta_c":2,"rainfall_delta_pct":-30} → 202 job with original run reference, baseline and scenario output |
| GET /crops, /crops/{slug}, /plan-templates | → {"items":[{"slug":"wheat","season":"rabi"}]} or catalog detail |
| GET/POST /fields/{id}/saved-plans; PATCH/DELETE /saved-plans/{id} | {"run_id":"r1","kind":"water_saver","favorite":true} → {"id":"p1","favorite":true}; build and compare through rotation run endpoint |
| GET /fields/{id}/alerts; POST /fields/{id}/alerts/{alert_id}/ack; GET /alert-trees/{version} | → {"items":[{"hazard":"heat","path":[]}]} or acknowledgement/tree |
| GET/PATCH /fields/{id}/water; POST /fields/{id}/watering-events; GET /fields/{id}/irrigation | {"weekday":4,"start":"08:30","duration_min":60,"reminder_min":15} → {"timezone":"Asia/Karachi","turn":{}}; irrigation includes ET/rain inputs and decision |
| GET/POST /push-subscriptions; DELETE /push-subscriptions/{id} | Browser push subscription keys → 201 {"id":"sub1"} or 204 |
| GET/POST /fields/{id}/records; GET/PATCH/DELETE /records/{id}; GET /fields/{id}/record-summary | {"type":"sale","description":"Wheat","amount":"1200.00","currency":"PKR","date":"2026-12-04"} → saved entry with UUID. Optional start and end ISO dates filter journal and summary. |
| GET /fields/{id}/market | → Manual prices only. Response excerpt {"source":"Manual","official_url":"https://pitb.gov.pk/amis","prices":[{"origin":"manual","amount":"1200.00","currency":"PKR","unit":"40 kg"}]}. Also returns as_of and six own_sales month/amount pairs. |
| GET/POST /fields/{id}/conversations; GET/DELETE /conversations/{id}; POST /conversations/{id}/messages | Create with {"variant":"water_saver"}. Send {"text":"Why the frost alert?","language":"ur","request_id":"cd79c1b1-9cf5-4e94-ba88-948c192e09ec"} → streamed SSE delta, citation, done events with terminal status; GET resumes with stored messages |

Use 201 for resource creation and 204 for deletion. Map validation to 400, authentication failures to 401/403, quotas to 429 and temporary upstream failures to a 503 or structured degraded state. Idempotency protects retried POSTs for jobs, chat and notification delivery. Stream only validated text chunks and persist terminal status on disconnect/error.

## Roadmap

Effort is estimated student engineering time, excluding review and upstream outages. Status vocabulary is Not started, In progress, Done, Blocked and Changed.

| Phase and status | Tasks and statuses | Deliverables and acceptance |
|---|---|---|
| 0 · Foundations and extraction · Done | Source inventory and release-rights gap recorded · Done. Seed extraction and structural validation · Done. Water-tier mapping for review · Done. Tooling and fixture loading moved to Phase 1 · Changed. | Extracted 11 crops, 28 reference templates, thresholds, scoring settings, scenarios and EN/Urdu strings. Validated unique crop/plan keys, template references, counts, locale keys and tier eligibility. Mapped candidate photo credits and flagged release-rights review. |
| 1 · Auth, map and data · Done | Tooling, auth/ownership, migrations and loadable Django fixtures · Done. Farm map/GPS/tile adapters · Done. Worker/cache/clients · Done. | 5–8 days. Two accounts isolated; validated field creates a nonblocking 20-year job; retries deduplicate and show partial data/SoilGrids outage correctly. |
| 2 · AI engine · Done | Features/KNN/K-Means · Done. Alert tree and rules · Done. BFS/heap/scoring/GA · Done. Trace APIs and course mapping · Done. | 6–9 days. All reference cases and five algorithm tests pass; explicit missing-data states and deterministic traces. Produce a verified fixed-run course demo. |
| 3 · Core UI · Done | Landing/auth/dashboard · Done. Rotation/Studio/Crop Guide · Done. What-If/alerts/water/canal/push · Done for implementation and integration tests. Search/help/settings · Done. | 7–11 days. Three-way compare, What-If, explainability panel, data-confidence badge and every algorithm's How this works view and trace usable at 360 px; forecast, countdown and consent-aware reminders exercise real paths. |
| 4 · Chatbot · Done | New grounding prompts and Gemini adapter · Done. Streaming/history · Done. Languages/speech/safety evaluation · Done. | 4–7 days. Missing-key and disconnect behavior, four languages, validated citations, past chat resumed and no chemical doses in adversarial cases. |
| 5 · Records, Market and extras · Done | Records CRUD/summary · Done. Manual Market and sales · Done. PDF comparison · Done. Climate-risk heatmap · Done. | 3–5 days plus 3–5 days for PDF and heatmap. Costs/sales/profit reconcile; manual prices display their origin and unit, and the official AMIS link stays separate. |
| 6 · Polish, testing and docs · Done | Automated accessibility/RTL/performance · Done. Integration/demo checks · Done. Course report and docs sync · Done. | 4–6 days. Keyboard, accessibility tree, reduced motion and 360/768/1440 px checks; reproducible deploy/demo and course mapping. |

## Tests and course mapping

Use pytest for deterministic boundary, parity and property-style cases. Test temporal slicing, missing coverage, unit metadata drift, concurrent lease recovery and status transitions with PostgreSQL. Mock NASA/SoilGrids/Open-Meteo/LLM and simulate 429, timeout, malformed payload, partial data, stale cache, disconnected streams and duplicate jobs. Verify cross-tenant object routes, CSRF, dose blocking in all chat languages and citations with missing evidence. UI integration should exercise keyboard/map search alternatives, marker placement, field switch, comparators, alert paths, reports of unavailable source, notification denial, international formatting and RTL mirroring. Use screenshots with vetted real data, accessibility contrast and reduced-motion checks. Final report maps topic → file → test → trace → demo view.

| Course topic | Module / trace / evidence |
|---|---|
| KNN | rotation/algorithms/knn.py · knn · manual distance and season alignment fixture |
| K-Means | rotation/algorithms/clustering.py · kmeans · synthetic separation and real historical quality metrics |
| Decision tree | rotation/algorithms/alert_tree.py · alerts trace · threshold and overlap oracle |
| BFS and priority queue | rotation/algorithms/search.py · bfs/heap · brute-force equivalence and stable ranking |
| Genetic algorithm | rotation/algorithms/genetic.py · genetic · feasibility, deterministic seed, monotone elite and exhaustive benchmark |

## Risks and mitigations

- Slow history pulls and provider quotas. Queue leased idempotent jobs with bounded workers, timeouts, jittered retries, provider limits, progress and stale data labeled. Phase 1 snapshots use 30-day TTLs and new NASA cache keys when the baseline window advances. Open-Meteo forecast TTL is 10 minutes.
- Sparse or incomplete 20-year evidence. Validate date alignment and input coverage, label low-separation clusters, expose exclusions and confidence, and suppress unsupported output.
- SoilGrids REST pause. The REST adapter and approved same-dataset WCS fallback are implemented. WCS supplied zero-filled tiles at the Faisalabad test point; the worker explicitly reports unavailable data and retains NASA results.
- Geocoding, imagery and weather service terms. Confirm provider usage limits, attribution and licenses. Allow map placement if search is unavailable. Use Esri World Imagery with proper attribution where permitted, otherwise omit the satellite toggle.
- BFS size. Profile the required eight-season search. Use admissible prefix pruning and a background execution envelope without silently truncating enumeration. Test all rolling four-season windows, seasonal and cycle cap boundaries, and compare GA to the exhaustive baseline.
- LLM safety and cost. Fixed token budgets, bounded histories, signup and chat throttles, evidence-only citations, no unchecked stream output and safe multilingual fallbacks.
- Notifications and speech are device-dependent. Consent and capability detection, test background push delivery, use in-app countdown and text/keyboard equivalents.

## Approved enhancements

| Feature | Value | Effort | Risk | Course link |
|---|---|---|---|---|
| Explainability panel | Inspect score contributions and algorithm traces together | 1–2 days in Phase 3 | Dense output; progressive disclosure | All five algorithms |
| Data-confidence badge | Inspect source, coverage, recency and gaps | 1 day in Phase 3 | Avoid false precision | Feature quality and reproducibility |
| Downloadable PDF rotation report | Portable comparison and provenance | 2–3 days | RTL rendering and data freshness | All algorithm reasoning |
| Climate-risk heatmap | Compare season risk across years | 1–2 days | Missing days can distort color; provide table | KNN, clustering |

## Overhaul roadmap · separate approval after each step

Original phase results remain historical. Step 1 was approved after the audit. No new schema, dependencies, score weights or delivery dates were required. Every step includes tests, both living docs and a stop for review.

| Step and status | Tasks and status | Acceptance |
|---|---|---|
| 0 · Done | Running UI and source review · Done. Local reference, database and live short probe · Done. E1/E2 design proposals · Done. | [UI findings](UI_AUDIT.md) and [data findings](DATA_AUDIT.md). No application code. |
| 1 · Done | Restore and supervise worker · Done. Reconcile current and archived points · Done. Provider and feature verification · Done. | See data gate below. Require separate approval of new persistence and feature definitions before migration. |
| 2 · Done | Design tokens, LiquidGlass, neon rim and fallbacks · Done. Browser checks and previews · Done. | Visual direction approved. See Step 2 review below. |
| 3 · Done | Motion package, central variants, liquid transitions and browser tests · Done. | See CONTEXT Motion and Step 3 evidence below. Physical phone target still open. |
| 4 · Done | Page redesigns · Done. Licensed imagery and docs/CREDITS.md · Done. | Use real content and three data states per screen. No generated images. |
| 5 · Done | Gemini scope gate, configuration and adversarial tests · Done. | See chat gate below. |
| 6 · In progress | Automated Chrome matrix, Lighthouse and documentation · Done. Physical and assistive technology review · Blocked. | Save 360, 768 and 1440 px EN/Urdu screenshots under docs/screenshots, inspect 1920 px, test keyboard, screen readers, reduced motion and real phone. Report Lighthouse performance and accessibility and fix scores under 90 before acceptance. |
| E1 · Done | Inline report, bilingual PDF and sharing · Done. | Approved and verified. See E1 handoff. |
| E2 · Done | Crop assumptions, scenario math, sensitivity UI, save and ranking · Done. | Approved under D36. See E2 handoff. |

### Step 1 handoff · Done

1. Done · Restored local PostgreSQL connectivity, rejected the old-location job and refreshed the moved demo. Added reconnection, heartbeat, job resumption, per-source updates, bounded polling and a foreground supervisor. Verified a real worker restart, simulated DB loss and both lease recovery paths. One combined request remained partial because of SoilGrids. No data was substituted.
2. Done · Dashboard, Planner, Studio, What-If, PDF and chat use matching evidence or distinguish archived data. The form restores pinned inputs. Field setup schedules new history and weather after saving changed coordinates. Direct callers can use POST data-jobs. Archived comparisons remain readable. Chrome verified the switch to a new draft.
3. Done · Verified AG catalog and response units, retained the nine inputs, stored an untouched short response, exposed diagnostics and counted missing values per year. New endpoints were unnecessary. GET field data includes active_jobs, worker_online, nasa_power.missing_by_year, diagnostics, periods, monthly_profile and crop_months. Run responses carry archive_reason and worker_online. A stale/missing history or archived What-If returns 409. See CONTEXT D27–29.
4. Done · Raw window objects and periods-1 aggregates live inside existing JSON snapshots. Cache key changed to power-v2. No migration. Use fresh links after upgrading. The old snapshot remains readable from its run. Exact coordinates preserve separate climate grids. The feature table retains incomplete dates explicitly and supports a wheat-only GDD diagnostic. Daily alignment is retained for ML and scenarios.
5. Done · [Three-city verification output](STEP1_VERIFICATION.md) and [original findings](DATA_AUDIT.md). All three local verification fields passed DRF and browser checks. Annual rain differs from older PMD station normals, especially Karachi. This remains a calibration question, not a correction factor. The complete-data label does not imply farm-scale accuracy.

Run python scripts/supervise_worker.py from the repository root with the same environment as Django instead of also launching run_data_worker. Run python scripts/verify_nasa.py only in the prepared local demo database. Use node frontend/tests/power.cjs with the documented browser environment before forecast expiry. The current location for the old demo field is retained. Choose the NASA verification farm for the three independent test points. Existing tabs may need a reload. The worker and development servers run for this local session only.

Step 2 approved and implemented below. Step 0 findings remain a historical record. Part E remains separate.

### Step 4 page matrix



| Screen and source | Current friction | Layout, focus and motion |
|---|---|---|
| Landing hero · Auth.jsx, styles.css | Photography and sign-in share one view. The large heading offers little explanation of the decision or evidence. | Retain credited Pakistan photography, use an asymmetric horizon crop and one example of the three-way decision. Single soft hero reveal with restrained parallax. |
| Sign-in and signup · Auth.jsx | Generic panel treatment and repeated controls compete with the hero. Validation needs reserved space. | Narrow glass form, pinned locale switch, inline validation, password visibility, focus edge, nudge, submission progress and success tick. |
| Dashboard · screens/Dashboard.jsx | Field name dominates. Two refresh controls and collapsed source disclosures obscure freshness and pending work. | Field and season line over photo, priority action for missing data, seven-day strip and draggable season rail. Matching skeletons, stagger, snap and refresh confirmation. |
| Map setup · screens/Fields.jsx, FieldMap.jsx | Form and map compete. A changed pin has no clear consequence for previous evidence. | Large map with search/GPS toolbar, coordinate alternative and docked form. Preview changed data scope before save. Marker landing, staged sheet, elastic return. |
| Planner · screens/Planner.jsx, Insights.jsx | Repeated equal cards, long form, heatmap between plan selection and reasoning. Draft and saved inputs are visually conflated. | Separate run banner and editable draft. Lead with selected outcome, align alternative deltas in a compact comparison. Attach explanation and E1 sections to selection. Shared layout transition, score sweep, focus rim. |
| Alerts · screens/Alerts.jsx, Insights.jsx | Unavailable and quiet periods need different messages. Tree jargon precedes a farmer's need to act. | Three-day dated list, action and severity first, path and tree disclosed underneath. Stagger and acknowledgement pulse. Keep historical exposure separate. |
| What-If · screens/WhatIf.jsx | Controls and chart do not lead with the paired change. Recharts bars have animation disabled. | Paired before/after values with units and fixed crop order, rain chart and text table. Stretch toggles, first-view bars and score ring. |
| Crop Guide · screens/Guide.jsx | English month names, catalog-only slider, no field stress context. | Crop portrait where licensed, stage rail, calendar and observed suitability in separate bands. Elastic slider and keyboard steps with RTL-aware travel. |
| Studio · screens/Studio.jsx | Template lists and saved plans use similar visual weight. Stress test leaves the page. | Goal filters above builder, year ribbon and comparison tray. Show whether a plan was evaluated. Elastic carousel, favorite tick, staged comparison. |
| Records · screens/Ledger.jsx | Totals, filters and rows use repeated panels. Empty journal is a single sentence. | Ledger with one net amount, subordinate dated entries and a keyboard-accessible editor sheet. Count-up, save tick and filter transitions. |
| Market · Ledger.jsx, ledger.css | Manual prices and recorded sales require distinct units and time scales. Zero sales bars can look like zero prices. | Separate manual quote ledger, six-month sales and E2 estimate workspace. Range bars, break-even marker, elastic controls and reduced-motion numeric updates. |
| Chat · screens/Chat.jsx, chat.css | Settings consume a full column, equal-weight chips and a short scrolling log crowd the conversation. No distinct farming-only refusal. | Field and language strip, collapsible history, staged conversation, sticky composer. Floating shortcut, checked message entrance and one screen-reader announcement per reply. |
| Help · screens/Support.jsx | Single dense text column. | Task index, short linked steps, evidence glossary and credits. Keyboard disclosures with simple fades. |
| Settings · Support.jsx | Short generic panel mixes locale and reminder navigation. | Group language preview, reminder availability and farm preferences. Selected pill and save confirmation. |


All page redesigns above · Done within Step 4 scope. The matrix describes the original brief. See delivery notes below for differences. The original sidebar, tablet rail and mobile bottom navigation were superseded by Round 3 Task 2. Use solid tables, palette-based charts, readable tooltips, real locations and unit labels.

### Step 5 chat gate

Done · backend/chat, frontend/src/screens/Chat.jsx and backend/tests/test_chat.py. Read GEMINI_API_KEY and GEMINI_MODEL on server only. Root .gitignore already excludes .env. Implemented a backend environment loader and placeholder .env.example. No credentials in source, logs, docs or frontend. Rotate exposed credentials before live tests.

Done · Classify on_topic, off_topic or app_help before the answer call. Restrict to crops, soil, agricultural weather, water, warabandi, pests and diseases without doses, farm records, costs, markets and app use. Exclude unsupported livestock and unrelated requests. Reply in the selected language with a friendly redirect. Retain strict system instructions, untrusted-text boundaries, evidence allowlists, output gate, expert guidance and safe streaming. Test EN/Urdu mixed intent, injection, app help, missing data and zero main-provider calls on rejection. Check Punjabi and Sindhi fallbacks. D44 subsequently added Pashto.

### Part E design gates

E1 · Done. Original brief · Add an inline crop selector and eight collapsible sections in Planner. Show field/season/area/coverage, 20-year trends and analogs, soil by depth, crop-stage suitability with sourced reasons, tree risks, seasonal water and current irrigation separately, ranked rotation and explanation, then EN/Urdu next steps with expert guidance. Backend computes all numbers. Gemini may only summarize checked facts. Provide matched skeletons, reveal and count-up with reduced-motion alternatives. Propose GET /rotation-runs/{id}/field-report?crop=…&locale=ur, bilingual PDF with embedded RTL shaping, and explicit opt-in expiring revocable read-only shares. Redact coordinates, identity and private amounts by default. Approved under D35. Test missing layers, unsupported crops, trace parity, disclosure, expiry, revocation and access isolation.

E2 · Done. Original brief · Market multi-select, per-acre and whole-field range bars, editable dated manual quotes, assumptions, break-even, confidence, required disclaimer, live sensitivity sliders with keyboard input and elastic return, and hotter/drier linkage. Start with five crops only once each has defensible yield and stress inputs. Source Pakistani statistics with region, year and units or label manual inputs. Require explicit allocation of recorded costs by crop, acreage and season. Never monetize tasks automatically. Use sourced editable defaults only. Propose POST /fields/{id}/estimates with a versioned assumption snapshot, separate from actual records and available to the owner in Records and E1 PDF. No automatic public sharing.

E2 ranking · Done. Original brief · See CONTEXT for conditional formulas. Preserve BFS constraints. Propose a separate ranking mode using farmer weights normalized to sum one over profit, water and soil. Compare feasible sequences on a common horizon and area. Scale profit over the same complete candidate set, handle ties explicitly and exclude incomplete estimates with reasons. Heap and GA use identical fitness. No decision-tree profit claims. Validate against exhaustive ranking, negative profit, unit conversions, zero denominators, singleton clusters, scenario ordering, missing analogs, What-If parity and no double counting.

## Revision Round 3 · Task 8 done, human review pending

Tasks 1–8 were approved individually. Pause before each later task. Test and report each task with screenshots before advancing. Pause for any new material decision. F = frontend/src, B = backend, S = F/screens. See CONTEXT Round 3 and D37–D40 for reference evidence and proposed formulas.

1. **Done · Field intelligence and place search.** Move the full eight-section view, sharing and PDF to Guide. Planner gets an explicit crop selector within results and a compact suitability, risk, water and confidence summary linked to the full view. No crop selected means a prompt. Treat “any” as any Guide crop, with partial evidence or unavailable states outside the 11 modeled crops. Reuse GET /api/v1/rotation-runs/{id}/field-report?crop={slug}. Preserve run, crop and optional private estimate links from Records. Use the latest matching field baseline if none selected. Offer comparison creation if missing. Guide place selection previews a pin, then offers field setup or saved field selection. Never attach another location’s analysis. Use shared Leaflet fly-to, animated pin and EN/UR glass search results after submission. Pakistan first via pk filter with explicit worldwide option. Keep Esri conditional. Test cross-field isolation, missing evidence, PDF privacy, cache, rate gate, keyboard and Urdu search. Files S/{Planner,Guide,Intelligence,Profit,Fields}.jsx, S/intelligence.css, F/FieldMap.jsx, shared PlaceSearch, B/climate/views.py, B/config/settings.py, B/rotation/{field_report,report_views}.py.
2. **Done · Navigation.** Replace persistent route menus at all widths with one accessible overlay drawer. Keep branding, shortcuts, search and account controls. Use installed motion/react variants and AnimatePresence. 13 route links × 120 ms stagger intervals between links gives 12 × 120 + 450 = 1,890 ms plus initial delay. Reverse before panel exit. Sign-out separate. Tokenize stagger and requested easing. Test early clicks, interruption, mirrored ±50 px travel, fade-only reduced motion, scroll lock, focus trap/return, Escape, active route, safe areas and 44 px targets. Files F/main.jsx, motion.ts, motion.css, styles.css.
3. **Done · Type.** Capture before views. Compare Fraunces and Newsreader with Manrope and DM Sans against green/sand. Trial Fraunces and Manrope first for distinct headings and compact data. Choose after rendering. Self-host subset WOFF2, swap and preload essential weights. Test tabular figures, optical sizing, script scales, 45–75 character measure, Nastaliq Urdu headings, Naskh/Sans Arabic UI and glyph fallbacks. Check glyph maps, shaping, line clipping and offline loads. Files frontend/{package.json,package-lock.json,index.html}, F/styles.css, glass.css, S/*.css, docs/font-test.html and CREDITS.md.
4. **Done · Languages.** Replace custom lookup with i18next page namespaces in one JSON per locale plus glossary files. EN source, Urdu, Punjabi Shahmukhi, Sindhi, Pashto, Saraiki and Balochi in Arabic script. All six translations draft, last two beta/limited. None native-verified. Flag-free endonyms at login and header, badges there and in Settings. Western digits default, optional Eastern Arabic display digits, canonical API numbers unchanged. English fallback, no raw keys. Keep existing EN/UR print pair, offer English plus selected RTL language for other locales. Test all seven across chat, report, PDF, chart and slider direction, saved preferences and refusal safety. Files F/{Auth,main,shared}.jsx, F/locales, F/i18n.js, S/*.jsx, B/chat/{language,scope,service,models,views}.py, existing B/rotation/field_report.py contract, docs/TRANSLATION_REVIEW.md and review CSV. Account and chat migrations 0002_seven_languages approved and applied.
5. **Done · Glass.** Audit every route, auth, public report and overlay in docs/UI_AUDIT.md. Consolidate through F/LiquidGlass.jsx, F/glass.css and F/surface-tokens.css, migrate F/*.jsx, S/*.jsx and related styles. Trial fills .14/.22/.30, blur 16/22/28 px and saturation 1.4/1.6/1.8 over textured sand and forest. Retain rims, highlights and shadows. Avoid stacked blur. Preserve opaque fallback and readable print. Test worst-case AA contrast, low-power mode, unsupported filters and beige visibility on every page.
6. **Done · Chat repair and live verification.** Reproduce before changing behavior. Preserve a sanitized baseline before Task 4 language edits. Trace browser request, headers, body, stream, console and Django logs through auth, CSRF, routing, topic gate, environment presence, official model support, provider request, timeout, quota, parsing and rendering. Local cause confirmed under D46. Add authenticated throttled GET /api/v1/chat/health with configuration and tiny live probe status only. No automatic paid probes on page loads. Distinguish failures and retry from valid refusals. Test mocked success, empty stream, errors, mixed intent, injection, grounding, history, voice and all languages. Verify one real non-private prompt. Files F/api.js, S/Chat.jsx, S/chat.css, B/chat/{views,provider,scope,service,language}.py, B/config/{settings,urls}.py, scripts/smoke_chat.py. Never capture secrets.
7. **Done · Photo timeline.** Shared F/CropTimeline.jsx in S/Planner.jsx and Guide.jsx. Jan–Dec axis with split Rabi ends preserves calendar order. Follow chronological crop stages across December and label inactive months and perennial exceptions. Reconcile all 61 images with calendar and credits before two-size WebP processing. Missing rights or mapping gets an explicit empty state. Files F/assets/crops/{crop}/, crop-stages.json, F/edgeMotion.js, motion tokens, docs/CREDITS.md. Test wrapping, stage order, lazy blur-up, alt text, arrow/Home/End controls, localized value text, RTL and reduced motion.
8. **Done · Rotation comparison.** Implemented CONTEXT formulas in B/rotation/algorithms/comparison.py using scoring.py, B/records/profit.py and owner-scoped B/rotation/{views,serializers}.py, B/config/urls.py. POST /api/v1/rotation-runs/{id}/comparison accepts weights and optional estimate ID, returns per-plan components, missing reasons, confidence, winners and trade-offs. No persisted reranking. F/Comparison.jsx, F/Insights.jsx and S/Planner.jsx render responsive columns, radar, bars, counts and ties. Test every formula, missing data, changing priorities, negative income, incompatible snapshots, infeasible plans and ties.

**Not started · Final checks.** Extend backend/tests and frontend/tests per task. Capture genuine before/after and final page matrix in docs/screenshots/round3 at 360, 768 and 1440 px in English and RTL. Include keyboard, real screen reader, reduced motion, glyph, privacy, contrast and production build checks. Record actual results, limitations, model and root cause in CONTEXT, PLAN, CREDITS and TOPIC_TO_CODE. No claim of live chat or native-language verification without evidence.

### Round 3 Task 1 handoff · 24 December 2026

- Done · D41. Changed frontend/src/screens/{Guide,Intelligence,Planner,Profit,Fields}.jsx, frontend/src/{FieldMap,PlaceSearch}.jsx, places.css, locales/{en,ur}.json, backend/climate/views.py, config/settings.py and rotation/report_views.py. Reused field_report.py unchanged. No new dependencies. Local Django uses AGROSHIFT_PLACE_CONTACT=https://github.com/abdulrehman688/agroshift_ai for this session. Use a valid operator contact in deployment.
- Done · 86 backend tests passed including tests/test_places.py for Urdu, country scope, cache isolation, contact, validation and rate gate. Production build passed. frontend/tests/round3.cjs passed with reduced motion and in a motion-enabled rerun. Real Nominatim searches for Multan and فیصل آباد returned 200, followed by cached repeats. Verified Enter, arrows, Escape, new field draft, no keystroke fetch, Faisalabad/Multan switching, wheat/cotton selection and no page overflow at sampled 360, 768 and 1440 widths. No field changes saved. Faisalabad wheat showed 85.43/100 climate fit, two historical flags and 500 mm catalog demand.
- Done · Updated frontend/tests/field-report.cjs for Guide. Public link read and revoke passed. Six guest axe runs returned no violations. frontend/tests/profit.cjs passed for private bilingual PDF with the existing temporary saved-estimate fixture. Restarted Vite to refresh stale translations. Verified exact selected-crop row and recaptured after repaint. [Planner](screenshots/round3/planner-1440.png), [Guide report](screenshots/round3/report-1440.png), [Urdu report](screenshots/round3/report-ur-360.png), [Guide search](screenshots/round3/guide-search-1440.png), [Field Setup](screenshots/round3/fields-ur-768.png). Screenshots show demo coordinates. Urdu remains machine-drafted. Physical screen-reader verification remains in final QA.
- Done · Task 2 approved and completed separately.

### Round 3 Task 2 handoff · 24 December 2026

- Done · D42. frontend/src/{Navigation.jsx,navigation.css,main.jsx,motion.ts,styles.css,pages.css,motion.css}, screens/intelligence.css and frontend/tests/{navigation,audit}.cjs. Production build passed. No backend changes. Keep 120 ms stagger. Normal entry takes 1.95 s and full reverse exit takes 2.21 s. Reduced motion fades over 140 ms.
- Done · Chromium sampled all 13 entry and reverse exit starts on English desktop and Urdu phone. Verified mirrored offsets, edge alignment, keyboard wrap, Escape, active page, early selection, focus restoration, body lock, 44 px links and unchanged trigger position. Both drawer axe scans passed. Verified fade-only positioning at 360, 768 and 1440 px. The repeat audit reported zero findings in 121 scans including 13 routes in English and Urdu at 360, 768, 1440 and 1920 px after the loading contrast fix. Physical phones and screen-reader verification remain open for final QA.
- Done · [Desktop](screenshots/round3/menu-en-1440.png), [phone RTL](screenshots/round3/menu-ur-360.png), [mid-entry](screenshots/round3/menu-stagger-ur-360.png), [reduced motion tablet](screenshots/round3/menu-reduced-768.png). The prior audit refreshed the Step 4 login, signup and dashboard screenshots. Use [Step 6](screenshots/step6/) for earlier designs. Future non-final page review writes to round3/audit-*.
- Done · Task 3 approved and completed separately.

### Round 3 Task 3 handoff · 24 December 2026

- Done · See D43. Changed frontend/index.html, package.json and lockfile, public/fonts, src/{main.jsx,styles.css,typography.css,screens/intelligence.css}. Four local subsets replace the earlier npm runtime font imports. No backend or language-selection changes. Production build passed.
- Done · [Candidate comparison](screenshots/round3/type-trials.png), [font sheet](font-test.html), [rendered sheet](screenshots/round3/type-seven.png). Run python scripts/check_fonts.py from the repo root with fonttools, brotli and uharfbuzz installed in a verification environment. Run node frontend/tests/font-sheet.cjs with the existing browser test environment. Seven sample sets, 201 Arabic-script letters in context, tabular advances and offline bounds passed. No system fallback detected on the sheet.
- Done · frontend/tests/typography.cjs generated 13 paired screenshots. Default run captures after only. [Login before](screenshots/round3/type-before-login.png) and [after](screenshots/round3/type-after-login.png). Dashboard, Planner and Guide follow screenshots/round3/type-{before|after}-{dashboard|planner|guide}-{en|ur}-{360|1440}.png. Verified real Faisalabad comparison. Fixed the --measure collision and repeated captures. frontend/tests/audit.cjs returned 121 clean scans across login, signup, search and all 13 routes in English and Urdu at 360, 768, 1440 and 1920 px.
- Done · Task 4 implemented under D44. Backend suite passed 93 tests including all seven locale contracts, mocked evidence selection, refusals and offline streaming. Local Chrome passed frontend/tests/languages.cjs with the NASA verification farm in Faisalabad. Checked mirrored login arrow, drawer side, keyboard slider, chart tick order, eight report folds, bilingual PDF creation, chat language, local help replies in the five new languages, saved preference and Eastern digits. Run separately from audit.cjs because both update the same demo account. Parallel execution changed the locale mid-test. Isolated rerun passed.
- Done · frontend/tests/audit.cjs returned 121 English and Urdu scans across 13 routes and supporting screens without findings. Production build succeeded with a 581 kB main chunk before gzip. Review [Pashto report](screenshots/round3/lang-ps-report-360.png) and [Punjabi assistant](screenshots/round3/lang-pa-answer-1440.png). Report captures use lang-CODE-report-WIDTH.png at 360, 768 and 1440. Chat uses 360 and 1440.
- In progress · Human translation and physical device review. See TRANSLATION_REVIEW.md and CSV. All six translations are drafts. Five languages use English for 159 dictionary rows apiece. Task 6 verified live English and Urdu replies. Browser speech availability varies. Task 5 approved.
- Done · Task 5 under D45. frontend/src/LiquidGlass.jsx, glass.css and surface-tokens.css unify all route surfaces. See [audit](UI_AUDIT.md) and [paired gallery](screenshots/round3/glass/README.md). No changes to field data, API, schema or ranking.
- Done · frontend/tests/glass-pages.cjs captured the English Faisalabad demo at 360, 768 and 1440 px. All 13 routes, login, signup, drawer, search and report have paired captures. Two additional entry dialogs have after captures. Map tiles are suppressed during automation. Run from the root with the browser environment in VERIFICATION.md. Default is after. Preserve the baseline rather than regenerating it on the new code.
- Done · Chrome tested rendered text by hiding glyph paint and sampling up to nine background pixels per visible text rectangle. 1,479 sampled rectangles passed, minimum 5.79 to 1 for ordinary text and 5.64 to 1 for large text. This is viewport sampling. It excludes disabled content, native menu choices, map tiles, SVG and offscreen text. Also verified alpha, nested filter exclusion, reduced transparency, simulated absent filter support and two-core mode. English and Urdu audit.cjs reported no findings in 121 scans including keyboard, reduced motion and overflow through 1920 px. Physical device performance and native assistive technology review remain open.
- Done · frontend/tests/glass.cjs checks direct-load preview spacing, selection, motion, opaque fallback, displacement budget and saved run scores at 360, 768, 1560 and 1920 px in English and Urdu. Compare the pinned run with its own API response. The latest dashboard run can differ. Vite production build passed with a chunk size advisory above 500 kB. Task 6 approved.

### Task 6 verification · 2026-12-25

- Done · Sanitized reproduction in CONTEXT. Authentication, CSRF, same-origin routing, DRF and SSE worked. Missing server credentials prevented generation. Fixed an independent Urdu alert rejection and a voice end-state bug.
- Done · D46. Backend chat provider, service, scope, language, views and config updated. Authenticated GET /api/v1/chat/health now returns {"configured":true,"success":true}. Added scripts/smoke_chat.py. No model, schema or ranking change.
- Done · Backend pytest 108 passed with test_chat_health.py, test_languages.py, test_scope.py and test_chat.py. All 21 UI starters checked. Includes mocked provider success, quota, wrong model or access, timeout, malformed or empty content, injection, mixed intent, dose and off-topic refusals, evidence checks, isolation, history and probe limits.
- Done · node --test frontend/tests/chat-stream.test.mjs passed six stream tests. frontend/tests/chat-repair.cjs verified retry identity, saved history, local help in seven languages, offline status and refusal using the Faisalabad demo. Recognition, synthesis and clipboard APIs were simulated. No real microphone or voice quality claim. The script explicitly checks health and waits across the existing message quota window. Run separately from other demo chat tests. Production build passed with a bundle size advisory.
- Done · [Before](screenshots/round3/chat-before.png), [offline and Retry](screenshots/round3/chat-offline-768.png), [refusal](screenshots/round3/chat-safety-1440.png). Local help screenshots [English](screenshots/round3/chat-en-1440.png), [Urdu](screenshots/round3/chat-ur-360.png), [Punjabi](screenshots/round3/chat-pa-768.png), [Sindhi](screenshots/round3/chat-sd-768.png), [Pashto](screenshots/round3/chat-ps-768.png), [Saraiki](screenshots/round3/chat-skr-768.png) and [Balochi](screenshots/round3/chat-bal-768.png).
- Done · Restarted Django with the saved server key. Limited Gemini structured output to supplied evidence IDs after live validation failed. scripts/smoke_chat.py returned ready. Authenticated health passed. frontend/tests/chat-live.cjs matched both rendered answers to saved messages and Field citations, then deleted its demo conversation. [English](screenshots/round3/chat-live-en.png) and [Urdu](screenshots/round3/chat-live-ur.png). Backend suite passed 108 tests. Task 7 delivered under D47.

### Task 7 verification · 2026-12-25

- Done · Checked all 11 crop windows and stage offsets against Android. All 13 crop-calendar.test.mjs tests passed, covering calendar bands, wraparound, 61 image records, credits and derivatives. See [licenses](CREDITS.md).
- Done · frontend/tests/timeline.cjs exercised the Faisalabad demo in Chrome at 360, 768 and 1440 px in English and Urdu. Verified both screens, image decoding, keyboard navigation, draft changes, harvest and inactive months, layout and scoped desktop axe checks. [Planner mobile](screenshots/round3/timeline-planner-ur-360.png), [Guide tablet](screenshots/round3/timeline-guide-en-768.png), [cotton desktop](screenshots/round3/timeline-cotton-7.png).
- Done · timeline-motion.cjs checked mirrored motion, edge return, reduced motion and failed image loading. audit.cjs reported 121 clean automated scans across 13 routes. Physical device and human translation reviews remain open.
- Done · timeline-locales.cjs checked all seven languages at three widths. Added explicit month assertions after reviewing [Sindhi](screenshots/round3/timeline-forage-sd.png) and [Pashto](screenshots/round3/timeline-forage-ps.png). Production build passed with the existing large chunk advisory. No backend changes. Task 8 approved under D48.

### Task 8 verification · 2026-12-25

- Done · D48 and CONTEXT describe comparison-1. Authenticated `POST /api/v1/rotation-runs/{id}/comparison` accepts `{}` for defaults, or a full weight vector from 0 to 5 and optional `estimate_id` UUID scoped to the run. No schema change. Invalid weights return 400, inaccessible runs or estimates 404, stale or incompatible baselines and incompatible estimate versions 409. Unavailable components return null and reasons with HTTP 200.
- Done · Faisalabad request after explicitly dropping the unsupported soil weight
  ```json
  {"weights":{"water":5,"climate":3.5,"soil":0,"erosion":2,"pest":2,"income":0}}
  ```
  Response excerpt
  ```json
  {"version":"comparison-1","confidence":"low","decision":{"winners":["water_saver"],"margin":1.92,"missing":[],"comparisons":[{"against":"soil_builder","differences":{"water":-0.0376,"climate":-0.6034,"erosion":-1.0433,"pest":3.6}}]}}
  ```
  Full response also includes defaults, weights, coverage, soil basis, expert guidance and plans with crops, feasibility, violations, scores, missing reasons, evidence, overall and applicable weighted points and PKR totals.
- Done · [Backend tests](../backend/tests/test_comparison.py) cover all components, missing inputs, ties and switches, incomplete and negative economics, ownership, expired data, incompatible estimates and persistence boundaries. The first test fixture used unnormalized coordinates and correctly triggered 409. Refreshing the fixture from PostgreSQL fixed the mismatch. All 116 tests passed, as did Django checks and strict OpenAPI validation.
- Done · [Chrome test](../frontend/tests/comparison.cjs) exercised the local Faisalabad run at 360, 768 and 1440 px in seven languages. Verified the default block, user-controlled weight removal, switching, evidence, keyboard zero and reset. Scoped mobile axe checks for English and Urdu reported no violations. [Default](screenshots/round3/comparison-default.png) · [English](screenshots/round3/comparison-en-1440.png) · [Urdu mobile](screenshots/round3/comparison-ur-360.png) · [Priority change](screenshots/round3/comparison-switch.png) · [Evidence](screenshots/round3/comparison-evidence.png).
- Done · Production build passed with the existing chunk advisory (main 620.07 kB, 193.29 kB gzip). No live economic assumptions were entered. Profit cases were tested with controlled data.
- In progress · Human review of translations and physical devices. A validated regional SOC reference is still needed for soil health. No automatic change to priorities or data sources is authorized.

## Open questions

1. What final project submission date applies? The attached form provides proposal submission dates by section.




### Step 2 review · 2026-12-22

- Done · Reusable LiquidGlass and glass.css tokens, auth form, planner comparison, EN and draft Urdu RTL strings. See CONTEXT design system and D30. No schema, endpoint, ranking or provider changes.
- Done · [English](screenshots/step2-en.png) and [Urdu](screenshots/step2-ur.png) from Faisalabad run fb0136d8-d3d1-4f1e-8600-a5ebca42ca0a. NASA POWER 2006–2025 complete, soil unavailable. The 4,800 mm four-year cap excludes the current 5,600 mm baseline (60.04), which also fails the soil-builder window. Water-saving uses 4,700 mm (67.38) and soil-building 4,800 mm (66.79). These are estimates.
- Done · Vite production build. Run node frontend/tests/glass.cjs from root against the Step 1 local database with the power.cjs browser environment. This refreshes the two screenshots and returns the demo account to English. Headless Chrome at 360, 768, 1560 and 1920 px in both languages showed no horizontal overflow, no axe WCAG A/AA violations in the comparison and at most two active glass layers. Mouse illumination, reduced motion, border sweep, selecting Current and reduced-transparency contrast passed.
- Not started · Physical mid-range phone profiling, Safari and Firefox validation and human Urdu review. Browser width checks cannot establish device performance or translation quality.
- Done · User approved Step 3 after review.

### Step 3 verification · 2026-12-22

- Done · Integrated Motion and shared springs, route and dialog behavior, native gesture feedback, first-view counters, chart reveals, loading and reduced-motion states. See CONTEXT Motion and D31 for components, parameters and tradeoffs. No changes to the backend, scoring, schema or chatbot scope.
- Done · Vite production build and frontend/tests/motion.cjs. Run with the glass.cjs environment and the Step 1 database. Saved Faisalabad scores settled to 60.04, 67.38 and 66.79. Selection, range spring return, history restoration (613 px before and after), phone-width drag dismissal, RTL range keys, Escape focus return and live reduced-motion switching passed.
- Done · frontend/tests/audit.cjs with AUDIT_FARM set to NASA verification and AUDIT_FIELD to Faisalabad. Chrome reduced motion, EN and UR, 13 routes at 360, 768 and 1440 px plus login and search. 80 automated scans with no findings after fixing a 139 px dashboard overflow and waiting for the destination heading during route changes.
- Done · frontend/tests/pacing.cjs. Chrome emulated 390 × 844 touch viewport, CPU slowed 4×, 1.1 s of requestAnimationFrame samples on selecting Current. Average improved from 36.1 to 53.8 fps with median 16.7 ms and 95th percentile 16.8 ms after optimization. A flat convergence curve has zero bounding height, so check SVG path length and completion of stroke reveal. This passed. This sample cannot establish sustained device performance.
- Not started · Physical mid-range phone testing against the 60 fps target, Safari and Firefox review and exact loading geometry across all data states. The native range and forecast strip use spring edge resistance, the bottom sheets use Motion drag. The second rain series starts 70 ms after the first.
- Done · Step 4 approved.

### Step 4 delivery · 2026-12-22

- Done · Landing, login, signup, Dashboard, Fields, Planner, Alerts, Water and canal, What-If, Guide, Studio, Records, Market, Chat, Help and Settings. See CONTEXT Step 4 and D32. [Photography](CREDITS.md) is illustrative. Task 7 expanded the original single photograph with the credited Android collection under D47.
- Done · Production Vite build. From the workspace root use the Step 3 audit environment with PAGE_REVIEW=1 and node frontend/tests/audit.cjs. Final Chrome audit returned 121 scans and zero findings. Includes 13 routes × two languages × four widths (360, 768, 1440, 1920), 16 auth scans and one search scan. Reduced motion, overflow, headings, planner traces and keyboard checks included. Map tile requests are stubbed during audit. Saved Faisalabad data came from NASA verification. Expired Open-Meteo and unavailable soil remain labeled.
- Done · Inspected selected captures and corrected phone navigation spacing, weather alignment and tablet chat overlap. [English phone](screenshots/step4-dashboard-en-360.png), [Urdu tablet](screenshots/step4-dashboard-ur-768.png), [desktop](screenshots/step4-dashboard-en-1440.png).
- Changed · The field editor stacks below the map on smaller widths. Stress testing stays in What-If. Step 5 refusal behavior and E1/E2 reports, estimates and break-even markers are separate gates.
- Not started · Exhaustive loading, empty and failure state testing, physical device, screen reader, Safari, Firefox and human Urdu review remain for QA. Browser scans do not certify all translations or live external services.
- Done · Step 5 approved.

### Step 5 verification · 2026-12-22

- Done · Local scope gate, provider instructions, evidence checks, dotenv configuration and localized refusal treatment. See CONTEXT Step 5 and D33. No credentials committed.
- Done · From backend run pytest tests/test_chat.py tests/test_scope.py. 51 passed including multilingual topic routing, mixed requests, injection, chemical restrictions, app help, no provider calls for local responses, missing evidence, drift, citations, disconnect recovery, permissions and rate limiting. Provider behavior was mocked.
- Done · Vite build passed. With the Step 4 disposable demo environment run node frontend/tests/scope.cjs. At 360 px Chrome showed checked English, Urdu, Punjabi and Sindhi refusals with correct direction and no page overflow. Test-created conversation removed.
- In progress · Live connectivity verified under Task 6. Wider relevance and native language review remain open. Five other languages have automated and local checks only.
- Done · Step 6 approved.

### Step 6 handoff · 24 December 2026

- Done · [QA report and 90 screenshots](STEP6_QA.md). Production build passed. Backend 80 passed. Chrome 121 scans with zero findings on the corrected build. Crop Guide delay, outage, empty and recovery tested in EN and UR.
- Done · Mobile login Lighthouse performance 90 and accessibility 100. Desktop 100 and 100. Fixed late photo discovery and detached glass event handling. See D34.
- Blocked · Physical phone and spoken screen reader validation need a device and human review. Native Urdu proofreading, cross-browser review and broader data failure coverage remain open. Numeric scores are lab measurements only.
- Changed · E1 approved after Step 6. E2 remains separate. No schema or algorithm changes in this step.

### E1 handoff · 24 December 2026

- Done · See CONTEXT D35 and E1.1. Applied rotation.0002_report_share, checked migration parity, rebuilt frontend and reloaded the local server and worker. Run Django migrate before deployment. No new runtime dependencies.
- Done · Under /api/v1, GET rotation-runs/{id}/field-report?crop=wheat returns both languages in a single report. POST to the same URL creates a 24-hour redacted snapshot returning id, token once and expires. GET rotation-runs/{id}/shares lists active shares, DELETE report-shares/{id} revokes. Anonymous POST shared-report accepts a token in JSON and returns the redacted report or 404. All write operations except the credential-free read exchange require owner session and CSRF. The original PDF is unchanged.
- Done · 82 backend tests passed including tests/test_field_report.py. Verified partial evidence, unsupported crop, owner isolation, location mismatch, redaction, revocation, expiry and nitrogen units. Checked both heap sequences for all eleven catalog crops against the saved Faisalabad run. Oats and alfalfa have no modeled climate-fit stage hazard. Alfalfa can still have waterlogging risk.
- Done · frontend/tests/field-report.cjs on the Step 4 demo environment verified wheat/cotton switching, export, temporary anonymous read and 404 after revoke. Six guest axe checks at 360, 768 and 1440 px EN/UR found no violations or horizontal overflow. Reviewed rendered pages from the [eight-page A4 sample](Faisalabad-wheat.pdf), with embedded Noto Sans Arabic. Browser print uses Save as PDF. Sample includes public demo coordinates. Area, soil and fresh forecasts were unavailable. No simulated soil was supplied.
- Review · Blank layer markers are intentional. Confirm native Urdu phrasing and print settings on target devices. Expired rows remain stored until deleted. Links created on localhost are local. No guest capability remains active from testing.
- Done · E2 approved under D36. Earlier manual QA items remain open.

### E2 handoff · 24 December 2026

- Done · D36 approved manual assumptions and optional ranking. Market → Profit estimator → Save estimate → Records → Saved estimates → Field report PDF. Use a current baseline comparison. Select the intended private estimate before printing. Check the date and crop list. Public links never include it.
- Done · backend/records/models.py and records.0002_profit_estimate add RotationRun 1 → many Estimate (UUID, run FK cascade, payload JSON, created). Migration applied locally. Run migrate on deployment. No new packages or changes to FarmRecord totals. backend/records/estimates.py and config/urls.py scope the run, quote and cost to the authenticated field owner. GET /api/v1/fields/{id}/estimates lists saved snapshots newest first. POST previews by default, save=true persists with 201 and adds id and created. Archived comparisons require refresh. Invalid inputs return 400, foreign objects 404.
- Done · Example POST body below uses artificial unit-test numbers only. A zero sensitivity yields the same −10 PKR/acre and −20 PKR/field in each case when evidence exists. Response includes version, assumptions, climate, confidence, disclaimer, results.wheat (groups, neighbors, factors and cases) and ranking=null. Optional item keys quote_id and cost_id resolve recorded amounts. Optional hot, dry and price_pct, yield_pct, cost_pct change the scenario. To rank, send rank=true and weights with profit, water and soil. Ranking returns feasible and excluded counts, normalized weights, top sequences and GA trace.

```json
{"run":"fb0136d8-d3d1-4f1e-8600-a5ebca42ca0a","date":"2026-12-24","area":2,"items":[{"crop":"wheat","yield_kg":10,"sensitivity":0,"price":40,"kg_per_unit":20,"cost":30}]}
```

- Done · Course mapping and formulas in CONTEXT E2. backend/records/profit.py connects climate features, KNN, K-Means, BFS, heap and GA. frontend/src/screens/Profit.jsx, profit.css, Ledger.jsx, WhatIf.jsx, Intelligence.jsx and locales/en.json and ur.json implement the bilingual controls, evidence, history and export.
- Done · 85 backend tests passed including tests/test_profit.py for arithmetic, break-even, losses, missing evidence, singleton groups, ties, normalization, reproducibility, hotter/drier execution, isolation, persistence, duplicate allocation and actual ledger parity. Production frontend build passed.
- Done · frontend/tests/profit.cjs on the E1 demo environment used real Faisalabad NASA POWER 2006–2025, analog observations through 16 December 2026 and synthetic economics. All nine crops returned estimates. The opt-in run covered 1,798 of 3,081 valid plans. Unit sensitivity wheat expected factor changed from 0.9722 to 0.9418 under both switches. Verified keyboard price sensitivity including zero, ranking initially off, EN/UR direction and no page overflow at 360/768/1440 px. Browser storage requests used a temporary fixture after live previews to protect the demo ledger. Database writes tested separately. Printed 18 sections across both languages and inspected rendered Urdu output. Set PROFIT_PDF to a local test path for a copy.
- In progress · Human review of Urdu wording and field assumptions. Confirm crop-to-record matching, unit conversion, sensitivity and recurring cost assumptions with a local expert before use. No validated yield-response curve, official prices or economic forecast. The same baseline year analogs can span different crop seasons. Earlier physical device and deployment checks remain open.
