import type { ReportDetail } from "../types/reports";
import { ReportDownloads } from "./ReportDownloads";

export function ReportPreview({ report }: { report: ReportDetail }) {
  return (
    <article
      aria-labelledby="report-preview-title"
      className="space-y-5 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm sm:p-6"
    >
      <header className="border-b border-slate-200 pb-4">
        <p className="text-sm font-semibold text-teal-700">Saved report</p>
        <h2
          id="report-preview-title"
          className="mt-1 text-xl font-bold text-slate-950"
        >
          {report.title}
        </h2>
        <p className="mt-2 break-words text-base text-slate-700">
          {report.patient.full_name} · Patient #{report.patient.id}
        </p>
        <p className="mt-1 text-sm text-slate-600">
          Generated {new Date(report.created_at).toLocaleString()}
        </p>
        <p className="mt-1 break-all text-sm text-slate-600">
          Report ID: {report.id}
        </p>
      </header>
      <ReportDownloads reportId={report.id} />
      <p className="rounded-xl border border-amber-200 bg-amber-50 p-4 text-sm leading-relaxed text-amber-950">
        {report.clinical_disclaimer}
      </p>
      {report.sections.map((section, index) => (
        <section
          key={`${section.title}-${index}`}
          className="border-t border-slate-100 pt-4"
        >
          <h3 className="text-lg font-semibold text-slate-950">
            {section.title}
          </h3>
          <dl className="mt-3 grid gap-4 sm:grid-cols-2">
            {section.fields.map((item, itemIndex) => (
              <div key={`${item.label}-${itemIndex}`} className="min-w-0">
                <dt className="text-sm font-medium text-slate-600">
                  {item.label}
                </dt>
                <dd className="mt-1 whitespace-pre-line break-words text-base leading-relaxed text-slate-900">
                  {item.value}
                </dd>
              </div>
            ))}
          </dl>
        </section>
      ))}
      {report.sources.length > 0 && (
        <section
          aria-label="Report sources"
          className="rounded-xl bg-slate-50 p-4"
        >
          <h3 className="font-semibold text-slate-900">Source records</h3>
          <ul className="mt-2 space-y-3 text-sm leading-relaxed text-slate-700">
            {report.sources.map((source) => (
              <li key={`${source.kind}-${source.id}`}>
                <strong>
                  {source.kind.replace(/_/g, " ")} #{source.id}
                </strong>{" "}
                · {new Date(source.recorded_at).toLocaleString()}
                <p className="mt-1">{source.note}</p>
              </li>
            ))}
          </ul>
        </section>
      )}
    </article>
  );
}
