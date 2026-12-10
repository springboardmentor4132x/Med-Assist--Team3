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

export interface PopulationReference {
  source: string;
  source_url: string;
  year: number;
  geography: string;
  population: string;
  statistic: string;
  use: string;
  retrieved_at: string;
  license: string;
  license_url: string;
  indicators: {
    id: string;
    topic: string;
    question: string;
    response: string;
    percent: number;
    states_in_summary: number;
    source_footnote: string;
  }[];
}
export interface HealthcareInsights extends AnalyticsBase {
  risk_records: number;
  categorized_records: number;
  full_risk_snapshots: number;
  legacy_risk_records: number;
  uncategorized_risk_records: number;
  invalid_risk_records: number;
  emergency_flags: number;
  care_plans: number;
  risk_categories: CountItem[];
  specialists: CountItem[];
  daily_care_plans: DailyCount[];
  population_reference: PopulationReference | null;
  population_reference_error: string | null;
}

export interface DurationSummary {
  mean_ms: number | null;
  p50_ms: number | null;
  p95_ms: number | null;
}
export interface SystemPerformance extends DurationSummary {
  generated_at: string;
  worker_id: string;
  process_started_at: string;
  uptime_seconds: number;
  window_minutes: number;
  observation_seconds: number;
  sample_capacity: number;
  sample_limited: boolean;
  capacity_drops_since_start: number;
  requests: number;
  client_errors: number;
  server_errors: number;
  server_error_percent: number | null;
  requests_per_minute: number | null;
  statuses: CountItem[];
  endpoints: (DurationSummary & {
    method: string;
    route: string;
    requests: number;
    server_errors: number;
  })[];
  other_endpoint_requests: number;
  readiness: {
    database: "available" | "unavailable";
    model_artifacts: "verified" | "unavailable";
    model_name: string | null;
    status: "available" | "degraded";
    note: string;
  };
  notes: string[];
}
