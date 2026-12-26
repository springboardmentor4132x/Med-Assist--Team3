# MedAssist AI — Medical Symptom Analysis & Disease Prediction System

Repository for **Team 3** implementing the **MedAssist AI** platform.

## Module 7: Analytics Dashboard

The Module 7 branch chain merges in this order: `feature/disease-prediction-analytics`, `feature/symptom-trend-analysis`, `feature/healthcare-insights`, and `feature/system-performance-monitoring`.

The `/analytics` workspace uses inclusive UTC date filters (up to 366 days), authenticated private/no-store APIs, and explicit empty/error/retry states. Patients see their own records; doctors and clinics select an authorized patient using the existing patient-record access policy. Only administrators can request platform-wide aggregates. A changed account or patient scope discards stale responses. Charts include exact daily values in accessible tables and responsive controls.

`GET /api/v1/analytics/disease-predictions` counts saved disease prediction reports by report generation date. Each symptom check contributes its latest valid report in the selected period once; repeated reports and incomplete snapshots are reported separately. These counts do not include unsaved prediction requests and are not confirmed diagnoses, prevalence, clinical accuracy, or patient outcomes. No prediction model runs during analytics requests.

Focused checks: `python -m pytest tests/test_disease_analytics.py -q` in `backend`, and `npm test -- --run src/test/AnalyticsPage.test.tsx` plus `npm run build` in `frontend`.

`GET /api/v1/analytics/symptom-trends` aggregates saved symptom checks by submission date, including zero-activity UTC days, symptom frequencies, categories, and recorded symptom severities. A symptom contributes once per check (highest recorded severity if duplicated). Incomplete checks are counted separately and excluded from trends. Zero saved activity does not mean symptoms were absent, and severity counts do not imply patient recovery or deterioration. Check with `python -m pytest tests/test_symptom_analytics.py -q` and the symptom panel UI tests.

`GET /api/v1/analytics/healthcare-insights` describes saved risk categories, full/legacy/uncategorized/invalid record counts, historical emergency flags, generated care plans, recommended specialties, and daily care-plan activity. Scores are never used to invent missing categories. These records do not prove current urgency, completed visits, or health outcomes. The offline CDC BRFSS 2023 survey reference is a separate attributed section with questions, response choices, state/territory medians, and source footnotes. It is independent of the activity date filter and cannot be read as local prevalence or individual risk. A missing population file does not hide available care activity. Checks: `tests/test_healthcare_insights.py` and `src/test/HealthcareInsightsPanel.test.tsx`.

`GET /api/v1/analytics/system-performance?window_minutes=15` is administrator-only. ASGI middleware records API response elapsed times, HTTP statuses, methods, and normalized route templates. Bodies, tokens, query strings, raw unmatched URLs, and patient identifiers are not collected. Health checks, assets, and the monitoring endpoint are excluded. The dashboard shows request counts, 4xx/5xx responses, mean/median/nearest-rank P95 latency, response codes, and the 50 busiest route templates. Database connectivity and bundled model artifact checksums are checked separately, without inference or training. These are readiness checks, not clinical accuracy measurements.

Monitoring is deliberately process-local: up to 60 minutes and 10,000 samples per worker, reset on restart, with no aggregation across workers/hosts. Capacity loss is visible; request rate is withheld when the requested period has lost samples. Empty periods have no latency or error-percentage estimate. Patient/date filters do not apply to the independent rolling monitoring window. Use external metrics infrastructure for deployment-wide monitoring. Checks: `tests/test_system_performance.py` and `src/test/SystemPerformancePanel.test.tsx`.

Module 7 validation: 140 backend tests and 53 frontend tests passed, along with the production build, dependency check, and local page/API smoke checks. The final dashboard uses separate compact views for predictions, symptoms, healthcare insights, and administrator monitoring. Desktop/mobile visual browser review remains unverified because the browser access host is unavailable.

## Integrated Modules 1-5

The `development` branch includes user management, symptom analysis, disease prediction, risk assessment, and healthcare/preventive/lifestyle/follow-up recommendations. This is an educational prototype; clinical accuracy has not been established.

