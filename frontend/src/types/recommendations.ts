/**
 * TypeScript definitions for Module 5: Treatment Recommendation & Clinical Advisory Engine.
 */

export interface RecommendationRequest {
  predicted_disease?: string;
  disease_category?: string;
  symptoms: string[];
  risk_category: string;
  severity_grade?: string;
  patient_age?: number;
}

export interface SafetyPrecautionItem {
  severity: "CRITICAL" | "CAUTION" | "INFO";
  title: string;
  detail: string;
  source_context: string;
}

export interface HealthcareRecommendationResult {
  matched_profile: string;
  recommended_specialist: string;
  secondary_specialists: string[];
  urgency_banner: string;
  supportive_care_steps: string[];
  symptom_targeted_relief: string[];
  safety_precautions: SafetyPrecautionItem[];
  clinical_disclaimer: string;
}

export interface PreventiveCareResult {
  matched_profile: string;
  preventive_measures: string[];
  recommended_screenings: string[];
  vaccination_reminders: string[];
  contagion_and_hygiene_precautions: string[];
}

export interface LifestylePillarItem {
  pillar:
    | "Nutrition & Hydration"
    | "Physical Activity & Rest"
    | "Sleep Hygiene"
    | "Habit Modification";
  recommendation: string;
  rationale: string;
}

export interface LifestyleAdviceResult {
  matched_profile: string;
  nutrition_and_hydration: string[];
  activity_and_rest: string[];
  personalized_habit_adjustments: LifestylePillarItem[];
  things_to_avoid: string[];
}

export interface FollowUpGuidanceResult {
  follow_up_window: string;
  urgency_level: string;
  recommended_consultation_type: string;
  when_to_consult_doctor: string[];
  immediate_er_triggers: string[];
  home_monitoring_checklist: string[];
  questions_for_doctor: string[];
}

export interface ComprehensiveRecommendationResponse {
  plan_id: number | null;
  condition_context: string;
  risk_category: string;
  healthcare: HealthcareRecommendationResult;
  preventive_care: PreventiveCareResult;
  lifestyle_advice: LifestyleAdviceResult;
  follow_up: FollowUpGuidanceResult;
  clinical_disclaimer: string;
  generated_at: string;
}
