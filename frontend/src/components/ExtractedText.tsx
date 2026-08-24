import { useState } from "react";
import { FileText, ChevronDown, ChevronUp } from "lucide-react";
import clsx from "clsx";

interface ExtractedTextProps {
  text: string;
}

export default function ExtractedText({ text }: ExtractedTextProps) {
  const [expanded, setExpanded] = useState(false);

  const wordCount = text.split(/\s+/).filter(Boolean).length;
  const charCount = text.length;
  const preview = expanded ? text : text.slice(0, 500);

  return (
    <div className="glass-panel p-5 space-y-4 animate-fade-in-up" id="extracted-text-panel">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <FileText className="w-4 h-4 text-teal-400" />
          <h2 className="text-sm font-semibold text-slate-100">
            Extracted Clinical Text
          </h2>
        </div>
        <div className="flex items-center gap-2 text-[11px] font-medium text-slate-400">
          <span>{wordCount.toLocaleString()} words</span>
          <span>•</span>
          <span>{charCount.toLocaleString()} chars</span>
        </div>
      </div>

      {/* Text content */}
      <div className="glass-panel-sm p-4 relative rounded-xl bg-slate-900/60 border border-slate-800">
        <pre className="text-xs leading-relaxed font-mono whitespace-pre-wrap break-words text-slate-300">
          {preview}
          {!expanded && text.length > 500 && "…"}
        </pre>

        {!expanded && text.length > 500 && (
          <div
            className="absolute bottom-0 left-0 right-0 h-16 pointer-events-none rounded-b-xl"
            style={{
              background: "linear-gradient(transparent, rgba(15, 23, 42, 0.95))",
            }}
          />
        )}
      </div>

      {/* Expand toggle */}
      {text.length > 500 && (
        <button
          onClick={() => setExpanded(!expanded)}
          className={clsx(
            "flex items-center gap-1 text-xs font-semibold transition-colors",
            "text-teal-400 hover:text-teal-300",
          )}
          id="toggle-extracted-text"
        >
          {expanded ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
          {expanded ? "Show less" : "Show full text"}
        </button>
      )}
    </div>
  );
}
