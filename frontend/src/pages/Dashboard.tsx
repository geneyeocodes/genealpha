import { useState, useEffect } from "react";
import type { Bot, DashboardSummary, PageTab } from "../types";
import { apiGet, apiPost, apiDelete } from "../api/client";
import MetricCard from "../components/MetricCard";
import BotTable from "../components/BotTable";

interface DashboardProps {
  onNavigate: (tab: PageTab, botId?: string) => void;
}

function formatPnl(value: number): string {
  const sign = value >= 0 ? "+" : "";
  return `${sign}$${value.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
}

export default function Dashboard({ onNavigate }: DashboardProps) {
  const [bots, setBots] = useState<Bot[]>([]);
  const [summary, setSummary] = useState<DashboardSummary | null>(null);

  const fetchData = () => {
    apiGet<Bot[]>("/bots")
      .then(setBots)
      .catch(() => {});
    apiGet<DashboardSummary>("/dashboard/summary")
      .then(setSummary)
      .catch(() => {});
  };

  useEffect(() => {
    fetchData();
  }, []);

  const running = bots.filter((b) => b.status === "running").length;

  const handleStop = async (id: string) => {
    try {
      await apiPost(`/bots/${id}/stop`);
      fetchData();
    } catch (e) {
      console.error("Stop failed:", e);
    }
  };

  const handleRemove = async (id: string) => {
    try {
      await apiDelete(`/bots/${id}`);
      fetchData();
    } catch (e) {
      console.error("Remove failed:", e);
    }
  };

  const handleView = (id: string) => onNavigate("deploy", id);
  const handleDeploy = (id: string) => onNavigate("deploy", id);

  const pnlValue = summary ? formatPnl(summary.total_pnl_today) : "—";
  const pnlSub = summary ? `↑ ${summary.profitable_bots_today} bot${summary.profitable_bots_today !== 1 ? "s" : ""} profitable` : "Loading...";

  const positionsValue = summary ? String(summary.open_positions) : "—";
  const positionsSub = summary ? `Across ${summary.open_positions_symbols} symbol${summary.open_positions_symbols !== 1 ? "s" : ""}` : "Loading...";

  const drawdownValue = summary ? `${summary.max_drawdown.toFixed(1)}%` : "—";
  const drawdownSub = summary ? `Max allowed: ${summary.max_allowed_drawdown.toFixed(0)}%` : "Loading...";

  return (
    <div>
      <div className="flex items-center justify-between mb-4">
        <div>
          <h1 className="text-sm font-semibold text-text">Dashboard</h1>
          <p className="text-[10px] text-muted mt-0.5">Overview of your trading bots and portfolio</p>
        </div>
        <div className="flex gap-1">
          <button onClick={() => onNavigate("strategies")} className="text-[10px] font-medium px-2.5 py-1.5 rounded-lg border border-accent bg-[#22d3a518] text-accent hover:bg-accent-dim transition-all">
            + Create Bot
          </button>
          <button onClick={fetchData} className="text-[10px] font-medium px-2.5 py-1.5 rounded-lg border border-[#3a4570] bg-dark-700 text-text-dim hover:text-text transition-all">
            ⟳ Refresh
          </button>
        </div>
      </div>

      <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5 mb-4">
        <MetricCard label="Total P&L Today" value={pnlValue} sub={pnlSub} color="green" sparklineData={summary?.pnl_sparkline} />
        <MetricCard label="Active Bots" value={`${running}`} sub={`${bots.length} total configured`} color="blue" />
        <MetricCard label="Open Positions" value={positionsValue} sub={positionsSub} color="amber" />
        <MetricCard label="Drawdown" value={drawdownValue} sub={drawdownSub} color="red" sparklineData={summary?.drawdown_sparkline} />
      </div>

      <div className="flex items-center gap-2 mb-2">
        <span className="text-[11px] font-semibold text-muted tracking-wider uppercase">Running Bots</span>
        <span className="text-[10px] text-dark-600 font-['JetBrains_Mono']">{bots.length} total</span>
      </div>

      <div className="bg-dark-800 border border-dark-600 rounded-xl overflow-hidden">
        <BotTable bots={bots} onStop={handleStop} onView={handleView} onDeploy={handleDeploy} onRemove={handleRemove} />
      </div>
    </div>
  );
}
