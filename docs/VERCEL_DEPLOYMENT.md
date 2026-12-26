# Deploy MedAssist AI on Vercel

Use the **repository root** as the Vercel project's Root Directory. The root `vercel.json` selects FastAPI, `.python-version` selects Python 3.12, and `main.py` exports the existing application. Select Node.js **22.x** in the Vercel project settings to match the root `package.json`. The build installs the locked frontend dependencies, builds React, copies its hashed assets to `public/assets` for Vercel CDN delivery and runs `scripts/check_deployment.py` with the managed Python runtime. FastAPI serves page refreshes through the built SPA document and retains a local/runtime asset fallback. API paths and the frontend share one origin; leave `VITE_API_BASE_URL` unset.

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

The build preflight imports the actual serverless entrypoint, checks the built frontend, loads and exercises the verified prediction model, and runs a read-only PostgreSQL readiness query. Missing settings or an unavailable database fail the build before it can replace production. This check does not initialize tables or seed accounts. It reports fixed remediation messages without printing secrets or connection strings. Environment changes apply to new deployments; redeploy after correcting them. A successful build still needs the hosted workflow checks below.

Provider access requires administrator approval and patient permission. Existing provider accounts are not automatically approved by deployment. See [patient access and first-administrator setup](PATIENT_ACCESS.md). Use a separate administrator account; deployment does not create one or promote an existing patient account.

## Deployment workflow

1. Connect the correct Vercel account/team and link this repository at its root.
2. Connect the database and set the environment variables above. Keep secrets out of Git and chat.
3. Create a preview deployment and wait for its build to complete.
4. Check `/health`, then registration, sign-in, medical-history save/reload, symptom assessment, predictions, risk, recommendations, all report types and their downloads, analytics, ownership restrictions and logout.
5. Open `/dashboard`, `/reports` and `/analytics` directly and refresh them. An unknown API route must return a JSON error, and a missing JavaScript asset must return 404.
6. Repeat the approved concurrent-user checks against isolated hosted test data, including PostgreSQL persistence across instance restarts. Monitoring and the in-memory registration limiter are process-local; they do not aggregate across serverless instances.
7. Promote the verified deployment to production. Do not enable paid features or change billing plans as part of a free internship demo.

`backend/scripts/validate_load.py` accepts localhost by default. For hosted validation, pass the unique HTTPS Vercel **preview** origin as both `--base-url` and `--staging-origin`, together with `--disposable-database`, `--database-label`, `--users 10 25` and `--output`. Confirm the preview uses its separate test database first. If Deployment Protection is enabled, supply its authorized bypass secret through `MEDASSIST_PREVIEW_BYPASS_SECRET` in the process environment. Do not place that value in command arguments or result files. Account setup is excluded from measurement and respects registration throttling; measured requests are never retried.

Runtime dependencies are pinned in the root `requirements.txt`, compiled from `requirements.in`. Training tools, test tools and pandas are excluded from the deployed environment; the bundled prediction model and its required data files remain included. Development and dataset rebuilding continue to use `backend/requirements.txt`.

`.vercelignore` keeps local databases, environment files, virtual environments, frontend dependency folders, generated assets, tests and raw training CSVs out of the upload. The build regenerates the frontend and public assets. Function exclusions omit frontend source while retaining the SPA HTML, asset fallback and model artifacts. CDN delivery uses the documented `public/` directory and does not depend on automatic StaticFiles promotion. Confirm the actual function size and cold-start behavior in the Vercel build; standard Python functions have an uncompressed size limit.

References: [Vercel FastAPI](https://vercel.com/docs/frameworks/backend/fastapi), [Python runtime](https://vercel.com/docs/functions/runtimes/python), [Postgres integrations](https://vercel.com/docs/postgres).

Recorded preview acceptance: [December 26 hosted checks, persistence and 10/25-user workload](validation/2026-12-26/VERCEL.md).
