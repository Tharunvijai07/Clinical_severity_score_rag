import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Database, Hammer, RefreshCw, CheckCircle2, AlertCircle, Loader2 } from "lucide-react";
import { useState, useEffect } from "react";
import clsx from "clsx";

import { getBuildStatus, buildKnowledgeBase, getKnowledgeBaseStatus } from "../api/client";
import type { BuildStatus } from "../types";

export default function Sidebar() {
  const queryClient = useQueryClient();
  const [forceRebuild, setForceRebuild] = useState(false);

  // KB status query
  const { data: kbStatus } = useQuery({
    queryKey: ["kb-status"],
    queryFn: getKnowledgeBaseStatus,
    refetchInterval: 30_000,
  });

  // Build status polling (enabled when building)
  const { data: buildStatus } = useQuery<BuildStatus>({
    queryKey: ["build-status"],
    queryFn: getBuildStatus,
    refetchInterval: (query) => {
      const data = query.state.data;
      return data?.running ? 2000 : false;
    },
  });

  const isBuilding = buildStatus?.running ?? false;

  // When build finishes, refetch KB status
  useEffect(() => {
    if (buildStatus && !buildStatus.running && buildStatus.progress === 100) {
      queryClient.invalidateQueries({ queryKey: ["kb-status"] });
    }
  }, [buildStatus, queryClient]);

  // Build mutation
  const buildMutation = useMutation({
    mutationFn: (force: boolean) => buildKnowledgeBase(force),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["build-status"] });
    },
  });

  const handleBuild = () => {
    if (isBuilding) return;
    buildMutation.mutate(forceRebuild);
  };

  const ready = kbStatus?.ready ?? false;
  const chunkCount = kbStatus?.chunk_count ?? buildStatus?.chunk_count ?? 0;

  return (
    <aside className="glass-panel p-6 space-y-6" id="sidebar">
      {/* Title */}
      <div className="flex items-center gap-2.5 pb-2 border-b border-slate-200/80">
        <div className="p-2 rounded-xl bg-teal-50 border border-teal-200 text-teal-600">
          <Database className="w-4 h-4" />
        </div>
        <div>
          <h2 className="text-sm font-bold text-slate-900">
            Knowledge Base
          </h2>
          <p className="text-[11px] text-slate-500 font-medium">Vector Store Guidelines</p>
        </div>
      </div>

      {/* Status badge */}
      <div className="glass-panel-sm p-4 space-y-3 bg-slate-50/80 border border-slate-200/80">
        <div className="flex items-center justify-between">
          <span className="text-xs font-semibold text-slate-600">Status</span>
          <div className={clsx(
            "flex items-center gap-1.5 px-2.5 py-1 rounded-full text-[11px] font-bold shadow-xs",
            ready
              ? "bg-emerald-50 text-emerald-700 border border-emerald-200"
              : "bg-amber-50 text-amber-700 border border-amber-200",
          )}>
            {ready ? <CheckCircle2 className="w-3.5 h-3.5" /> : <AlertCircle className="w-3.5 h-3.5" />}
            {ready ? "Ready" : "Not Built"}
          </div>
        </div>

        <div className="flex items-center justify-between pt-1">
          <span className="text-xs text-slate-500 font-medium">Indexed Chunks</span>
          <span className="text-xs font-bold tabular-nums text-slate-900 bg-white px-2 py-0.5 rounded border border-slate-200">
            {chunkCount.toLocaleString()}
          </span>
        </div>

        {kbStatus?.collection_name && (
          <div className="flex items-center justify-between">
            <span className="text-xs text-slate-500 font-medium">Collection</span>
            <span className="text-[11px] font-mono font-medium text-slate-700">
              {kbStatus.collection_name}
            </span>
          </div>
        )}
      </div>

      {/* Build progress */}
      {isBuilding && buildStatus && (
        <div className="space-y-2 animate-fade-in-up bg-teal-50/60 p-3 rounded-xl border border-teal-200">
          <div className="flex items-center justify-between text-xs font-bold text-teal-700">
            <span className="flex items-center gap-1.5">
              <Loader2 className="w-3.5 h-3.5 animate-spin" />
              Building Store…
            </span>
            <span>{buildStatus.progress}%</span>
          </div>
          <div className="w-full h-2 rounded-full bg-teal-100 overflow-hidden">
            <div
              className="progress-fill h-full bg-gradient-to-r from-teal-500 to-emerald-500"
              style={{ width: `${buildStatus.progress}%` }}
            />
          </div>
          <p className="text-[11px] text-teal-800 font-medium">
            {buildStatus.message}
          </p>
        </div>
      )}

      {/* Build error */}
      {buildStatus?.error && (
        <div className="glass-panel-sm p-3.5 border-red-200 bg-red-50 text-xs text-red-700 animate-fade-in-up">
          <p className="font-bold">Build Failed</p>
          <p className="mt-1 opacity-90">{buildStatus.error}</p>
        </div>
      )}

      {/* Force rebuild toggle */}
      <label className="flex items-center gap-2.5 cursor-pointer group" id="force-rebuild-toggle">
        <input
          type="checkbox"
          checked={forceRebuild}
          onChange={(e) => setForceRebuild(e.target.checked)}
          className="sr-only peer"
        />
        <div className={clsx(
          "relative w-9 h-5 rounded-full transition-colors border border-slate-300",
          forceRebuild ? "bg-teal-600 border-teal-600" : "bg-slate-200",
        )}>
          <div className={clsx(
            "absolute top-[2px] w-4 h-4 rounded-full transition-all duration-200 bg-white shadow-sm",
            forceRebuild ? "left-[18px]" : "left-[2px]",
          )} />
        </div>
        <span className="text-xs font-medium text-slate-700 group-hover:text-slate-900">
          Force Rebuild Store
        </span>
      </label>

      {/* Build button */}
      <button
        onClick={handleBuild}
        disabled={isBuilding}
        className={clsx(
          "w-full flex items-center justify-center gap-2 px-4 py-3 rounded-xl text-sm font-bold transition-all duration-200 shadow-md",
          isBuilding
            ? "opacity-50 cursor-not-allowed bg-slate-200 text-slate-400 shadow-none"
            : "bg-gradient-to-r from-teal-600 to-emerald-600 text-white hover:from-teal-700 hover:to-emerald-700 hover:shadow-lg hover:shadow-teal-600/25 active:scale-[0.98]",
        )}
        id="build-kb-button"
      >
        {isBuilding ? (
          <Loader2 className="w-4 h-4 animate-spin" />
        ) : forceRebuild ? (
          <RefreshCw className="w-4 h-4" />
        ) : (
          <Hammer className="w-4 h-4" />
        )}
        {isBuilding ? "Building…" : forceRebuild ? "Rebuild Knowledge Base" : "Build Knowledge Base"}
      </button>
    </aside>
  );
}
