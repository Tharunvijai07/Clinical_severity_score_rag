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
  Pill,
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
          stroke="hsl(var(--border))"
          strokeWidth="10"
          strokeLinecap="round"
          opacity="0.3"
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
        <span className="text-4xl font-extrabold tabular-nums" style={{ color }}>
          {score}
        </span>
        <span className="text-xs font-medium mt-1" style={{ color: "hsl(var(--text-muted))" }}>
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
      className="inline-flex items-center gap-2 px-4 py-2 rounded-xl text-sm font-bold border"
      style={{
        background: `${color}15`,
        borderColor: `${color}40`,
        color,
      }}
      id="severity-level-badge"
    >
      <Shield className="w-4 h-4" />
      {level}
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
        <div className="glass-panel p-5 border-l-4 border-amber-500 bg-amber-950/30 space-y-2 animate-slide-in" id="irrelevant-doc-banner">
          <div className="flex items-center gap-2">
            <AlertTriangle className="w-5 h-5 text-amber-400" />
            <h3 className="text-base font-bold text-amber-300">
              Irrelevant Document Uploaded
            </h3>
          </div>
          <p className="text-xs text-amber-200/90 leading-relaxed">
            The uploaded file does not appear to contain patient clinical findings, lab results, or vital signs. No medical entities were detected in the text.
          </p>
        </div>
      )}

      {/* ── Score + Level row ───────────────────────────────────────── */}
      <div className="glass-panel p-6">
        <div className="flex items-center gap-2 mb-5">
          <Stethoscope className="w-4 h-4 text-teal-400" />
          <h2 className="text-sm font-semibold" style={{ color: "hsl(var(--text-primary))" }}>
            Severity Assessment
          </h2>
        </div>

        <div className="flex flex-col sm:flex-row items-center gap-6 sm:gap-10">
          <SeverityGauge score={result.severity_score} level={result.severity_level} />

          <div className="flex flex-col items-center sm:items-start gap-4 flex-1 min-w-0">
            <LevelBadge level={result.severity_level} />

            <div className="w-full max-w-xs space-y-1.5">
              <div className="flex items-center justify-between">
                <span className="text-xs font-medium" style={{ color: "hsl(var(--text-secondary))" }}>
                  Confidence
                </span>
                <span className="text-xs font-bold tabular-nums text-teal-400">
                  {formatPercent(confidence)}
                </span>
              </div>
              <div className="w-full h-2 rounded-full" style={{ background: "hsl(var(--bg-surface))" }}>
                <div
                  className="progress-fill h-full"
                  style={{ width: `${Math.round(confidence * 100)}%` }}
                />
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* ── Clinical Calculator Risk Badges ─────────────────────────── */}
      {Object.keys(clinicalScores).length > 0 && (
        <div className="glass-panel p-5 space-y-3">
          <div className="flex items-center gap-2">
            <Activity className="w-4 h-4 text-teal-400" />
            <h3 className="text-sm font-semibold" style={{ color: "hsl(var(--text-primary))" }}>
              Clinical Calculators (NEWS2, qSOFA, CURB-65, Child-Pugh)
            </h3>
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
            {Object.entries(clinicalScores).map(([name, data]) => (
              <div
                key={name}
                className="glass-panel-sm p-3 flex flex-col items-center justify-center text-center border border-teal-500/20"
              >
                <span className="text-xs font-bold text-teal-300">{name}</span>
                <span className="text-lg font-extrabold text-teal-400 my-1">
                  {data.score} / {data.max_score}
                </span>
                <span className="text-[10px] text-slate-300 font-medium">{data.risk || "N/A"}</span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* ── Extracted Clinical Entities ──────────────────────────────── */}
      <div className="glass-panel p-5 space-y-3">
        <div className="flex items-center gap-2">
          <HeartPulse className="w-4 h-4 text-rose-400" />
          <h3 className="text-sm font-semibold" style={{ color: "hsl(var(--text-primary))" }}>
            Extracted Clinical Entities
          </h3>
        </div>

        {/* Tab Selection */}
        <div className="flex flex-wrap gap-2 border-b border-slate-700/50 pb-2">
          {(["vitals", "labs", "diagnoses", "symptoms", "medications"] as const).map((tab) => {
            const count = (entities[tab] || []).length;
            return (
              <button
                key={tab}
                onClick={() => setActiveTab(tab)}
                className={clsx(
                  "px-3 py-1.5 rounded-lg text-xs font-semibold transition-all duration-200 capitalize",
                  activeTab === tab
                    ? "bg-teal-500/20 text-teal-300 border border-teal-500/40"
                    : "text-slate-400 hover:text-slate-200 hover:bg-slate-800/40",
                )}
              >
                {tab} ({count})
              </button>
            );
          })}
        </div>

        {/* Tab Content */}
        <div className="flex flex-wrap gap-2 pt-1">
          {(entities[activeTab] || []).length > 0 ? (
            (entities[activeTab] || []).map((item, idx) => (
              <span
                key={idx}
                className="px-2.5 py-1 rounded-md text-xs font-medium bg-slate-800/60 text-slate-200 border border-slate-700/60"
              >
                {item}
              </span>
            ))
          ) : (
            <span className="text-xs text-slate-500 italic">No {activeTab} detected in report text.</span>
          )}
        </div>
      </div>

      {/* ── Missing Data Alerts ──────────────────────────────────────── */}
      {result.missing_data && result.missing_data.length > 0 && (
        <div className="glass-panel p-5 border-l-4 border-amber-500/80 space-y-2">
          <div className="flex items-center gap-2">
            <FileQuestion className="w-4 h-4 text-amber-400" />
            <h3 className="text-sm font-semibold text-amber-300">
              Missing Clinical Information Alerts
            </h3>
          </div>
          <ul className="space-y-1">
            {result.missing_data.map((item, idx) => (
              <li key={idx} className="text-xs text-slate-300 flex items-center gap-2">
                <span className="w-1.5 h-1.5 rounded-full bg-amber-400 flex-shrink-0" />
                {item}
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* ── Key Findings ────────────────────────────────────────────── */}
      {result.key_findings.length > 0 && (
        <div className="glass-panel p-6 space-y-3">
          <div className="flex items-center gap-2">
            <AlertTriangle className="w-4 h-4 text-amber-400" />
            <h3 className="text-sm font-semibold" style={{ color: "hsl(var(--text-primary))" }}>
              Key Findings
            </h3>
          </div>

          <ul className="space-y-2">
            {result.key_findings.map((finding, i) => (
              <li
                key={i}
                className="flex items-start gap-3 glass-panel-sm p-3 animate-slide-in"
                style={{ animationDelay: `${i * 60}ms` }}
              >
                <span
                  className="flex-shrink-0 w-5 h-5 rounded-full flex items-center justify-center text-[10px] font-bold mt-0.5"
                  style={{
                    background: "hsl(var(--accent) / 0.15)",
                    color: "hsl(var(--accent-glow))",
                    border: "1px solid hsl(var(--accent) / 0.25)",
                  }}
                >
                  {i + 1}
                </span>
                <p className="text-xs leading-relaxed" style={{ color: "hsl(var(--text-secondary))" }}>
                  {finding}
                </p>
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* ── Risk Explanation ─────────────────────────────────────────── */}
      {result.risk_explanation && (
        <div className="glass-panel p-6 space-y-3 border-l-2 border-teal-500/50">
          <div className="flex items-center gap-2">
            <Info className="w-4 h-4 text-teal-400" />
            <h3 className="text-sm font-semibold" style={{ color: "hsl(var(--text-primary))" }}>
              Risk Explanation & Physiology
            </h3>
          </div>
          <p className="text-xs leading-relaxed text-slate-300">{result.risk_explanation}</p>
        </div>
      )}

      {/* ── Evidence ────────────────────────────────────────────────── */}
      {result.evidence.length > 0 && (
        <div className="glass-panel p-6 space-y-3">
          <div className="flex items-center gap-2">
            <Quote className="w-4 h-4 text-emerald-400" />
            <h3 className="text-sm font-semibold" style={{ color: "hsl(var(--text-primary))" }}>
              Medical Evidence
            </h3>
          </div>

          <div className="space-y-2">
            {result.evidence.map((item, i) => (
              <div
                key={i}
                className="glass-panel-sm p-3 border-l-2 animate-slide-in"
                style={{
                  borderLeftColor: "hsl(var(--accent))",
                  animationDelay: `${i * 60}ms`,
                }}
              >
                <p className="text-xs leading-relaxed" style={{ color: "hsl(var(--text-secondary))" }}>
                  {item}
                </p>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* ── Clinical Summary ────────────────────────────────────────── */}
      <div className="glass-panel p-6 space-y-3">
        <div className="flex items-center gap-2">
          <ClipboardList className="w-4 h-4 text-teal-400" />
          <h3 className="text-sm font-semibold" style={{ color: "hsl(var(--text-primary))" }}>
            Clinical Summary
          </h3>
        </div>
        <p className="text-sm leading-relaxed" style={{ color: "hsl(var(--text-secondary))" }}>
          {result.summary}
        </p>
      </div>

      {/* ── Export ───────────────────────────────────────────────────── */}
      <button
        onClick={handleDownload}
        className={clsx(
          "flex items-center justify-center gap-2 px-5 py-2.5 rounded-lg text-sm font-semibold w-full",
          "border border-teal-500/30 text-teal-400",
          "hover:bg-teal-500/10 hover:border-teal-500/50 transition-all duration-200 active:scale-[0.98]",
        )}
        id="download-json-button"
      >
        <Download className="w-4 h-4" />
        Download Assessment as JSON
      </button>
    </div>
  );
}
