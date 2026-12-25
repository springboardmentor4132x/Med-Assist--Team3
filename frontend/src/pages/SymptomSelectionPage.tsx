import { useEffect,useMemo,useRef,useState } from "react";
import { Link } from "react-router-dom";
import {
  Activity,
  AlertCircle,
  AlertTriangle,
  Check,
  CheckCircle2,
  FileText,
  HeartPulse,
  History,
  Loader2,
  Plus,
  Search,
  Sparkles,
  Trash2,
  X,
} from "lucide-react";
import { AppNavbar } from "../components/AppNavbar";
import { DiseasePredictionCard } from "../components/DiseasePredictionCard";
import { AssessmentSummary } from "../components/AssessmentSummary";
import { ResultDetails } from "../components/ResultDetails";
import { EmergencyAlertBanner } from "../components/EmergencyAlertBanner";
import { RiskAssessmentCard } from "../components/RiskAssessmentCard";
import { TreatmentRecommendationCard } from "../components/TreatmentRecommendationCard";
import {
  fetchMySymptomAssessments,
  fetchSymptomsCatalog,
} from "../services/symptoms";
import { runAssessment,type AssessmentIssue } from "../services/assessment";
import type { ComprehensivePredictionResponse } from "../types/predictions";
import type { EmergencyAssessmentResponse,VitalSignsInput } from "../types/emergency";
import type { RiskCategorizationResponse } from "../types/risk";
import type { ComprehensiveRecommendationResponse } from "../types/recommendations";
import type {
  ClusterCoherence,
  IntegratedSymptomAssessmentResponse,
  SymptomCatalogItem,
  SymptomInputItem,
  SymptomSeverity,
} from "../types/symptoms";

const COHERENCE_STYLES: Record<
  ClusterCoherence,
  { badge: string; label: string }
>={
  high: {
    badge: "border-teal-200 bg-teal-50 text-teal-800",
    label: "Closely related symptoms",
  },
  moderate: {
    badge: "border-amber-200 bg-amber-50 text-amber-800",
    label: "Some related symptoms",
  },
  low: {
    badge: "border-slate-200 bg-slate-100 text-slate-700",
    label: "Mixed symptom pattern",
  },
};

function formatLabel(value: string): string {
  return value.replace(/_/g," ").replace(/\b\w/g,(ch) => ch.toUpperCase());
}

