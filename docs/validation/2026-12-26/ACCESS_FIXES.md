# Patient access, staff workflow and saved-report fixes

The shared patient-data policy now requires both administrator approval and patient permission for Doctor and Clinic accounts. It applies to medical histories, symptom/risk assessments, recommendation plans, report creation/listing/retrieval/downloads and patient analytics. Missing approval denies access to existing and newly registered providers alike.

The `/patient-access` page provides administrator approval, patient sharing/revocation and the provider's authorized patient list. Approval revocation cancels existing patient permissions; reapproval does not restore them. Permission changes are audited. Production administrator provisioning is deliberate and separate from patient accounts; see [the setup guide](../../PATIENT_ACCESS.md).

Staff navigation and dashboard actions now lead to patient records and access management. The personal symptom route and assessment-saving endpoints are patient-only. Existing medical records are preserved.

Risk report generation validates nested request/vitals/factor data. Incomplete saved records return an actionable 409 without saving a broken report or reconstructing missing clinical results. Valid legacy records remain reportable.

API responses, including authorization errors, use private no-store headers. Client requests bypass earlier HTTP caches. Production login no longer requests development demo accounts.

## Local verification

- **173 backend tests passed** in 371.92 seconds, zero failures/errors/skips. There were 24 dependency/framework deprecation warnings.
- **73 frontend tests across 19 files passed** in 51.22 seconds. Vitest now uses two workers by default to avoid resource-contention loading failures on shared machines.
- The final frontend production build and public asset publication passed. JavaScript: 410.21 kB / 108.29 kB gzip. CSS: 58.33 kB / 10.50 kB gzip.
- New regression checks cover approval, patient consent, idempotent grants, revocation with existing tokens, unrelated-patient denial, every patient-data read surface, all three report-creation types, staff assessment ownership, additive existing-database initialization, administrator bootstrap, non-restoring demo seeding, malformed risk records and private HTTP caching.
- A staging check confirmed the primary Vercel project's generated deployment URL redirects anonymous requests to Vercel authentication, while the public production alias remains available. Older deployment URLs remain subject to that project protection policy.

Hosted PostgreSQL acceptance and release details are recorded in the release pull request. Production promotion requires the normal patient workflow and provider approval/consent/revocation checks against the isolated preview database first. Test operators created for preview acceptance must be disabled afterward; no production administrator is provisioned by these tests.

## Administrator command follow-up

The trusted operator command does not need the web runtime's JWT signing key. It refuses demo seeding in every environment and refuses a SQLite target for production before prompting for a password. The web application's production signing-key checks remain unchanged.

All **19 targeted bootstrap/configuration/serverless tests passed**, including five new command-entry cases. A separate test against the isolated Neon preview database confirmed that a short, unusable local web signing key still fails web security validation while the database-authorized operator command creates a separate administrator successfully. That administrator signed into the preview's approval controls and was disabled afterward. No production administrator was created by the test.

## Remaining scope

The final visual and physical Android/iOS checks remain unverified. The browser host was unavailable; alternative browser automation requires the user's explicit selection. Automated component tests are not device testing.

The [Pillow advisory](PILLOW_ADVISORY.md) has no published patched release as of this review. The affected ImageMath operation is not used by the application. This release does not claim that upstream dependency is patched.
