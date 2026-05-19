import { Link } from "react-router-dom";
import type { Service } from "../api/client";
import ServiceControls from "./ServiceControls";
import ServiceIcon from "./ServiceIcon";
import StatusBadge from "./StatusBadge";

function timeAgo(iso: string): string {
  if (!iso) return "—";
  const diff = Date.now() - new Date(iso + "Z").getTime();
  const s = Math.max(0, Math.floor(diff / 1000));
  if (s < 60) return `${s}s ago`;
  if (s < 3600) return `${Math.floor(s / 60)}m ago`;
  return `${Math.floor(s / 3600)}h ago`;
}

export default function ServiceCard({
  service,
  onChanged,
}: {
  service: Service;
  onChanged?: () => void;
}) {
  const isError = service.status === "error";

  return (
    <div
      className={`animate-fade-in flex flex-col gap-4 rounded-2xl border bg-card p-5 transition-all duration-300 hover:bg-cardhover ${
        isError ? "border-red-500/70 shadow-[0_0_0_1px_rgba(239,68,68,0.4)]" : "border-border"
      }`}
    >
      <div className="flex items-start justify-between">
        <div className="flex items-center gap-3">
          <ServiceIcon icon={service.icon} />
          <div>
            <h3 className="text-lg font-semibold text-slate-100">
              {service.name}
            </h3>
            <p className="text-xs text-slate-400">
              Updated {timeAgo(service.checked_at)}
            </p>
          </div>
        </div>
        <StatusBadge status={service.status} />
      </div>

      <div
        className={`min-h-[2.5rem] rounded-lg border border-border bg-bg/50 px-3 py-2 font-mono text-xs ${
          isError ? "text-red-300" : "text-slate-400"
        }`}
      >
        {service.last_log || service.detail || "No recent activity"}
      </div>

      <div className="flex items-center justify-between">
        <ServiceControls
          serviceId={service.id}
          serviceName={service.name}
          onChanged={onChanged}
        />
        <div className="flex gap-2">
          {service.external_url && (
            <a
              href={service.external_url}
              target="_blank"
              rel="noreferrer"
              title="Open service UI"
              className="rounded-md border border-border px-3 py-1.5 text-xs text-slate-300 hover:bg-bg"
            >
              Open ↗
            </a>
          )}
          <Link
            to={`/service/${service.id}`}
            className="rounded-md bg-sky-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-sky-500"
          >
            View Logs
          </Link>
        </div>
      </div>
    </div>
  );
}
