export interface AnalyticsFilters {
  start_date: string;
  end_date: string;
  scope: "patient" | "platform";
  patient_id?: number;
}
export interface CountItem {
  key: string;
  label: string;
  count: number;
}
export interface DailyCount {
  date: string;
  count: number;
}
export interface AnalyticsBase {
  generated_at: string;
  period: { start_date: string; end_date: string; time_zone: "UTC" };
  scope: { kind: "patient" | "platform"; patient_id: number | null };
  notes: string[];
}
export interface DiseaseAnalytics extends AnalyticsBase {
  saved_reports: number;
  distinct_checks: number;
  repeated_reports: number;
  invalid_reports: number;
  conditions: CountItem[];
  daily: DailyCount[];
}

export interface SymptomAnalytics extends AnalyticsBase {
  saved_checks: number;
  valid_checks: number;
  invalid_checks: number;
  symptom_mentions: number;
  symptoms: CountItem[];
  categories: CountItem[];
  severities: CountItem[];
  daily: DailyCount[];
}
