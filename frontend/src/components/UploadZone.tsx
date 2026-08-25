import { useCallback } from "react";
import { useDropzone } from "react-dropzone";
import { Upload, FileText, X, Loader2, Search } from "lucide-react";
import clsx from "clsx";

interface UploadZoneProps {
  file: File | null;
  onFileSelect: (file: File | null) => void;
  onAnalyze: () => void;
  isAnalyzing: boolean;
  kbReady: boolean;
}

export default function UploadZone({ file, onFileSelect, onAnalyze, isAnalyzing, kbReady }: UploadZoneProps) {
  const onDrop = useCallback(
    (accepted: File[]) => {
      if (accepted.length > 0) {
        onFileSelect(accepted[0]);
      }
    },
    [onFileSelect],
  );

  const { getRootProps, getInputProps, isDragActive, isDragReject } = useDropzone({
    onDrop,
    accept: { "application/pdf": [".pdf"] },
    maxFiles: 1,
    disabled: isAnalyzing,
  });

  const formatSize = (bytes: number) => {
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  };

  return (
    <div className="glass-panel p-6 space-y-5 animate-fade-in-up" id="upload-zone-panel">
      <div className="flex items-center gap-2.5 pb-2 border-b border-slate-200/80">
        <div className="p-2 rounded-xl bg-teal-50 border border-teal-200 text-teal-600">
          <Upload className="w-4 h-4" />
        </div>
        <div>
          <h2 className="text-sm font-bold text-slate-900">
            Upload Patient Lab Report
          </h2>
          <p className="text-[11px] text-slate-500 font-medium">Select or drag PDF report file</p>
        </div>
      </div>

      {/* Drop zone */}
      {!file ? (
        <div
          {...getRootProps()}
          className={clsx(
            "drop-zone flex flex-col items-center justify-center gap-3 p-10 text-center",
            isDragActive && !isDragReject && "active",
            isDragReject && "reject",
          )}
          id="drop-area"
        >
          <input {...getInputProps()} id="file-input" />
          <div className="w-16 h-16 rounded-2xl bg-teal-50 border border-teal-200 flex items-center justify-center shadow-sm">
            <FileText className={clsx("w-8 h-8 text-teal-600 transition-transform", isDragActive && "scale-110")} />
          </div>
          <div>
            <p className="text-sm font-bold text-slate-900">
              {isDragActive
                ? isDragReject
                  ? "Only PDF files are accepted"
                  : "Drop your PDF here"
                : "Drag & drop a PDF lab report"}
            </p>
            <p className="text-xs mt-1 font-medium text-slate-500">
              or click to browse • PDF files up to 25MB
            </p>
          </div>
        </div>
      ) : (
        /* File preview */
        <div className="glass-panel-sm p-4 flex items-center justify-between animate-slide-in bg-white border border-teal-200/80 shadow-sm" id="file-preview">
          <div className="flex items-center gap-3 min-w-0">
            <div className="w-11 h-11 rounded-xl bg-teal-50 border border-teal-200 flex items-center justify-center flex-shrink-0 text-teal-600 shadow-xs">
              <FileText className="w-6 h-6" />
            </div>
            <div className="min-w-0">
              <p className="text-sm font-bold text-slate-900 truncate">
                {file.name}
              </p>
              <p className="text-xs font-medium text-slate-500">
                {formatSize(file.size)} • PDF Clinical Document
              </p>
            </div>
          </div>
          {!isAnalyzing && (
            <button
              onClick={() => onFileSelect(null)}
              className="p-2 rounded-xl text-slate-400 hover:text-slate-700 hover:bg-slate-100 transition-colors"
              aria-label="Remove file"
              id="remove-file-button"
            >
              <X className="w-4 h-4" />
            </button>
          )}
        </div>
      )}

      {/* Analyze button */}
      <button
        onClick={onAnalyze}
        disabled={!file || isAnalyzing || !kbReady}
        className={clsx(
          "w-full flex items-center justify-center gap-2.5 px-5 py-3.5 rounded-xl text-sm font-bold transition-all duration-200 shadow-md",
          !file || !kbReady
            ? "opacity-40 cursor-not-allowed bg-slate-200 text-slate-400 shadow-none"
            : isAnalyzing
              ? "opacity-80 cursor-wait bg-gradient-to-r from-teal-600 to-emerald-600 text-white"
              : "bg-gradient-to-r from-teal-600 to-emerald-600 text-white hover:from-teal-700 hover:to-emerald-700 hover:shadow-lg hover:shadow-teal-600/25 active:scale-[0.98]",
        )}
        id="analyze-button"
      >
        {isAnalyzing ? (
          <>
            <Loader2 className="w-4 h-4 animate-spin" />
            Analyzing Report Parameters…
          </>
        ) : (
          <>
            <Search className="w-4 h-4" />
            Analyze Report Severity
          </>
        )}
      </button>

      {!kbReady && file && (
        <p className="text-xs text-amber-700 font-medium text-center bg-amber-50 py-1.5 px-3 rounded-lg border border-amber-200">
          Build the Knowledge Base first to enable clinical analysis.
        </p>
      )}
    </div>
  );
}
