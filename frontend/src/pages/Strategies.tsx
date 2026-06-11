import { useState, useEffect } from "react";
import type { StrategyScript, BacktestResult, PageTab } from "../types";
import { apiPost, apiGet } from "../api/client";

interface StrategiesProps {
  onOptimize: (scriptName: string, params: Record<string, number>) => void;
  onNavigate?: (tab: PageTab, botId?: string) => void;
}

// Static descriptions for the 3 pre-coded strategies
const STATIC_STRATEGY_INFO: Record<
  string,
  {
    category: string;
    tags: string[];
    entry_logic: string;
    exit_logic: string;
    market_conditions: string;
    long_description: string;
  }
> = {
  "SMA Crossover": {
    category: "Trend Following",
    tags: ["SMA", "RSI", "Trend", "Momentum"],
    entry_logic: "Fast SMA crosses above Slow SMA AND RSI is above entry threshold (default 50)",
    exit_logic: "Fast SMA crosses below Slow SMA OR RSI falls below exit threshold (default 40)",
    market_conditions: "Works best in trending markets with clear directional moves. Struggles in sideways / choppy markets.",
    long_description:
      "A classic trend-following strategy that enters long positions when a short-term moving average crosses above a long-term moving average, confirmed by RSI momentum. The RSI filter helps avoid entering during weak or overextended moves. Exits are triggered on crossover reversals or when momentum fades.",
  },
  "RSI Reversal": {
    category: "Mean Reversion",
    tags: ["RSI", "Oversold", "Reversal", "Contrarian"],
    entry_logic: "RSI was below oversold threshold and now crosses back above it (mean reversion bounce)",
    exit_logic: "RSI crosses above overbought threshold OR RSI crosses above neutral level (50)",
    market_conditions: "Works best in range-bound / mean-reverting markets. Poor performance during strong trends.",
    long_description:
      "A contrarian mean-reversion strategy that buys oversold bounces when RSI recovers from extreme lows. The strategy expects prices to revert to the mean after temporary overreactions. Exits are taken when RSI reaches overbought territory or returns to neutral, capturing the reversion move.",
  },
  "Market-Neutral Statistical Arbitrage": {
    category: "Statistical Arbitrage",
    tags: ["Z-Score", "Mean Reversion", "Market Neutral", "Volatility"],
    entry_logic: "Price deviates significantly from its rolling mean — z-score exceeds entry threshold (default 2.0)",
    exit_logic: "Price reverts toward the mean — z-score falls below exit threshold (default 0.5)",
    market_conditions: "Works best in liquid, mean-reverting instruments. Suitable for pairs trading and market-neutral strategies.",
    long_description:
      "A pure mean-reversion strategy that exploits temporary price deviations from a rolling mean. Uses z-score normalization to identify statistically significant overreactions. Market-neutral by construction — profits from volatility without directional bias. Best suited for highly liquid instruments.",
  },
};

