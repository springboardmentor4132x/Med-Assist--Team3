/**
 * API client service for Module 4: Health Risk Assessment & Unified Risk Categorization.
 */

import type {
  RiskCategorizationRequest,
  RiskCategorizationResponse,
  SavedRiskAssessmentItem,
} from "../types/risk";
import { authorizedFetch, getStoredTokens } from "./api";

const API_BASE =
  (import.meta.env.VITE_API_BASE_URL as string | undefined)?.replace(/\/$/, "") ?? "";

export async function evaluateUnifiedRisk(
  payload: RiskCategorizationRequest
): Promise<RiskCategorizationResponse> {
  const { accessToken } = getStoredTokens();
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
  };
  if (accessToken) {
    headers["Authorization"] = `Bearer ${accessToken}`;
  }

  const response = await fetch(`${API_BASE}/api/v1/risk/categorize`, {
    method: "POST",
    headers,
    body: JSON.stringify(payload),
  });

  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || `Risk categorization failed (${response.status})`);
  }

  return response.json();
}

export async function fetchMyRiskAssessments(): Promise<SavedRiskAssessmentItem[]> {
  return authorizedFetch<SavedRiskAssessmentItem[]>("/api/v1/risk/assessments/me");
}
