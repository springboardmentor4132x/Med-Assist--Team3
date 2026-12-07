import { useCallback, useEffect, useRef, useState } from "react";
import {
  createDiseaseReport,
  createPatientSummary,
  createRiskReport,
  fetchReport,
  fetchReports,
  fetchReportSources,
  REPORT_PAGE_SIZE,
} from "../services/reports";
import type {
  ReportDetail,
  ReportListItem,
  ReportSourceItem,
  ReportSourceKind,
  ReportType,
} from "../types/reports";

export interface SourcePage {
  items: ReportSourceItem[];
  selectedId: string;
  nextOffset: number;
  hasMore: boolean;
  loading: boolean;
  error: string;
}

const emptySource = (): SourcePage => ({
  items: [],
  selectedId: "",
  nextOffset: 0,
  hasMore: false,
  loading: false,
  error: "",
});
const emptySources = (): Record<ReportSourceKind, SourcePage> => ({
  symptom_assessment: emptySource(),
  risk_assessment: emptySource(),
});
export const sourceLabels = {
  symptom_assessment: "Saved symptom checks",
  risk_assessment: "Risk assessment history",
};
const message = (reason: unknown, fallback: string) =>
  reason instanceof Error ? reason.message : fallback;
function appendUnique<T extends { id: number | string }>(
  previous: T[],
  added: T[],
): T[] {
  const known = new Set(previous.map((item) => item.id));
  return [...previous, ...added.filter((item) => !known.has(item.id))];
}

export function useReportWorkspace(user: { id: number; role: string } | null) {
  const [patientId, setPatientId] = useState<number | null>(null);
  const [reports, setReports] = useState<ReportListItem[]>([]);
  const [reportsOffset, setReportsOffset] = useState(0);
  const [hasMoreReports, setHasMoreReports] = useState(false);
  const [reportsError, setReportsError] = useState("");
  const [sources, setSources] = useState(emptySources);
  const [preview, setPreview] = useState<ReportDetail | null>(null);
  const [loading, setLoading] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const scope = useRef(0);

  const reset = useCallback(() => {
    const request = ++scope.current;
    setPatientId(null);
    setReports([]);
    setReportsOffset(0);
    setHasMoreReports(false);
    setReportsError("");
    setSources(emptySources());
    setPreview(null);
    setError("");
    setLoading(false);
    setBusy(false);
    return request;
  }, []);

  const loadPatient = useCallback(
    async (id: number) => {
      const request = reset();
      setLoading(true);
      try {
        const [list, symptoms, risks] = await Promise.allSettled([
          fetchReports(id),
          fetchReportSources(id, "symptom_assessment"),
          fetchReportSources(id, "risk_assessment"),
        ]);
        if (request !== scope.current) return;
        if (list.status === "rejected") throw list.reason;
        setPatientId(id);
        setReports(list.value);
        setReportsOffset(list.value.length);
        setHasMoreReports(list.value.length === REPORT_PAGE_SIZE);
        const page = (
          kind: ReportSourceKind,
          result: PromiseSettledResult<ReportSourceItem[]>,
        ): SourcePage =>
          result.status === "fulfilled"
            ? {
                ...emptySource(),
                items: result.value,
                selectedId: result.value[0] ? String(result.value[0].id) : "",
                nextOffset: result.value.length,
                hasMore: result.value.length === REPORT_PAGE_SIZE,
              }
            : {
                ...emptySource(),
                error: `${sourceLabels[kind]} could not be loaded. ${message(result.reason, "Please retry.")}`,
              };
        setSources({
          symptom_assessment: page("symptom_assessment", symptoms),
          risk_assessment: page("risk_assessment", risks),
        });
      } catch (reason) {
        if (request === scope.current)
          setError(message(reason, "Unable to load reports."));
      } finally {
        if (request === scope.current) setLoading(false);
      }
    },
    [reset],
  );

  useEffect(() => {
    if (user?.role === "patient") void loadPatient(user.id);
    else reset();
    return () => {
      scope.current += 1;
    };
  }, [user?.id, user?.role, loadPatient, reset]);

  function selectSource(kind: ReportSourceKind, selectedId: string) {
    setSources((old) => ({ ...old, [kind]: { ...old[kind], selectedId } }));
  }

  async function loadSources(kind: ReportSourceKind) {
    if (patientId === null || loading || busy || sources[kind].loading) return;
    const request = scope.current;
    const offset = sources[kind].nextOffset;
    setSources((old) => ({
      ...old,
      [kind]: { ...old[kind], loading: true, error: "" },
    }));
    try {
      const items = await fetchReportSources(patientId, kind, offset);
      if (request !== scope.current) return;
      setSources((old) => ({
        ...old,
        [kind]: {
          ...old[kind],
          items: appendUnique(old[kind].items, items),
          selectedId:
            old[kind].selectedId || (items[0] ? String(items[0].id) : ""),
          nextOffset: offset + items.length,
          hasMore: items.length === REPORT_PAGE_SIZE,
          loading: false,
          error: "",
        },
      }));
    } catch (reason) {
      if (request === scope.current)
        setSources((old) => ({
          ...old,
          [kind]: {
            ...old[kind],
            loading: false,
            error: `${sourceLabels[kind]} could not be loaded. ${message(reason, "Please retry.")}`,
          },
        }));
    }
  }

  async function loadOlderReports() {
    if (patientId === null || loading || busy) return;
    const request = scope.current;
    setBusy(true);
    setReportsError("");
    try {
      const items = await fetchReports(patientId, reportsOffset);
      if (request !== scope.current) return;
      setReports((old) => appendUnique(old, items));
      setReportsOffset(reportsOffset + items.length);
      setHasMoreReports(items.length === REPORT_PAGE_SIZE);
    } catch (reason) {
      if (request === scope.current)
        setReportsError(
          message(reason, "Unable to load older reports. Please retry."),
        );
    } finally {
      if (request === scope.current) setBusy(false);
    }
  }

  async function generate(kind: ReportType) {
    if (patientId === null || loading || busy) return;
    const source =
      sources[
        kind === "disease_prediction" ? "symptom_assessment" : "risk_assessment"
      ].selectedId;
    if (kind !== "patient_summary" && !source) return;
    const request = scope.current;
    setBusy(true);
    setError("");
    setPreview(null);
    try {
      const report =
        kind === "disease_prediction"
          ? await createDiseaseReport(Number(source))
          : kind === "risk_assessment"
            ? await createRiskReport(Number(source))
            : await createPatientSummary(patientId);
      if (request !== scope.current) return;
      setPreview(report);
      setReports((old) => [
        report,
        ...old.filter((item) => item.id !== report.id),
      ]);
      setReportsOffset((offset) => offset + 1);
    } catch (reason) {
      if (request === scope.current)
        setError(message(reason, "Unable to generate the report."));
    } finally {
      if (request === scope.current) setBusy(false);
    }
  }

  async function openReport(id: string) {
    if (loading || busy) return;
    const request = scope.current;
    setBusy(true);
    setError("");
    setPreview(null);
    try {
      const report = await fetchReport(id);
      if (request === scope.current) setPreview(report);
    } catch (reason) {
      if (request === scope.current)
        setError(message(reason, "Unable to open this report."));
    } finally {
      if (request === scope.current) setBusy(false);
    }
  }

  return {
    patientId,
    reports,
    hasMoreReports,
    reportsError,
    sources,
    preview,
    loading,
    busy,
    error,
    setError,
    loadPatient,
    loadSources,
    selectSource,
    loadOlderReports,
    generate,
    openReport,
  };
}
