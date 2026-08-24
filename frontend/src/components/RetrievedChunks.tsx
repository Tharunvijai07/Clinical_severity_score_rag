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
    <div className="glass-panel p-5 space-y-4 animate-fade-in-up" id="retrieved-chunks-panel">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <BookOpen className="w-4 h-4 text-teal-400" />
          <h2 className="text-sm font-semibold text-slate-100">
            Retrieved Medical Guidelines
          </h2>
        </div>
        <span className="text-[11px] font-semibold px-2.5 py-0.5 rounded-full bg-teal-500/15 text-teal-400 border border-teal-500/25">
          {chunks.length} chunks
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
              className="glass-panel-sm p-4 space-y-2.5 rounded-xl bg-slate-900/60 border border-slate-800 hover:border-teal-500/30 transition-all"
            >
              {/* Source & similarity */}
              <div className="flex items-center justify-between gap-3">
                <span className="text-[11px] font-semibold uppercase tracking-wider text-slate-400 truncate">
                  {chunk.source.replace(/\.[^.]+$/, "").replace(/[_-]/g, " ")}
                </span>
                <span
                  className={clsx(
                    "text-[11px] font-bold tabular-nums flex-shrink-0",
                    similarity >= 75
                      ? "text-emerald-400"
                      : similarity >= 50
                        ? "text-amber-400"
                        : "text-amber-500",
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
              <p className="text-xs leading-relaxed text-slate-300 font-mono">
                {displayText}
                {!isExpanded && chunk.text.length > 180 && "…"}
              </p>

              {/* Expand toggle */}
              {chunk.text.length > 180 && (
                <button
                  onClick={() => setExpandedIndex(isExpanded ? null : index)}
                  className="flex items-center gap-1 text-[11px] font-semibold text-teal-400 hover:text-teal-300 transition-colors"
                >
                  {isExpanded ? <ChevronUp className="w-3 h-3" /> : <ChevronDown className="w-3 h-3" />}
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
