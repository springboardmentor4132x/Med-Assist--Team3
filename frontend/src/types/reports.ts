export type ReportType =
  "disease_prediction" | "risk_assessment" | "patient_summary";

export interface ReportListItem {
  id: string;
  patient_id: number;
  report_type: ReportType;
  title: string;
  created_at: string;
}

export type ReportFormat = "pdf" | "html" | "json";
export type ReportSourceKind = "symptom_assessment" | "risk_assessment";

export interface ReportSourceItem {
  id: number;
  kind: ReportSourceKind;
  recorded_at: string;
  label: string;
}

export interface ReportDetail extends ReportListItem {
  schema_version: number;
  clinical_validation: false;
  clinical_disclaimer: string;
  patient: { id: number; full_name: string };
  sources: {
    kind: string;
    id: number | string;
    recorded_at: string;
    note: string;
  }[];
  sections: { title: string; fields: { label: string; value: string }[] }[];
  data: Record<string, unknown>;
}
