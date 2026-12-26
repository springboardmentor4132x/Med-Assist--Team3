# Role layout follow-up

## Findings and changes

The doctor portal was reviewed at normal desktop zoom and in Edge responsive previews at 320 x 844 and 320 x 600 CSS pixels. The review used a new local database containing synthetic accounts and patient records, with the same built frontend as the application. Original local medical-history data and the hosted databases were not modified.

Two issues were reproduced at 320 pixels:

- In provider patient records, the assessment heading, coherence badge and red-flag badge competed for one row, splitting short labels into narrow columns. The section heading also crowded its ordering label. These elements now stack on phones and allow complete badges to wrap onto separate rows.
- The profile activity table compressed its early columns into vertical text because its date column could not wrap. The profile and administrator dashboard tables now keep readable column widths inside a labelled, keyboard-focusable horizontal scroll region. Short activity/status labels do not wrap, and smaller screens show a scrolling hint.

The doctor mobile menu exposed all six navigation destinations and sign-out. Patient-history entries with long sample text stayed inside their cards. Provider report lookup, report preview and stacked download actions fitted the phone viewport; a PDF download completed in Edge. Provider analytics date/patient filters and populated metric cards were also inspected.

## Automated verification

- The frontend production build passed and published its assets successfully.
- All **57 frontend tests across 16 files passed** after the changes (97.69 seconds).
- **39 role-specific API checks passed** across doctor, clinic and admin accounts: all three report types in PDF/HTML/JSON, patient/platform analytics and monitoring permissions. Another nine setup checks verified provider history, report-list and symptom-analytics access. These use isolated synthetic data and are not visual layout checks.

See [role API results](role-api-results.json).

## Visual and physical-device status

Rechecking the changed layouts and completing clinic/admin visual review are in progress. The separate Edge review window was minimized; the native browser-control tool could not capture it after recovery. Continuation requires restoring that window or approving background automated browser tests.

No Android device is connected to the available Android bridge, and no physical iPhone or real-device testing service is connected. Real-device testing is pending user/device access. Responsive browser emulation is not physical Android or iOS verification.