- Symptom models use an attributed, versioned public benchmark with duplicate-free training/validation/test partitions. Model selection uses validation data, and probability calibration fits within training only. See [model evaluation](backend/app/ml/MODEL_EVALUATION.md).
- Every supported model class has disease metadata. Missing or changed model artifacts return HTTP 503 rather than silently training on generated records.
- Risk assessments include a bundled CDC BRFSS population reference. Survey medians remain separate from the provisional patient index. See [risk method](backend/app/ml/RISK_EVALUATION.md).
- The symptom page reports partial failures, retains independent successful results, and skips recommendations when prediction or risk results are unavailable. Authenticated risk and recommendation requests use token refresh.
- Dataset attribution, licenses, checksums and rebuild commands are documented in [data sources](backend/app/data/DATA_SOURCES.md).

The following section describes the original authentication feature branch.

## Module 6: Health Reports feature branches

Module 6 is developed as a branch chain, in this merge order:

1. `feature/disease-prediction-reports` — patient-owned report storage, authenticated list/detail APIs, disease report generation, and the Reports screen.
2. `feature/risk-assessment-reports` — risk report generation.
3. `feature/patient-health-summaries` — combined patient health summaries.
4. `feature/downloadable-reports` — report downloads.

The first branch adds `POST /api/v1/reports/disease-prediction`, `GET /api/v1/reports`, and `GET /api/v1/reports/{id}`. The frontend route is `/reports`. Patients access their own reports; doctor, clinic, and admin roles follow the existing patient-record access policy. Responses use `Cache-Control: private, no-store`.

Disease reports run the current prediction model against a selected saved symptom check. The source check's time and the report generation time remain distinct. Saved report contents are immutable and include the educational model limitations. Report creation accepts a source record ID rather than client-supplied prediction results. Existing databases gain the new report table through the application's normal `create_all` startup; no existing table is modified.

Feature checks: `cd backend; .\.venv\Scripts\python.exe -m pytest tests/test_disease_reports.py -q` and `cd frontend; npm test -- --run src/test/ReportsPage.test.tsx`.

The risk report branch adds `POST /api/v1/reports/risk-assessment` using a saved risk assessment ID. New risk assessments retain the full response and input measurements in the existing JSON context column, so no column migration is needed. Older records remain readable, with explicit missing-data notices and no reconstructed severity, emergency flags, or care advice. Reports preserve original emergency instructions and use the saved result rather than recalculating it.

The patient summary branch adds `POST /api/v1/reports/patient-summary` with an optional patient ID (defaults to the signed-in patient). It snapshots current health history, up to five recent symptom checks, the latest saved disease report, the latest risk assessment, and the latest care plan. Every included source is dated independently; records are not presented as belonging to the same visit. Missing records are marked as not recorded. Creating a summary does not create an empty medical history or rerun a model.

The downloads branch adds `GET /api/v1/reports/{id}/download?format=pdf|html|json` and download controls in the report preview. PDF and printable HTML contain the readable report fields; JSON includes the full saved snapshot. Downloads are generated in memory and require the same patient/provider permissions as report viewing, with private/no-store responses and safe filenames. Binary downloads share access-token refresh with the existing JSON client. HTML escapes all user text and disables scripts and remote resources.

PDF exports use the embedded Bitstream Vera fonts bundled with ReportLab, escape markup, wrap long content, and include page numbers. Some scripts are outside that font's character coverage: the API returns a visible error instead of replacing characters, and HTML/JSON downloads preserve the original Unicode text. Oversized PDF exports return an error directing the user to HTML/JSON. Install the updated `backend/requirements.txt` before starting this branch.

Module 6 backend checks: `.\.venv\Scripts\python.exe -m pytest tests/test_disease_reports.py tests/test_risk_reports.py tests/test_patient_summaries.py tests/test_report_downloads.py tests/test_report_audit_fixes.py -q` from `backend/`. Run `npm test` and `npm run build` from `frontend/` for UI, authentication/download regression checks, and the production build.

Validation on the completed branch chain: 128 backend tests and 40 frontend tests passed, the production build passed, and `pip check` reported no broken requirements. Synthetic disease, risk, and patient-summary PDFs were rendered and visually inspected across all pages. The local browser access host was unavailable, so rendered desktop/mobile viewport checks remain unverified. Report interactions and responsive source layouts were checked independently.

