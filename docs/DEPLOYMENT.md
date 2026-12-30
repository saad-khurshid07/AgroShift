# GitHub and Vercel deployment preparation

Status: **Production API seed-bundle fix in progress**, 30 December 2026. The earlier login-table failure is fixed. GitHub: https://github.com/saad-khurshid07/AgroShift. Latest deployed source before this fix is `32d6b10`. No paid plan or migration of existing Android/Render data.

## Repository and local folder status

- The public GitHub repository is `https://github.com/saad-khurshid07/AgroShift`. Local `main` and GitHub `main` are synchronized at `32d6b10`.
- The local folder can run on this Windows machine with its separately installed `AgroShiftRuntime`, PostgreSQL data and ignored local environment. A fresh clone does not include those machine-specific dependencies, database contents, credentials or environment files; follow README setup and provide local values.
- Added the project README and line-ending rules.
- Expanded `.gitignore` for environment variants, Vercel metadata, credentials, logs and database backups. Keep `.env.example` without secrets.
- Retain seed catalogs, attribution, source code and reference fixtures. Do not upload the local PostgreSQL database, private chat history or the local demo password.
- `scripts/check_publication.py` passed for 776 candidate files (132.2 MiB): no recognized credentials, configured local secret values, private environment files or files at/above 100 MiB. This targeted check does not replace final staged review.
- Root `vercel.json` configures the Vite frontend and Django API with same-origin rewrites and a one-instance 1 GiB worker. The daemon's root is `.` because `Dockerfile.worker` is in the repository root. Worker startup applies Django migrations, loads `agroshift_catalog_v1`, then runs `manage.py run_data_worker`. Vercel rejected an include glob traversing outside the backend service root. The backend now carries a byte-for-byte mirror of canonical `data/seeds/v1`; the API bundles `backend/data/seeds/v1/**` and reads that path.

## Current hosting layout

Preserve React/Vite, Django, PostgreSQL and the existing `run_data_worker` consumer. Vercel Services route frontend/backend traffic; the deployed daemon runs the background worker.

1. Vercel frontend service builds `frontend/` with `npm ci` and `npm run build`, serving `dist/`.
2. A Django service exposes the existing `/api/v1/` routes at the same public origin. Preserve session cookies, CSRF and streaming responses. Do not point the production app at localhost or the unrelated Android backend.
3. One worker daemon consumes jobs from the same new PostgreSQL database. Include `backend/` and `data/seeds/v1/` in both API and worker artifacts: the catalog resolves the seed path outside the backend directory.
4. Use the separately provisioned Neon free PostgreSQL project for the web demo. Keep the existing Android/Render database untouched. The worker applies migrations and the catalog fixture at startup.
5. Production environment values are configured in Vercel. Debug is disabled; secret, host/CSRF, proxy and database TLS settings stay out of source. Gemini has no confirmed production key and must use the existing honest fallback until configured.

Deployment integration uses root `vercel.json`, a worker Dockerfile, the configured Django WSGI entrypoint, environment-based PostgreSQL TLS/proxy configuration and packaging tests. These are deployment additions; domain schemas and algorithm behavior are unchanged. A new production-server library or alternate hosting arrangement must be recorded and reviewed under the living-docs rule.

## Free-tier limit

