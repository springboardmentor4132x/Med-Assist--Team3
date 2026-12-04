import type { ComprehensivePredictionResponse } from "../types/predictions";
import type { ComprehensiveRecommendationResponse } from "../types/recommendations";
import type { RiskCategorizationResponse } from "../types/risk";
import type { IntegratedSymptomAssessmentResponse } from "../types/symptoms";

export const assessmentFixture: IntegratedSymptomAssessmentResponse = {
  assessment_id: 1, user_id: 1, created_at: "2026-12-04T10:00:00Z",
  validated_symptoms: [{ symptom_id: "cough", name: "Cough", category: "Respiratory", severity: "moderate", duration_days: 2, clinical_weight: 3, is_red_flag: false, description: "Cough" }],
  warnings: [], has_red_flags: false, red_flag_symptoms: [], cluster_coherence: "high",
  top_correlated_pairs: [], suggested_co_occurring_symptoms: [], primary_affected_systems: ["Respiratory"], potential_disease_categories: [],
  medical_history_context: { medical_history_id: 1, blood_group: null, chronic_conditions: [], allergies: [], current_medications: [], past_surgeries: [], family_history: [], lifestyle_factors: {}, previous_assessments_count: 0, history_last_updated_at: null },
};

export const predictionFixture: ComprehensivePredictionResponse = {
  classification: { predicted_disease: "Common Cold", display_name: "Common cold", category: "Respiratory", icd10: "J00", urgency_level: "low", description: "Educational example condition.", matched_symptoms: ["cough"], primary_symptoms_matched: ["cough"], total_symptoms_evaluated: 1, match_ratio: 1 },
  probabilities: [], differential_diagnoses: [], triage_urgency: "low", clinical_summary: "Educational example result.",
  confidence: { score_kind: "symptom_alignment_heuristic", clinical_validation: false, confidence_score: 0.35, confidence_percent: 35, confidence_level: "Low", margin_of_separation: 0.1, symptom_coverage: 1, hallmark_symptoms_present: 1, ambiguity_flag: true, clinical_recommendation: "Review with a clinician." },
  model_information: { model: "Example", clinical_validation: false, evaluation: "Educational benchmark", limitations: "Clinical accuracy has not been established." },
};

export const riskFixture: RiskCategorizationResponse = {
  assessment_id: 2, risk_category: "Low", composite_risk_score: 15,
  care_priority: "Routine follow-up", response_window: "As needed", recommended_care_setting: "Primary care",
  escalation_triggered: false, escalation_reason: null,
  severity_evaluation: { overall_severity_score: 10, severity_grade: "Mild", total_symptoms_evaluated: 1, total_clinical_weight: 3, max_symptom_weight: 3, average_symptom_weight: 3, red_flag_count: 0, symptom_details: [], organ_system_burdens: [], severity_summary: "Mild reported symptoms", evaluated_at: "2026-12-04T10:00:00Z" },
  health_risk_calculation: {
    method: "educational_rule_index_v1", clinical_validation: false, status: "provisional", risk_score: 5, risk_category: "Low", contributing_factors: [], message: "Educational index, not a disease probability.",
    population_context: { source: "CDC BRFSS", source_url: "https://data.cdc.gov/", year: 2023, geography: "State/territory medians", statistic: "Population context only", use: "Descriptive only", indicators: [] },
  },
  emergency_assessment: { is_emergency: false, urgency_tier: "NON_EMERGENCY", risk_score: 0, primary_emergency_category: null, red_flags: [], vital_warnings: [], immediate_actions: [], triage_summary: "No emergency flags identified by the example service.", emergency_hotlines: {}, recommended_destination: "Primary care", assessed_at: "2026-12-04T10:00:00Z" },
  domain_breakdown: [], preventive_next_steps: ["Next-step advice returned by the risk service."], categorization_summary: "Educational example priority.", assessed_at: "2026-12-04T10:00:00Z",
};

export const recommendationsFixture: ComprehensiveRecommendationResponse = {
  plan_id: 3, condition_context: "Common cold", risk_category: "Low", clinical_disclaimer: "Educational guidance only.", generated_at: "2026-12-04T10:00:00Z",
  healthcare: { matched_profile: "Common cold", recommended_specialist: "General physician", secondary_specialists: [], urgency_banner: "Care guidance from the service.", supportive_care_steps: ["Example care advice from the service."], symptom_targeted_relief: [], safety_precautions: [], clinical_disclaimer: "Educational guidance only." },
  preventive_care: { matched_profile: "Common cold", preventive_measures: [], recommended_screenings: [], vaccination_reminders: [], contagion_and_hygiene_precautions: [] },
  lifestyle_advice: { matched_profile: "Common cold", nutrition_and_hydration: [], activity_and_rest: [], personalized_habit_adjustments: [], things_to_avoid: [] },
  follow_up: { follow_up_window: "As needed", urgency_level: "ROUTINE_MONITORING", recommended_consultation_type: "Primary care", when_to_consult_doctor: [], immediate_er_triggers: [], home_monitoring_checklist: [], questions_for_doctor: [] },
};
