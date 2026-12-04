import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { SymptomSelectionPage } from "../pages/SymptomSelectionPage";
import { runAssessment } from "../services/assessment";
import { fetchMySymptomAssessments, fetchSymptomsCatalog } from "../services/symptoms";
import { assessmentFixture, predictionFixture, recommendationsFixture, riskFixture } from "./uiFixtures";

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
    vi.stubGlobal("requestAnimationFrame", () => 1);
  });

  it("shows failures and clears previous cards when a later assessment fails", async () => {
    const success = { assessment: assessmentFixture, prediction: predictionFixture, risk: riskFixture, recommendations: recommendationsFixture, issues: [] };
    vi.mocked(runAssessment).mockResolvedValueOnce(success).mockResolvedValueOnce({
      assessment: null, prediction: null, risk: null, recommendations: null,
      issues: [
        { stage: "Disease prediction", message: "Model unavailable" },
        { stage: "Risk assessment", message: "Risk service offline" },
        { stage: "Recommendations", message: "Recommendations could not be generated" },
      ],
    });
    render(<MemoryRouter><SymptomSelectionPage /></MemoryRouter>);
    await userEvent.click(await screen.findByRole("button", { name: "Add Cough" }));
    await userEvent.click(screen.getByRole("button", { name: "Check symptoms" }));
    expect(await screen.findByRole("heading", { name: "Your results at a glance" })).toBeVisible();
    expect(within(screen.getByRole("region", { name: "Possible condition" })).getByText("Common cold")).toBeVisible();
    expect(screen.getByTestId("prediction")).not.toBeVisible();
    expect(screen.getByTestId("risk")).not.toBeVisible();
    expect(screen.getByTestId("recommendations")).not.toBeVisible();
    await userEvent.click(screen.getByText("Possible conditions", { exact: true }));
    await userEvent.click(screen.getByText("Care priority details", { exact: true }));
    await userEvent.click(screen.getByText("Care & follow-up", { exact: true }));
    expect(screen.getByTestId("prediction")).toBeVisible();
    expect(screen.getByTestId("risk")).toBeVisible();
    expect(screen.getByTestId("recommendations")).toBeVisible();
    await userEvent.click(screen.getByRole("button", { name: "Check symptoms" }));
    await waitFor(() => expect(screen.getByRole("alert")).toHaveTextContent("Assessment incomplete"));
    expect(screen.getByRole("alert")).toHaveTextContent("Model unavailable");
    expect(screen.getByRole("alert")).toHaveTextContent("Risk service offline");
    expect(screen.getByRole("alert")).toHaveTextContent("Recommendations could not be generated");
    expect(screen.queryByTestId("prediction")).not.toBeInTheDocument();
    expect(screen.queryByTestId("risk")).not.toBeInTheDocument();
    expect(screen.queryByTestId("recommendations")).not.toBeInTheDocument();
    expect(screen.queryByRole("heading", { name: "Your results at a glance" })).not.toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Your check could not be completed" })).toBeVisible();
  });

  it("keeps symptom red flags visible when the risk service is unavailable", async () => {
    vi.mocked(runAssessment).mockResolvedValueOnce({
      assessment: { ...assessmentFixture, has_red_flags: true, red_flag_symptoms: ["chest_pain"] },
      prediction: predictionFixture, risk: null, recommendations: null,
      issues: [{ stage: "Risk assessment", message: "Risk service offline" }],
    });
    render(<MemoryRouter><SymptomSelectionPage /></MemoryRouter>);
    await userEvent.click(await screen.findByRole("button", { name: "Add Cough" }));
    await userEvent.click(screen.getByRole("button", { name: "Check symptoms" }));
    const warning = await screen.findByText("Symptoms that may need urgent attention");
    expect(warning).toBeVisible();
    expect(warning.closest("details")).toBeNull();
    expect(screen.getByText(/chest pain/i)).toBeVisible();
    expect(within(screen.getByRole("region", { name: "Care priority" })).getByText("Unavailable")).toBeVisible();
  });

  it("filters categories and aliases without losing selected symptoms", async () => {
    vi.mocked(fetchSymptomsCatalog).mockResolvedValueOnce([
      { id: "cough", name: "Cough", category: "Respiratory", clinical_weight: 3, is_red_flag: false, aliases: [], description: "Cough" },
      { id: "chest_pain", name: "Chest pain", category: "Cardiovascular", clinical_weight: 7, is_red_flag: true, aliases: ["Chest pressure"], description: "Chest pain" },
    ]);
    render(<MemoryRouter><SymptomSelectionPage /></MemoryRouter>);
    await userEvent.click(await screen.findByRole("button", { name: "Add Cough" }));
    await userEvent.selectOptions(screen.getByRole("combobox", { name: "Symptom category" }), "Cardiovascular");
    expect(screen.queryByRole("button", { name: "Remove Cough", pressed: true })).not.toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Add Chest pain" })).toBeVisible();
    expect(screen.getByRole("heading", { name: "Your symptoms (1)" })).toBeVisible();
    expect(screen.getByRole("link", { name: "Review 1 selected symptom" })).toHaveAttribute("href", "#selected-symptoms");
    await userEvent.selectOptions(screen.getByRole("combobox", { name: "Symptom category" }), "All");
    await userEvent.type(screen.getByRole("searchbox", { name: "Search symptoms" }), "pressure");
    expect(screen.getByRole("button", { name: "Add Chest pain" })).toBeVisible();
    expect(screen.queryByRole("button", { name: "Remove Cough", pressed: true })).not.toBeInTheDocument();
    await userEvent.clear(screen.getByRole("searchbox", { name: "Search symptoms" }));
    expect(screen.getByRole("button", { name: "Remove Cough", pressed: true })).toBeVisible();
  });

  it("submits the selected severity and optional measurements from the compact controls", async () => {
    vi.mocked(runAssessment).mockResolvedValueOnce({ assessment: assessmentFixture, prediction: predictionFixture, risk: riskFixture, recommendations: recommendationsFixture, issues: [] });
    render(<MemoryRouter><SymptomSelectionPage /></MemoryRouter>);
    await userEvent.click(await screen.findByRole("button", { name: "Add Cough" }));
    await userEvent.selectOptions(screen.getByRole("combobox", { name: "Severity" }), "severe");
    await userEvent.click(screen.getByRole("button", { name: /measurements.*optional/i, expanded: false }));
    await userEvent.type(screen.getByRole("spinbutton", { name: "Heart Rate (bpm)" }), "80");
    await userEvent.type(screen.getByRole("spinbutton", { name: /oxygen/i }), "98");
    await userEvent.click(screen.getByRole("button", { name: "Check symptoms" }));
    expect(runAssessment).toHaveBeenCalledWith([{ symptom_id: "cough", severity: "severe", duration_days: 2 }], { heart_rate: 80, spo2: 98 });
  });
});
