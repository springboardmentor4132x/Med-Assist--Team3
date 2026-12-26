# Vercel deployment preparation

This records local preparation, not a successful public deployment. Vercel account access, a hosted PostgreSQL database, a provider build and hosted acceptance checks are still required.

## Runtime and packaging

- Python 3.12.16 with the root pinned runtime requirements imports the application and loads the bundled 41-class prediction model. This was checked before installing test dependencies; pandas and pytest were absent.
- The Linux CPython 3.12 runtime wheels install successfully into an isolated target. Dependency files occupy approximately 259.83 MiB before Vercel packaging. This is not the actual deployed function size.
- The isolated root build installs frontend dependencies and generates the React production build. Static assets use the `/assets` mount; application page requests use the built HTML document. Actual CDN promotion still requires a Vercel build.
- Vercel entrypoint checks reject SQLite, development/debug settings, insecure JWT defaults and demo-user seeding. PostgreSQL provider URL normalization retains TLS query parameters. The production database starts without the public development accounts.

## HTTP acceptance

The local root `main:app` entrypoint passed **30 checks** with Python 3.12.16, production application settings, a private ephemeral JWT secret and a disposable SQLite database. `VERCEL` was unset for this local-only run; SQLite is rejected when deployed on Vercel.

Coverage includes registration, medical history, symptoms, prediction, risk, recommendations, all three report types, PDF/HTML/JSON downloads, patient analytics, restricted monitoring, direct application routes, missing API/assets, logout and revoked credentials. Report responses retain private cache headers. No real patient data or local development database was uploaded.

The result file [vercel-local-smoke.json](vercel-local-smoke.json) contains statuses and check descriptions, without tokens, passwords, patient data or account identifiers.

## Automated regression checks

The full backend suite passed **157 tests** under Python 3.12.16 with the pinned deployment runtime and separate test dependencies installed (615.02 seconds). All 48 installed packages passed the dependency compatibility check. Framework deprecation warnings remain; there were no failing tests.

All **57 frontend tests** passed across 16 test files after upgrading React Router to 7.18.8, Vitest to 4.1.12 and jsdom to 31.3.0 (140.48 seconds, two workers). Both the isolated frontend build and the root deployment build passed. The root command `npm run build` performed a fresh `npm ci` successfully with Node 22.24.0 and its bundled npm 10.9.9. Its JavaScript bundle is 399.21 kB (105.53 kB gzip), with 59.32 kB CSS (10.59 kB gzip). These are file sizes, not hosted page-load measurements. The npm audit reports zero known vulnerabilities in the resolved dependency graph as of this check.

See [numeric validation results](vercel-results.json) and [the dependency audit](vercel-frontend-audit.json). Reproduce frontend checks with `npm test -- --maxWorkers=2`; use the root `requirements.txt` plus the development test tools for the Python 3.12 backend suite.

Configuration follow-up: the function exclusion glob is 215 characters, below Vercel's 256-character schema limit. The complete corrected `vercel.json` passes validation against the provider's published schema. Node's POSIX glob matcher passed 17 exclusion checks and nine checks that required runtime files remain included, covering the SPA HTML, application code, model artifacts and prediction data. See [configuration validation results](vercel-configuration.json). This is a configuration and file-selection check; the hosted build remains unverified.

## Hosted work remaining

Connect the authorized Vercel account and separate preview/production PostgreSQL databases. Configure deployment secrets in the provider's environment settings, verify the actual Python function size and build, and repeat the full workflow and 10/25-user workload with isolated hosted data. Confirm persistence across instance restarts, backups, HTTPS and desktop/mobile behavior before promotion to production. In-memory platform metrics and rate limiting remain instance-local on serverless hosting.
