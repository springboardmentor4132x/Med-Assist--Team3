import React, { useState } from "react";
import {
  AlertTriangle,
  CalendarClock,
  CheckCircle2,
  ClipboardCheck,
  HeartHandshake,
  Shield,
  ShieldAlert,
  Stethoscope,
  Utensils,
} from "lucide-react";
import type { ComprehensiveRecommendationResponse } from "../types/recommendations";

interface Props {
  recommendations: ComprehensiveRecommendationResponse;
}

type AdvisoryTab = "healthcare" | "preventive" | "lifestyle" | "followup";

export const TreatmentRecommendationCard: React.FC<Props> = ({ recommendations }) => {
  const [activeTab, setActiveTab] = useState<AdvisoryTab>("healthcare");
  const { healthcare, preventive_care, lifestyle_advice, follow_up } = recommendations;

  const tabs: Array<{ id: AdvisoryTab; label: string; icon: React.ReactNode }> = [
    {
      id: "healthcare",
      label: "Healthcare & Safety",
      icon: <Stethoscope className="h-3.5 w-3.5" />,
    },
    {
      id: "preventive",
      label: "Preventive Care",
      icon: <Shield className="h-3.5 w-3.5" />,
    },
    {
      id: "lifestyle",
      label: "Diet & Lifestyle",
      icon: <Utensils className="h-3.5 w-3.5" />,
    },
    {
      id: "followup",
      label: "Follow-Up & Doctor Consult",
      icon: <CalendarClock className="h-3.5 w-3.5" />,
    },
  ];

  return (
    <section className="space-y-5 rounded-2xl border border-emerald-200 bg-white p-6 shadow-md sm:p-7">
      {/* Header */}
      <div className="flex flex-wrap items-start justify-between gap-4 border-b border-slate-100 pb-4">
        <div className="flex items-start gap-3">
          <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-emerald-700 text-white shadow-xs">
            <HeartHandshake className="h-6 w-6" />
          </div>
          <div>
            <span className="text-xs font-bold uppercase tracking-wider text-emerald-700">
              Clinical Care &amp; Advisory Plan
            </span>
            <h2 className="text-xl font-bold text-slate-900 sm:text-2xl">
              {healthcare.recommended_specialist}
            </h2>
            <p className="mt-0.5 text-xs text-slate-500">
              Tailored for <strong>{recommendations.condition_context}</strong> •{" "}
              {recommendations.risk_category} Risk Priority
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <span className="rounded-full border border-emerald-200 bg-emerald-50 px-3 py-1 text-xs font-bold text-emerald-800">
            Follow-Up: {follow_up.follow_up_window}
          </span>
        </div>
      </div>

      {/* Urgency Guidance Strip */}
      <div className="rounded-xl border border-teal-200 bg-teal-50/70 px-4 py-3 text-xs font-semibold text-teal-950">
        {healthcare.urgency_banner}
      </div>

      {/* Tab Navigation */}
      <div className="flex flex-wrap gap-2 border-b border-slate-100 pb-3">
        {tabs.map((tab) => {
          const isActive = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              type="button"
              onClick={() => setActiveTab(tab.id)}
              className={`inline-flex items-center gap-1.5 rounded-xl px-3.5 py-2 text-xs font-semibold transition ${
                isActive
                  ? "bg-emerald-700 text-white shadow-xs"
                  : "border border-slate-200 bg-slate-50 text-slate-600 hover:bg-slate-100"
              }`}
            >
              {tab.icon}
              {tab.label}
            </button>
          );
        })}
      </div>

      {/* Tab Content */}
      {activeTab === "healthcare" && (
        <div className="space-y-4">
          {healthcare.safety_precautions.length > 0 && (
            <div className="space-y-2">
              <h3 className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-rose-900">
                <ShieldAlert className="h-4 w-4 text-rose-600" />
                Personalized Allergy &amp; Contraindication Screening
              </h3>
              <div className="grid gap-2.5 sm:grid-cols-2">
                {healthcare.safety_precautions.map((item, idx) => (
                  <div
                    key={idx}
                    className={`rounded-xl border p-3 text-xs ${
                      item.severity === "CRITICAL"
                        ? "border-rose-300 bg-rose-50/80 text-rose-950"
                        : item.severity === "CAUTION"
                          ? "border-amber-300 bg-amber-50/70 text-amber-950"
                          : "border-sky-200 bg-sky-50/60 text-sky-950"
                    }`}
                  >
                    <div className="flex items-center justify-between gap-2 font-bold">
                      <span>{item.title}</span>
                      <span className="rounded bg-white/80 px-1.5 py-0.5 text-[10px] uppercase">
                        {item.severity}
                      </span>
                    </div>
                    <p className="mt-1 leading-relaxed opacity-90">{item.detail}</p>
                  </div>
                ))}
              </div>
            </div>
          )}

          <div className="grid gap-4 lg:grid-cols-2">
            <div className="rounded-xl border border-slate-200 bg-slate-50/60 p-4">
              <h3 className="text-xs font-bold uppercase tracking-wider text-slate-700">
                Recommended Supportive Care Steps
              </h3>
              <ul className="mt-2.5 space-y-2">
                {healthcare.supportive_care_steps.map((step, i) => (
                  <li key={i} className="flex items-start gap-2 text-xs text-slate-700">
                    <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-emerald-600" />
                    <span>{step}</span>
                  </li>
                ))}
              </ul>
            </div>

            <div className="rounded-xl border border-slate-200 bg-slate-50/60 p-4">
              <h3 className="text-xs font-bold uppercase tracking-wider text-slate-700">
                Symptom-Targeted Comfort Measures
              </h3>
              <ul className="mt-2.5 space-y-2">
                {healthcare.symptom_targeted_relief.map((step, i) => (
                  <li key={i} className="flex items-start gap-2 text-xs text-slate-700">
                    <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-teal-600" />
                    <span>{step}</span>
                  </li>
                ))}
              </ul>
            </div>
          </div>
        </div>
      )}

      {activeTab === "preventive" && (
        <div className="grid gap-4 lg:grid-cols-2">
          <div className="rounded-xl border border-slate-200 bg-slate-50/60 p-4 space-y-3">
            <h3 className="text-xs font-bold uppercase tracking-wider text-slate-700">
              Preventive Care &amp; Hygiene Precautions
            </h3>
            <ul className="space-y-2">
              {[...preventive_care.preventive_measures, ...preventive_care.contagion_and_hygiene_precautions].map(
                (item, i) => (
                  <li key={i} className="flex items-start gap-2 text-xs text-slate-700">
                    <Shield className="mt-0.5 h-3.5 w-3.5 shrink-0 text-emerald-600" />
                    <span>{item}</span>
                  </li>
                )
              )}
            </ul>
          </div>

          <div className="space-y-4">
            <div className="rounded-xl border border-slate-200 bg-slate-50/60 p-4">
              <h3 className="text-xs font-bold uppercase tracking-wider text-slate-700">
                Recommended Clinical Screenings
              </h3>
              <ul className="mt-2 space-y-1.5">
                {preventive_care.recommended_screenings.map((s, i) => (
                  <li key={i} className="text-xs font-medium text-slate-700">
                    • {s}
                  </li>
                ))}
              </ul>
            </div>

            <div className="rounded-xl border border-slate-200 bg-slate-50/60 p-4">
              <h3 className="text-xs font-bold uppercase tracking-wider text-slate-700">
                Vaccination Reminders
              </h3>
              <ul className="mt-2 space-y-1.5">
                {preventive_care.vaccination_reminders.map((v, i) => (
                  <li key={i} className="text-xs font-medium text-slate-700">
                    • {v}
                  </li>
                ))}
              </ul>
            </div>
          </div>
        </div>
      )}

      {activeTab === "lifestyle" && (
        <div className="space-y-4">
          <div className="grid gap-4 lg:grid-cols-2">
            <div className="rounded-xl border border-slate-200 bg-slate-50/60 p-4">
              <h3 className="text-xs font-bold uppercase tracking-wider text-slate-700">
                Nutrition &amp; Hydration Therapy
              </h3>
              <ul className="mt-2.5 space-y-2">
                {lifestyle_advice.nutrition_and_hydration.map((n, i) => (
                  <li key={i} className="flex items-start gap-2 text-xs text-slate-700">
                    <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-emerald-600" />
                    <span>{n}</span>
                  </li>
                ))}
              </ul>
            </div>

            <div className="rounded-xl border border-slate-200 bg-slate-50/60 p-4">
              <h3 className="text-xs font-bold uppercase tracking-wider text-slate-700">
                Physical Activity, Rest &amp; Things to Avoid
              </h3>
              <ul className="mt-2.5 space-y-2">
                {lifestyle_advice.activity_and_rest.map((a, i) => (
                  <li key={i} className="flex items-start gap-2 text-xs text-slate-700">
                    <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-teal-600" />
                    <span>{a}</span>
                  </li>
                ))}
              </ul>
              <div className="mt-3 flex flex-wrap gap-1.5 border-t border-slate-200 pt-2.5">
                {lifestyle_advice.things_to_avoid.map((avoid, idx) => (
                  <span
                    key={idx}
                    className="rounded-full border border-rose-200 bg-rose-50 px-2.5 py-0.5 text-[11px] font-semibold text-rose-800"
                  >
                    Avoid: {avoid}
                  </span>
                ))}
              </div>
            </div>
          </div>

          <div className="grid gap-3 sm:grid-cols-2">
            {lifestyle_advice.personalized_habit_adjustments.map((adj, idx) => (
              <div
                key={idx}
                className="rounded-xl border border-emerald-100 bg-emerald-50/40 p-3.5 text-xs"
              >
                <span className="text-[10px] font-bold uppercase tracking-wider text-emerald-700">
                  {adj.pillar}
                </span>
                <p className="mt-1 font-semibold text-slate-800">{adj.recommendation}</p>
                <p className="mt-1 text-[11px] text-slate-500">{adj.rationale}</p>
              </div>
            ))}
          </div>
        </div>
      )}

      {activeTab === "followup" && (
        <div className="space-y-4">
          <div className="rounded-xl border border-amber-200 bg-amber-50/70 p-4">
            <h3 className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-amber-900">
              <AlertTriangle className="h-4 w-4 text-amber-600" />
              When to Consult a Doctor ({follow_up.recommended_consultation_type})
            </h3>
            <ul className="mt-2.5 space-y-1.5">
              {follow_up.when_to_consult_doctor.map((w, i) => (
                <li key={i} className="text-xs font-medium text-amber-950">
                  • {w}
                </li>
              ))}
            </ul>
          </div>

          <div className="grid gap-4 lg:grid-cols-2">
            <div className="rounded-xl border border-slate-200 bg-slate-50/60 p-4">
              <h3 className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-slate-700">
                <ClipboardCheck className="h-4 w-4 text-emerald-600" />
                Home Self-Monitoring Checklist
              </h3>
              <ul className="mt-2.5 space-y-1.5">
                {follow_up.home_monitoring_checklist.map((m, i) => (
                  <li key={i} className="text-xs text-slate-700">
                    ✓ {m}
                  </li>
                ))}
              </ul>
            </div>

            <div className="rounded-xl border border-slate-200 bg-slate-50/60 p-4">
              <h3 className="text-xs font-bold uppercase tracking-wider text-slate-700">
                Helpful Questions for Your Doctor
              </h3>
              <ul className="mt-2.5 space-y-1.5">
                {follow_up.questions_for_doctor.map((q, i) => (
                  <li key={i} className="text-xs text-slate-700">
                    {i + 1}. {q}
                  </li>
                ))}
              </ul>
            </div>
          </div>
        </div>
      )}

      {/* Disclaimer Footer */}
      <p className="border-t border-slate-100 pt-3 text-[11px] leading-relaxed text-slate-400">
        {recommendations.clinical_disclaimer}
      </p>
    </section>
  );
};