The [Vercel Daemon limits](https://vercel.com/docs/daemons/limits) checked on 29 December 2026 list Hobby quotas of 5 active CPU-hours and 420 GB-hours of provisioned memory per month, with 1 or 2 GiB instances. Hobby daemons stop when either quota is reached and restart eligibility resets the next month. A continuously provisioned 1 GiB worker consumes 420 GB-hours in 17.5 days; a 2 GiB worker reaches it in 8.75 days, before considering other usage. Therefore this proposal is a quota-limited demo, not a promise of uninterrupted monthly availability. Stop the worker between demonstrations if appropriate, and display unavailable job processing honestly. Do not upgrade or subscribe without approval.

## Publication and acceptance gates

- Done: GitHub account and public repository creation authorized by user; initial `main` branch and README verified on GitHub after an HTTP/2 reset. Keep local secret and chat keys private.
- Done: Vercel deployment configuration and worker-root fix are published. Current production `https://agroshift-sooty.vercel.app` is Ready at commit `32d6b10`.
- Done: separate free PostgreSQL project and production environment are configured. Existing Android/Render database remains untouched.
- Done: live CSRF returned HTTP 200. Before the fix, login returned HTTP 500 because `accounts_user` was missing. After deployment, a same-origin nonexistent-account login returned the expected HTTP 401 `invalid_credentials`, confirming auth now reaches the database. No user was created by this probe.
- Blocked pending deploy: runtime logs show API failures because seed JSON files were absent from the function bundle (`FileNotFoundError` for `/var/data/seeds/v1/...`). A generated deployment hostname also raised `DisallowedHost`. `vercel.json` now includes seeds relative to the backend service root; Django now trusts only the exact `VERCEL_URL` host and its HTTPS CSRF origin in addition to configured stable hosts. Two focused settings tests pass. Recheck data-dependent pages after deployment.
- Done: recorded repository URL, public application URL, current source deployment commit, free-worker quota and live authentication smoke-check result in both living documents.

## Earlier deployment failure · 30 December 2026

Vercel's initial error was `Set DJANGO_SECRET_KEY.` while loading `backend/manage.py`. The user approved generation and storage of a Django secret in Vercel. This was corrected; no key is stored in source control or chat.

## Neon database integration · 30 December 2026

The user approved the marketplace terms/data-sharing notice and the free plan. Created `neon-copper-engine` in `iad1`, disabled Managed Better Auth and Realtime, and linked it to the `agroshift` project for Production only. Neon integration variables are Vercel secrets, including `POSTGRES_DATABASE`, `POSTGRES_PGDATABASE`, `POSTGRES_USER`, `POSTGRES_PGUSER`, `POSTGRES_PASSWORD`, `POSTGRES_PGPASSWORD`, `POSTGRES_HOST`, `POSTGRES_PGHOST`, and `POSTGRES_URL`. Database name/user/password/host values were not copied into docs. Django needs `POSTGRES_DATABASE`/`POSTGRES_PGDATABASE` aliases; port defaults to 5432. Set `POSTGRES_SSLMODE=require` in Vercel. The worker startup now applies Django migrations and loads the versioned catalog fixture before it accepts jobs. This is limited to the separate web-demo database.

## Vercel folder-drop daemon root correction · 30 December 2026

The user's Vercel folder-drop log showed 380 files and `[INVALID_DAEMON_ROOT]`: it looked for `backend/Dockerfile.worker`. The earlier local edit had changed API root accidentally. Correct config is API `root: backend/`; worker daemon `root: .`, `entrypoint: Dockerfile.worker`. Local resolution and `.vercelignore` checks passed. Commit cf10b8c containing this fix is published and verified by GitHub API. Redeploy the GitHub `main` commit (or redrop the corrected root project folder) and check that the worker error disappears; a successful Vercel build is not yet observed.

## Django settings discovery · 30 December 2026

After the root fix, Vercel reported `DJANGO_SETTINGS_FAILED` reading `backend/manage.py`; production settings require `DJANGO_SECRET_KEY`. The user approved generating and storing it in Vercel. Database aliases were added and tested. Exact values remain out of Git and docs.

## Sign-in database failure · 30 December 2026

The live `/api/v1/auth/csrf` returned HTTP 200. Vercel logs showed the sign-in POST returned HTTP 500 because `accounts_user` did not exist in the isolated production database. `Dockerfile.worker` now runs migrations and loads `agroshift_catalog_v1` before starting the queue consumer. Commit `32d6b10` deployed Ready. A same-origin invalid-account login check returned HTTP 401 `invalid_credentials`, confirming the missing-table error is fixed. The probe did not create a user.

## Change Log

- 2026-12-30 — Diagnosed deployed sign-in failure as an uninitialized Neon database and added worker startup migration plus catalog loading. Affected: `Dockerfile.worker`, deployment initialization and smoke-test steps.
- 2026-12-30 — Deployed commit `32d6b10` and confirmed Vercel Ready; live login now returns expected HTTP 401 for a nonexistent account instead of HTTP 500. Updated hosting status and remaining smoke-test gates.
- 2026-12-30 — Runtime logs showed data-dependent API failures because versioned seed JSON was absent from the Django bundle, plus generated Vercel hostnames outside `ALLOWED_HOSTS`. Changed the include glob and added exact `VERCEL_URL` host/CSRF support with regression tests. Deploy and feature checks pending.
- 2026-12-30 — Vercel rejected the `../data/seeds/v1/**` glob because traversal outside the function directory is invalid. Superseded that include-path choice with a backend-local seed mirror; a regression test requires byte equality with canonical seed files. Deploy and feature checks pending.
