import { useState } from "react";
import { BookOpen, ChevronDown, ChevronUp } from "lucide-react";
import clsx from "clsx";

import type { RetrievedChunk } from "../types";
import { formatPercent } from "../utils/format";

interface RetrievedChunksProps {
  chunks: RetrievedChunk[];
}

export default function RetrievedChunks({ chunks }: RetrievedChunksProps) {
  const [expandedIndex, setExpandedIndex] = useState<number | null>(null);

  if (chunks.length === 0) return null;

  return (
    <div className="glass-panel p-5 space-y-4 animate-fade-in-up bg-white shadow-md" id="retrieved-chunks-panel">
      {/* Header */}
      <div className="flex items-center justify-between pb-2 border-b border-slate-200">
        <div className="flex items-center gap-2">
          <BookOpen className="w-4 h-4 text-teal-600" />
          <div>
            <h2 className="text-sm font-bold text-slate-900">
              Retrieved Medical Guidelines
            </h2>
            <p className="text-[11px] font-medium text-slate-500">
              Given to the AI as context for its explanation
            </p>
          </div>
        </div>
        <span className="text-[11px] font-bold px-2.5 py-1 rounded-full bg-teal-50 text-teal-700 border border-teal-200">
          {chunks.length} chunks matched
        </span>
      </div>

      {/* Chunk cards */}
      <div className="space-y-3">
        {chunks.map((chunk, index) => {
          const isExpanded = expandedIndex === index;
          const similarity = Math.round(chunk.similarity * 100);
          const displayText = isExpanded ? chunk.text : chunk.text.slice(0, 180);

          return (
            <div
              key={index}
              className="glass-panel-sm p-4 space-y-2.5 rounded-xl bg-slate-50 border border-slate-200 hover:border-teal-300 hover:shadow-sm transition-all"
            >
              {/* Source & similarity */}
              <div className="flex items-center justify-between gap-3">
                <span className="text-[11px] font-bold uppercase tracking-wider text-slate-600 truncate">
                  {chunk.source.replace(/\.[^.]+$/, "").replace(/[_-]/g, " ")}
                </span>
                <span
                  className={clsx(
                    "text-[11px] font-extrabold tabular-nums flex-shrink-0 px-2 py-0.5 rounded border",
                    similarity >= 75
                      ? "bg-emerald-50 text-emerald-700 border-emerald-200"
                      : similarity >= 50
                        ? "bg-amber-50 text-amber-700 border-amber-200"
                        : "bg-slate-100 text-slate-700 border-slate-200",
                  )}
                >
                  {formatPercent(chunk.similarity)} match
                </span>
              </div>

              {/* Similarity bar */}
              <div className="sim-bar">
                <div className="sim-bar-fill" style={{ width: `${similarity}%` }} />
              </div>

              {/* Text snippet */}
              <p className="text-xs leading-relaxed text-slate-800 font-mono">
                {displayText}
                {!isExpanded && chunk.text.length > 180 && "…"}
              </p>

              {/* Expand toggle */}
              {chunk.text.length > 180 && (
                <button
                  onClick={() => setExpandedIndex(isExpanded ? null : index)}
                  className="flex items-center gap-1 text-[11px] font-bold text-teal-700 hover:text-teal-800 transition-colors"
                >
                  {isExpanded ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
                  {isExpanded ? "Collapse" : "Read more"}
                </button>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
