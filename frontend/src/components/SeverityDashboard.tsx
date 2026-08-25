import { useEffect, useRef, useMemo, useState } from "react";
import {
  AlertTriangle,
  Download,
  Shield,
  Stethoscope,
  ClipboardList,
  Quote,
  Activity,
  HeartPulse,
  FileQuestion,
  Info,
} from "lucide-react";
import clsx from "clsx";

import type { SeverityResult, RetrievedChunk } from "../types";
import { severityColor, formatPercent, normalizeConfidence } from "../utils/format";

interface SeverityDashboardProps {
  result: SeverityResult;
  chunks: RetrievedChunk[];
  extractedText: string;
  rawResponse: string;
}

/* ── SVG Gauge ────────────────────────────────────────────────────── */
function SeverityGauge({ score, level }: { score: number; level: string }) {
  const gaugeRef = useRef<SVGCircleElement>(null);
  const color = severityColor(level as SeverityResult["severity_level"]);
  const radius = 70;
  const circumference = 2 * Math.PI * radius;
  const progress = Math.min(score / 10, 1);
  const dashOffset = circumference * (1 - progress);

  useEffect(() => {
    const el = gaugeRef.current;
    if (!el) return;
    el.style.setProperty("--circumference", `${circumference}`);
    el.style.setProperty("--dash-offset", `${dashOffset}`);
    el.style.strokeDasharray = `${circumference}`;
    el.style.strokeDashoffset = `${circumference}`;

    requestAnimationFrame(() => {
      el.style.animation = "gauge-draw 1.2s cubic-bezier(0.25,1,0.5,1) forwards";
    });
  }, [circumference, dashOffset]);

  return (
    <div className="relative flex items-center justify-center" id="severity-gauge">
      <svg width="180" height="180" viewBox="0 0 180 180" className="-rotate-90">
        <circle
          cx="90"
          cy="90"
          r={radius}
          fill="none"
          stroke="#e2e8f0"
          strokeWidth="10"
          strokeLinecap="round"
        />
        <circle
          ref={gaugeRef}
          cx="90"
          cy="90"
          r={radius}
          fill="none"
          stroke={color}
          strokeWidth="10"
          strokeLinecap="round"
          className="severity-ring"
          style={{ color }}
        />
      </svg>

      <div className="absolute inset-0 flex flex-col items-center justify-center">
        <span className="text-4xl font-extrabold tabular-nums text-slate-900">
          {score}
        </span>
        <span className="text-xs font-semibold text-slate-500 mt-1">
          out of 10
        </span>
      </div>
    </div>
  );
}

/* ── Level Badge ──────────────────────────────────────────────────── */
function LevelBadge({ level }: { level: string }) {
  const color = severityColor(level as SeverityResult["severity_level"]);
  return (
    <div
      className="inline-flex items-center gap-2 px-4 py-2 rounded-xl text-sm font-extrabold border shadow-xs"
      style={{
        background: `${color}15`,
        borderColor: `${color}40`,
        color,
      }}
      id="severity-level-badge"
    >
      <Shield className="w-4 h-4" />
      {level} Severity
    </div>
  );
}

