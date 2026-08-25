import { useQuery } from "@tanstack/react-query";
import { Activity, ShieldCheck } from "lucide-react";

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "";

export default function Header() {
  const { data: health } = useQuery({
    queryKey: ["health"],
    queryFn: async () => {
      const res = await fetch(`${API_BASE}/api/health`);
      if (!res.ok) throw new Error("offline");
      return (await res.json()) as { status: string };
    },
    refetchInterval: 15_000,
    retry: false,
  });

  const online = health?.status === "ok";

  return (
    <div className="flex items-center justify-between py-1" id="app-header">
      {/* Brand */}
      <div className="flex items-center gap-3">
        <div className="relative flex items-center justify-center w-11 h-11 rounded-2xl bg-gradient-to-br from-teal-500 to-emerald-600 text-white shadow-lg shadow-teal-500/25">
          <Activity className="w-6 h-6 animate-heartbeat" />
        </div>
        <div>
          <h1 className="text-xl font-extrabold tracking-tight bg-gradient-to-r from-teal-700 via-cyan-700 to-indigo-700 bg-clip-text text-transparent">
            MedSeverity AI
          </h1>
          <p className="text-[11px] font-semibold tracking-wider uppercase text-slate-500 flex items-center gap-1 mt-0.5">
            <ShieldCheck className="w-3.5 h-3.5 text-teal-600" />
            Clinical Severity Decision Support
          </p>
        </div>
      </div>

      {/* Connection status badge */}
      <div className="flex items-center gap-2 text-xs font-semibold px-3.5 py-1.5 rounded-full bg-white border border-slate-200 shadow-sm text-slate-700">
        <span className={`status-dot ${online ? "online" : "offline"}`} />
        <span>{online ? "API Connected" : "API Offline"}</span>
      </div>
    </div>
  );
}
