import { authorizedFetch } from "./api";
import type { ReportDetail, ReportListItem } from "../types/reports";

export function fetchReports(patientId: number): Promise<ReportListItem[]> {
  return authorizedFetch(`/api/v1/reports?patient_id=${patientId}`);
}

export function fetchReport(id: string): Promise<ReportDetail> {
  return authorizedFetch(`/api/v1/reports/${encodeURIComponent(id)}`);
}

export function createDiseaseReport(
  assessmentId: number,
): Promise<ReportDetail> {
  return authorizedFetch("/api/v1/reports/disease-prediction", {
    method: "POST",
    body: JSON.stringify({ symptom_assessment_id: assessmentId }),
  });
}
