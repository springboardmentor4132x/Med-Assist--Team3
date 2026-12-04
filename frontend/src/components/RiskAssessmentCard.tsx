import React from "react";
import {
  Activity,
  AlertTriangle,
  CheckCircle2,
  Clock,
  Gauge,
  HeartPulse,
  Layers,
  ShieldCheck,
  TrendingUp,
} from "lucide-react";
import type { RiskCategorizationResponse, RiskCategoryTier } from "../types/risk";

interface Props {
  risk: RiskCategorizationResponse;
}

const RISK_THEMES: Record<
  RiskCategoryTier,
  {
    badge: string;
    border: string;
    ring: string;
    bar: string;
    softBg: string;
    text: string;
  }
> = {
  Critical: {
    badge: "bg-rose-600 text-white border-rose-700",
    border: "border-rose-300",
    ring: "ring-rose-100",
    bar: "bg-rose-600",
    softBg: "bg-rose-50/70",
    text: "text-rose-900",
  },
  High: {
    badge: "bg-orange-600 text-white border-orange-700",
    border: "border-orange-300",
    ring: "ring-orange-100",
    bar: "bg-orange-500",
    softBg: "bg-orange-50/70",
    text: "text-orange-900",
  },
  Moderate: {
    badge: "bg-amber-500 text-white border-amber-600",
    border: "border-amber-300",
    ring: "ring-amber-100",
    bar: "bg-amber-500",
    softBg: "bg-amber-50/60",
    text: "text-amber-900",
  },
  Low: {
    badge: "bg-emerald-600 text-white border-emerald-700",
    border: "border-emerald-200",
    ring: "ring-emerald-50",
    bar: "bg-emerald-500",
    softBg: "bg-emerald-50/60",
    text: "text-emerald-900",
  },
};

