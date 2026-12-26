# Hosted preview acceptance

## Deployment fixes

The original production deployment passed its build but failed at startup because its JWT secret was missing. Hosted checks also exposed JavaScript and CSS failures: the function excluded those files while automatic StaticFiles CDN promotion was unavailable for this project.

The build now checks the real production entrypoint, frontend files, verified prediction model and PostgreSQL before accepting a release. It explicitly copies hashed frontend assets into `public/assets` for CDN delivery and retains the runtime asset fallback. The preflight verifies that published assets match the build. The complete Vercel configuration passes the provider schema; its exclusion pattern is **201 characters**, within the 256-character limit.

The `medassist-ai` project uses Node.js 22.x and separate Neon **Free** databases for production and preview. Each environment has a different private JWT secret, production mode, debug disabled and demo-user seeding disabled. No local SQLite database or real patient records were uploaded. Preview access remains protected; test credentials were supplied privately through the automation header.

## Hosted workflow

All **52 acceptance checks passed** against preview deployment `dpl_2Tv7vDQwCdQdZHtAxWdRdoVK9uLG`, built from commit `1492750`. Coverage includes:

- Healthy API startup, the React document, JavaScript/CSS CDN responses and direct application route refreshes.
- Registration, sign-in, profile update and medical-history save/reload.
- Saved symptoms, the 41-condition model, risk assessment and care recommendations.
- All three report types, with PDF, HTML and JSON downloads and private cache headers.
- Patient analytics, cross-patient access restrictions, restricted platform monitoring, logout and token revocation.
- Disabled demo credentials, invalid prediction inputs, hidden files and missing API/assets.

See [hosted workflow results](hosted-smoke.json).

## Concurrent workflows

The approved workload ran on the isolated preview PostgreSQL database using synthetic accounts. Registration honoured its rate limit and was excluded from measurement. Each virtual user ran three complete workflows; measured requests were never retried.

| Concurrent users | Complete workflows | Requests | Duration | Request P95 | Maximum request | Failures |
| --- | --- | --- | --- | --- | --- | --- |
| 10 | 30 | 360 | 16.165 s | 809.31 ms | 1,250.36 ms | 0 |
| 25 | 75 | 900 | 17.186 s | 733.07 ms | 2,244.54 ms | 0 |

In total, **105 workflows and 1,260 requests completed without failures**. These are warm-model, closed-loop measurements from this client and region, not a cold-start or higher-capacity guarantee. See [load results and per-step timings](hosted-load-results.json).

## Persistence and local regression

A fresh preview deployment (`dpl_CREaaE6t3kW7wX6cZmyGaPdjGdQg`) retained the existing account, saved medical history and report ownership. This verifies persistence across deployment instances using the same hosted database. See [persistence results](hosted-persistence.json).

The final targeted deployment/routing run passed **17 tests** in 21.52 seconds. An earlier run overlapping the local dependency installation hit one 30-second import timeout; the isolated rerun passed with unchanged code. The root production build passed, including asset publication, and the dependency audit reported zero findings. The earlier full runs of 157 backend and 57 frontend tests are documented in [the December 25 report](../2026-12-25/VERCEL.md).

This report records preview acceptance. The release workflow merges the verified changes into `development`, deploys that branch using the separate production database, checks the production deployment and then promotes it. Monitoring and registration throttling remain local to each serverless instance. The earlier desktop/mobile browser review was local; real-device Safari and a fresh hosted visual review are separate from these HTTP checks.
