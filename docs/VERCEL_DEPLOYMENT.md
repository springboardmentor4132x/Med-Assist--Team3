# Deploy MedAssist AI on Vercel

Use the **repository root** as the Vercel project's Root Directory. The root `vercel.json` selects FastAPI, `.python-version` selects Python 3.12, and `main.py` exports the existing application. The build installs the locked frontend dependencies and builds React. FastAPI serves page refreshes through the built SPA document, while Vercel promotes the `/assets` StaticFiles mount to its CDN. API paths and the frontend share one origin; leave `VITE_API_BASE_URL` unset.

## Database and environment

Connect a **new, empty PostgreSQL database** using a Vercel Marketplace integration or an existing authorized database. Use separate databases for previews and production. Do not upload a local SQLite database or import real patient records for an internship demonstration.

Set these variables for every deployment environment being used:

| Variable | Value |
| --- | --- |
| `ENVIRONMENT` | `production` |
| `DEBUG` | `false` |
| `SEED_DEMO_USERS` | `false` |
| `JWT_SECRET_KEY` | A private random secret of at least 32 characters, stored only in Vercel environment settings |
| `DATABASE_URL` | The provider's PostgreSQL connection string, with its required TLS settings; use a pooled URL when offered |
| `CORS_ORIGINS` | The exact HTTPS application origin if cross-origin clients are needed; same-origin browser requests do not require a separate API origin |

Provider URLs using `postgres://` or `postgresql://` select the installed psycopg driver automatically. On Vercel, database connections are returned to the provider's pooler after use and connection-local prepared statements are disabled. A transaction-scoped Postgres advisory lock serializes schema initialization when several instances start together.

Vercel deployments reject local SQLite, development mode, debug mode, the default JWT secret and seeded demo accounts. The database starts without the public development login accounts. Register a new application account through the deployed site; administrator access requires deliberate provisioning by the project owner.

## Deployment workflow

1. Connect the correct Vercel account/team and link this repository at its root.
2. Connect the database and set the environment variables above. Keep secrets out of Git and chat.
3. Create a preview deployment and wait for its build to complete.
4. Check `/health`, then registration, sign-in, medical-history save/reload, symptom assessment, predictions, risk, recommendations, all report types and their downloads, analytics, ownership restrictions and logout.
5. Open `/dashboard`, `/reports` and `/analytics` directly and refresh them. An unknown API route must return a JSON error, and a missing JavaScript asset must return 404.
6. Repeat the approved concurrent-user checks against isolated hosted test data, including PostgreSQL persistence across instance restarts. Monitoring and the in-memory registration limiter are process-local; they do not aggregate across serverless instances.
7. Promote the verified deployment to production. Do not enable paid features or change billing plans as part of a free internship demo.

Runtime dependencies are pinned in the root `requirements.txt`, compiled from `requirements.in`. Training tools, test tools and pandas are excluded from the deployed environment; the bundled prediction model and its required data files remain included. Development and dataset rebuilding continue to use `backend/requirements.txt`.

`.vercelignore` keeps local databases, environment files, virtual environments, frontend dependency folders, tests and raw training CSVs out of the upload. Function exclusions also omit frontend source and CDN assets from the Python bundle while retaining the SPA HTML and model artifacts. Confirm the actual function size and cold-start behavior in the Vercel build; standard Python functions have an uncompressed size limit.

References: [Vercel FastAPI](https://vercel.com/docs/frameworks/backend/fastapi), [Python runtime](https://vercel.com/docs/functions/runtimes/python), [Postgres integrations](https://vercel.com/docs/postgres).