export default function Strategies({ onOptimize, onNavigate }: StrategiesProps) {
  const [availableScripts, setAvailableScripts] = useState<StrategyScript[]>([]);
  const [selectedScript, setSelectedScript] = useState<string>("SMA Crossover");
  const [scriptSpec, setScriptSpec] = useState<StrategyScript | null>(null);
  const [paramValues, setParamValues] = useState<Record<string, number>>({});
  const [backtesting, setBacktesting] = useState(false);
  const [backtestResult, setBacktestResult] = useState<BacktestResult | null>(null);
  const [backtestError, setBacktestError] = useState<string | null>(null);
  const [deploying, setDeploying] = useState(false);
  const [deployError, setDeployError] = useState<string | null>(null);
  const [showDetails, setShowDetails] = useState(false);

  const apiBase = import.meta.env.VITE_API_BASE || "http://localhost:8000/api/v1";

  useEffect(() => {
    apiGet<{ scripts: StrategyScript[] }>("/strategies/scripts")
      .then((data) => {
        setAvailableScripts(data.scripts);
        if (data.scripts.length > 0) setSelectedScript(data.scripts[0].name);
      })
      .catch(() => {});
  }, []);

  useEffect(() => {
    if (!selectedScript) return;
    apiGet<StrategyScript>(`/scripts/${selectedScript}`)
      .then((spec) => {
        setScriptSpec(spec);
        const defaults: Record<string, number> = {};
        for (const [key, val] of Object.entries(spec.params)) {
          defaults[key] = val.default;
        }
        setParamValues(defaults);
        setBacktestResult(null);
        setBacktestError(null);
        setShowDetails(false);
      })
      .catch(() => {});
  }, [selectedScript]);

  const staticInfo = STATIC_STRATEGY_INFO[selectedScript];

  const handleBacktest = async () => {
    setBacktesting(true);
    setBacktestError(null);
    const endDate = new Date().toISOString().split("T")[0];
    const startDate = new Date(Date.now() - 20 * 365 * 24 * 60 * 60 * 1000).toISOString().split("T")[0];
    try {
      const res = await fetch(`${apiBase}/strategies/backtest`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          script_name: selectedScript,
          params: paramValues,
          symbol: "SPY",
          start_date: startDate,
          end_date: endDate,
          initial_capital: 10000,
        }),
      });
      if (!res.ok) {
        const err = await res.json().catch(() => ({ detail: res.statusText }));
        throw new Error(err.detail || "Backtest failed");
      }
      const result: BacktestResult = await res.json();
      setBacktestResult(result);
    } catch (e) {
      setBacktestError(e instanceof Error ? e.message : "Backtest failed");
    } finally {
      setBacktesting(false);
    }
  };

  const handleDeployStrategy = async () => {
    setDeploying(true);
    setDeployError(null);
    try {
      const bot = await apiPost<{ id: string }>("/bots/", {
        name: selectedScript,
        symbol: "SPY",
        script_name: selectedScript,
        script_params: paramValues,
        account_mode: "paper",
        order_type: "market",
        max_position_size: 5000,
        max_daily_loss: 200,
        schedule_cron: "0 9 * * 1-5",
      });
      onNavigate?.("deploy", bot.id);
    } catch (e) {
      setDeployError(e instanceof Error ? e.message : "Failed to create bot");
    } finally {
      setDeploying(false);
    }
  };

  return (
    <div className="grid grid-cols-2 gap-3 items-start">
      {/* Left Column: Strategy Library */}
      <div>
        {/* Strategy Browser */}
        <div className="bg-dark-800 border border-dark-600 rounded-xl p-3.5 mb-2.5">
          <div className="text-[11px] font-semibold text-muted tracking-wider uppercase mb-2.5">Bot Library — Select a Strategy</div>

          {/* Strategy Cards */}
          <div className="space-y-2 mb-3">
            {availableScripts.map((s) => {
              const info = STATIC_STRATEGY_INFO[s.name];
              const isSelected = selectedScript === s.name;
              return (
                <div key={s.name} onClick={() => setSelectedScript(s.name)} className={`cursor-pointer rounded-lg border p-3 transition-all ${isSelected ? "border-accent bg-[#22d3a518] shadow-[0_0_12px_#22d3a520]" : "border-dark-600 bg-dark-700 hover:border-dark-500 hover:bg-dark-650"}`}>
                  <div className="flex items-center justify-between mb-1">
                    <span className={`text-xs font-semibold ${isSelected ? "text-accent" : "text-text"}`}>{s.name}</span>
                    {isSelected && (
                      <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="#22d3a5" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
                        <polyline points="20 6 9 17 4 12" />
                      </svg>
                    )}
                  </div>
                  <div className="text-[10px] text-text-dim mb-1.5 line-clamp-2">{s.description}</div>
                  {info && (
                    <div className="flex flex-wrap gap-1">
                      <span className="text-[9px] font-medium px-1.5 py-0.5 rounded-full bg-[#4e9eff18] border border-[#1a2a4a] text-blue">{info.category}</span>
                      {info.tags.slice(0, 3).map((tag) => (
                        <span key={tag} className="text-[9px] font-medium px-1.5 py-0.5 rounded-full bg-dark-750 border border-dark-500 text-text-dim">
                          {tag}
                        </span>
                      ))}
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        </div>

        {/* Strategy Details + Parameters */}
        {scriptSpec && (
          <div className="bg-dark-800 border border-dark-600 rounded-xl p-3.5">
            <div className="flex items-center justify-between mb-2">
              <div className="text-[11px] font-semibold text-muted tracking-wider uppercase">Strategy Details</div>
              <button onClick={() => setShowDetails(!showDetails)} className="text-[10px] text-muted hover:text-text transition-colors">
                {showDetails ? "Hide Details ▲" : "Show Details ▼"}
              </button>
            </div>

            {/* Collapsible description */}
            {showDetails && staticInfo && (
              <div className="mb-3 p-2.5 bg-dark-700 border border-dark-600 rounded-lg space-y-2">
                <div>
                  <span className="text-[10px] font-semibold text-muted uppercase tracking-wider">About</span>
                  <p className="text-[11px] text-text-dim mt-0.5 leading-relaxed">{staticInfo.long_description}</p>
                </div>
                <div>
                  <span className="text-[10px] font-semibold text-accent uppercase tracking-wider">Entry Logic</span>
                  <p className="text-[11px] text-text-dim mt-0.5">{staticInfo.entry_logic}</p>
                </div>
                <div>
                  <span className="text-[10px] font-semibold text-red uppercase tracking-wider">Exit Logic</span>
                  <p className="text-[11px] text-text-dim mt-0.5">{staticInfo.exit_logic}</p>
                </div>
                <div>
                  <span className="text-[10px] font-semibold text-amber uppercase tracking-wider">Best For</span>
                  <p className="text-[11px] text-text-dim mt-0.5">{staticInfo.market_conditions}</p>
                </div>
              </div>
            )}

            {/* Parameters */}
            <div className="text-[10px] text-muted mb-2 font-semibold tracking-wider uppercase">Parameters</div>
            <div className="space-y-2 mb-3">
              {Object.entries(scriptSpec.params).map(([key, spec]) => (
                <div key={key} className="flex items-center gap-2">
                  <label className="text-[10px] text-muted w-28 shrink-0">{key.replace(/_/g, " ")}</label>
                  <input
                    type="number"
                    value={paramValues[key] ?? spec.default}
                    onChange={(e) => setParamValues((p) => ({ ...p, [key]: Number(e.target.value) }))}
                    min={spec.min}
                    max={spec.max}
                    step={spec.type === "float" ? 0.5 : 1}
                    className="flex-1 bg-dark-700 border border-dark-600 rounded-lg px-2 py-1 text-xs text-text outline-none focus:border-blue font-['JetBrains_Mono']"
                  />
                  <span className="text-[9px] text-muted w-12 text-right">
                    [{spec.min}–{spec.max}]
                  </span>
                </div>
              ))}
            </div>

            {/* Actions */}
            <div className="mt-3 pt-2 border-t border-dark-600 flex gap-2">
              <button onClick={handleBacktest} disabled={backtesting || !selectedScript} className="text-xs font-medium px-3 py-1 rounded-lg border border-accent bg-[#22d3a518] text-accent hover:bg-accent-dim transition-all disabled:opacity-50">
                {backtesting ? "Backtesting..." : "Run Backtest ↗"}
              </button>
              <button onClick={() => onOptimize(selectedScript, paramValues)} className="text-xs font-medium px-3 py-1 rounded-lg border border-[#3a4570] bg-dark-700 text-text-dim hover:text-text transition-all">
                Optimize →
              </button>
              <button onClick={handleDeployStrategy} disabled={deploying} className="text-xs font-medium px-3 py-1 rounded-lg border border-accent bg-accent/10 text-accent hover:bg-accent-dim transition-all disabled:opacity-50">
                {deploying ? "Creating..." : "🚀 Deploy Bot"}
              </button>
            </div>
            {backtestError && <div className="mt-2 text-[10px] text-red">{backtestError}</div>}
            {deployError && <div className="mt-2 text-[10px] text-red">{deployError}</div>}
          </div>
        )}
      </div>

      {/* Right Column: Backtest Results */}
      <div className="bg-dark-800 border border-dark-600 rounded-xl p-3.5">
        <div className="text-[11px] font-semibold text-muted tracking-wider uppercase mb-2.5">
          Backtest Results {backtestResult ? `— ${backtestResult.total_trades} trades` : ""}
          {selectedScript && !backtestResult && <span className="text-[10px] font-normal text-text-dim ml-1">· {selectedScript}</span>}
        </div>
        {backtestResult ? (
          <>
            <div className="grid grid-cols-2 gap-2 mb-2.5">
              <div className="bg-linear-to-br from-dark-800 to-dark-750 border border-dark-600 rounded-lg p-2.5">
                <div className="text-[10px] font-medium text-muted tracking-wider uppercase mb-1">Total PnL</div>
                <div className={`font-['JetBrains_Mono'] text-base font-semibold ${backtestResult.total_pnl >= 0 ? "text-accent" : "text-red"}`}>
                  {backtestResult.total_pnl >= 0 ? "+" : ""}
                  {backtestResult.total_pnl}%
                </div>
              </div>
              <div className="bg-linear-to-br from-dark-800 to-dark-750 border border-dark-600 rounded-lg p-2.5">
                <div className="text-[10px] font-medium text-muted tracking-wider uppercase mb-1">Max Drawdown</div>
                <div className="font-['JetBrains_Mono'] text-base font-semibold text-red">-{Math.abs(backtestResult.max_drawdown)}%</div>
              </div>
              <div className="bg-linear-to-br from-dark-800 to-dark-750 border border-dark-600 rounded-lg p-2.5">
                <div className="text-[10px] font-medium text-muted tracking-wider uppercase mb-1">Profitable Trades</div>
                <div className="font-['JetBrains_Mono'] text-base font-semibold text-accent">
                  {backtestResult.profitable_trades}/{backtestResult.total_trades}
                </div>
              </div>
              <div className="bg-linear-to-br from-dark-800 to-dark-750 border border-dark-600 rounded-lg p-2.5">
                <div className="text-[10px] font-medium text-muted tracking-wider uppercase mb-1">Profit Factor</div>
                <div className="font-['JetBrains_Mono'] text-base font-semibold text-amber">{backtestResult.profit_factor ?? "∞"}</div>
              </div>
            </div>
            {backtestResult.equity_curve?.length > 0 && (
              <div className="bg-dark-700 border border-dark-600 rounded-lg p-2.5 mb-2">
                <div className="text-[10px] text-muted mb-1">EQUITY CURVE</div>
                <svg width="100%" viewBox="0 0 320 80" className="overflow-visible">
                  <defs>
                    <linearGradient id="eq" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="0%" stopColor="#22d3a5" stopOpacity="0.25" />
                      <stop offset="100%" stopColor="#22d3a5" stopOpacity="0" />
                    </linearGradient>
                    <filter id="eqGlow">
                      <feGaussianBlur stdDeviation="1" result="blur" />
                      <feMerge>
                        <feMergeNode in="blur" />
                        <feMergeNode in="SourceGraphic" />
                      </feMerge>
                    </filter>
                  </defs>
                  <path d={generateEquityPath(backtestResult.equity_curve, 320, 80)} fill="url(#eq)" />
                  <path d={generateEquityPath(backtestResult.equity_curve, 320, 80)} fill="none" stroke="#22d3a5" strokeWidth="1.5" filter="url(#eqGlow)" />
                </svg>
              </div>
            )}
            <div className="text-[10px] text-muted font-['JetBrains_Mono']">
              <div className="flex justify-between py-0.5 border-b border-dark-600">
                <span>Total Trades</span>
                <span className="text-text">{backtestResult.total_trades}</span>
              </div>
              <div className="flex justify-between py-0.5 border-b border-dark-600">
                <span>Sharpe Ratio</span>
                <span className="text-blue">{backtestResult.sharpe_ratio}</span>
              </div>
              <div className="flex justify-between py-0.5">
                <span>Final Capital</span>
                <span className="text-text">${backtestResult.final_capital?.toFixed(2) ?? "10,000.00"}</span>
              </div>
            </div>
          </>
        ) : (
          <div className="text-center py-8 text-muted">
            <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="#2a3050" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" className="mx-auto mb-2">
              <polyline points="22 12 18 12 15 21 9 3 6 12 2 12" />
            </svg>
            {backtesting ? "Running backtest..." : <>Select a strategy from the library, configure parameters, then run a backtest to evaluate performance.</>}
          </div>
        )}
      </div>
    </div>
  );
}

function generateEquityPath(curve: number[], width: number, height: number): string {
  if (curve.length < 2) return "";
  const min = Math.min(...curve),
    max = Math.max(...curve),
    range = max - min || 1;
  const points = curve.map((p, i) => {
    const x = (i / (curve.length - 1)) * width;
    const y = height - ((p - min) / range) * (height * 0.85) - height * 0.075;
    return `${x},${y}`;
  });
  return `M0,${height} L${points[0]} L${points.slice(1).join(" L")} L${width},${height}Z M${points[0]} ${points.slice(1).join(" L")}`;
}
