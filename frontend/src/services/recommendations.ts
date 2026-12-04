/** Authenticated recommendation requests share token refresh and error handling. */
import type { ComprehensiveRecommendationResponse, RecommendationRequest } from "../types/recommendations";
import { authorizedFetch } from "./api";

export async function fetchComprehensiveRecommendations(payload: RecommendationRequest): Promise<ComprehensiveRecommendationResponse> {
  return authorizedFetch<ComprehensiveRecommendationResponse>("/api/v1/recommendations/comprehensive", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}