export const RiskAssessmentCard: React.FC<Props> = ({ risk }) => {
  const theme = RISK_THEMES[risk.risk_category] || RISK_THEMES.Moderate;
  const { severity_evaluation, health_risk_calculation, domain_breakdown } = risk;

  return (
    <section
      className={`space-y-5 rounded-2xl border bg-white p-6 shadow-md sm:p-7 ${theme.border}`}
    >
      {/* Header: Clinical Risk Category & Composite Score */}
      <div className="flex flex-wrap items-start justify-between gap-4 border-b border-slate-100 pb-4">
        <div className="flex items-start gap-3">
          <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-slate-900 text-white shadow-xs">
            <Gauge className="h-6 w-6" />
          </div>
          <div>
            <span className="text-xs font-bold uppercase tracking-wider text-teal-700">
              Clinical Risk Stratification &amp; Severity Profile
            </span>
            <h2 className="text-xl font-bold text-slate-900 sm:text-2xl">
              {risk.care_priority}
            </h2>
            <p className="mt-0.5 text-xs text-slate-500">
              {risk.categorization_summary}
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <span
            className={`rounded-full border px-3.5 py-1 text-xs font-extrabold uppercase tracking-wide shadow-xs ${theme.badge}`}
          >
            {risk.risk_category} Risk ({risk.composite_risk_score}/100)
          </span>
          <span className="inline-flex items-center gap-1 rounded-full border border-slate-200 bg-slate-100 px-3 py-1 text-xs font-semibold text-slate-700">
            <Clock className="h-3.5 w-3.5 text-slate-500" />
            {risk.response_window}
          </span>
        </div>
      </div>

      <div className="rounded-xl border border-amber-200 bg-amber-50 p-4 text-xs text-amber-950">
        <p className="font-semibold">Educational risk index - not a disease probability</p>
        <p className="mt-1">{health_risk_calculation.message}</p>
      </div>

      {health_risk_calculation.population_context?.indicators.length > 0 && (
        <div className="rounded-xl border border-slate-200 bg-slate-50 p-4 text-xs text-slate-700">
          <p className="font-semibold">CDC BRFSS population context ({health_risk_calculation.population_context.year})</p>
          <p className="mt-1">{health_risk_calculation.population_context.statistic}. These values do not change your risk score.</p>
          <ul className="mt-2 list-disc space-y-1 pl-4">
            {health_risk_calculation.population_context.indicators.map((item) => (
              <li key={item.id}>{item.topic} ({item.response}): {item.percent}%</li>
            ))}
          </ul>
          <a className="mt-2 inline-block underline" href={health_risk_calculation.population_context.source_url} target="_blank" rel="noreferrer">Source: CDC BRFSS</a>
        </div>
      )}

      {/* Escalation Notice if Triggered */}
      {risk.escalation_triggered && risk.escalation_reason && (
        <div className="flex items-start gap-2.5 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-xs font-semibold text-rose-900">
          <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-rose-600" />
          <span>{risk.escalation_reason}</span>
        </div>
      )}

      {/* Key Metrics Strip */}
      <div className="grid gap-3 sm:grid-cols-4">
        <div className={`rounded-xl border p-3.5 ${theme.border} ${theme.softBg}`}>
          <span className="text-[11px] font-bold uppercase tracking-wider text-slate-500">
            Composite Risk Score
          </span>
          <div className={`mt-1 text-2xl font-black ${theme.text}`}>
            {risk.composite_risk_score}
            <span className="text-xs font-semibold opacity-70"> / 100</span>
          </div>
          <div className="mt-2 h-1.5 w-full overflow-hidden rounded-full bg-white/80">
            <div
              className={`h-full rounded-full ${theme.bar}`}
              style={{ width: `${Math.min(100, risk.composite_risk_score)}%` }}
            />
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-3.5">
          <span className="text-[11px] font-bold uppercase tracking-wider text-slate-500">
            Severity Evaluation
          </span>
          <div className="mt-1 text-2xl font-black text-slate-900">
            {severity_evaluation.severity_grade}
          </div>
          <p className="mt-0.5 text-[11px] text-slate-500">
            Score {severity_evaluation.overall_severity_score}/100 • Max weight{" "}
            {severity_evaluation.max_symptom_weight}/7
          </p>
        </div>

        <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-3.5">
          <span className="text-[11px] font-bold uppercase tracking-wider text-slate-500">
            History &amp; Lifestyle Index
          </span>
          <div className="mt-1 text-2xl font-black text-slate-900">
            {health_risk_calculation.risk_score}
            <span className="text-xs font-semibold text-slate-500"> / 100</span>
          </div>
          <p className="mt-0.5 text-[11px] text-slate-500">
            Baseline Tier: {health_risk_calculation.risk_category}
          </p>
        </div>

        <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-3.5">
          <span className="text-[11px] font-bold uppercase tracking-wider text-slate-500">
            Recommended Care Setting
          </span>
          <div className="mt-1 text-xs font-bold leading-snug text-slate-900">
            {risk.recommended_care_setting}
          </div>
        </div>
      </div>

      {/* 4-Domain Weighted Breakdown & Severity Table */}
      <div className="grid gap-5 lg:grid-cols-2">
        {/* Weighted Domain Breakdown */}
        <div className="rounded-xl border border-slate-200 bg-slate-50/60 p-4">
          <h3 className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-slate-700">
            <TrendingUp className="h-4 w-4 text-teal-600" />
            Multi-Domain Risk Contribution
          </h3>
          <div className="mt-3 space-y-2.5">
            {domain_breakdown.map((d) => (
              <div
                key={d.domain}
                className="rounded-lg border border-slate-200/80 bg-white p-3"
              >
                <div className="flex items-center justify-between gap-2 text-xs">
                  <span className="font-bold text-slate-800">{d.domain}</span>
                  <div className="flex items-center gap-2">
                    <span className="rounded bg-slate-100 px-2 py-0.5 text-[10px] font-semibold text-slate-600">
                      Weight {d.weight_percent}%
                    </span>
                    <span className="font-bold text-teal-700">
                      {d.raw_score}/100 ({d.status})
                    </span>
                  </div>
                </div>
                <p className="mt-1 text-[11px] leading-relaxed text-slate-500">
                  {d.summary}
                </p>
              </div>
            ))}
          </div>
        </div>

        {/* Organ System Burden & Symptom Weights */}
        <div className="space-y-4">
          <div className="rounded-xl border border-slate-200 bg-slate-50/60 p-4">
            <h3 className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-slate-700">
              <Layers className="h-4 w-4 text-teal-600" />
              Organ System Burden &amp; Symptom Severity Weights
            </h3>

            {/* Organ System Pills */}
            <div className="mt-2.5 flex flex-wrap gap-2">
              {severity_evaluation.organ_system_burdens.map((b) => (
                <span
                  key={b.system}
                  className="inline-flex items-center gap-1.5 rounded-full border border-slate-200 bg-white px-3 py-1 text-[11px] font-semibold text-slate-700"
                >
                  <HeartPulse className="h-3 w-3 text-teal-600" />
                  {b.system}: {b.burden_level} ({b.symptom_count})
                </span>
              ))}
            </div>

            {/* Individual Symptom Weights */}
            <div className="mt-3 space-y-1.5">
              {severity_evaluation.symptom_details.slice(0, 6).map((s) => (
                <div
                  key={s.symptom_id}
                  className="flex items-center justify-between rounded-lg bg-white px-3 py-2 text-xs border border-slate-100"
                >
                  <div className="flex items-center gap-2">
                    <Activity className="h-3.5 w-3.5 text-slate-400" />
                    <span className="font-semibold text-slate-800">
                      {s.display_name}
                    </span>
                    <span className="text-[11px] capitalize text-slate-400">
                      ({s.reported_intensity}, {s.duration_days}d)
                    </span>
                  </div>
                  <span className="font-mono text-[11px] font-bold text-slate-700">
                    Wt {s.clinical_weight}/7 • Score {s.weighted_severity_score}
                  </span>
                </div>
              ))}
            </div>
          </div>

          {/* Contributing Chronic/Lifestyle Factors */}
          {health_risk_calculation.contributing_factors.length > 0 && (
            <div className="rounded-xl border border-slate-200 bg-slate-50/60 p-4">
              <h3 className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-slate-700">
                <ShieldCheck className="h-4 w-4 text-teal-600" />
                Contributing Risk Factors
              </h3>
              <div className="mt-2.5 flex flex-wrap gap-2">
                {health_risk_calculation.contributing_factors.map((f, idx) => (
                  <span
                    key={`${f.factor}-${idx}`}
                    className="rounded-lg border border-slate-200 bg-white px-2.5 py-1 text-[11px] font-semibold text-slate-700"
                  >
                    {f.factor}: +{f.points} pts
                  </span>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Actionable Care Guidance */}
      {risk.preventive_next_steps.length > 0 && (
        <div className="rounded-xl border border-teal-200/80 bg-teal-50/40 p-4">
          <h3 className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-teal-900">
            <CheckCircle2 className="h-4 w-4 text-teal-700" />
            Recommended Care &amp; Monitoring Steps
          </h3>
          <ul className="mt-2.5 grid gap-2 sm:grid-cols-2">
            {risk.preventive_next_steps.map((step, i) => (
              <li
                key={i}
                className="flex items-start gap-2 rounded-lg border border-teal-100 bg-white px-3 py-2 text-xs text-slate-700"
              >
                <span className="flex h-4 w-4 shrink-0 items-center justify-center rounded-full bg-teal-100 text-[10px] font-bold text-teal-800">
                  {i + 1}
                </span>
                <span>{step}</span>
              </li>
            ))}
          </ul>
        </div>
      )}
    </section>
  );
};
