# Local UI and deployment preparation validation — 25 December 2026

Branch: `feature/clinical-dashboard-ui`, based on development `f0a7185`.

The seven feature modules are covered by an integrated patient acceptance test. Local concurrent assessment workflows passed at 10 and 25 users. Hosting and production database performance are separate release checks; these local results do not establish clinical accuracy or production capacity.

## Changes

- Mobile navigation remains at the top-right. Escape closes the menu and returns keyboard focus, route changes close it, and the menu can scroll on short screens.
- Pages start at the top after navigation. Dashboard shortcuts now include reports and analytics.
- Small-screen authentication forms have more usable space, password controls have enough clearance, validation errors are associated with their inputs, and registration supports browser autofill.
- Sign-in activity failures have visible retry controls rather than appearing as empty histories. Profile and medical history requests can be retried.
- Medical history cannot show an empty editable form after its initial load fails. This prevents accidentally replacing saved history with an empty form. History fields and removal controls have accessible names.
- Selected symptom inputs use normal page scrolling on phones. The category selector uses the available width on narrow screens.
- Authentication screens describe implemented access controls without unsupported encryption or clinical-grade privacy claims.
- CORS environment values accept both the documented comma-separated format and JSON arrays. Pydantic Settings >=2.7 is required for field-level parsing control.
- The frontend container uses a same-origin API proxy, hashed-asset caching, and a React Router fallback. A direct refresh of `/reports` or `/analytics` no longer depends on first visiting `/`. Missing assets and unauthorized API calls retain their actual errors.

## Automated and API acceptance coverage

Commands, with dependencies installed from the repository manifests:

```powershell
cd backend
python -m pytest -q
cd ../frontend
npm test -- --maxWorkers=2
npm run build
```

Final results: **144 backend tests passed, 57 frontend tests passed, production build passed, dependency check passed**. The backend suite took 516.95 seconds; the frontend suite took 76.67 seconds with two workers. Existing framework deprecation warnings did not fail the suites. Validation used isolated Python 3.11.18 and Node 22.24.0 runtimes because the previously configured local interpreter installations were unavailable.

The integrated acceptance test in `backend/tests/test_full_patient_workflow.py` covers:

| Module | Verified behavior |
| --- | --- |
| 1 — User management | Register, sign in, update profile/history, role permissions, logout and token revocation |
| 2 — Symptom analysis | Save a symptom assessment with the patient's medical history context |
| 3 — Prediction | Obtain a comprehensive prediction with explicit model limitations |
| 4 — Risk assessment | Save a categorized risk assessment with supplied measurements |
| 5 — Recommendations | Save a comprehensive care and follow-up plan |
| 6 — Reports | Create all three report types, retrieve saved snapshots, download PDF/HTML/JSON, enforce patient ownership |
| 7 — Analytics | Retrieve disease, symptom and care activity; restrict platform and monitoring views by role |

The frontend build after the dashboard follow-up contains a 382.63 kB JavaScript bundle (99.65 kB gzip) and 57.53 kB CSS (10.38 kB gzip). These are build sizes, not measured page-load times.

## Browser review

The browser connector remained unavailable after reconnection. Review used the supported native Edge controls, with browser zoom reset to 100%, and Edge's responsive device preview. Both Vite and the built application served through Nginx were exercised.

Observed desktop screens include sign-in, dashboard, profile, medical history, symptom selection, and a complete assessment result. Phone previews at 320, 390 and 400 CSS pixels include navigation, symptoms, medical history, analytics and report generation. All six navigation links and sign-out were reachable in the 320-pixel menu. Medical history was saved and remained present after reload; sample labels were subsequently removed as requested. A disease report was generated through the built application's phone UI. Its PDF download completed in Edge. The report page was also reviewed at 768-pixel tablet width and 1440-pixel desktop width, where all six navigation links fit. Responsive emulation was then turned off and the preview returned to the normal desktop display at 100% browser zoom.

This was a targeted Edge review, not a full cross-browser or physical-device certification. Safari/iOS, Android devices, and provider/admin visual review remain release checks. Their API permissions and frontend role behavior are covered by automated tests. Browser extensions produced unrelated console errors in the normal browser profile; the separate InPrivate production preview did not show those extension errors.