export function SymptomSelectionPage() {
  const resultsRef=useRef<HTMLElement|null>(null);

  const [catalog,setCatalog]=useState<SymptomCatalogItem[]>([]);
  const [selected,setSelected]=useState<SymptomInputItem[]>([]);
  const [search,setSearch]=useState("");
  const [category,setCategory]=useState("All");
  const [redFlagsOnly,setRedFlagsOnly]=useState(false);
  const [loading,setLoading]=useState(true);
  const [submitting,setSubmitting]=useState(false);
  const [error,setError]=useState("");
  const [assessmentIssues,setAssessmentIssues]=useState<AssessmentIssue[]>([]);
  const [assessment,setAssessment]=
    useState<IntegratedSymptomAssessmentResponse|null>(null);
  const [diseasePrediction,setDiseasePrediction]=
    useState<ComprehensivePredictionResponse|null>(null);
  const [emergencyAssessment,setEmergencyAssessment]=
    useState<EmergencyAssessmentResponse|null>(null);
  const [riskAssessment,setRiskAssessment]=
    useState<RiskCategorizationResponse|null>(null);
  const [recommendations,setRecommendations]=
    useState<ComprehensiveRecommendationResponse|null>(null);
  const [showVitals,setShowVitals]=useState(false);
  const [vitalsInput,setVitalsInput]=useState({
    heart_rate: "",
    systolic_bp: "",
    diastolic_bp: "",
    spo2: "",
    temperature: "",
  });

  const [historyList,setHistoryList]=useState<
    IntegratedSymptomAssessmentResponse[]
  >([]);
  const [loadingHistory,setLoadingHistory]=useState(true);

  useEffect(() => {
    let active=true;

    async function loadCatalog() {
      try {
        setLoading(true);
        const data=await fetchSymptomsCatalog();
        if(active) setCatalog(data);
      } catch(err) {
        if(active) {
          setError(
            err instanceof Error? err.message:"Unable to load symptoms catalog."
          );
        }
      } finally {
        if(active) setLoading(false);
      }
    }

    async function loadHistory() {
      try {
        setLoadingHistory(true);
        const data=await fetchMySymptomAssessments();
        if(active) setHistoryList(data);
      } catch {
        // Patient may have no history records yet
      } finally {
        if(active) setLoadingHistory(false);
      }
    }

    void loadCatalog();
    void loadHistory();

    return () => {
      active=false;
    };
  },[]);

  const categories=useMemo(() => {
    const set=new Set<string>();
    catalog.forEach((item) => {
      if(item.category) set.add(item.category);
    });
    return ["All",...Array.from(set).sort()];
  },[catalog]);

  const selectedIds=useMemo(
    () => new Set(selected.map((s) => s.symptom_id)),
    [selected]
  );

  const catalogMap=useMemo(() => {
    const map=new Map<string,SymptomCatalogItem>();
    catalog.forEach((item) => map.set(item.id,item));
    return map;
  },[catalog]);

  const filteredCatalog=useMemo(() => {
    const q=search.trim().toLowerCase();
    return catalog.filter((item) => {
      if(category!=="All"&&item.category!==category) return false;
      if(redFlagsOnly&&!item.is_red_flag) return false;
      if(!q) return true;

      const nameMatch=item.name.toLowerCase().includes(q);
      const catMatch=item.category.toLowerCase().includes(q);
      const aliasMatch=item.aliases.some((a) => a.toLowerCase().includes(q));
      return nameMatch||catMatch||aliasMatch;
    });
  },[catalog,search,category,redFlagsOnly]);

  function toggleSymptom(item: SymptomCatalogItem) {
    setSelected((prev) => {
      const exists=prev.some((s) => s.symptom_id===item.id);
      if(exists) {
        return prev.filter((s) => s.symptom_id!==item.id);
      }
      return [
        ...prev,
        {
          symptom_id: item.id,
          severity: "moderate",
          duration_days: 2,
        },
      ];
    });
  }

  function addSymptomById(id: string) {
    if(selectedIds.has(id)) return;
    const catItem=catalogMap.get(id);
    setSelected((prev) => [
      ...prev,
      {
        symptom_id: id,
        severity: catItem?.is_red_flag? "severe":"moderate",
        duration_days: 2,
      },
    ]);
  }

  function removeSymptomById(id: string) {
    setSelected((prev) => prev.filter((s) => s.symptom_id!==id));
  }

  function updateSeverity(id: string,severity: SymptomSeverity) {
    setSelected((prev) =>
      prev.map((s) => (s.symptom_id===id? { ...s,severity }:s))
    );
  }

  function updateDuration(id: string,raw: string) {
    const parsed=parseInt(raw,10);
    const duration_days=Number.isNaN(parsed)? 1:Math.max(1,Math.min(365,parsed));
    setSelected((prev) =>
      prev.map((s) => (s.symptom_id===id? { ...s,duration_days }:s))
    );
  }

  async function handleAnalyzeAndSubmit() {
    if(selected.length===0) {
      setError("Please select at least one symptom to analyze.");
      return;
    }

    try {
      setSubmitting(true);
      setError("");
      setAssessmentIssues([]);
      setAssessment(null);
      setDiseasePrediction(null);
      setRiskAssessment(null);
      setRecommendations(null);
      setEmergencyAssessment(null);

      const parsedVitals: VitalSignsInput={};
      if(vitalsInput.heart_rate.trim()) parsedVitals.heart_rate=Number(vitalsInput.heart_rate);
      if(vitalsInput.systolic_bp.trim()) parsedVitals.systolic_bp=Number(vitalsInput.systolic_bp);
      if(vitalsInput.diastolic_bp.trim()) parsedVitals.diastolic_bp=Number(vitalsInput.diastolic_bp);
      if(vitalsInput.spo2.trim()) parsedVitals.spo2=Number(vitalsInput.spo2);
      if(vitalsInput.temperature.trim()) parsedVitals.temperature=Number(vitalsInput.temperature);
      const hasVitals=Object.keys(parsedVitals).length>0;

      const result=await runAssessment(selected,hasVitals? parsedVitals:undefined);
      setAssessment(result.assessment);
      setDiseasePrediction(result.prediction);
      setRiskAssessment(result.risk);
      setRecommendations(result.recommendations);
      setAssessmentIssues(result.issues);
      setEmergencyAssessment(result.risk?.emergency_assessment??null);
      if(result.assessment) setHistoryList((prev) => [result.assessment!,...prev]);

      window.requestAnimationFrame(() => {
        resultsRef.current?.scrollIntoView({ behavior: "smooth",block: "start" });
      });
    } catch(err) {
      setError(
        err instanceof Error? err.message:"Unable to complete symptom analysis."
      );
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <AppNavbar />

      <main className="mx-auto max-w-6xl space-y-5 px-4 py-6 sm:px-6">
        {/* Page Header */}
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <div className="inline-flex items-center gap-1.5 text-sm font-semibold text-teal-700">
              <HeartPulse className="h-3.5 w-3.5" />
              Symptom checker
            </div>
            <h1 className="mt-2 text-2xl font-bold tracking-tight text-slate-900 sm:text-3xl">
              Check your symptoms
            </h1>
            <p className="mt-1 max-w-2xl text-base text-slate-500">
              Choose symptoms and add their severity and duration. Your saved health history is included in the check.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-3">
            <Link
              to="/medical-history"
              className="inline-flex min-h-11 items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm font-semibold text-teal-800 transition hover:bg-teal-50"
            >
              <FileText className="h-4 w-4" />
              Update health history
            </Link>
            <p className="text-sm text-slate-600">{selected.length} selected</p>
          </div>
        </div>

        {error&&(
          <div
            role="alert"
            className="flex items-start gap-3 rounded-2xl border border-rose-200 bg-rose-50 p-4 text-base text-rose-800"
          >
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-rose-600" />
            <div className="flex-1">
              <p className="font-semibold text-rose-900">Please check this</p>
              <p className="mt-0.5 text-rose-800">{error}</p>
            </div>
            <button
              type="button"
              onClick={() => setError("")}
              className="text-rose-500 hover:text-rose-700"
              aria-label="Dismiss alert"
            >
              <X className="h-4 w-4" />
            </button>
          </div>
        )}
        {/* Main 2-Column Clinical Layout */}
        <div className="grid items-start gap-4 lg:grid-cols-12 lg:gap-5">
          {/* Catalog & Search Section */}
          <section aria-label="Choose symptoms" className="min-w-0 space-y-4 lg:col-span-7">
            <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm sm:p-5">
              {/* Search Bar + Red Flag Filter */}
              <div className="flex flex-col gap-3 sm:flex-row">
                <div className="relative min-w-0 flex-1">
                  <Search className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-500" />
                  <input
                    aria-label="Search symptoms"
                    type="search"
                    value={search}
                    onChange={(event) => setSearch(event.target.value)}
                    placeholder="Search symptoms, such as fever or cough"
                    className="w-full rounded-xl border border-slate-200 bg-slate-50/70 py-2.5 pl-10 pr-4 text-base text-slate-900 outline-none transition focus:border-teal-600 focus:bg-white focus:ring-3 focus:ring-teal-600/15"
                  />
                </div>

                <button
                  type="button"
                  onClick={() => setRedFlagsOnly((prev) => !prev)}
                  aria-pressed={redFlagsOnly}
                  className={`inline-flex shrink-0 items-center justify-center gap-1.5 rounded-lg border px-3 py-2 text-sm font-semibold transition ${redFlagsOnly
                      ? "border-rose-300 bg-rose-50 text-rose-800"
                      :"border-slate-200 bg-white text-slate-600 hover:border-slate-300 hover:bg-slate-50"
                    }`}
                >
                  <AlertTriangle
                    className={`h-3.5 w-3.5 ${redFlagsOnly? "text-rose-600":"text-slate-500"
                      }`}
                  />
                  Urgent symptoms
                </button>
              </div>

              {/* A dropdown keeps filtering compact on phones and desktops. */}
              <div className="mt-3 flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
                <label htmlFor="symptom-category" className="sr-only">Symptom category</label>
                <select
                  id="symptom-category"
                  value={category}
                  onChange={(event) => setCategory(event.target.value)}
                  className="w-full min-w-0 rounded-lg border border-slate-200 bg-white px-3 py-2 pr-10 text-base text-slate-700 sm:max-w-64 sm:flex-1"
                >
                  {categories.map((cat) => <option key={cat} value={cat}>{cat==="All"? "All categories":cat}</option>)}
                </select>
                <span className="text-sm text-slate-600">{filteredCatalog.length} of {catalog.length} symptoms</span>
              </div>

              {/* Catalog Items Grid */}
              <div className="mt-4">
                {loading? (
                  <div className="flex h-56 flex-col items-center justify-center gap-2 text-slate-500">
                    <Loader2 className="h-6 w-6 animate-spin text-teal-600" />
                    <p className="text-base">Loading symptom catalog…</p>
                  </div>
                ):filteredCatalog.length===0? (
                  <div className="rounded-xl border border-dashed border-slate-200 p-8 text-center">
                    <p className="text-base font-semibold text-slate-700">
                      No matching symptoms found
                    </p>
                    <p className="mt-1 text-base text-slate-500">
                      Try clearing filters or searching another clinical term.
                    </p>
                  </div>
                ):(
                  <div className="max-h-[55svh] space-y-2 overflow-y-auto pr-1 lg:max-h-[32rem]">
                    {filteredCatalog.map((item) => {
                      const isSelected=selectedIds.has(item.id);
                      return (
                        <button
                          key={item.id}
                          type="button"
                          aria-label={`${isSelected? "Remove":"Add"} ${item.name}`}
                          aria-pressed={isSelected}
                          onClick={() => toggleSymptom(item)}
                          className={`group flex w-full cursor-pointer items-start justify-between gap-3 rounded-xl border p-3 text-left transition ${isSelected
                              ? "border-teal-300 bg-teal-50/70 shadow-xs"
                              :"border-slate-200 bg-white hover:border-slate-300 hover:bg-slate-50/60"
                            }`}
                        >
                          <span className="min-w-0 flex-1">
                            <span className="flex flex-wrap items-center gap-x-2 gap-y-1">
                              <span className="break-words text-base font-semibold text-slate-900">
                                {item.name}
                              </span>
                              {item.is_red_flag&&(
                                <span className="inline-flex items-center gap-1 rounded-full border border-rose-200 bg-rose-50 px-2 py-0.5 text-sm font-semibold text-rose-700">
                                  <AlertTriangle className="h-3 w-3" />
                                  Red Flag
                                </span>
                              )}
                              <span className="rounded-full bg-slate-100 px-2 py-0.5 text-sm font-medium text-slate-600">
                                {item.category}
                              </span>
                            </span>

                            {item.aliases.length>0&&(
                              <span className="mt-1 block break-words text-sm leading-relaxed text-slate-600">
                                Also known as: {item.aliases.slice(0,3).join(", ")}
                              </span>
                            )}
                          </span>

                          <span
                            aria-hidden="true"
                            className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-lg border transition ${isSelected
                                ? "border-teal-600 bg-teal-700 text-white"
                                :"border-slate-300 bg-white text-slate-500 group-hover:border-teal-500 group-hover:text-teal-700"
                              }`}
                          >
                            {isSelected? <Check className="h-4 w-4" />:<Plus className="h-4 w-4" />}
                          </span>
                        </button>
                      );
                    })}
                  </div>
                )}
              </div>
              {selected.length>0&&(
                <a href="#selected-symptoms" className="mt-3 flex min-h-11 items-center justify-center rounded-lg bg-teal-50 px-3 text-sm font-semibold text-teal-800 lg:hidden">
                  Review {selected.length} selected symptom{selected.length===1? "":"s"}
                </a>
              )}
            </div>
          </section>

          {/* Selected Symptoms & Submission Tray */}
          <aside id="selected-symptoms" aria-labelledby="selected-symptoms-title" className="min-w-0 scroll-mt-28 rounded-2xl border border-slate-200 bg-white p-4 shadow-sm sm:p-5 lg:col-span-5">
            <div className="flex flex-wrap items-start justify-between gap-2 border-b border-slate-100 pb-3">
              <div className="min-w-0 flex-1">
                <h2 id="selected-symptoms-title" className="text-lg font-bold text-slate-900">
                  Your symptoms ({selected.length})
                </h2>
                <p className="mt-1 text-sm leading-relaxed text-slate-600">
                  Add severity and duration, then run your check.
                </p>
              </div>

              {selected.length>0&&(
                <button
                  type="button"
                  onClick={() => setSelected([])}
                  className="inline-flex shrink-0 items-center gap-1 text-sm font-semibold text-rose-600 hover:text-rose-700"
                >
                  <Trash2 className="h-3.5 w-3.5" />
                  Clear All
                </button>
              )}
            </div>

            {selected.length===0? (
              <div className="py-6 text-center text-slate-500">
                <HeartPulse className="mx-auto h-8 w-8 text-slate-300" />
                <p className="mt-2 text-base font-semibold text-slate-600">
                  Start with what you’re feeling
                </p>
                <p className="mt-1 text-sm text-slate-600">
                  Choose symptoms from the list to add them here.
                </p>
              </div>
            ):(
              <div className="mt-3 space-y-3 lg:max-h-[28rem] lg:overflow-y-auto lg:pr-1">
                {selected.map((item) => {
                  const details=catalogMap.get(item.symptom_id);
                  return (
                    <div
                      key={item.symptom_id}
                      className="rounded-xl border border-slate-200 bg-slate-50/70 p-3.5"
                    >
                      <div className="mb-2.5 flex items-center justify-between gap-2">
                        <div className="flex min-w-0 items-center gap-1.5">
                          <span className="break-words text-base font-semibold text-slate-900">
                            {details?.name??formatLabel(item.symptom_id)}
                          </span>
                          {details?.is_red_flag&&(
                            <AlertTriangle className="h-3.5 w-3.5 text-rose-600" />
                          )}
                        </div>
                        <button
                          type="button"
                          onClick={() => removeSymptomById(item.symptom_id)}
                          aria-label={`Remove ${details?.name??item.symptom_id}`}
                          className="flex shrink-0 items-center justify-center rounded-md p-1 text-slate-500 transition hover:bg-rose-100 hover:text-rose-600"
                        >
                          <X className="h-3.5 w-3.5" />
                        </button>
                      </div>

                      <div className="grid gap-2.5 sm:grid-cols-2">
                        <div>
                          <label htmlFor={`severity-${item.symptom_id}`} className="mb-1 block text-sm font-semibold text-slate-600">
                            Severity
                          </label>
                          <select
                            id={`severity-${item.symptom_id}`}
                            value={item.severity}
                            onChange={(event) =>
                              updateSeverity(
                                item.symptom_id,
                                event.target.value as SymptomSeverity
                              )
                            }
                            className="w-full rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-base font-medium text-slate-800 outline-none focus:border-teal-600 focus:ring-2 focus:ring-teal-600/15 pr-10"
                          >
                            <option value="mild">Mild</option>
                            <option value="moderate">Moderate</option>
                            <option value="severe">Severe</option>
                          </select>
                        </div>

                        <div>
                          <label htmlFor={`duration-${item.symptom_id}`} className="mb-1 block text-sm font-semibold text-slate-600">
                            Duration (days)
                          </label>
                          <input
                            id={`duration-${item.symptom_id}`}
                            type="number"
                            min={1}
                            max={365}
                            value={item.duration_days}
                            onChange={(event) =>
                              updateDuration(item.symptom_id,event.target.value)
                            }
                            className="w-full rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-base font-medium text-slate-800 outline-none focus:border-teal-600 focus:ring-2 focus:ring-teal-600/15"
                          />
                        </div>
                      </div>
                    </div>
                  );
                })}
              </div>
            )}

            {/* Optional Clinical Vital Signs Toggle & Inputs */}
            <div className="mt-4 rounded-xl border border-slate-200 bg-slate-50/70 p-3">
              <button
                type="button"
                onClick={() => setShowVitals((v) => !v)}
                aria-expanded={showVitals}
                aria-controls="vital-measurements"
                className="flex w-full items-center justify-between gap-3 text-left text-sm font-semibold text-slate-700 hover:text-teal-700"
              >
                <span className="flex items-center gap-1.5">
                  <HeartPulse className="h-3.5 w-3.5 text-teal-600" />
                  Measurements (optional)
                </span>
                <span className="shrink-0 text-sm text-teal-700">
                  {showVitals? "Hide":"Add"}
                </span>
              </button>

              {showVitals&&(
                <div id="vital-measurements" className="mt-3 grid gap-2.5 border-t border-slate-200 pt-3 sm:grid-cols-2">
                  <div>
                    <label htmlFor="vital-heart-rate" className="mb-1 block text-sm font-semibold text-slate-600">
                      Heart Rate (bpm)
                    </label>
                    <input
                      id="vital-heart-rate"
                      type="number"
                      placeholder="e.g. 78"
                      value={vitalsInput.heart_rate}
                      onChange={(e) =>
                        setVitalsInput((prev) => ({ ...prev,heart_rate: e.target.value }))
                      }
                      className="w-full rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-base outline-none focus:border-teal-600"
                    />
                  </div>
                  <div>
                    <label htmlFor="vital-oxygen" className="mb-1 block text-sm font-semibold text-slate-600">
                      SpO₂ Oxygen (%)
                    </label>
                    <input
                      id="vital-oxygen"
                      type="number"
                      placeholder="e.g. 98"
                      value={vitalsInput.spo2}
                      onChange={(e) =>
                        setVitalsInput((prev) => ({ ...prev,spo2: e.target.value }))
                      }
                      className="w-full rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-base outline-none focus:border-teal-600"
                    />
                  </div>
                  <div>
                    <label htmlFor="vital-blood-pressure" className="mb-1 block text-sm font-semibold text-slate-600">
                      Systolic BP (mmHg)
                    </label>
                    <input
                      id="vital-blood-pressure"
                      type="number"
                      placeholder="e.g. 120"
                      value={vitalsInput.systolic_bp}
                      onChange={(e) =>
                        setVitalsInput((prev) => ({ ...prev,systolic_bp: e.target.value }))
                      }
                      className="w-full rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-base outline-none focus:border-teal-600"
                    />
                  </div>
                  <div>
                    <label htmlFor="vital-temperature" className="mb-1 block text-sm font-semibold text-slate-600">
                      Temp (°C)
                    </label>
                    <input
                      id="vital-temperature"
                      type="number"
                      step="0.1"
                      placeholder="e.g. 37.0"
                      value={vitalsInput.temperature}
                      onChange={(e) =>
                        setVitalsInput((prev) => ({ ...prev,temperature: e.target.value }))
                      }
                      className="w-full rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-base outline-none focus:border-teal-600"
                    />
                  </div>
                </div>
              )}
            </div>

            <button
              type="button"
              onClick={handleAnalyzeAndSubmit}
              disabled={submitting||loading||selected.length===0}
              className="mt-5 flex w-full items-center justify-center gap-2 rounded-xl bg-teal-700 px-5 py-3 text-sm font-semibold text-white shadow-sm transition hover:bg-teal-800 disabled:cursor-not-allowed disabled:opacity-50"
            >
              {submitting? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" />
                  Checking your symptoms…
                </>
              ):(
                <>
                  <Sparkles className="h-4 w-4" />
                  Check symptoms
                </>
              )}
            </button>

            <p className="mt-2.5 text-sm leading-relaxed text-slate-600">
              Your check uses your saved health history. Results are educational and cannot confirm a diagnosis.
            </p>
          </aside>
        </div>

        {(assessment||diseasePrediction||riskAssessment||recommendations||assessmentIssues.length>0)&&(
          <section ref={resultsRef} aria-labelledby="assessment-results-title" className="scroll-mt-28 space-y-5">
            {!assessment&&!diseasePrediction&&!riskAssessment&&!recommendations&&(
              <h2 id="assessment-results-title" className="text-2xl font-bold text-slate-950">Your check could not be completed</h2>
            )}
            {emergencyAssessment&&(
              <EmergencyAlertBanner emergency={emergencyAssessment} onDismiss={() => setEmergencyAssessment(null)} />
            )}

            {/* Emergency Red-Flag Banner */}
            {assessment&&assessment.has_red_flags&&!emergencyAssessment?.is_emergency&&(
              <div
                role="alert"
                className="flex items-start gap-3 rounded-xl border border-rose-200 bg-rose-50 p-4 text-base text-rose-900"
              >
                <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-rose-600" />
                <div>
                  <p className="font-bold text-rose-900">
                    Symptoms that may need urgent attention
                  </p>
                  <p className="mt-1 leading-relaxed text-rose-800">
                    The following reported symptom(s) can indicate an urgent medical condition:{" "}
                    <strong>
                      {assessment.red_flag_symptoms.map(formatLabel).join(", ")}
                    </strong>
                    . Please seek prompt medical evaluation or call emergency services if symptoms are severe or worsening.
                  </p>
                </div>
              </div>
            )}

            {assessmentIssues.length>0&&(
              <div role="alert" className="rounded-2xl border border-amber-300 bg-amber-50 p-4 text-base text-amber-950">
                <p className="font-semibold">Assessment incomplete</p>
                <p className="mt-1">Some results are unavailable. Review the messages below and try the assessment again.</p>
                <ul className="mt-2 list-disc space-y-1 pl-5">
                  {assessmentIssues.map((issue) => (
                    <li key={issue.stage}><strong>{issue.stage}:</strong> {issue.message}</li>
                  ))}
                </ul>
              </div>
            )}

            {(assessment||diseasePrediction||riskAssessment||recommendations)&&(
              <AssessmentSummary
                assessment={assessment}
                prediction={diseasePrediction}
                risk={riskAssessment}
                recommendations={recommendations}
                incomplete={assessmentIssues.length>0}
              />
            )}

            <div className="space-y-3">
              {diseasePrediction&&(
                <ResultDetails id="prediction-details" title="Possible conditions" description="Explore symptom matches, model scores, and questions for a clinician.">
                  <DiseasePredictionCard prediction={diseasePrediction} />
                </ResultDetails>
              )}
              {riskAssessment&&(
                <ResultDetails id="risk-details" title="Care priority details" description="Understand how symptoms, health history, and measurements contributed.">
                  <RiskAssessmentCard risk={riskAssessment} />
                </ResultDetails>
              )}
              {recommendations&&(
                <ResultDetails id="care-details" title="Care & follow-up" description="Read care advice, prevention tips, daily habits, and follow-up guidance.">
                  <TreatmentRecommendationCard recommendations={recommendations} />
                </ResultDetails>
              )}
              {/* Live Clinical Analysis & Medical History Integration Results */}
              {assessment&&(
                <ResultDetails id="symptom-details" title="Symptoms & health history" description="See the symptoms and saved health history used for this check.">
                  <section className="space-y-5">
                    {/* Header & Confirmation */}
                    <div className="flex flex-wrap items-start justify-between gap-3 border-b border-slate-100 pb-4">
                      <div className="flex items-start gap-3">
                        <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-teal-50 text-teal-700">
                          <CheckCircle2 className="h-5 w-5" />
                        </div>
                        <div>
                          <h2 className="text-lg font-bold text-slate-900">
                            Saved symptom check #{assessment.assessment_id}
                          </h2>
                          <p className="mt-0.5 text-base text-slate-500">
                            Created: {new Date(assessment.created_at).toLocaleString()} •{" "}
                            {assessment.validated_symptoms.length} reported symptom
                            {assessment.validated_symptoms.length===1? "":"s"}
                          </p>
                        </div>
                      </div>
                      <span
                        className={`rounded-full border px-3 py-1 text-sm font-semibold ${COHERENCE_STYLES[assessment.cluster_coherence].badge
                          }`}
                      >
                        {COHERENCE_STYLES[assessment.cluster_coherence].label}
                      </span>
                    </div>

                    {/* Medical History Integration Context Card */}
                    <div className="rounded-xl border border-teal-200/80 bg-teal-50/50 p-4">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <span className="text-sm font-bold uppercase tracking-wider text-teal-900">
                          Health history used for this check
                        </span>
                        <Link
                          to="/medical-history"
                          className="text-sm font-semibold text-teal-700 hover:underline"
                        >
                          Update health history
                        </Link>
                      </div>

                      <div className="mt-3 grid gap-3 sm:grid-cols-2 lg:grid-cols-4 text-base">
                        <div className="rounded-lg bg-white p-3 border border-teal-100">
                          <p className="font-semibold text-slate-500">Blood Group</p>
                          <p className="mt-1 font-bold text-slate-800">
                            {assessment.medical_history_context.blood_group||"Not recorded"}
                          </p>
                        </div>

                        <div className="rounded-lg bg-white p-3 border border-teal-100">
                          <p className="font-semibold text-slate-500">Chronic Conditions</p>
                          <p className="mt-1 text-slate-800">
                            {assessment.medical_history_context.chronic_conditions.length>0
                              ? assessment.medical_history_context.chronic_conditions.join(", ")
                              :"None recorded"}
                          </p>
                        </div>

                        <div className="rounded-lg bg-white p-3 border border-teal-100">
                          <p className="font-semibold text-slate-500">Active Medications</p>
                          <p className="mt-1 text-slate-800">
                            {assessment.medical_history_context.current_medications.length>0
                              ? assessment.medical_history_context.current_medications
                                .map((m) => m.name)
                                .join(", ")
                              :"None recorded"}
                          </p>
                        </div>

                        <div className="rounded-lg bg-white p-3 border border-teal-100">
                          <p className="font-semibold text-slate-500">Known Allergies</p>
                          <p className="mt-1 text-slate-800">
                            {assessment.medical_history_context.allergies.length>0
                              ? assessment.medical_history_context.allergies.join(", ")
                              :"None recorded"}
                          </p>
                        </div>
                      </div>
                    </div>

                    {/* Affected Systems & Disease Categories */}
                    <div className="grid gap-4 md:grid-cols-2">
                      <div className="rounded-xl border border-slate-200/80 bg-slate-50/70 p-4">
                        <p className="text-sm font-semibold uppercase tracking-wide text-slate-500">
                          Affected areas
                        </p>
                        <div className="mt-2.5 flex flex-wrap gap-2">
                          {assessment.primary_affected_systems.length>0? (
                            assessment.primary_affected_systems.map((sys) => (
                              <span
                                key={sys}
                                className="rounded-full border border-teal-200 bg-white px-3 py-1 text-sm font-semibold capitalize text-teal-800"
                              >
                                {sys.replace(/_/g," ")}
                              </span>
                            ))
                          ):(
                            <span className="text-base text-slate-500">General</span>
                          )}
                        </div>
                      </div>

                      <div className="rounded-xl border border-slate-200/80 bg-slate-50/70 p-4">
                        <p className="text-sm font-semibold uppercase tracking-wide text-slate-500">
                          Related health categories
                        </p>
                        <div className="mt-2.5 flex flex-wrap gap-2">
                          {assessment.potential_disease_categories.length>0? (
                            assessment.potential_disease_categories.map((cat) => (
                              <span
                                key={cat}
                                className="rounded-full border border-cyan-200 bg-white px-3 py-1 text-sm font-semibold text-cyan-800"
                              >
                                {cat}
                              </span>
                            ))
                          ):(
                            <span className="text-base text-slate-500">
                              Add more symptoms to narrow clinical categories
                            </span>
                          )}
                        </div>
                      </div>
                    </div>

                    {/* Co-Occurrence Correlations */}
                    {assessment.top_correlated_pairs.length>0&&(
                      <div>
                        <div className="flex items-center gap-2">
                          <Activity className="h-4 w-4 text-teal-700" />
                          <h3 className="text-base font-bold text-slate-900">
                            Symptom Co-Occurrence Correlations
                          </h3>
                        </div>
                        <div className="mt-3 grid gap-3 sm:grid-cols-2">
                          {assessment.top_correlated_pairs.map((pair) => {
                            const pct=Math.round(pair.correlation_score*100);
                            return (
                              <div
                                key={`${pair.symptom_a}-${pair.symptom_b}`}
                                className="rounded-xl border border-slate-200 p-3.5"
                              >
                                <div className="flex items-center justify-between gap-2 text-base font-semibold text-slate-800">
                                  <span>
                                    {formatLabel(pair.symptom_a)} + {formatLabel(pair.symptom_b)}
                                  </span>
                                  <span className="text-teal-700">{pct}% match</span>
                                </div>
                                <div className="mt-2 h-1.5 w-full overflow-hidden rounded-full bg-slate-100">
                                  <div
                                    className="h-full rounded-full bg-teal-600"
                                    style={{ width: `${Math.min(100,Math.max(8,pct))}%` }}
                                  />
                                </div>
                                <p className="mt-2 text-sm text-slate-500">
                                  {pair.clinical_relevance}
                                </p>
                              </div>
                            );
                          })}
                        </div>
                      </div>
                    )}

                    {/* Suggested Co-Occurring Symptoms */}
                    {assessment.suggested_co_occurring_symptoms.length>0&&(
                      <div>
                        <h3 className="text-base font-bold text-slate-900">
                          Related Symptoms to Consider
                        </h3>
                        <p className="mt-0.5 text-base text-slate-500">
                          Patients reporting your symptoms frequently also experience the following. Click to add any that apply and re-analyze.
                        </p>
                        <div className="mt-3 grid gap-2.5 sm:grid-cols-2 lg:grid-cols-3">
                          {assessment.suggested_co_occurring_symptoms.map((suggestion) => {
                            const alreadyAdded=selectedIds.has(suggestion.symptom_id);
                            return (
                              <div
                                key={suggestion.symptom_id}
                                className="flex flex-col justify-between rounded-xl border border-slate-200 bg-slate-50/60 p-3.5"
                              >
                                <div>
                                  <div className="flex items-center justify-between gap-2">
                                    <span className="text-base font-bold text-slate-900">
                                      {suggestion.name}
                                    </span>
                                    <span className="text-sm font-semibold text-teal-700">
                                      {Math.round(suggestion.correlation_score*100)}%
                                    </span>
                                  </div>
                                  <p className="mt-1 text-sm text-slate-500">
                                    {suggestion.reason}
                                  </p>
                                </div>
                                <button
                                  type="button"
                                  disabled={alreadyAdded}
                                  onClick={() => addSymptomById(suggestion.symptom_id)}
                                  className="mt-3 inline-flex items-center justify-center gap-1 rounded-lg border border-teal-200 bg-white px-2.5 py-1.5 text-sm font-semibold text-teal-800 transition hover:bg-teal-50 disabled:border-slate-200 disabled:bg-slate-100 disabled:text-slate-500"
                                >
                                  {alreadyAdded? (
                                    <>
                                      <Check className="h-3 w-3" />
                                      Added
                                    </>
                                  ):(
                                    <>
                                      <Plus className="h-3 w-3" />
                                      Add Symptom
                                    </>
                                  )}
                                </button>
                              </div>
                            );
                          })}
                        </div>
                      </div>
                    )}
                  </section>
                </ResultDetails>
              )}
            </div>
          </section>
        )}

        {/* Past Integrated Symptom Assessments History */}
        <ResultDetails id="past-checks" title="Past symptom checks" description="Review symptoms and health history saved with earlier checks.">
          <section className="space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-4">
              <div className="flex items-center gap-2">
                <History className="h-5 w-5 text-teal-700" />
                <div>
                  <h2 className="text-lg font-bold text-slate-900">
                    Saved checks ({historyList.length})
                  </h2>
                  <p className="mt-0.5 text-base text-slate-500">
                    Symptoms and health history saved with your earlier checks.
                  </p>
                </div>
              </div>
              <span className="text-base text-slate-500">Newest first</span>
            </div>

            {loadingHistory? (
              <div className="flex items-center justify-center py-8 text-slate-500">
                <Loader2 className="h-5 w-5 animate-spin text-teal-600" />
                <span className="ml-2 text-base">Loading past assessments…</span>
              </div>
            ):historyList.length===0? (
              <p className="mt-4 rounded-xl bg-slate-50 p-6 text-center text-base text-slate-500">
                No past symptom assessments found. Submit symptoms above to create your first integrated record.
              </p>
            ):(
              <div className="mt-4 space-y-4">
                {historyList.map((item) => (
                  <div
                    key={item.assessment_id}
                    className="rounded-xl border border-slate-200 bg-slate-50/60 p-4"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="text-base font-bold text-slate-900">
                          Check #{item.assessment_id}
                        </span>
                        <span className="rounded-full bg-teal-100 px-2.5 py-0.5 text-sm font-semibold capitalize text-teal-800">
                          {COHERENCE_STYLES[item.cluster_coherence].label}
                        </span>
                        {item.has_red_flags&&(
                          <span className="rounded-full bg-rose-100 px-2.5 py-0.5 text-sm font-semibold text-rose-800">
                            Red Flags: {item.red_flag_symptoms.join(", ")}
                          </span>
                        )}
                      </div>
                      <span className="text-base text-slate-500">
                        {new Date(item.created_at).toLocaleString()}
                      </span>
                    </div>

                    <div className="mt-3 flex flex-wrap gap-1.5">
                      {item.validated_symptoms.map((sym) => (
                        <span
                          key={sym.symptom_id}
                          className="rounded-full border border-blue-200 bg-white px-2.5 py-0.5 text-sm font-medium text-blue-800"
                        >
                          {sym.name} ({sym.severity}, {sym.duration_days}d)
                        </span>
                      ))}
                    </div>

                    <div className="mt-3 grid gap-2 border-t border-slate-200 pt-2.5 text-base text-slate-600 sm:grid-cols-2">
                      <div>
                        <span className="font-semibold text-slate-800">
                          Affected Systems:
                        </span>{" "}
                        <span className="capitalize">
                          {item.primary_affected_systems
                            .join(", ")
                            .replace(/_/g," ")||"General"}
                        </span>
                      </div>
                      <div>
                        <span className="font-semibold text-slate-800">
                          Health conditions recorded then:
                        </span>{" "}
                        {item.medical_history_context.chronic_conditions.length>0
                          ? item.medical_history_context.chronic_conditions.join(", ")
                          :"None"}
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </section>
        </ResultDetails>
      </main>
    </div>
  );
}
