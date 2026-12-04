/**
 * TypeScript types for Module 4: Risk Assessment, Severity Evaluation & Risk Categorization.
 */

import type { EmergencyAssessmentResponse, VitalSignsInput } from "./emergency";

export type SeverityGrade = "Minimal" | "Mild" | "Moderate" | "Severe" | "Critical";
export type RiskCategoryTier = "Low" | "Moderate" | "High" | "Critical";

export interface SymptomSeverityDetail {
  symptom_id: string;
  display_name: string;
  system_category: string;
  reported_intensity: "mild" | "moderate" | "severe";
  duration_days: number;
  clinical_weight: number;
  intensity_multiplier: number;
  duration_multiplier: number;
  weighted_severity_score: number;
  is_red_flag: boolean;
}

export interface OrganSystemBurden {
  system: string;
  symptom_count: number;
  cumulative_weight: number;
  average_weight: number;
  burden_level: "Low" | "Moderate" | "High" | "Critical";
}

export interface SeverityEvaluationResponse {
  overall_severity_score: number;
  severity_grade: SeverityGrade;
  total_symptoms_evaluated: number;
  total_clinical_weight: number;
  max_symptom_weight: number;
  average_symptom_weight: number;
  red_flag_count: number;
  symptom_details: SymptomSeverityDetail[];
  organ_system_burdens: OrganSystemBurden[];
  severity_summary: string;
  evaluated_at: string;
}

export interface HealthRiskFactorItem {
  factor: string;
  points: number;
  details: unknown;
  note?: string;
}

export interface HealthRiskCalculationResult {
  method: string;
  clinical_validation: false;
  population_context: {
    source: string;
    source_url: string;
    year: number;
    geography: string;
    statistic: string;
    use: string;
    indicators: Array<{ id: string; topic: string; response: string; percent: number; source_footnote: string }>;
  };
  status: string;
  risk_score: number;
  risk_category: string;
  contributing_factors: HealthRiskFactorItem[];
  message: string;
  assessment_id?: number;
}

export interface RiskDomainBreakdown {
  domain: string;
  raw_score: number;
  weight_percent: number;
  weighted_contribution: number;
  status: string;
  summary: string;
}

export interface RiskCategorizationRequest {
  symptoms: Array<{
    symptom_id: string;
    severity: "mild" | "moderate" | "severe";
    duration_days: number;
  }>;
  vitals?: VitalSignsInput;
  patient_age?: number;
  disease_prediction?: {
    predicted_disease?: string;
    urgency_level?: string;
    confidence_percent?: number;
  };
}

export interface RiskCategorizationResponse {
  assessment_id: number | null;
  risk_category: RiskCategoryTier;
  composite_risk_score: number;
  care_priority: string;
  response_window: string;
  recommended_care_setting: string;
  escalation_triggered: boolean;
  escalation_reason: string | null;
  severity_evaluation: SeverityEvaluationResponse;
  health_risk_calculation: HealthRiskCalculationResult;
  emergency_assessment: EmergencyAssessmentResponse;
  domain_breakdown: RiskDomainBreakdown[];
  preventive_next_steps: string[];
  categorization_summary: string;
  assessed_at: string;
}

export interface SavedRiskAssessmentItem {
  id: number;
  user_id: number;
  risk_score: number | null;
  risk_category: string;
  status: string;
  contributing_factors: HealthRiskFactorItem[];
  created_at: string;
}
