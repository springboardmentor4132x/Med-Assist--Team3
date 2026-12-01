/**
 * API client service for Module 5: Treatment Recommendation & Advisory Plans.
 */

import type {
  ComprehensiveRecommendationResponse,
  RecommendationRequest,
} from "../types/recommendations";
import { getStoredTokens } from "./api";

const API_BASE =
  (import.meta.env.VITE_API_BASE_URL as string | undefined)?.replace(/\/$/, "") ?? "";

export async function fetchComprehensiveRecommendations(
  payload: RecommendationRequest
): Promise<ComprehensiveRecommendationResponse> {
  const { accessToken } = getStoredTokens();
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
  };
  if (accessToken) {
    headers["Authorization"] = `Bearer ${accessToken}`;
  }

  const response = await fetch(`${API_BASE}/api/v1/recommendations/comprehensive`, {
    method: "POST",
    headers,
    body: JSON.stringify(payload),
  });

  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(
      errorData.detail || `Treatment recommendations request failed (${response.status})`
    );
  }

  return response.json();
}
