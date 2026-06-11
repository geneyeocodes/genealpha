import { useState, useEffect, useRef } from "react";
import type { PageTab } from "./types";
import Navbar from "./components/Navbar";
import Dashboard from "./pages/Dashboard";
import Strategies from "./pages/Strategies";
import Optimize from "./pages/Optimize";
import Deploy from "./pages/Deploy";

function App() {
  const [activeTab, setActiveTab] = useState<PageTab>("dashboard");
  const [wsStatus, setWsStatus] = useState<"connected" | "disconnected" | "connecting">("connecting");
  const wsRef = useRef<WebSocket | null>(null);
  const [transitionKey, setTransitionKey] = useState(0);
  const [optimizeScript, setOptimizeScript] = useState<{ name: string; params: Record<string, number> } | null>(null);
  const [deployBotId, setDeployBotId] = useState<string | null>(null);

  useEffect(() => {
    let reconnectTimer: ReturnType<typeof setTimeout>;
    function connect() {
      setWsStatus("connecting");
      const wsBase = import.meta.env.VITE_WS_BASE || "ws://localhost:8000/api/v1";
      const ws = new WebSocket(`${wsBase}/ws/live`);
      wsRef.current = ws;
      ws.onopen = () => setWsStatus("connected");
      ws.onclose = () => {
        setWsStatus("disconnected");
        reconnectTimer = setTimeout(connect, 3000);
      };
      ws.onerror = () => ws.close();
    }
    connect();
    return () => {
      clearTimeout(reconnectTimer);
      wsRef.current?.close();
    };
  }, []);

  const handleTabChange = (tab: PageTab) => {
    setActiveTab(tab);
    setTransitionKey((k) => k + 1);
    if (tab !== "deploy") setDeployBotId(null);
  };

  const handleNavigate = (tab: PageTab, botId?: string) => {
    if (botId) setDeployBotId(botId);
    setActiveTab(tab);
    setTransitionKey((k) => k + 1);
  };

  const handleOptimize = (scriptName: string, params: Record<string, number>) => {
    setOptimizeScript({ name: scriptName, params });
    setActiveTab("optimize");
    setTransitionKey((k) => k + 1);
  };

  const renderPage = () => {
    const className = "page-enter";
    switch (activeTab) {
      case "dashboard":
        return (
          <div key={transitionKey} className={className}>
            <Dashboard onNavigate={handleNavigate} />
          </div>
        );
      case "strategies":
        return (
          <div key={transitionKey} className={className}>
            <Strategies onOptimize={handleOptimize} onNavigate={handleNavigate} />
          </div>
        );
      case "optimize":
        return (
          <div key={transitionKey} className={className}>
            <Optimize scriptName={optimizeScript?.name ?? null} scriptParams={optimizeScript?.params ?? null} onNavigate={handleNavigate} />
          </div>
        );
      case "deploy":
        return (
          <div key={transitionKey} className={className}>
            <Deploy botId={deployBotId} />
          </div>
        );
    }
  };

  return (
    <div className="min-h-screen text-text flex flex-col">
      <Navbar activeTab={activeTab} onTabChange={handleTabChange} wsStatus={wsStatus} />
      <main className="flex-1 p-4 sm:p-5">{renderPage()}</main>
      <footer className="text-center text-[10px] text-dark-600 font-['JetBrains_Mono'] pb-3 tracking-wider">GENEALPHA v0.1.0 · {new Date().getFullYear()}</footer>
    </div>
  );
}

export default App;
