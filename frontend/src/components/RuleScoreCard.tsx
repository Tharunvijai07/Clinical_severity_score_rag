import { useState } from "react";
import { AlertTriangle, ChevronDown, ChevronUp, MinusCircle } from "lucide-react";

import type { RuleResult } from "../types";
import { formatValue, humanize, riskColor, riskLabel } from "../utils/format";

/** One rule's deterministic score: value, risk band, missing inputs and the inputs it used. */
export function RuleScoreCard({ rule }: { rule: RuleResult }) {
  const [showInputs, setShowInputs] = useState(false);
  const indeterminate = rule.risk_band === "indeterminate" || rule.score === null;
  const color = riskColor(rule.risk_band);

  return (
    <div
      className="glass-panel-sm p-4 flex flex-col gap-2.5 border bg-white shadow-xs rounded-xl"
      style={{ borderColor: `${color}55` }}
      data-testid={`rule-card-${rule.rule_name}`}
    >
      <div className="flex items-center justify-between gap-2">
        <span className="text-sm font-extrabold text-slate-900">{rule.rule_name}</span>
        <span className="text-[10px] font-semibold text-slate-400">v{rule.version}</span>
      </div>

      <div className="flex items-baseline gap-1.5">
        {indeterminate ? (
          <span className="text-xl font-extrabold text-slate-500">Not scored</span>
        ) : (
          <>
            <span className="text-3xl font-extrabold tabular-nums" style={{ color }}>
              {rule.score}
            </span>
            {rule.max_score !== null && (
              <span className="text-sm font-bold text-slate-400">/ {rule.max_score}</span>
            )}
          </>
        )}
      </div>

      <span
        className="self-start inline-flex items-center gap-1 px-2.5 py-1 rounded-lg text-[11px] font-extrabold border"
        style={{ background: `${color}15`, borderColor: `${color}40`, color }}
      >
        {indeterminate && <AlertTriangle className="w-3 h-3" />}
        {riskLabel(rule.risk_band)}
      </span>

      {indeterminate && (
        <p className="text-[11px] font-medium text-slate-600 leading-snug">
          Too many inputs were missing to give a reliable score.
        </p>
      )}

      {rule.missing_inputs.length > 0 && (
        <div className="space-y-1">
          <p className="text-[11px] font-bold text-amber-800">Missing inputs</p>
          <div className="flex flex-wrap gap-1.5">
            {rule.missing_inputs.map((m) => (
              <span
                key={m}
                className="px-2 py-0.5 rounded-md text-[11px] font-semibold bg-amber-50 text-amber-900 border border-amber-200"
              >
                {humanize(m)}
              </span>
            ))}
          </div>
        </div>
      )}

      <button
        onClick={() => setShowInputs(!showInputs)}
        className="self-start flex items-center gap-1 text-[11px] font-bold text-teal-700 hover:text-teal-800"
      >
        {showInputs ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
        {showInputs ? "Hide inputs used" : "Show inputs used"}
      </button>

      {showInputs && (
        <dl className="grid grid-cols-2 gap-x-3 gap-y-1 text-[11px]">
          {Object.entries(rule.inputs_used).map(([k, v]) => (
            <div key={k} className="contents">
              <dt className="font-semibold text-slate-500">{humanize(k)}</dt>
              <dd className={v === null ? "italic text-slate-400" : "font-bold text-slate-800"}>
                {formatValue(v)}
              </dd>
            </div>
          ))}
        </dl>
      )}
    </div>
  );
}

/** Placeholder for a registered rule that did not run on this report. */
export function RuleNotApplicableCard({ name }: { name: string }) {
  return (
    <div
      className="glass-panel-sm p-4 flex flex-col gap-2 border border-dashed border-slate-300 bg-slate-50 rounded-xl"
      data-testid={`rule-card-${name}`}
    >
      <span className="text-sm font-extrabold text-slate-500">{name}</span>
      <span className="inline-flex items-center gap-1 text-[11px] font-bold text-slate-500">
        <MinusCircle className="w-3.5 h-3.5" />
        Not applicable
      </span>
      <p className="text-[11px] font-medium text-slate-500 leading-snug">
        The report had none of the findings this rule needs, so it was not run.
      </p>
    </div>
  );
}
