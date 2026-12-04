import { Activity, Clock, HeartHandshake, ShieldAlert, Stethoscope } from "lucide-react";
import type { ComprehensivePredictionResponse } from "../types/predictions";
import type { ComprehensiveRecommendationResponse } from "../types/recommendations";
import type { RiskCategorizationResponse, RiskCategoryTier } from "../types/risk";
import type { IntegratedSymptomAssessmentResponse } from "../types/symptoms";

interface Props {
  assessment: IntegratedSymptomAssessmentResponse | null;
  prediction: ComprehensivePredictionResponse | null;
  risk: RiskCategorizationResponse | null;
  recommendations: ComprehensiveRecommendationResponse | null;
  incomplete: boolean;
}

const PRIORITY_COLORS: Record<RiskCategoryTier, string> = {
  Critical: "border-rose-200 bg-rose-50 text-rose-950",
  High: "border-orange-200 bg-orange-50 text-orange-950",
  Moderate: "border-amber-200 bg-amber-50 text-amber-950",
  Low: "border-teal-200 bg-teal-50 text-teal-950",
};

export function AssessmentSummary({ assessment, prediction, risk, recommendations, incomplete }: Props) {
  const condition = prediction?.classification;
  const undetermined = condition?.predicted_disease.startsWith("Undetermined");
  const nextStep = risk?.emergency_assessment?.is_emergency
    ? risk.emergency_assessment.immediate_actions?.[0] ?? risk.preventive_next_steps?.[0]
    : risk?.preventive_next_steps?.[0];
  const criticalCautions = recommendations?.healthcare?.safety_precautions?.filter(
    (item) => item.severity === "CRITICAL"
  ) ?? [];

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <p className="text-sm font-semibold uppercase tracking-wider text-teal-700">Your symptom check</p>
          <h2 id="assessment-results-title" className="mt-1 text-2xl font-bold tracking-tight text-slate-950 sm:text-3xl">Your results at a glance</h2>
          {assessment && (
            <p className="mt-2 text-sm text-slate-600">
              {assessment.validated_symptoms.length} symptom{assessment.validated_symptoms.length === 1 ? "" : "s"} saved · {new Date(assessment.created_at).toLocaleString()}
            </p>
          )}
        </div>
        {incomplete && <span className="rounded-full border border-amber-200 bg-amber-50 px-3 py-1.5 text-sm font-semibold text-amber-900">Partial results</span>}
      </div>

      <div className="grid gap-4 lg:grid-cols-3">
        <section aria-label="Possible condition" className="min-w-0 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:p-6">
          <Stethoscope className="h-6 w-6 text-teal-700" aria-hidden="true" />
          <h3 className="mt-4 text-sm font-semibold text-slate-600">Possible condition</h3>
          <p className="mt-2 break-words text-xl font-bold leading-snug text-slate-950">
            {undetermined ? "Not enough information" : condition?.display_name ?? "Unavailable"}
          </p>
          <p className="mt-3 text-base leading-relaxed text-slate-600">
            {condition && !undetermined
              ? "A possible match for your symptoms. A healthcare professional can confirm the cause."
              : "A condition could not be identified. Review the messages and try the check again."}
          </p>
        </section>

        <section aria-label="Care priority" className={`min-w-0 rounded-2xl border p-5 sm:p-6 ${risk ? PRIORITY_COLORS[risk.risk_category] : "border-slate-200 bg-slate-50 text-slate-900"}`}>
          <Activity className="h-6 w-6" aria-hidden="true" />
          <h3 className="mt-4 text-sm font-semibold">Care priority</h3>
          <p className="mt-2 text-2xl font-bold">{risk ? `${risk.risk_category} priority` : "Unavailable"}</p>
          <p className="mt-2 text-base leading-relaxed">{risk?.care_priority ?? "Your care priority has not been assessed."}</p>
          {risk?.response_window && <p className="mt-4 flex items-start gap-2 text-sm font-semibold"><Clock className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />{risk.response_window}</p>}
        </section>

        <section aria-label="Next step" className="min-w-0 rounded-2xl bg-slate-900 p-5 text-white shadow-sm sm:p-6">
          <HeartHandshake className="h-6 w-6 text-teal-300" aria-hidden="true" />
          <h3 className="mt-4 text-sm font-semibold text-slate-300">Your next step</h3>
          <p className="mt-2 text-base font-medium leading-relaxed">{nextStep ?? "Next-step advice is unavailable. Retry the risk assessment before relying on a care plan."}</p>
          {risk?.recommended_care_setting && <p className="mt-4 border-t border-white/15 pt-4 text-sm leading-relaxed text-slate-300">Where: {risk.recommended_care_setting}</p>}
        </section>
      </div>

      {criticalCautions.length > 0 && (
        <section aria-label="Important medicine and allergy cautions" className="rounded-2xl border border-rose-200 bg-rose-50 p-5 text-rose-950">
          <h3 className="flex items-center gap-2 text-base font-semibold"><ShieldAlert className="h-5 w-5 shrink-0" aria-hidden="true" />Important medicine and allergy cautions</h3>
          <ul className="mt-3 space-y-3 text-base leading-relaxed">
            {criticalCautions.map((item, index) => <li key={`${item.title}-${index}`}><strong>{item.title}:</strong> {item.detail}</li>)}
          </ul>
        </section>
      )}

      <p className="rounded-xl border border-teal-100 bg-teal-50/60 px-4 py-3 text-sm leading-relaxed text-teal-950">
        Educational guidance only. These results cannot confirm a diagnosis or replace professional medical care. Open the sections below for the full breakdown.
      </p>
    </div>
  );
}
