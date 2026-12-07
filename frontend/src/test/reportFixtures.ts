import type { ReportDetail } from "../types/reports";

export const reportFixture: ReportDetail = {
  id: "72f92836-f96a-4b6c-8dcb-e17d0adca891",
  patient_id: 1,
  report_type: "disease_prediction",
  title: "Disease prediction report",
  created_at: "2026-12-07T10:00:00Z",
  schema_version: 1,
  clinical_validation: false,
  clinical_disclaimer:
    "Educational guidance only. This report cannot confirm a diagnosis.",
  patient: { id: 1, full_name: "Demo patient" },
  sources: [
    {
      kind: "symptom_assessment",
      id: 1,
      recorded_at: "2026-12-04T10:00:00Z",
      note: "Prediction generated at report creation from saved symptoms.",
    },
  ],
  sections: [
    {
      title: "Possible condition",
      fields: [
        {
          label: "Possible condition",
          value: "Example condition from the service",
        },
      ],
    },
  ],
  data: {},
};
