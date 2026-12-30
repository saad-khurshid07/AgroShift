# GitHub and Vercel deployment preparation

Status: **Free Neon Postgres connected to Production; Django integration fix in progress**, 30 December 2026. GitHub: https://github.com/saad-khurshid07/AgroShift. Latest source commit 183b865 was on `main` before the current settings change. No paid plan or migration of existing Android/Render data.

## Repository and local folder status

- The public GitHub repository is `https://github.com/saad-khurshid07/AgroShift`. Local `main` and GitHub `main` were synchronized at 183b865 before the current deployment fix. Current code/docs changes must be tested and pushed before redeploying.
- The local folder can run on this Windows machine with its separately installed `AgroShiftRuntime`, PostgreSQL data and ignored local environment. A fresh clone does not include those machine-specific dependencies, database contents, credentials or environment files; follow README setup and provide local values.
- Added the project README and line-ending rules.
- Expanded `.gitignore` for environment variants, Vercel metadata, credentials, logs and database backups. Keep `.env.example` without secrets.
- Retain seed catalogs, attribution, source code and reference fixtures. Do not upload the local PostgreSQL database, private chat history or the local demo password.
- `scripts/check_publication.py` passed for 776 candidate files (132.2 MiB): no recognized credentials, configured local secret values, private environment files or files at/above 100 MiB. This targeted check does not replace final staged review.
- Root `vercel.json` configures the Vite frontend and Django API with same-origin rewrites and a one-instance 1 GiB worker. The daemon's root is `.` because `Dockerfile.worker` is in the repository root; this resolves the reported `INVALID_DAEMON_ROOT`. `Dockerfile.worker` copies `backend/` and shared `data/seeds/v1` and runs `manage.py run_data_worker`. Remote build acceptance is pending.

## Proposed hosting layout

