/** Authenticated risk requests share token refresh and error handling. */
import type { RiskCategorizationRequest, RiskCategorizationResponse, SavedRiskAssessmentItem } from "../types/risk";
import { authorizedFetch } from "./api";

export async function evaluateUnifiedRisk(payload: RiskCategorizationRequest): Promise<RiskCategorizationResponse> {
  return authorizedFetch<RiskCategorizationResponse>("/api/v1/risk/categorize", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function fetchMyRiskAssessments(): Promise<SavedRiskAssessmentItem[]> {
  return authorizedFetch<SavedRiskAssessmentItem[]>("/api/v1/risk/assessments/me");
}
