# GitHub and Vercel deployment preparation

Status: **Initial source published; application not deployed**, 30 December 2026. User requested public GitHub, a Vercel demo and free services only. Repository: https://github.com/saad-khurshid07/AgroShift. No paid plan or migration of the existing Android/Neon data.

## Prepared locally

- The initial source commit 06ea5e9 is published on `main` and verified using GitHub's API. Vercel deployment-package/docs commit is staged; awaiting push.
- Added the project README and line-ending rules.
- Expanded `.gitignore` for environment variants, Vercel metadata, credentials, logs and database backups. Keep `.env.example` without secrets.
- Retain seed catalogs, attribution, source code and reference fixtures. Do not upload the local PostgreSQL database, private chat history or the local demo password.
- `scripts/check_publication.py` passed for 776 candidate files (132.2 MiB): no recognized credentials, configured local secret values, private environment files or files at/above 100 MiB. This targeted check does not replace final staged review.
- Root `vercel.json` configures the Vite frontend and Django API with same-origin rewrites and a one-instance 1 GiB worker. `Dockerfile.worker` copies `backend/` and its shared `data/seeds/v1` and runs `manage.py run_data_worker`. Production TLS and HTTPS proxy handling use explicit environment settings. Remote build acceptance is pending.

## Proposed hosting layout

Preserve React/Vite, Django, PostgreSQL and the existing `run_data_worker` consumer. Vercel currently documents [Services](https://vercel.com/docs/services) for frontend/backend routing and [Daemons](https://vercel.com/docs/daemons) for continuously running workers. Confirm these features are available in the target Hobby account before generating the final configuration.

1. Vercel frontend service builds `frontend/` with `npm ci` and `npm run build`, serving `dist/`.
2. A Django service exposes the existing `/api/v1/` routes at the same public origin. Preserve session cookies, CSRF and streaming responses. Do not point the production app at localhost or the unrelated Android backend.
3. One worker daemon consumes jobs from the same new PostgreSQL database. Include `backend/` and `data/seeds/v1/` in both API and worker artifacts: the catalog resolves the seed path outside the backend directory.
4. Use a new free PostgreSQL project for the web demo, subject to account availability and its quota. Keep the existing Android/Neon database untouched. Obtain explicit target confirmation before migrations or fixtures are applied remotely.
5. Configure production environment values through the hosting service. Disable debug. Set a fresh secret, exact allowed hosts, CSRF origins, verified HTTPS forwarding, database TLS and backend-only Gemini credentials. Confirm free Gemini quota before enabling live chat.

Deployment integration may require `vercel.json`, a worker Dockerfile, a production entrypoint, environment-based PostgreSQL TLS/proxy configuration and packaging tests. These are deployment additions; do not change domain schemas or algorithm behavior. A new production-server library or alternate hosting arrangement must be recorded and reviewed under the living-docs rule.

## Free-tier limit

The [Vercel Daemon limits](https://vercel.com/docs/daemons/limits) checked on 29 December 2026 list Hobby quotas of 5 active CPU-hours and 420 GB-hours of provisioned memory per month, with 1 or 2 GiB instances. Hobby daemons stop when either quota is reached and restart eligibility resets the next month. A continuously provisioned 1 GiB worker consumes 420 GB-hours in 17.5 days; a 2 GiB worker reaches it in 8.75 days, before considering other usage. Therefore this proposal is a quota-limited demo, not a promise of uninterrupted monthly availability. Stop the worker between demonstrations if appropriate, and display unavailable job processing honestly. Do not upgrade or subscribe without approval.

## Publication and acceptance gates

- Done: GitHub account and public repository creation authorized by user; initial `main` branch and README verified on GitHub after an HTTP/2 reset. Keep local secret and chat keys private.
- In progress: commit and push the deployment settings and current handoff docs.
- Blocked: Vercel device authorization and creation of a separate free PostgreSQL project. Existing Android/Neon database remains untouched.
- Not started: Vercel remote build, isolated database initialization, environment configuration, production-domain CSRF/session tests and complete HTTPS smoke test.
- Not started: test the actual HTTPS URL for registration/login, ownership isolation, place search, Faisalabad data retrieval, comparison, scenario, Gemini safety/fallback, report PDF and records. Verify the worker heartbeat and stream delivery. Do not call the full app deployed after only a static build succeeds.
- Not started: record the repository URL, public application URL, commit ID, actual quota constraints and smoke-test results in both living documents.
