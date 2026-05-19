import type { ServiceStatus } from "../api/client";

const MAP: Record<
  ServiceStatus,
  { dot: string; text: string; label: string; ring: string }
> = {
  running: {
    dot: "bg-green-500",
    text: "text-green-300",
    label: "Running",
    ring: "animate-pulse-ring",
  },
  stopped: {
    dot: "bg-slate-500",
    text: "text-slate-300",
    label: "Stopped",
    ring: "",
  },
  error: {
    dot: "bg-red-500",
    text: "text-red-300",
    label: "Error",
    ring: "",
  },
  unknown: {
    dot: "bg-amber-400",
    text: "text-amber-300",
    label: "Unknown",
    ring: "",
  },
};

export default function StatusBadge({ status }: { status: ServiceStatus }) {
  const s = MAP[status] ?? MAP.unknown;
  return (
    <span
      className={`inline-flex items-center gap-2 rounded-full border border-border bg-bg/60 px-3 py-1 text-xs font-medium ${s.text}`}
    >
      <span className={`h-2.5 w-2.5 rounded-full ${s.dot} ${s.ring}`} />
      {s.label}
    </span>
  );
}
