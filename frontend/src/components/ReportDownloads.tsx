import { useEffect, useRef, useState } from "react";
import { Download } from "lucide-react";
import { fetchReportDownload } from "../services/reports";
import type { ReportFormat } from "../types/reports";

export function ReportDownloads({ reportId }: { reportId: string }) {
  const [preparing, setPreparing] = useState<ReportFormat | null>(null);
  const [error, setError] = useState("");
  const scope = useRef(0);
  useEffect(() => {
    scope.current += 1;
    setPreparing(null);
    setError("");
    return () => {
      scope.current += 1;
    };
  }, [reportId]);

  async function download(format: ReportFormat) {
    if (preparing) return;
    const request = scope.current;
    setPreparing(format);
    setError("");
    try {
      const blob = await fetchReportDownload(reportId, format);
      if (request !== scope.current) return;
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = `medassist-${reportId}.${format}`;
      document.body.append(link);
      try {
        link.click();
      } finally {
        link.remove();
        window.setTimeout(() => URL.revokeObjectURL(url), 1000);
      }
    } catch (reason) {
      if (request === scope.current)
        setError(
          reason instanceof Error
            ? reason.message
            : "Unable to download this report. Please try again.",
        );
    } finally {
      if (request === scope.current) setPreparing(null);
    }
  }

  return (
    <section
      aria-label="Download this report"
      className="space-y-3 rounded-xl border border-slate-200 bg-slate-50 p-4"
    >
      <div className="flex flex-wrap gap-2">
        {(["pdf", "html", "json"] as const).map((format) => (
          <button
            key={format}
            type="button"
            disabled={preparing !== null}
            onClick={() => void download(format)}
            className="inline-flex items-center justify-center gap-2 rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm font-semibold text-teal-800 disabled:opacity-50"
          >
            <Download aria-hidden="true" className="h-4 w-4" />
            {preparing === format
              ? `Preparing ${format.toUpperCase()}…`
              : `Download ${format.toUpperCase()}`}
          </button>
        ))}
      </div>
      <p className="text-sm leading-relaxed text-slate-600">
        PDF and HTML contain the readable report. JSON includes the full saved
        assessment data.
      </p>
      {preparing && (
        <p role="status" className="text-sm text-slate-600">
          Preparing your download…
        </p>
      )}
      {error && (
        <p role="alert" className="text-base text-rose-800">
          {error}
        </p>
      )}
    </section>
  );
}
