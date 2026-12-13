import { useMemo } from "react";
import {
  AlertTriangle,
  Bot,
  Calculator,
  Download,
  FileQuestion,
  HeartPulse,
  Info,
  Quote,
  ShieldAlert,
} from "lucide-react";
import clsx from "clsx";

import type { AssessmentResponse } from "../types";
import { formatValue, humanize, riskColor, riskLabel, riskRank } from "../utils/format";
import { RuleNotApplicableCard, RuleScoreCard } from "./RuleScoreCard";

interface SeverityDashboardProps {
  assessment: AssessmentResponse;
}

/*
 * Layout, top to bottom:
 *   1. Rules-engine scores  (deterministic; the source of truth)
 *   2. Parameters the extractor found in the report (what the rules ran on)
 *   3. AI explanation       (LLM text; cannot change any score)
 */
export default function SeverityDashboard({ assessment }: SeverityDashboardProps) {
  const { rule_results, rules_not_applicable, reasoning, extracted_record } = assessment;

  const scored = rule_results.filter((r) => r.score !== null && r.risk_band !== "indeterminate");
  const indeterminate = rule_results.filter((r) => !scored.includes(r));
  const highest = scored.reduce<typeof scored[number] | null>(
    (best, r) => (best === null || riskRank(r.risk_band) > riskRank(best.risk_band) ? r : best),
    null,
  );
  const highestAtBand = highest ? scored.filter((r) => r.risk_band === highest.risk_band) : [];

  const noScorableData =
    scored.length === 0 &&
    extracted_record.diagnoses.length === 0 &&
    extracted_record.symptoms.length === 0;

  const vitals = Object.entries(extracted_record.vitals).filter(
    ([k, v]) => v !== null && k !== "recorded_at",
  );
  const labs = Object.entries(extracted_record.labs).filter(([, v]) => v !== null);

  const exportData = useMemo(() => JSON.stringify(assessment, null, 2), [assessment]);

  const handleDownload = () => {
    const blob = new Blob([exportData], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `assessment-${assessment.assessment_id}.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-5 animate-fade-in-up delay-300" id="severity-dashboard">
      {noScorableData && (
        <div className="glass-panel p-5 border-l-4 border-amber-500 bg-amber-50/90 text-amber-900 space-y-2 shadow-md" id="irrelevant-doc-banner">
          <div className="flex items-center gap-2.5">
            <AlertTriangle className="w-5 h-5 text-amber-600 flex-shrink-0" />
            <h3 className="text-base font-bold text-amber-900">No scorable clinical data found</h3>
          </div>
          <p className="text-xs text-amber-800 font-medium leading-relaxed">
            None of the rules could produce a score, and no diagnoses or symptoms were detected.
            Check that the file is a patient report with vital signs or lab values.
          </p>
        </div>
      )}

      {/* ── 1. Rules-engine scores ───────────────────────────────────── */}
      <div className="glass-panel p-6 bg-white shadow-md space-y-4" id="rule-scores-panel">
        <div className="flex items-center gap-2.5 pb-3 border-b border-slate-200/80">
          <div className="p-2 rounded-xl bg-teal-50 border border-teal-200 text-teal-600">
            <Calculator className="w-4 h-4" />
          </div>
          <div>
            <h2 className="text-sm font-bold text-slate-900">Clinical Rule Scores</h2>
            <p className="text-[11px] font-medium text-slate-500">
              Calculated by fixed clinical formulas from the values in the report. The AI does not choose or change these scores.
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-3 text-xs">
          {highest ? (
            <span
              className="inline-flex items-center gap-2 px-3 py-1.5 rounded-xl font-extrabold border"
              style={{
                background: `${riskColor(highest.risk_band)}15`,
                borderColor: `${riskColor(highest.risk_band)}40`,
                color: riskColor(highest.risk_band),
              }}
              id="highest-risk-badge"
            >
              <ShieldAlert className="w-4 h-4" />
              Highest: {riskLabel(highest.risk_band)} ({highestAtBand.map((r) => r.rule_name).join(", ")})
            </span>
          ) : (
            <span className="font-bold text-slate-500">No rule could be scored</span>
          )}
          <span className="font-semibold text-slate-500">
            {scored.length} scored · {indeterminate.length} indeterminate · {rules_not_applicable.length} not applicable
          </span>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          {rule_results.map((rule) => (
            <RuleScoreCard key={rule.rule_name} rule={rule} />
          ))}
          {rules_not_applicable.map((name) => (
            <RuleNotApplicableCard key={name} name={name} />
          ))}
        </div>
      </div>

      {/* ── 2. Extracted parameters ──────────────────────────────────── */}
      <div className="glass-panel p-5 space-y-3 bg-white shadow-md" id="extracted-parameters-panel">
        <div className="flex items-center gap-2 pb-2 border-b border-slate-200">
          <HeartPulse className="w-4 h-4 text-rose-600" />
          <h3 className="text-sm font-bold text-slate-900">Values Found in the Report</h3>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs">
          <ParamList title="Vitals" items={vitals} />
          <ParamList title="Labs" items={labs} />
        </div>

        <div className="space-y-2 pt-1">
          {extracted_record.age !== null && (
            <p className="text-xs"><span className="font-bold text-slate-500">Age:</span> <span className="font-bold text-slate-800">{extracted_record.age}</span></p>
          )}
          <TagRow title="Diagnoses" items={extracted_record.diagnoses} />
          <TagRow title="Symptoms" items={extracted_record.symptoms} />
          <TagRow title="Medications" items={extracted_record.medications} />
        </div>
      </div>

      {/* ── 3. AI explanation ────────────────────────────────────────── */}
      <div className="glass-panel p-6 space-y-4 border-l-4 border-indigo-400 bg-white shadow-md" id="llm-reasoning-panel">
        <div className="flex items-start justify-between gap-3 pb-2 border-b border-slate-200">
          <div className="flex items-center gap-2">
            <Bot className="w-4 h-4 text-indigo-600" />
            <div>
              <h3 className="text-sm font-bold text-slate-900">AI Explanation</h3>
              <p className="text-[11px] font-medium text-slate-500">
                Written by the language model from the rule scores and the retrieved guidelines. It explains the scores above and cannot change them.
              </p>
            </div>
          </div>
          <span
            className={clsx(
              "flex-shrink-0 text-[11px] font-extrabold px-2 py-0.5 rounded border capitalize",
              reasoning.confidence === "high"
                ? "bg-emerald-50 text-emerald-700 border-emerald-200"
                : reasoning.confidence === "medium"
                  ? "bg-amber-50 text-amber-700 border-amber-200"
                  : "bg-slate-100 text-slate-700 border-slate-200",
            )}
          >
            {reasoning.confidence} confidence
          </span>
        </div>

        {reasoning.requires_clinician_review && (
          <p className="flex items-center gap-2 text-xs font-bold text-rose-700 bg-rose-50 border border-rose-200 rounded-lg px-3 py-2">
            <ShieldAlert className="w-4 h-4" />
            Needs clinician review before any decision is made.
          </p>
        )}

        <div className="space-y-1.5">
          <h4 className="text-xs font-bold text-slate-700">Clinical narrative</h4>
          <p className="text-sm leading-relaxed font-medium text-slate-800">{reasoning.clinical_narrative}</p>
        </div>

        {reasoning.risk_explanation && (
          <div className="space-y-1.5">
            <h4 className="flex items-center gap-1.5 text-xs font-bold text-slate-700">
              <Info className="w-3.5 h-3.5 text-teal-600" />
              What drives the scores
            </h4>
            <p className="text-xs leading-relaxed font-medium text-slate-700">{reasoning.risk_explanation}</p>
          </div>
        )}

        {reasoning.missing_data_flagged.length > 0 && (
          <div className="space-y-1.5">
            <h4 className="flex items-center gap-1.5 text-xs font-bold text-amber-800">
              <FileQuestion className="w-3.5 h-3.5" />
              Missing data the AI flagged
            </h4>
            <ul className="space-y-1">
              {reasoning.missing_data_flagged.map((item, idx) => (
                <li key={idx} className="text-xs font-medium text-amber-900 flex items-center gap-2">
                  <span className="w-1.5 h-1.5 rounded-full bg-amber-500 flex-shrink-0" />
                  {item}
                </li>
              ))}
            </ul>
          </div>
        )}

        {reasoning.guideline_citations.length > 0 && (
          <div className="space-y-1.5">
            <h4 className="flex items-center gap-1.5 text-xs font-bold text-slate-700">
              <Quote className="w-3.5 h-3.5 text-emerald-600" />
              Guidelines cited
            </h4>
            <ul className="space-y-1">
              {reasoning.guideline_citations.map((c, i) => (
                <li key={i} className="text-xs font-medium text-slate-700 border-l-2 border-emerald-400 pl-2">
                  {c}
                </li>
              ))}
            </ul>
          </div>
        )}
      </div>

      <p className="text-[11px] text-slate-400 text-center">
        Assessment {assessment.assessment_id} · {new Date(assessment.generated_at).toLocaleString()}
      </p>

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

function ParamList({ title, items }: { title: string; items: [string, unknown][] }) {
  return (
    <div className="space-y-1.5">
      <h4 className="font-bold text-slate-700">{title}</h4>
      {items.length === 0 ? (
        <p className="italic text-slate-400">None found</p>
      ) : (
        <dl className="grid grid-cols-2 gap-x-3 gap-y-1">
          {items.map(([k, v]) => (
            <div key={k} className="contents">
              <dt className="font-semibold text-slate-500">{humanize(k)}</dt>
              <dd className="font-bold text-slate-800">{formatValue(v)}</dd>
            </div>
          ))}
        </dl>
      )}
    </div>
  );
}

function TagRow({ title, items }: { title: string; items: string[] }) {
  return (
    <div className="flex flex-wrap items-center gap-1.5 text-xs">
      <span className="font-bold text-slate-500">{title}:</span>
      {items.length === 0 ? (
        <span className="italic text-slate-400">none detected</span>
      ) : (
        items.map((item, idx) => (
          <span key={idx} className="px-2 py-0.5 rounded-md font-semibold bg-slate-100 text-slate-800 border border-slate-200">
            {item}
          </span>
        ))
      )}
    </div>
  );
}
