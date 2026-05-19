import { useEffect, useRef, useState } from "react";
import type { Service } from "../api/client";

interface StatusMessage {
  type: "status";
  services: Service[];
}

/**
 * Subscribes to /ws/status. Reconnects with backoff on drop.
 * `connected` lets the UI show a live/offline indicator.
 */
export function useStatusSocket(enabled: boolean) {
  const [services, setServices] = useState<Service[]>([]);
  const [connected, setConnected] = useState(false);
  const wsRef = useRef<WebSocket | null>(null);
  const retryRef = useRef(0);
  const timerRef = useRef<number | null>(null);

  useEffect(() => {
    if (!enabled) return;
    let closed = false;

    const connect = () => {
      const proto = window.location.protocol === "https:" ? "wss" : "ws";
      const ws = new WebSocket(
        `${proto}://${window.location.host}/ws/status`
      );
      wsRef.current = ws;

      ws.onopen = () => {
        retryRef.current = 0;
        setConnected(true);
      };
      ws.onmessage = (ev) => {
        try {
          const msg: StatusMessage = JSON.parse(ev.data);
          if (msg.type === "status") setServices(msg.services);
        } catch {
          /* ignore malformed frame */
        }
      };
      ws.onclose = () => {
        setConnected(false);
        if (closed) return;
        const delay = Math.min(1000 * 2 ** retryRef.current, 15000);
        retryRef.current += 1;
        timerRef.current = window.setTimeout(connect, delay);
      };
      ws.onerror = () => ws.close();
    };

    connect();
    return () => {
      closed = true;
      if (timerRef.current) window.clearTimeout(timerRef.current);
      wsRef.current?.close();
    };
  }, [enabled]);

  return { services, connected };
}