The final Module 6 audit adds paginated report and source history, with `GET /api/v1/reports/sources?kind=symptom_assessment|risk_assessment&patient_id=...&limit=...&offset=...`. Source timestamps are returned in UTC. The Reports screen can load older pages and retry source failures without describing an unavailable service as an empty history. Concurrent authenticated requests share one token refresh, and pending requests cannot restore or deliver a previous session after accounts change. New risk reports preserve the original decimal composite score and surface saved urgent next steps near the care priority. Incomplete saved data returns an actionable HTTP 409 rather than an unhandled error. Existing report snapshots remain unchanged.

## Branch Scope: `feature/login` (Person 2 — Login & Authentication)

Implements the **User Management & API Security Layer** defined in the MedAssist AI architecture:

- **Login & Registration UI (`frontend/`)**: React + TypeScript + Tailwind CSS healthcare authentication portal (`/login`, `/register`, `/dashboard`) with client/server validation, password visibility toggle, remember-me session storage, and protected route guards.
- **Login & Credential Verification (`backend/`)**: FastAPI `/api/v1/auth/login`, `/api/v1/auth/token` (OAuth2 password flow), and `/api/v1/auth/register` with `bcrypt` password verification, email normalization, failed-login tracking, temporary account lockout, and sliding-window rate limiting.
- **JWT Generation & Rotation**: HS256 signed short-lived access tokens + refresh token rotation (`POST /api/v1/auth/refresh`) with unique `jti` claims.
- **Protected API Routes & RBAC**: `get_current_user` and `require_roles(...)` dependencies enforcing access across `patient`, `doctor`, `clinic`, and `admin` roles (`/api/v1/auth/me`, `/api/v1/protected/dashboard`, `/patient/profile`, `/doctor/workspace`, `/clinic/overview`, `/admin/audit-logs`).
- **Patient-Controlled Provider Access**: Doctor and Clinic accounts need administrator approval and each patient's explicit permission before accessing their records. Patients manage sharing at `/patient-access`; administrators approve providers there. See [access policy and administrator setup](docs/PATIENT_ACCESS.md).
- **Logout & Token Revocation**: `POST /api/v1/auth/logout` revokes access and refresh token `jti` identifiers server-side and records audit trail entries.
- **Structured Authentication Error Handling**: Consistent JSON errors (`error_code`, `detail`, `status_code`) across invalid credentials (`401`), expired/tampered/revoked JWTs (`401`), inactive accounts & insufficient RBAC permissions (`403`), account lockouts (`423`), rate limiting (`429`), and validation errors (`422`).

---

## Quick Start (Local Development)

Local UI and workflow checks are recorded in [the 25 December validation report](docs/validation/2026-12-25/README.md). Subsequent [hosted PostgreSQL and 10/25-user checks](docs/validation/2026-12-26/VERCEL.md) and [role layout checks](docs/validation/2026-12-26/RESPONSIVE_LAYOUT.md) distinguish completed verification from remaining device checks.

### 1. Backend (FastAPI + Python 3.11+)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
.\.venv\Scripts\uvicorn app.main:app --reload --port 8000
```

- Uses SQLite (`medassist_auth.db`) automatically when `DATABASE_URL` is unset; set `DATABASE_URL=postgresql+psycopg://...` in `backend/.env` for PostgreSQL.
- Interactive OpenAPI docs: http://127.0.0.1:8000/docs

### 2. Frontend (React + Vite + Tailwind CSS)

Use Node 22.22.2 or later in the Node 22 series. The Vercel configuration selects Node 22.

```powershell
cd frontend
npm install
npm run dev
```

- Opens at http://localhost:5173 (proxies `/api` requests to `http://127.0.0.1:8000`).

### 3. Running Automated Tests

```powershell
# Backend tests
cd backend
.\.venv\Scripts\pytest -v

# Frontend tests & production build check
cd frontend
npm test
npm run build
```

### 4. Docker Compose (PostgreSQL + Backend + Frontend)

```powershell
docker compose up --build
```

### 5. Vercel deployment

The application is deployed at [MedAssist AI](https://medassist-ai-beige.vercel.app). See [the Vercel deployment guide](docs/VERCEL_DEPLOYMENT.md) for the single-project React/FastAPI setup. Import the repository root, connect persistent PostgreSQL, and configure private production environment variables before deploying. Local SQLite databases and development demo accounts are excluded from deployment. New production administrator accounts require [trusted operator provisioning](docs/PATIENT_ACCESS.md); deployment does not create a default administrator.
