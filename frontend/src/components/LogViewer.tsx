import { useEffect, useRef } from "react";
import type { LogLine } from "../api/client";

const LEVEL_COLOR: Record<LogLine["level"], string> = {
  error: "text-red-400",
  warning: "text-amber-400",
  info: "text-green-400",
  default: "text-slate-300",
};

export default function LogViewer({
  lines,
  autoScroll = true,
}: {
  lines: LogLine[];
  autoScroll?: boolean;
}) {
  const endRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (autoScroll) endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [lines, autoScroll]);

  return (
    <div className="h-[60vh] overflow-y-auto rounded-xl border border-border bg-black/40 p-4 font-mono text-xs leading-relaxed">
      {lines.length === 0 && (
        <div className="text-slate-500">No logs available.</div>
      )}
      {lines.map((l, i) => (
        <div
          key={i}
          className={`whitespace-pre-wrap break-all ${LEVEL_COLOR[l.level]}`}
        >
          {l.text}
        </div>
      ))}
      <div ref={endRef} />
    </div>
  );
}