Preserve React/Vite, Django, PostgreSQL and the existing `run_data_worker` consumer. Vercel currently documents [Services](https://vercel.com/docs/services) for frontend/backend routing and [Daemons](https://vercel.com/docs/daemons) for continuously running workers. Confirm these features are available in the target Hobby account before generating the final configuration.

1. Vercel frontend service builds `frontend/` with `npm ci` and `npm run build`, serving `dist/`.
2. A Django service exposes the existing `/api/v1/` routes at the same public origin. Preserve session cookies, CSRF and streaming responses. Do not point the production app at localhost or the unrelated Android backend.
3. One worker daemon consumes jobs from the same new PostgreSQL database. Include `backend/` and `data/seeds/v1/` in both API and worker artifacts: the catalog resolves the seed path outside the backend directory.
4. Use a new free PostgreSQL project for the web demo, subject to account availability and its quota. Keep the existing Android/Neon database untouched. Obtain explicit target confirmation before migrations or fixtures are applied remotely.
5. Configure production environment values through the hosting service. Disable debug. Set a fresh secret, exact allowed hosts, CSRF origins, verified HTTPS forwarding, database TLS and backend-only Gemini credentials. Confirm free Gemini quota before enabling live chat.

Deployment integration uses root `vercel.json`, a worker Dockerfile, the configured Django WSGI entrypoint, environment-based PostgreSQL TLS/proxy configuration and packaging tests. These are deployment additions; domain schemas and algorithm behavior are unchanged. A new production-server library or alternate hosting arrangement must be recorded and reviewed under the living-docs rule.

## Free-tier limit

The [Vercel Daemon limits](https://vercel.com/docs/daemons/limits) checked on 29 December 2026 list Hobby quotas of 5 active CPU-hours and 420 GB-hours of provisioned memory per month, with 1 or 2 GiB instances. Hobby daemons stop when either quota is reached and restart eligibility resets the next month. A continuously provisioned 1 GiB worker consumes 420 GB-hours in 17.5 days; a 2 GiB worker reaches it in 8.75 days, before considering other usage. Therefore this proposal is a quota-limited demo, not a promise of uninterrupted monthly availability. Stop the worker between demonstrations if appropriate, and display unavailable job processing honestly. Do not upgrade or subscribe without approval.

## Publication and acceptance gates

- Done: GitHub account and public repository creation authorized by user; initial `main` branch and README verified on GitHub after an HTTP/2 reset. Keep local secret and chat keys private.
- Done: Vercel deployment configuration and worker-root fix are published at cf10b8c. Source and local folder configuration agree.
- Blocked: separate PostgreSQL project and production environment variables are not configured. Existing Android/Neon database remains untouched.
- Not started: Vercel remote build, isolated database initialization, environment configuration, production-domain CSRF/session tests and complete HTTPS smoke test.
- Not started: test the actual HTTPS URL for registration/login, ownership isolation, place search, Faisalabad data retrieval, comparison, scenario, Gemini safety/fallback, report PDF and records. Verify the worker heartbeat and stream delivery. Do not call the full app deployed after only a static build succeeds.
- Not started: record the repository URL, public application URL, commit ID, actual quota constraints and smoke-test results in both living documents.

## Current deployment failure · 30 December 2026

Vercel's exact latest error was `Set DJANGO_SECRET_KEY.` while loading `backend/manage.py`. The project had no environment variables. User approved generation and storage of a Django secret in Vercel. The environment is now being configured; no key is stored in source control or chat. Full deployment remains pending until a new build succeeds.

## Neon database integration · 30 December 2026

The user approved the marketplace terms/data-sharing notice and the free plan. Created `neon-copper-engine` in `iad1`, disabled Managed Better Auth and Realtime, and linked it to the `agroshift` project for Production only. Neon integration variables are Vercel secrets, including `POSTGRES_DATABASE`, `POSTGRES_PGDATABASE`, `POSTGRES_USER`, `POSTGRES_PGUSER`, `POSTGRES_PASSWORD`, `POSTGRES_PGPASSWORD`, `POSTGRES_HOST`, `POSTGRES_PGHOST`, and `POSTGRES_URL`. Database name/user/password/host values were not copied into docs. Django needs `POSTGRES_DATABASE`/`POSTGRES_PGDATABASE` aliases; port defaults to 5432. Set `POSTGRES_SSLMODE=require` in Vercel and deploy only after the settings update is pushed. The database is empty until Django migrations and `agroshift_catalog_v1` fixture are applied.

## Vercel folder-drop daemon root correction · 30 December 2026

The user's Vercel folder-drop log showed 380 files and `[INVALID_DAEMON_ROOT]`: it looked for `backend/Dockerfile.worker`. The earlier local edit had changed API root accidentally. Correct config is API `root: backend/`; worker daemon `root: .`, `entrypoint: Dockerfile.worker`. Local resolution and `.vercelignore` checks passed. Commit cf10b8c containing this fix is published and verified by GitHub API. Redeploy the GitHub `main` commit (or redrop the corrected root project folder) and check that the worker error disappears; a successful Vercel build is not yet observed.

## Django settings discovery · 30 December 2026

After the root fix, Vercel reported `DJANGO_SETTINGS_FAILED` reading `backend/manage.py`. Production settings explicitly fail with `Set DJANGO_SECRET_KEY.` if Vercel doesn't supply it while Django discovers the WSGI app. Add a newly generated secret in Vercel Project Settings → Environment Variables for the API/web runtime; never add it to Git. Also configure a separate PostgreSQL database with POSTGRES_DB, POSTGRES_USER, POSTGRES_PASSWORD, POSTGRES_HOST and POSTGRES_PORT. The current project settings do not read DATABASE_URL. Set `POSTGRES_SSLMODE=require` when supported by the chosen managed PostgreSQL service. Set `DJANGO_DEBUG=0`, `DJANGO_ALLOWED_HOSTS` and `DJANGO_CSRF_TRUSTED_ORIGINS` to the exact deployment host(s). Set `DJANGO_TRUST_PROXY=1` only after confirming Vercel forwards the expected `X-Forwarded-Proto` value. Set the same database and worker-relevant environment variables on both API and worker. Environment state and detailed underlying exception were not visible here; these are configuration requirements to check, not proof that a specific variable was omitted.
