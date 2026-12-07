import { authorizedBlob, authorizedFetch } from "./api";
import type { ReportDetail, ReportListItem } from "../types/reports";
import type {
  ReportFormat,
  ReportSourceItem,
  ReportSourceKind,
} from "../types/reports";

export const REPORT_PAGE_SIZE = 20;

export function fetchReportDownload(
  id: string,
  format: ReportFormat,
): Promise<Blob> {
  return authorizedBlob(
    `/api/v1/reports/${encodeURIComponent(id)}/download?format=${format}`,
  );
}

export function fetchReports(
  patientId: number,
  offset = 0,
): Promise<ReportListItem[]> {
  return authorizedFetch(
    `/api/v1/reports?patient_id=${patientId}&limit=${REPORT_PAGE_SIZE}&offset=${offset}`,
  );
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

export function fetchReportSources(
  patientId: number,
  kind: ReportSourceKind,
  offset = 0,
): Promise<ReportSourceItem[]> {
  return authorizedFetch(
    `/api/v1/reports/sources?patient_id=${patientId}&kind=${kind}&limit=${REPORT_PAGE_SIZE}&offset=${offset}`,
  );
}