/* ── Main Dashboard ────────────────────────────────────────────────── */
export default function SeverityDashboard({
  result,
  chunks,
  extractedText,
  rawResponse,
}: SeverityDashboardProps) {
  const confidence = normalizeConfidence(result.confidence);
  const [activeTab, setActiveTab] = useState<"vitals" | "labs" | "diagnoses" | "symptoms" | "medications">("vitals");

  const exportData = useMemo(
    () =>
      JSON.stringify(
        {
          severity_score: result.severity_score,
          severity_level: result.severity_level,
          confidence: result.confidence,
          clinical_scores: result.clinical_scores,
          extracted_entities: result.extracted_entities,
          key_findings: result.key_findings,
          missing_data: result.missing_data,
          risk_explanation: result.risk_explanation,
          evidence: result.evidence,
          summary: result.summary,
          retrieved_chunks: chunks.map((c) => ({
            source: c.source,
            similarity: c.similarity,
            text: c.text,
          })),
          extracted_text: extractedText,
          raw_model_response: rawResponse,
        },
        null,
        2,
      ),
    [result, chunks, extractedText, rawResponse],
  );

  const handleDownload = () => {
    const blob = new Blob([exportData], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `medseverity-report-${Date.now()}.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const entities = result.extracted_entities || {};
  const clinicalScores = result.clinical_scores || {};
  const totalEntityCount = Object.values(entities).reduce((acc, curr) => acc + (curr?.length || 0), 0);
  const hasClinicalData = totalEntityCount > 0 || Object.keys(clinicalScores).length > 0;

  const isIrrelevantDoc =
    !hasClinicalData &&
    (
      result.summary.toLowerCase().includes("irrelevant") ||
      result.summary.toLowerCase().includes("non-clinical") ||
      (result.risk_explanation || "").toLowerCase().includes("non-clinical") ||
      (result.risk_explanation || "").toLowerCase().includes("irrelevant") ||
      result.key_findings.some(
        (f) => f.toLowerCase().includes("irrelevant") || f.toLowerCase().includes("non-clinical")
      )
    );

  return (
    <div className="space-y-5 animate-fade-in-up delay-300" id="severity-dashboard">
      {/* ── Irrelevant Document Banner ─────────────────────────────────── */}
      {isIrrelevantDoc && (
        <div className="glass-panel p-5 border-l-4 border-amber-500 bg-amber-50/90 text-amber-900 space-y-2 animate-slide-in shadow-md" id="irrelevant-doc-banner">
          <div className="flex items-center gap-2.5">
            <AlertTriangle className="w-5 h-5 text-amber-600 flex-shrink-0" />
            <h3 className="text-base font-bold text-amber-900">
              Irrelevant Document Uploaded
            </h3>
          </div>
          <p className="text-xs text-amber-800 font-medium leading-relaxed">
            The uploaded file does not appear to contain patient clinical findings, lab results, or vital signs. No medical entities were detected in the text.
          </p>
        </div>
      )}

      {/* ── Score + Level row ───────────────────────────────────────── */}
      <div className="glass-panel p-6 bg-white shadow-md">
        <div className="flex items-center gap-2.5 mb-5 pb-3 border-b border-slate-200/80">
          <div className="p-2 rounded-xl bg-teal-50 border border-teal-200 text-teal-600">
            <Stethoscope className="w-4 h-4" />
          </div>
          <h2 className="text-sm font-bold text-slate-900">
            Clinical Severity Score
          </h2>
        </div>

        <div className="flex flex-col sm:flex-row items-center gap-6 sm:gap-10">
          <SeverityGauge score={result.severity_score} level={result.severity_level} />

          <div className="flex flex-col items-center sm:items-start gap-4 flex-1 min-w-0">
            <LevelBadge level={result.severity_level} />

            <div className="w-full max-w-xs space-y-2">
              <div className="flex items-center justify-between">
                <span className="text-xs font-bold text-slate-600">
                  Model Confidence
                </span>
                <span className="text-xs font-extrabold tabular-nums text-teal-700 bg-teal-50 px-2 py-0.5 rounded border border-teal-200">
                  {formatPercent(confidence)}
                </span>
              </div>
              <div className="w-full h-2.5 rounded-full bg-slate-100 overflow-hidden border border-slate-200">
                <div
                  className="progress-fill h-full bg-gradient-to-r from-teal-500 to-emerald-500"
                  style={{ width: `${Math.round(confidence * 100)}%` }}
                />
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* ── Clinical Calculator Risk Badges ─────────────────────────── */}
      {Object.keys(clinicalScores).length > 0 && (
        <div className="glass-panel p-5 space-y-3 bg-white shadow-md">
          <div className="flex items-center gap-2 pb-2 border-b border-slate-200">
            <Activity className="w-4 h-4 text-teal-600" />
            <h3 className="text-sm font-bold text-slate-900">
              Clinical Calculators (NEWS2, qSOFA, CURB-65, Child-Pugh)
            </h3>
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
            {Object.entries(clinicalScores).map(([name, data]) => (
              <div
                key={name}
                className="glass-panel-sm p-3.5 flex flex-col items-center justify-center text-center border border-teal-200/80 bg-gradient-to-b from-white to-teal-50/40 shadow-xs"
              >
                <span className="text-xs font-extrabold text-teal-800">{name}</span>
                <span className="text-xl font-extrabold text-teal-700 my-1">
                  {data.score} / {data.max_score}
                </span>
                <span className="text-[11px] text-slate-600 font-semibold">{data.risk || "N/A"}</span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* ── Extracted Clinical Entities ──────────────────────────────── */}
      <div className="glass-panel p-5 space-y-3 bg-white shadow-md">
        <div className="flex items-center gap-2 pb-2 border-b border-slate-200">
          <HeartPulse className="w-4 h-4 text-rose-600" />
          <h3 className="text-sm font-bold text-slate-900">
            Extracted Clinical Entities
          </h3>
        </div>

        {/* Tab Selection */}
        <div className="flex flex-wrap gap-2 pb-1">
          {(["vitals", "labs", "diagnoses", "symptoms", "medications"] as const).map((tab) => {
            const count = (entities[tab] || []).length;
            return (
              <button
                key={tab}
                onClick={() => setActiveTab(tab)}
                className={clsx(
                  "px-3 py-1.5 rounded-lg text-xs font-bold transition-all duration-200 capitalize",
                  activeTab === tab
                    ? "bg-teal-600 text-white shadow-md shadow-teal-600/20"
                    : "bg-slate-100 text-slate-600 hover:text-slate-900 hover:bg-slate-200",
                )}
              >
                {tab} ({count})
              </button>
            );
          })}
        </div>

        {/* Tab Content */}
        <div className="flex flex-wrap gap-2 pt-2">
          {(entities[activeTab] || []).length > 0 ? (
            (entities[activeTab] || []).map((item, idx) => (
              <span
                key={idx}
                className="px-3 py-1 rounded-lg text-xs font-bold bg-slate-100 text-slate-800 border border-slate-200 shadow-xs hover:border-teal-300 hover:bg-teal-50"
              >
                {item}
              </span>
            ))
          ) : (
            <span className="text-xs text-slate-400 italic">No {activeTab} detected in report text.</span>
          )}
        </div>
      </div>

      {/* ── Missing Data Alerts ──────────────────────────────────────── */}
      {result.missing_data && result.missing_data.length > 0 && (
        <div className="glass-panel p-5 border-l-4 border-amber-500 bg-amber-50/80 space-y-2.5 shadow-sm">
          <div className="flex items-center gap-2">
            <FileQuestion className="w-4 h-4 text-amber-600" />
            <h3 className="text-sm font-bold text-amber-900">
              Missing Clinical Information Alerts
            </h3>
          </div>
          <ul className="space-y-1.5">
            {result.missing_data.map((item, idx) => (
              <li key={idx} className="text-xs font-medium text-amber-900 flex items-center gap-2">
                <span className="w-1.5 h-1.5 rounded-full bg-amber-500 flex-shrink-0" />
                {item}
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* ── Key Findings ────────────────────────────────────────────── */}
      {result.key_findings.length > 0 && (
        <div className="glass-panel p-6 space-y-3 bg-white shadow-md">
          <div className="flex items-center gap-2 pb-2 border-b border-slate-200">
            <AlertTriangle className="w-4 h-4 text-amber-600" />
            <h3 className="text-sm font-bold text-slate-900">
              Key Findings
            </h3>
          </div>

          <ul className="space-y-2.5">
            {result.key_findings.map((finding, i) => (
              <li
                key={i}
                className="flex items-start gap-3 glass-panel-sm p-3.5 bg-slate-50 border border-slate-200/80 rounded-xl animate-slide-in"
                style={{ animationDelay: `${i * 60}ms` }}
              >
                <span
                  className="flex-shrink-0 w-6 h-6 rounded-full flex items-center justify-center text-xs font-extrabold mt-0.5 bg-teal-100 text-teal-800 border border-teal-200"
                >
                  {i + 1}
                </span>
                <p className="text-xs font-medium leading-relaxed text-slate-800">
                  {finding}
                </p>
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* ── Risk Explanation ─────────────────────────────────────────── */}
      {result.risk_explanation && (
        <div className="glass-panel p-6 space-y-3 border-l-4 border-teal-600 bg-white shadow-md">
          <div className="flex items-center gap-2">
            <Info className="w-4 h-4 text-teal-600" />
            <h3 className="text-sm font-bold text-slate-900">
              Risk Explanation & Physiology
            </h3>
          </div>
          <p className="text-xs leading-relaxed font-medium text-slate-700">{result.risk_explanation}</p>
        </div>
      )}

      {/* ── Evidence ────────────────────────────────────────────────── */}
      {result.evidence.length > 0 && (
        <div className="glass-panel p-6 space-y-3 bg-white shadow-md">
          <div className="flex items-center gap-2 pb-2 border-b border-slate-200">
            <Quote className="w-4 h-4 text-emerald-600" />
            <h3 className="text-sm font-bold text-slate-900">
              Medical Evidence
            </h3>
          </div>

          <div className="space-y-2.5">
            {result.evidence.map((item, i) => (
              <div
                key={i}
                className="glass-panel-sm p-3.5 border-l-3 border-emerald-500 bg-emerald-50/40 rounded-r-xl animate-slide-in"
                style={{ animationDelay: `${i * 60}ms` }}
              >
                <p className="text-xs font-medium leading-relaxed text-slate-800">
                  {item}
                </p>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* ── Clinical Summary ────────────────────────────────────────── */}
      <div className="glass-panel p-6 space-y-3 bg-white shadow-md">
        <div className="flex items-center gap-2 pb-2 border-b border-slate-200">
          <ClipboardList className="w-4 h-4 text-teal-600" />
          <h3 className="text-sm font-bold text-slate-900">
            Clinical Summary
          </h3>
        </div>
        <p className="text-sm leading-relaxed font-medium text-slate-800">
          {result.summary}
        </p>
      </div>

      {/* ── Export ───────────────────────────────────────────────────── */}
      <button
        onClick={handleDownload}
        className={clsx(
          "flex items-center justify-center gap-2 px-5 py-3 rounded-xl text-sm font-bold w-full shadow-sm",
          "border border-teal-600/30 text-teal-700 bg-teal-50",
          "hover:bg-teal-100 hover:border-teal-600/50 transition-all duration-200 active:scale-[0.98]",
        )}
        id="download-json-button"
      >
        <Download className="w-4 h-4" />
        Download Assessment as JSON
      </button>
    </div>
  );
}
