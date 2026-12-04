import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";
import { AssessmentSummary } from "../components/AssessmentSummary";
import { ResultDetails } from "../components/ResultDetails";
import { TreatmentRecommendationCard } from "../components/TreatmentRecommendationCard";
import { assessmentFixture, predictionFixture, recommendationsFixture, riskFixture } from "./uiFixtures";

describe("patient result summary", () => {
  it("puts the possible condition, care priority and service-provided next step together", () => {
    render(<AssessmentSummary assessment={assessmentFixture} prediction={predictionFixture} risk={riskFixture} recommendations={recommendationsFixture} incomplete={false} />);
    expect(screen.getByRole("heading", { name: "Your results at a glance" })).toBeVisible();
    expect(within(screen.getByRole("region", { name: "Possible condition" })).getByText("Common cold")).toBeVisible();
    expect(within(screen.getByRole("region", { name: "Care priority" })).getByText("Low priority")).toBeVisible();
    expect(within(screen.getByRole("region", { name: "Next step" })).getByText(riskFixture.preventive_next_steps[0])).toBeVisible();
    expect(screen.getByText(/results cannot confirm a diagnosis/i)).toBeVisible();
  });

  it("does not invent a condition or reassuring priority when services are unavailable", () => {
    render(<AssessmentSummary assessment={assessmentFixture} prediction={null} risk={null} recommendations={null} incomplete />);
    expect(screen.getAllByText("Unavailable")).toHaveLength(2);
    expect(screen.getByText("Partial results")).toBeVisible();
    expect(screen.queryByText("Low priority")).not.toBeInTheDocument();
    expect(screen.getByText(/retry the risk assessment/i)).toBeVisible();
  });

  it("keeps emergency instructions and critical medicine cautions visible outside disclosures", () => {
    const risk = { ...riskFixture, risk_category: "Critical" as const, emergency_assessment: { ...riskFixture.emergency_assessment, is_emergency: true, immediate_actions: ["Immediate advice from the emergency service."] } };
    const recommendations = { ...recommendationsFixture, healthcare: { ...recommendationsFixture.healthcare, safety_precautions: [{ severity: "CRITICAL" as const, title: "Medicine caution", detail: "Important safety message from the service.", source_context: "Recorded allergy" }] } };
    render(<AssessmentSummary assessment={assessmentFixture} prediction={predictionFixture} risk={risk} recommendations={recommendations} incomplete={false} />);
    expect(screen.getByText(risk.emergency_assessment.immediate_actions[0])).toBeVisible();
    const caution = screen.getByRole("region", { name: "Important medicine and allergy cautions" });
    expect(caution).toBeVisible();
    expect(caution.closest("details")).toBeNull();
    expect(within(caution).getByText(/important safety message/i)).toBeVisible();
  });

  it("labels an undetermined prediction without presenting it as a diagnosis", () => {
    const prediction = { ...predictionFixture, classification: { ...predictionFixture.classification, predicted_disease: "Undetermined Non-Specific Presentation" } };
    render(<AssessmentSummary assessment={null} prediction={prediction} risk={riskFixture} recommendations={null} incomplete={false} />);
    expect(screen.getByText("Not enough information")).toBeVisible();
    expect(screen.queryByText("Common cold")).not.toBeInTheDocument();
  });
});

it("lets patients open and close optional result details", async () => {
  render(<ResultDetails id="example-details" title="More about this result" description="Optional explanation"><p>Detailed explanation</p></ResultDetails>);
  const content = screen.getByText("Detailed explanation");
  expect(content).not.toBeVisible();
  await userEvent.click(screen.getByText("More about this result"));
  expect(content).toBeVisible();
  await userEvent.click(screen.getByText("More about this result"));
  expect(content).not.toBeVisible();
});

it("announces which care-plan section is selected", async () => {
  render(<TreatmentRecommendationCard recommendations={recommendationsFixture} />);
  expect(screen.getByRole("button", { name: "Care advice", pressed: true })).toBeVisible();
  await userEvent.click(screen.getByRole("button", { name: "Prevention" }));
  expect(screen.getByRole("button", { name: "Prevention", pressed: true })).toBeVisible();
  expect(screen.getByRole("button", { name: "Care advice", pressed: false })).toBeVisible();
});
