import { beforeEach, describe, expect, it, vi } from "vitest";
import { runAssessment } from "../services/assessment";
import { submitSelectedSymptoms } from "../services/symptoms";
import { fetchComprehensivePrediction } from "../services/predictions";
import { evaluateUnifiedRisk } from "../services/risk";
import { fetchComprehensiveRecommendations } from "../services/recommendations";
import type { SymptomInputItem } from "../types/symptoms";

vi.mock("../services/symptoms", () => ({ submitSelectedSymptoms: vi.fn() }));
vi.mock("../services/predictions", () => ({ fetchComprehensivePrediction: vi.fn() }));
vi.mock("../services/risk", () => ({ evaluateUnifiedRisk: vi.fn() }));
vi.mock("../services/recommendations", () => ({ fetchComprehensiveRecommendations: vi.fn() }));

const symptoms: SymptomInputItem[] = [{ symptom_id: "cough", severity: "moderate", duration_days: 2 }];
const prediction = { classification: { predicted_disease: "Pneumonia", category: "Respiratory", urgency_level: "high" }, confidence: { confidence_percent: 60 } } as Awaited<ReturnType<typeof fetchComprehensivePrediction>>;
const risk = { risk_category: "Critical", severity_evaluation: { severity_grade: "Severe" }, emergency_assessment: { is_emergency: true } } as Awaited<ReturnType<typeof evaluateUnifiedRisk>>;
const assessment = { assessment_id: 1 } as Awaited<ReturnType<typeof submitSelectedSymptoms>>;
const recommendations = { plan_id: 4 } as Awaited<ReturnType<typeof fetchComprehensiveRecommendations>>;

describe("assessment workflow", () => {
  beforeEach(() => {
    vi.resetAllMocks();
    vi.mocked(submitSelectedSymptoms).mockResolvedValue(assessment);
    vi.mocked(fetchComprehensivePrediction).mockResolvedValue(prediction);
    vi.mocked(evaluateUnifiedRisk).mockResolvedValue(risk);
    vi.mocked(fetchComprehensiveRecommendations).mockResolvedValue(recommendations);
  });

  it("passes actual disease and risk results into recommendations", async () => {
    const result = await runAssessment(symptoms, { spo2: 89 });
    expect(result.issues).toEqual([]);
    expect(result.recommendations).toBe(recommendations);
    expect(evaluateUnifiedRisk).toHaveBeenCalledWith(expect.objectContaining({ vitals: { spo2: 89 }, disease_prediction: expect.objectContaining({ predicted_disease: "Pneumonia" }) }));
    expect(fetchComprehensiveRecommendations).toHaveBeenCalledWith(expect.objectContaining({ risk_category: "Critical", predicted_disease: "Pneumonia" }));
  });

  it("reports prediction failures while preserving emergency checks", async () => {
    vi.mocked(fetchComprehensivePrediction).mockRejectedValue(new Error("Model unavailable"));
    const result = await runAssessment(symptoms);
    expect(result.risk?.emergency_assessment.is_emergency).toBe(true);
    expect(result.prediction).toBeNull();
    expect(result.issues).toEqual(expect.arrayContaining([{ stage: "Disease prediction", message: "Model unavailable" }]));
    expect(evaluateUnifiedRisk).toHaveBeenCalledWith({ symptoms });
    expect(fetchComprehensiveRecommendations).not.toHaveBeenCalled();
  });

  it("never invents a Moderate risk when risk assessment fails", async () => {
    vi.mocked(evaluateUnifiedRisk).mockRejectedValue(new Error("Risk service offline"));
    const result = await runAssessment(symptoms);
    expect(result.assessment).toBe(assessment);
    expect(result.prediction).toBe(prediction);
    expect(result.risk).toBeNull();
    expect(result.recommendations).toBeNull();
    expect(result.issues.map((issue) => issue.stage)).toEqual(["Risk assessment", "Recommendations"]);
    expect(fetchComprehensiveRecommendations).not.toHaveBeenCalled();
  });

  it("reports recommendation failures without discarding successful results", async () => {
    vi.mocked(fetchComprehensiveRecommendations).mockRejectedValue(new Error("Plan could not be saved"));
    const result = await runAssessment(symptoms);
    expect(result.risk).toBe(risk);
    expect(result.issues).toEqual([{ stage: "Recommendations", message: "Plan could not be saved" }]);
  });

  it("does not skip emergency checks when saving symptoms fails", async () => {
    vi.mocked(submitSelectedSymptoms).mockRejectedValue(new Error("Save failed"));
    const result = await runAssessment(symptoms);
    expect(result.assessment).toBeNull();
    expect(result.risk).toBe(risk);
    expect(result.issues[0]).toEqual({ stage: "Symptoms", message: "Save failed" });
  });

  it("does not generate condition-specific advice for an undetermined prediction", async () => {
    vi.mocked(fetchComprehensivePrediction).mockResolvedValue({ ...prediction, classification: { ...prediction.classification, predicted_disease: "Undetermined Non-Specific Presentation" } });
    const result = await runAssessment(symptoms);
    expect(result.recommendations).toBeNull();
    expect(fetchComprehensiveRecommendations).not.toHaveBeenCalled();
    expect(result.issues[0].stage).toBe("Recommendations");
  });
});