Dashboard follow-up: replaced the large static urgent-help panel with a compact neutral safety disclosure at the bottom, after administrator activity when present. Its preliminary-guidance disclaimer remains visible when collapsed. The existing emergency information expands through the native disclosure control, including with the keyboard. Opening and closing were checked on desktop and at 320 CSS pixels; actual assessment warnings remain separate and prominent. All 57 frontend tests passed again (94.27 seconds), including urgent-result visibility checks, and the updated production build passed. No backend code changed in this follow-up.

## Concurrent users

Each user runs three sequential, complete workflows without think time: symptom check, prediction, risk, care plan, three report creations, a PDF download, report listing, and the three patient analytics APIs. Each user has an independent authenticated HTTP client. Measured requests have a 30-second timeout and are never retried. Authentication setup respects the server's registration throttle and is excluded from timings. The model is warmed before measurement.

| Concurrent users | Completed workflows | Requests | Duration | Requests/second | Request median | Request P95 | Maximum | Failures |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 10 | 30/30 | 360 | 26.467 s | 13.602 | 577.72 ms | 1626.44 ms | 2535.95 ms | 0 |
| 25 | 75/75 | 900 | 64.778 s | 13.894 | 1482.32 ms | 3779.09 ms | 8264.20 ms | 0 |

Environment: local Windows machine, 12 logical CPUs, Python 3.11.18, one Uvicorn process, isolated file-based SQLite database. This is a closed-loop local functional load check on a shared development machine. It is neither an open-loop throughput limit nor a production SLA test. No mentor latency target was supplied.

An earlier diagnostic used a shared connection pool while other validation activity ran. It completed 69/75 workflows at 25 users, with six HTTP transport errors and no HTTP 5xx responses. The final harness gives each virtual user its own client, with a two-second keep-alive expiry, and the repeated run completed without transport failures. No server rate limits were weakened and no retry was added to measured requests. Initial and final numeric results are retained here for transparency.

Reproduce against a server configured with a separate disposable database:

```powershell
cd backend
python scripts/validate_load.py --disposable-database --database-label "Isolated local SQLite" --users 10 25 --iterations 3 --output load-results.json
```

The script restricts its target to local HTTP hosts and creates synthetic accounts. It does not store credentials, tokens, report contents, or patient identifiers in its result file. Do not point the server at a real patient database.

Evidence: [final load results](load-results.json), [initial diagnostic](load-initial-diagnostic.json).

## Web server validation

The checked-in Nginx template was instantiated using a local backend upstream, the built frontend, and localhost port 8180. Nginx 1.30.9 accepted its syntax. Nine direct application routes returned the SPA document with revalidation enabled; the health proxy returned JSON, an unauthenticated reports request remained HTTP 401 JSON, and a missing JavaScript asset remained HTTP 404. See [routing results](routing-results.json).

Docker is unavailable on this workstation. The actual Linux container build and Compose stack have not been executed here. The native Nginx check verifies the instantiated routing configuration, not Docker's template-substitution entrypoint or PostgreSQL integration.

## Deployment remains last

Vercel was subsequently selected for hosting. See [Vercel preparation and separate runtime checks](VERCEL.md) and [the deployment guide](../../VERCEL_DEPLOYMENT.md). Docker remains an option for local development and container hosting; it is not a prerequisite for this Vercel setup. The checked-in default Compose configuration is for local development.

Before public deployment, connect the hosting account and PostgreSQL instance; configure `ENVIRONMENT=production`, `DEBUG=false`, a private random `JWT_SECRET_KEY`, `SEED_DEMO_USERS=false`, the PostgreSQL `DATABASE_URL`, and any required allowed HTTPS origins.

Verify TLS, persistence across restarts, database backup/restore, direct route refresh, report downloads, and the same 10/25-user workload against isolated staging data on PostgreSQL before final release. Do not publish development credentials or import this validation database. Complete the remaining device/browser review for the intended audience. No public deployment has been performed by this validation work.
