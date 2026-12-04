import { submitSelectedSymptoms } from "./symptoms";
import { fetchComprehensivePrediction } from "./predictions";
import { evaluateUnifiedRisk } from "./risk";
import { fetchComprehensiveRecommendations } from "./recommendations";
import type { SymptomInputItem } from "../types/symptoms";
import type { VitalSignsInput } from "../types/emergency";

export interface AssessmentIssue {
  stage: "Symptoms" | "Disease prediction" | "Risk assessment" | "Recommendations";
  message: string;
}

function failure(stage: AssessmentIssue["stage"], reason: unknown): AssessmentIssue {
  return {
    stage,
    message: reason instanceof Error ? reason.message : "This part of the assessment is unavailable. Please try again.",
  };
}

/** Preserve independent results and report each failure without inventing defaults. */
export async function runAssessment(symptoms: SymptomInputItem[], vitals?: VitalSignsInput) {
  const issues: AssessmentIssue[] = [];
  const symptomIds = symptoms.map((s) => s.symptom_id);
  const [submission, predictionResult] = await Promise.allSettled([
    submitSelectedSymptoms(symptoms),
    fetchComprehensivePrediction(symptomIds),
  ]);
  const assessment = submission.status === "fulfilled" ? submission.value : null;
  const prediction = predictionResult.status === "fulfilled" ? predictionResult.value : null;
  if (submission.status === "rejected") issues.push(failure("Symptoms", submission.reason));
  if (predictionResult.status === "rejected") issues.push(failure("Disease prediction", predictionResult.reason));

  // Red-flag and vital-sign checks still run when disease prediction is unavailable.
  let risk: Awaited<ReturnType<typeof evaluateUnifiedRisk>> | null = null;
  try {
    risk = await evaluateUnifiedRisk({
      symptoms,
      ...(vitals ? { vitals } : {}),
      ...(prediction ? {
        disease_prediction: {
          predicted_disease: prediction.classification.predicted_disease,
          urgency_level: prediction.classification.urgency_level,
          confidence_percent: prediction.confidence.confidence_percent,
        },
      } : {}),
    });
  } catch (reason) {
    issues.push(failure("Risk assessment", reason));
  }

  let recommendations: Awaited<ReturnType<typeof fetchComprehensiveRecommendations>> | null = null;
  if (prediction && risk && !prediction.classification.predicted_disease.startsWith("Undetermined")) {
    try {
      recommendations = await fetchComprehensiveRecommendations({
        predicted_disease: prediction.classification.predicted_disease,
        disease_category: prediction.classification.category,
        symptoms: symptomIds,
        risk_category: risk.risk_category,
        severity_grade: risk.severity_evaluation.severity_grade,
      });
    } catch (reason) {
      issues.push(failure("Recommendations", reason));
    }
  } else {
    issues.push({stage: "Recommendations", message: "Recommendations are unavailable until disease prediction and risk assessment both return usable results."});
  }

  return { assessment, prediction, risk, recommendations, issues };
}
