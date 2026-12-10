import { useState } from "react";
import type { CountItem, DailyCount } from "../types/analytics";

export function Stat({
  label,
  value,
}: {
  label: string;
  value: string | number;
}) {
  return (
    <div className="min-w-0 rounded-xl border border-slate-200 bg-slate-50 p-4">
      <p className="text-sm font-medium text-slate-600">{label}</p>
      <p className="mt-1 break-words text-2xl font-bold text-slate-950">
        {value}
      </p>
    </div>
  );
}

export function CountBars({
  title,
  items,
  empty,
}: {
  title: string;
  items: CountItem[];
  empty: string;
}) {
  const max = Math.max(...items.map((item) => item.count), 1);
  return (
    <section aria-label={title} className="min-w-0">
      <h3 className="text-base font-semibold text-slate-900">{title}</h3>
      {items.length === 0 ? (
        <p className="mt-3 text-base text-slate-600">{empty}</p>
      ) : (
        <ol className="mt-4 max-h-80 space-y-4 overflow-y-auto pr-2">
          {items.map((item) => (
            <li key={item.key}>
              <div className="mb-1 flex items-start justify-between gap-3 text-sm">
                <span className="min-w-0 break-words text-slate-700">
                  {item.label}
                </span>
                <span className="shrink-0 font-semibold tabular-nums text-slate-950">
                  {item.count}
                </span>
              </div>
              <div aria-hidden="true" className="h-2 rounded-full bg-slate-100">
                <div
                  className="h-full rounded-full bg-teal-600"
                  style={{ width: `${(item.count / max) * 100}%` }}
                />
              </div>
            </li>
          ))}
        </ol>
      )}
    </section>
  );
}

export function DailyChart({
  title,
  points,
}: {
  title: string;
  points: DailyCount[];
}) {
  const [showTable, setShowTable] = useState(false);
  const max = Math.max(...points.map((point) => point.count), 1);
  const total = points.reduce((sum, point) => sum + point.count, 0);
  const coordinates = points
    .map(
      (point, index) =>
        `${(index * 640) / Math.max(points.length - 1, 1)},${130 - (point.count / max) * 120}`,
    )
    .join(" ");
  return (
    <section aria-label={title} className="min-w-0">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 className="text-base font-semibold text-slate-900">{title}</h3>
        <button
          type="button"
          className="min-h-11 rounded-lg px-3 text-sm font-semibold text-teal-800 underline"
          aria-expanded={showTable}
          onClick={() => setShowTable((old) => !old)}
        >
          {showTable ? "Hide daily values" : "View daily values"}
        </button>
      </div>
      {total === 0 ? (
        <p className="mt-3 text-base text-slate-600">
          No saved activity in this period.
        </p>
      ) : (
        <>
          <div className="mt-4 flex gap-2">
            <div
              aria-hidden="true"
              className="flex flex-col justify-between pb-1 text-sm tabular-nums text-slate-600"
            >
              <span>{max}</span>
              <span>0</span>
            </div>
            <svg
              viewBox="-5 0 650 140"
              role="img"
              aria-label={`${title}: ${total} records across ${points.length} UTC days`}
              className="h-auto min-w-0 flex-1"
            >
              <line x1="0" y1="130" x2="640" y2="130" stroke="#cbd5e1" />
              <polyline
                points={coordinates}
                fill="none"
                stroke="#0f766e"
                strokeWidth="3"
              />
              {points.length === 1 && (
                <circle
                  cx="0"
                  cy={130 - (points[0].count / max) * 120}
                  r="4"
                  fill="#0f766e"
                />
              )}
            </svg>
          </div>
          <div className="mt-1 flex flex-wrap justify-between gap-2 text-sm text-slate-600">
            <span>{points[0]?.date}</span>
            <span>{points[points.length - 1]?.date}</span>
          </div>
          <p className="mt-2 text-sm text-slate-600">
            {total} records in the selected UTC period. View daily values for
            exact counts.
          </p>
        </>
      )}
      {showTable && (
        <div className="mt-3 max-h-64 overflow-auto rounded-lg border border-slate-200">
          <table className="w-full text-left text-sm">
            <caption className="sr-only">{title} daily values in UTC</caption>
            <thead className="sticky top-0 bg-slate-50">
              <tr>
                <th className="px-3 py-2">UTC date</th>
                <th className="px-3 py-2">Count</th>
              </tr>
            </thead>
            <tbody>
              {points.map((point) => (
                <tr key={point.date} className="border-t border-slate-100">
                  <td className="px-3 py-2">{point.date}</td>
                  <td className="px-3 py-2 tabular-nums">{point.count}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
