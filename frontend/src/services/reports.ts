import { authorizedBlob, authorizedFetch } from "./api";
import type { ReportDetail, ReportListItem } from "../types/reports";
import type { SavedRiskAssessmentItem } from "../types/risk";
import type { ReportFormat } from "../types/reports";

export function fetchReportDownload(
  id: string,
  format: ReportFormat,
): Promise<Blob> {
  return authorizedBlob(
    `/api/v1/reports/${encodeURIComponent(id)}/download?format=${format}`,
  );
}

export function fetchReports(patientId: number): Promise<ReportListItem[]> {
  return authorizedFetch(`/api/v1/reports?patient_id=${patientId}`);
}

export function fetchReport(id: string): Promise<ReportDetail> {
  return authorizedFetch(`/api/v1/reports/${encodeURIComponent(id)}`);
}

export function createPatientSummary(patientId: number): Promise<ReportDetail> {
  return authorizedFetch("/api/v1/reports/patient-summary", {
    method: "POST",
    body: JSON.stringify({ patient_id: patientId }),
  });
}

export function createDiseaseReport(
  assessmentId: number,
): Promise<ReportDetail> {
  return authorizedFetch("/api/v1/reports/disease-prediction", {
    method: "POST",
    body: JSON.stringify({ symptom_assessment_id: assessmentId }),
  });
}

export function createRiskReport(assessmentId: number): Promise<ReportDetail> {
  return authorizedFetch("/api/v1/reports/risk-assessment", {
    method: "POST",
    body: JSON.stringify({ risk_assessment_id: assessmentId }),
  });
}

export function fetchRiskReportSources(
  patientId: number,
  isPatient: boolean,
): Promise<SavedRiskAssessmentItem[]> {
  return authorizedFetch(
    isPatient
      ? "/api/v1/risk/assessments/me"
      : `/api/v1/risk/assessments/patient/${patientId}`,
  );
}
