import { useState, useCallback } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";
import { Loader2 } from "lucide-react";

import { analyzeReport, getKnowledgeBaseStatus } from "./api/client";
import Header from "./components/Header";
import Sidebar from "./components/Sidebar";
import StepIndicator from "./components/StepIndicator";
import UploadZone from "./components/UploadZone";
import ExtractedText from "./components/ExtractedText";
import RetrievedChunks from "./components/RetrievedChunks";
import SeverityDashboard from "./components/SeverityDashboard";
import type { AnalyzeResponse } from "./types";

const STEPS = [
  { label: "Upload", description: "PDF lab report" },
  { label: "Extract", description: "Clinical text" },
  { label: "Retrieve", description: "Medical guidelines" },
  { label: "Assess", description: "Severity result" },
];

export default function App() {
  const [file, setFile] = useState<File | null>(null);
  const [result, setResult] = useState<AnalyzeResponse | null>(null);

  // KB readiness
  const { data: kbStatus } = useQuery({
    queryKey: ["kb-status"],
    queryFn: getKnowledgeBaseStatus,
    refetchInterval: 30_000,
  });

  const kbReady = kbStatus?.ready ?? false;

  // Analysis mutation
  const analyzeMutation = useMutation({
    mutationFn: analyzeReport,
    onSuccess: (data) => {
      setResult(data);
    },
  });

  const handleAnalyze = useCallback(() => {
    if (!file) return;
    setResult(null);
    analyzeMutation.mutate(file);
  }, [file, analyzeMutation]);

  const handleFileSelect = useCallback((f: File | null) => {
    setFile(f);
    if (!f) setResult(null);
  }, []);

  // Derive current step
  const currentStep = result
    ? 3
    : analyzeMutation.isPending
      ? 2
      : file
        ? 1
        : 0;

  return (
    <div className="min-h-screen flex flex-col bg-slate-50 text-slate-900 font-sans">
      {/* Top Navbar Header */}
      <header className="sticky top-0 z-40 bg-white/90 backdrop-blur-xl border-b border-slate-200/90 px-6 py-3.5 shadow-sm">
        <div className="max-w-[1650px] mx-auto">
          <Header />
        </div>
      </header>

      {/* Main Layout Container */}
      <div className="flex-1 flex flex-col xl:flex-row gap-6 p-4 pt-6 max-w-[1650px] mx-auto w-full">
        {/* Left Sidebar */}
        <div className="xl:w-72 flex-shrink-0">
          <div className="xl:sticky xl:top-20">
            <Sidebar />
          </div>
        </div>

        {/* Main Content Workspace */}
        <main className="flex-1 min-w-0 space-y-6" id="main-content">
          {/* Step indicator */}
          <div className="glass-panel px-6 py-3.5 bg-white shadow-sm border border-slate-200">
            <StepIndicator steps={STEPS} currentStep={currentStep} />
          </div>

          {/* Upload zone */}
          <UploadZone
            file={file}
            onFileSelect={handleFileSelect}
            onAnalyze={handleAnalyze}
            isAnalyzing={analyzeMutation.isPending}
            kbReady={kbReady}
          />

          {/* Loading state */}
          {analyzeMutation.isPending && (
            <div className="glass-panel p-10 flex flex-col items-center justify-center gap-4 animate-fade-in-up bg-white shadow-md">
              <div className="relative">
                <div className="w-16 h-16 rounded-2xl bg-teal-50 border border-teal-200 flex items-center justify-center shadow-sm">
                  <Loader2 className="w-8 h-8 text-teal-600 animate-spin" />
                </div>
              </div>
              <div className="text-center space-y-1">
                <p className="text-base font-bold text-slate-900">
                  Analyzing Clinical Report
                </p>
                <p className="text-xs font-medium text-slate-500">
                  Extracting parameters → Retrieving RAG guidelines → Synthesizing severity assessment…
                </p>
              </div>
              {/* Shimmer placeholders */}
              <div className="w-full space-y-3 mt-2 max-w-md">
                <div className="shimmer-loading h-4 w-3/4 mx-auto" />
                <div className="shimmer-loading h-4 w-1/2 mx-auto" />
                <div className="shimmer-loading h-4 w-2/3 mx-auto" />
              </div>
            </div>
          )}

          {/* Error state */}
          {analyzeMutation.isError && (
            <div
              className="glass-panel p-5 border-red-200 animate-fade-in-up bg-red-50 text-red-900 shadow-sm"
              role="alert"
              id="analysis-error"
            >
              <p className="text-sm font-bold text-red-700">Analysis Failed</p>
              <p className="text-xs mt-1 text-red-600 font-medium">
                {analyzeMutation.error instanceof Error
                  ? analyzeMutation.error.message
                  : "An unexpected error occurred. Check the backend logs."}
              </p>
            </div>
          )}

          {/* Results: Split View with Assessment Dashboard on Left, Extracted Text & Guidelines Side Panel on Right */}
          {result && (
            <div className="grid grid-cols-1 2xl:grid-cols-12 gap-6 items-start">
              {/* Left Column: Severity Assessment Dashboard */}
              <div className="2xl:col-span-7 space-y-6 min-w-0">
                <SeverityDashboard
                  result={result.severity_result}
                  chunks={result.retrieved_chunks}
                  extractedText={result.extracted_text}
                  rawResponse={result.raw_model_response}
                />
              </div>

              {/* Right Side Panel: Extracted Clinical Text & Retrieved Guidelines */}
              <div className="2xl:col-span-5 space-y-6 2xl:sticky 2xl:top-20 max-h-[calc(100vh-6.5rem)] overflow-y-auto pr-1">
                <ExtractedText text={result.extracted_text} />
                <RetrievedChunks chunks={result.retrieved_chunks} />
              </div>
            </div>
          )}
        </main>
      </div>

      {/* Footer */}
      <footer className="text-center py-6 text-xs font-semibold text-slate-500 border-t border-slate-200 bg-white mt-10">
        MedSeverity AI • RAG-Powered Clinical Decision Support System
      </footer>
    </div>
  );
}
