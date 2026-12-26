# Vercel startup follow-up

## Confirmed failure and completed fixes

Authenticated runtime logs for the original production deployment showed startup failing because `JWT_SECRET_KEY` was not configured. The project initially had no environment variables. A successful provider build had therefore not established application readiness.

The Vercel `medassist-ai` project now uses Node.js 22.x. Production and preview have separate private JWT secrets and the required production settings (`ENVIRONMENT=production`, `DEBUG=false`, `SEED_DEMO_USERS=false`). Secret values are stored in Vercel, not in this repository or report.

The new build preflight imports the real serverless entrypoint, checks the frontend bundle, loads and exercises the prediction model, and performs a read-only PostgreSQL query. Failures report fixed remediation guidance without exposing settings values or database connection strings. Local environment files remain excluded from Git and deployment uploads.

## Verification

- All **17 targeted deployment and frontend-routing tests passed** under Python 3.12.16 (32.10 seconds). Four new cases verify that missing JWT configuration, SQLite, debug mode and demo-user seeding stop the build without exposing credentials.
- An additional check with an unreachable PostgreSQL endpoint failed during the database phase with no traceback or credential output.
- The complete configuration passes Vercel's published schema. The function exclusion pattern remains **215 characters**, below the 256-character limit.
- Three load-harness guard checks reject arbitrary hosts, unapproved Vercel origins and URLs containing credentials. Hosted execution requires an exact HTTPS preview origin and explicit confirmation of a disposable database. Authorized Deployment Protection bypass credentials are accepted only through the process environment.
- Vercel itself ran the new Python 3.12 build check on preview deployment `dpl_3DB1ZghQf3xyZhWfMKPh9XjUvpkH`. The frontend build completed, then the preflight rejected the missing PostgreSQL configuration. The provider correctly marked this preview **Error**, preventing it from being promoted as a healthy application.

The earlier full regression and local workflow results are recorded in [the December 25 report](../2026-12-25/VERCEL.md). They do not replace hosted acceptance.

## Work blocked on provider consent

Neon Free database creation requires acceptance of the Neon platform terms, privacy policy and Vercel Marketplace addendum. Consent is pending. No database resources or paid plans were created.

Once approved, create separate production and preview PostgreSQL resources, verify hosted workflows and persistence, and run the approved 10/25-user workload against preview data. Only then promote production and merge [PR 15](https://github.com/springboardmentor4132x/Med-Assist--Team3/pull/15) into `development`. The original public deployment is still failing; a healthy replacement and the final merge have **not** been verified.
