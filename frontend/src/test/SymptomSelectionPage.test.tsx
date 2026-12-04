import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { SymptomSelectionPage } from "../pages/SymptomSelectionPage";
import { runAssessment } from "../services/assessment";
import { fetchMySymptomAssessments, fetchSymptomsCatalog } from "../services/symptoms";

vi.mock("../components/AppNavbar", () => ({ AppNavbar: () => null }));
vi.mock("../components/DiseasePredictionCard", () => ({ DiseasePredictionCard: () => <div data-testid="prediction">Prediction result</div> }));
vi.mock("../components/RiskAssessmentCard", () => ({ RiskAssessmentCard: () => <div data-testid="risk">Risk result</div> }));
vi.mock("../components/TreatmentRecommendationCard", () => ({ TreatmentRecommendationCard: () => <div data-testid="recommendations">Recommendation result</div> }));
vi.mock("../components/EmergencyAlertBanner", () => ({ EmergencyAlertBanner: () => null }));
vi.mock("../services/assessment", () => ({ runAssessment: vi.fn() }));
vi.mock("../services/symptoms", () => ({ fetchMySymptomAssessments: vi.fn(), fetchSymptomsCatalog: vi.fn() }));

describe("symptom assessment feedback", () => {
  afterEach(() => vi.unstubAllGlobals());
  beforeEach(() => {
    vi.resetAllMocks();
    vi.mocked(fetchSymptomsCatalog).mockResolvedValue([{ id: "cough", name: "Cough", category: "Respiratory", clinical_weight: 3, is_red_flag: false, aliases: [], description: "Cough" }]);
    vi.mocked(fetchMySymptomAssessments).mockResolvedValue([]);
    vi.stubGlobal("requestAnimationFrame", (callback: FrameRequestCallback) => { callback(0); return 1; });
  });

  it("shows failures and clears previous cards when a later assessment fails", async () => {
    const success = { assessment: null, prediction: {}, risk: { emergency_assessment: null }, recommendations: {}, issues: [] } as unknown as Awaited<ReturnType<typeof runAssessment>>;
    vi.mocked(runAssessment).mockResolvedValueOnce(success).mockResolvedValueOnce({
      assessment: null, prediction: null, risk: null, recommendations: null,
      issues: [
        { stage: "Disease prediction", message: "Model unavailable" },
        { stage: "Risk assessment", message: "Risk service offline" },
        { stage: "Recommendations", message: "Recommendations could not be generated" },
      ],
    });
    render(<MemoryRouter><SymptomSelectionPage /></MemoryRouter>);
    await userEvent.click(await screen.findByRole("button", { name: "Select" }));
    await userEvent.click(screen.getByRole("button", { name: /analyze.*submit assessment/i }));
    expect(await screen.findByTestId("prediction")).toBeInTheDocument();
    expect(screen.getByTestId("risk")).toBeInTheDocument();
    expect(screen.getByTestId("recommendations")).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: /analyze.*submit assessment/i }));
    await waitFor(() => expect(screen.getByRole("alert")).toHaveTextContent("Assessment incomplete"));
    expect(screen.getByRole("alert")).toHaveTextContent("Model unavailable");
    expect(screen.getByRole("alert")).toHaveTextContent("Risk service offline");
    expect(screen.getByRole("alert")).toHaveTextContent("Recommendations could not be generated");
    expect(screen.queryByTestId("prediction")).not.toBeInTheDocument();
    expect(screen.queryByTestId("risk")).not.toBeInTheDocument();
    expect(screen.queryByTestId("recommendations")).not.toBeInTheDocument();
  });
});
