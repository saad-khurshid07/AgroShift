# AgroShift

**Crop Rotation Planner Using NASA Climate Data (Web)** — SE-314L.

AgroShift compares current, water-saving and soil-building crop rotations over four years (eight Rabi/Kharif seasons). It presents real climate evidence, confidence and algorithm traces alongside field records, historical risks, forecast alerts, scenario analysis, reports and a farming-focused Gemini assistant.

## Stack

- React, Vite, Leaflet, Recharts and Motion.
- Python, Django, Django REST Framework and PostgreSQL.
- NumPy, pandas and scikit-learn: KNN, K-Means, decision trees, BFS, priority queues and a reproducible genetic algorithm.
- NASA POWER, Open-Meteo and SoilGrids/ISRIC. Market figures are clearly labeled sample or manual data.

## Run locally

Use Python 3.12+, Node 22+ and PostgreSQL. Install dependencies:

```sh
python -m pip install -r backend/requirements.txt
npm --prefix frontend ci
```

Configure the backend environment following [the living plan](docs/PLAN.md#phase-1-local-setup). Copy `backend/.env.example` to `backend/.env` and supply local database settings. Set `DJANGO_DEBUG=1` for local development only. Gemini credentials are optional; without a key the assistant displays its fallback.

From `backend/`, initialize a new local database:

```sh
python manage.py migrate
python manage.py loaddata agroshift_catalog_v1
```

Run these in separate terminals:

```sh
# Terminal 1, from backend/
python manage.py runserver 127.0.0.1:8000
# Terminal 2, from backend/ with the same environment
python manage.py run_data_worker
# Terminal 3, from the repository root
npm --prefix frontend run dev
```

Open the Vite URL. The worker is required for climate retrieval, rotation comparisons and scenarios. `scripts/start_local.ps1` is an optional launcher for this project's previously installed Windows runtime; it is not a general dependency installer.

## Verification

```sh
# From backend/ with an isolated PostgreSQL test database
python -m pytest -q
# From the repository root
node --test frontend/tests/*.test.mjs
npm --prefix frontend run build
```

See [verification guidance](docs/VERIFICATION.md), [the course mapping](docs/TOPIC_TO_CODE.md) and the latest test results in [PLAN.md](docs/PLAN.md). Browser tests require a disposable account and their documented environment.

## Hosting status

The source is published at [saad-khurshid07/AgroShift](https://github.com/saad-khurshid07/AgroShift). The Vercel configuration is included, but no working public application URL is verified yet. A separate PostgreSQL database and production environment variables still need configuration. See [deployment status and remaining requirements](docs/DEPLOYMENT.md). Publishing only the static frontend does not run the API, PostgreSQL or worker.

## Data and attribution

Missing evidence stays missing. Climate scores and manual profit scenarios are estimates, not field guarantees. Consult a local agricultural expert; the assistant does not provide fertilizer or pesticide doses. Regional translations include machine drafts awaiting human review.

Preserve [photo/font credits and licenses](docs/CREDITS.md), source metadata and confidence labels. Project decisions and provenance are recorded in [CONTEXT.md](docs/CONTEXT.md). Private environment files, database backups and authentication credentials must not be committed.
