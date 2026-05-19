import { useCallback, useEffect, useState } from "react";
import { getServices, logout, type Service } from "../api/client";
import ServiceCard from "../components/ServiceCard";
import { useStatusSocket } from "../hooks/useWebSocket";

export default function Dashboard({ onLogout }: { onLogout: () => void }) {
  const [fallback, setFallback] = useState<Service[]>([]);
  const { services: live, connected } = useStatusSocket(true);

  const refresh = useCallback(() => {
    getServices()
      .then(setFallback)
      .catch(() => {});
  }, []);

  // Seed immediately + poll as a fallback when the socket is down.
  useEffect(() => {
    refresh();
    const t = window.setInterval(() => {
      if (!connected) refresh();
    }, 10000);
    return () => window.clearInterval(t);
  }, [refresh, connected]);

  const services = live.length > 0 ? live : fallback;
  const running = services.filter((s) => s.status === "running").length;

  const doLogout = async () => {
    try {
      await logout();
    } finally {
      onLogout();
    }
  };

  return (
    <div className="min-h-screen bg-bg">
      <header className="sticky top-0 z-10 border-b border-border bg-bg/80 backdrop-blur">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-6 py-4">
          <div className="flex items-center gap-4">
            <h1 className="text-xl font-bold text-slate-100">
              OrchestratorHub
            </h1>
            <span className="rounded-full border border-border bg-card px-3 py-1 text-sm text-slate-300">
              {running}/{services.length} services running
            </span>
          </div>
          <div className="flex items-center gap-4">
            <span
              className={`flex items-center gap-2 text-xs ${
                connected ? "text-green-400" : "text-amber-400"
              }`}
            >
              <span
                className={`h-2 w-2 rounded-full ${
                  connected ? "bg-green-500" : "bg-amber-400"
                }`}
              />
              {connected ? "Live" : "Polling"}
            </span>
            <button
              onClick={doLogout}
              className="rounded-md border border-border px-3 py-1.5 text-xs text-slate-300 hover:bg-card"
            >
              Logout
            </button>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-7xl px-6 py-8">
        {services.length === 0 ? (
          <p className="text-slate-400">Loading services…</p>
        ) : (
          <div className="grid grid-cols-1 gap-6 md:grid-cols-2 lg:grid-cols-3">
            {services.map((s) => (
              <ServiceCard key={s.id} service={s} onChanged={refresh} />
            ))}
          </div>
        )}
      </main>
    </div>
  );
}
