import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Link, useParams } from "react-router-dom";
import {
  Area,
  AreaChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import {
  getConfig,
  getHistory,
  getLogs,
  getServiceStatus,
  putConfig,
  type EnvEntry,
  type HistoryPoint,
  type LogLine,
  type Service,
} from "../api/client";
import LogViewer from "../components/LogViewer";
import ServiceControls from "../components/ServiceControls";
import StatusBadge from "../components/StatusBadge";
import { useToast } from "../components/Toast";

export default function ServiceDetail() {
  const { id = "" } = useParams();
  const toast = useToast();
  const [svc, setSvc] = useState<Service | null>(null);
  const [lines, setLines] = useState<LogLine[]>([]);
  const [env, setEnv] = useState<EnvEntry[]>([]);
  const [edited, setEdited] = useState<Record<string, string>>({});
  const [history, setHistory] = useState<HistoryPoint[]>([]);
  const esRef = useRef<EventSource | null>(null);
  const esRetryRef = useRef(0);
  const esTimerRef = useRef<number | null>(null);

  const refreshStatus = useCallback(() => {
    getServiceStatus(id).then(setSvc).catch(() => {});
    getHistory(id).then(setHistory).catch(() => {});
  }, [id]);

  useEffect(() => {
    refreshStatus();
    getLogs(id).then(setLines).catch(() => {});
    getConfig(id).then(setEnv).catch(() => {});

    let destroyed = false;

    const connectSse = () => {
      if (destroyed) return;
      const es = new EventSource(`/api/services/${id}/logs/stream`, {
        withCredentials: true,
      });
      esRef.current = es;

      es.onopen = () => {
        esRetryRef.current = 0;
      };
      es.onmessage = (ev) => {
        try {
          const line: LogLine = JSON.parse(ev.data);
          setLines((prev) => [...prev.slice(-400), line]);
        } catch {
          /* ignore malformed frame */
        }
      };
      es.onerror = () => {
        es.close();
        if (destroyed) return;
        const delay = Math.min(1000 * 2 ** esRetryRef.current, 30000);
        esRetryRef.current += 1;
        esTimerRef.current = window.setTimeout(connectSse, delay);
      };
    };

    connectSse();

    const t = window.setInterval(refreshStatus, 15000);
    return () => {
      destroyed = true;
      if (esTimerRef.current !== null) window.clearTimeout(esTimerRef.current);
      esRef.current?.close();
      window.clearInterval(t);
    };
  }, [id, refreshStatus]);

  const chartData = useMemo(
    () =>
      history.map((p) => ({
        t: new Date(p.checked_at).toLocaleTimeString([], {
          hour: "2-digit",
          minute: "2-digit",
        }),
        up: p.up,
      })),
    [history]
  );

  const saveConfig = async () => {
    try {
      const updated = await putConfig(id, edited);
      setEnv(updated);
      setEdited({});
      toast("Config saved", "success");
    } catch {
      toast("Failed to save config", "error");
    }
  };

  return (
    <div className="min-h-screen bg-bg">
      <header className="border-b border-border bg-bg/80 backdrop-blur">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-6 py-4">
          <div className="flex items-center gap-4">
            <Link
              to="/"
              className="rounded-md border border-border px-3 py-1.5 text-xs text-slate-300 hover:bg-card"
            >
              ← Back
            </Link>
            <h1 className="text-xl font-bold text-slate-100">
              {svc?.name ?? id}
            </h1>
            {svc && <StatusBadge status={svc.status} />}
          </div>
          {svc && (
            <ServiceControls
              serviceId={id}
              serviceName={svc.name}
              size="md"
              onChanged={refreshStatus}
            />
          )}
        </div>
      </header>

      <main className="mx-auto grid max-w-6xl gap-6 px-6 py-8 lg:grid-cols-3">
        <section className="lg:col-span-2">
          <h2 className="mb-3 text-sm font-semibold text-slate-300">
            Logs (last 200 lines, live)
          </h2>
          <LogViewer lines={lines} />
        </section>

        <aside className="flex flex-col gap-6">
          <div className="rounded-xl border border-border bg-card p-4">
            <h2 className="mb-3 text-sm font-semibold text-slate-300">
              Uptime (24h)
            </h2>
            <div className="h-36">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={chartData}>
                  <defs>
                    <linearGradient id="g" x1="0" y1="0" x2="0" y2="1">
                      <stop
                        offset="5%"
                        stopColor="#22c55e"
                        stopOpacity={0.6}
                      />
                      <stop
                        offset="95%"
                        stopColor="#22c55e"
                        stopOpacity={0}
                      />
                    </linearGradient>
                  </defs>
                  <XAxis dataKey="t" hide />
                  <YAxis domain={[0, 1]} hide />
                  <Tooltip
                    contentStyle={{
                      background: "#1e293b",
                      border: "1px solid #334155",
                      borderRadius: 8,
                      fontSize: 12,
                    }}
                  />
                  <Area
                    type="stepAfter"
                    dataKey="up"
                    stroke="#22c55e"
                    fill="url(#g)"
                  />
                </AreaChart>
              </ResponsiveContainer>
            </div>
            {chartData.length === 0 && (
              <p className="text-xs text-slate-500">
                No history yet — collecting…
              </p>
            )}
          </div>

          <div className="rounded-xl border border-border bg-card p-4">
            <h2 className="mb-3 text-sm font-semibold text-slate-300">
              Links
            </h2>
            <div className="flex flex-col gap-2 text-sm">
              {svc?.repo_url ? (
                <a
                  className="text-sky-400 hover:underline"
                  href={svc.repo_url}
                  target="_blank"
                  rel="noreferrer"
                >
                  GitHub Repository ↗
                </a>
              ) : (
                <span className="text-slate-500">No repo configured</span>
              )}
              {svc?.external_url ? (
                <a
                  className="text-sky-400 hover:underline"
                  href={svc.external_url}
                  target="_blank"
                  rel="noreferrer"
                >
                  Open Service UI ↗
                </a>
              ) : (
                <span className="text-slate-500">No external URL</span>
              )}
            </div>
          </div>

          <div className="rounded-xl border border-border bg-card p-4">
            <h2 className="mb-3 text-sm font-semibold text-slate-300">
              Environment (.env)
            </h2>
            {env.length === 0 && (
              <p className="text-xs text-slate-500">
                No env file or it is empty.
              </p>
            )}
            <div className="flex flex-col gap-2">
              {env.map((e) => (
                <div key={e.key}>
                  <label className="text-[11px] text-slate-400">
                    {e.key}
                    {e.secret && (
                      <span className="ml-1 text-amber-500">(secret)</span>
                    )}
                  </label>
                  <input
                    className="w-full rounded-md border border-border bg-bg px-2 py-1 text-xs text-slate-100 outline-none focus:border-sky-500"
                    defaultValue={e.value}
                    placeholder={e.secret ? "*** (unchanged)" : ""}
                    onChange={(ev) =>
                      setEdited((p) => ({
                        ...p,
                        [e.key]: ev.target.value,
                      }))
                    }
                  />
                </div>
              ))}
            </div>
            {env.length > 0 && (
              <button
                onClick={saveConfig}
                disabled={Object.keys(edited).length === 0}
                className="mt-4 w-full rounded-md bg-sky-600 py-1.5 text-xs font-medium text-white hover:bg-sky-500 disabled:opacity-50"
              >
                Save changes
              </button>
            )}
          </div>
        </aside>
      </main>
    </div>
  );
}
