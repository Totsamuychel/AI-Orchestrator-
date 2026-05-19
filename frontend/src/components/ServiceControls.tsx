import { useState } from "react";
import {
  restartService,
  startService,
  stopService,
} from "../api/client";
import { useToast } from "./Toast";

interface Props {
  serviceId: string;
  serviceName: string;
  onChanged?: () => void;
  size?: "sm" | "md";
}

export default function ServiceControls({
  serviceId,
  serviceName,
  onChanged,
  size = "sm",
}: Props) {
  const toast = useToast();
  const [busy, setBusy] = useState<string | null>(null);

  const pad = size === "sm" ? "px-3 py-1.5 text-xs" : "px-4 py-2 text-sm";

  const run = async (
    action: "start" | "stop" | "restart",
    fn: (id: string) => Promise<{ ok: boolean; message: string }>
  ) => {
    setBusy(action);
    try {
      const res = await fn(serviceId);
      toast(
        `${serviceName}: ${res.message}`,
        res.ok ? "success" : "error"
      );
      onChanged?.();
    } catch {
      toast(`${serviceName}: ${action} failed`, "error");
    } finally {
      setBusy(null);
    }
  };

  const btn =
    "rounded-md font-medium transition-colors disabled:opacity-50 disabled:cursor-not-allowed";

  return (
    <div className="flex flex-wrap gap-2">
      <button
        className={`${btn} ${pad} bg-green-600 hover:bg-green-500 text-white`}
        disabled={busy !== null}
        onClick={() => run("start", startService)}
      >
        {busy === "start" ? "…" : "Start"}
      </button>
      <button
        className={`${btn} ${pad} bg-red-600 hover:bg-red-500 text-white`}
        disabled={busy !== null}
        onClick={() => run("stop", stopService)}
      >
        {busy === "stop" ? "…" : "Stop"}
      </button>
      <button
        className={`${btn} ${pad} bg-amber-600 hover:bg-amber-500 text-white`}
        disabled={busy !== null}
        onClick={() => run("restart", restartService)}
      >
        {busy === "restart" ? "…" : "Restart"}
      </button>
    </div>
  );
}
