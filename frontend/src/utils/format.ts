import type { RiskBand } from "../types";

export function formatPercent(value: number): string {
  const normalized = value > 1 ? value / 100 : value;
  return `${Math.round(Math.max(0, Math.min(1, normalized)) * 100)}%`;
}

/** Ordering used to pick the highest risk band across rules. */
const RISK_ORDER: Record<string, number> = { low: 1, medium: 2, high: 3 };

export function riskRank(band: string): number {
  return RISK_ORDER[band.toLowerCase()] ?? 0;
}

export function riskColor(band: RiskBand | string): string {
  return (
    {
      low: "#4f8f6a",
      medium: "#b89b46",
      high: "#c97942",
      indeterminate: "#64748b",
    }[band.toLowerCase()] ?? "#64748b"
  );
}

export function riskLabel(band: RiskBand | string): string {
  const b = band.toLowerCase();
  if (b === "indeterminate") return "Indeterminate";
  return `${b.charAt(0).toUpperCase()}${b.slice(1)} risk`;
}

const LABELS: Record<string, string> = {
  spo2: "SpO2",
  bun: "BUN",
  inr: "INR",
  wbc: "WBC",
  ph: "pH",
  systolic_bp: "Systolic BP",
  diastolic_bp: "Diastolic BP",
  on_supplemental_oxygen: "On supplemental O2",
};

/** "respiratory_rate" -> "Respiratory rate" */
export function humanize(key: string): string {
  if (LABELS[key]) return LABELS[key];
  const s = key.replace(/_/g, " ");
  return s.charAt(0).toUpperCase() + s.slice(1);
}

export function formatValue(value: unknown): string {
  if (value === null || value === undefined) return "not found";
  if (typeof value === "boolean") return value ? "yes" : "no";
  return String(value);
}

export function truncateText(text: string, limit = 360): string {
  if (text.length <= limit) {
    return text;
  }
  return `${text.slice(0, limit).trim()}...`;
}
