import { authorizedFetch } from "./api";
import type { SystemPerformance } from "../types/analytics";
import type { HealthcareInsights } from "../types/analytics";
import type { AnalyticsFilters, DiseaseAnalytics } from "../types/analytics";
import type { SymptomAnalytics } from "../types/analytics";

export function analyticsParams(filters: AnalyticsFilters): string {
  const params = new URLSearchParams({
    start_date: filters.start_date,
    end_date: filters.end_date,
    scope: filters.scope,
  });
  if (filters.patient_id !== undefined)
    params.set("patient_id", String(filters.patient_id));
  return params.toString();
}

export const fetchSystemPerformance = (windowMinutes: number) =>
  authorizedFetch<SystemPerformance>(
    `/api/v1/analytics/system-performance?window_minutes=${windowMinutes}`,
  );

export const fetchHealthcareInsights = (filters: AnalyticsFilters) =>
  authorizedFetch<HealthcareInsights>(
    `/api/v1/analytics/healthcare-insights?${analyticsParams(filters)}`,
  );
export const fetchDiseaseAnalytics = (filters: AnalyticsFilters) =>
  authorizedFetch<DiseaseAnalytics>(
    `/api/v1/analytics/disease-predictions?${analyticsParams(filters)}`,
  );

export const fetchSymptomAnalytics = (filters: AnalyticsFilters) =>
  authorizedFetch<SymptomAnalytics>(
    `/api/v1/analytics/symptom-trends?${analyticsParams(filters)}`,
  );
