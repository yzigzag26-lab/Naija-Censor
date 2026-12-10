"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import { Loader2, RefreshCw } from "lucide-react";

type State = { kind: "idle" } | { kind: "busy" } | { kind: "done"; message: string } | { kind: "error"; message: string };

export function SyncButton() {
  const router = useRouter();
  const [state, setState] = useState<State>({ kind: "idle" });

  async function run() {
    setState({ kind: "busy" });
    try {
      const response = await fetch("/api/control/sync", { method: "POST" });
      const payload = await response.json();
      if (!response.ok) throw new Error(payload?.detail || "sync failed");
      const ingested = payload?.news_ingested ?? 0;
      const message =
        payload?.anchor_changed === false
          ? `Held at guardrail · ${ingested} new signals`
          : `Recalibrated · ${ingested} new signals`;
      setState({ kind: "done", message });
      router.refresh();
    } catch (error) {
      setState({
        kind: "error",
        message: error instanceof Error ? error.message.slice(0, 60) : "sync failed",
      });
    } finally {
      setTimeout(() => setState({ kind: "idle" }), 6000);
    }
  }

  const busy = state.kind === "busy";

  return (
    <div className="flex items-center gap-2">
      {state.kind !== "idle" && (
        <span
          aria-live="polite"
          className={`hidden max-w-[220px] truncate font-mono text-[10.5px] tracking-tight sm:block ${
            state.kind === "error" ? "text-danger" : "text-naija-300"
          }`}
        >
          {state.kind === "busy" ? "syncing sources…" : state.message}
        </span>
      )}
      <button
        type="button"
        onClick={run}
        disabled={busy}
        className="btn-primary !px-3.5 !py-2"
        title="Run the UN / World Bank / HDX sync and the AI news pipeline"
      >
        {busy ? (
          <Loader2 className="h-3.5 w-3.5 animate-spin" aria-hidden />
        ) : (
          <RefreshCw className="h-3.5 w-3.5" aria-hidden />
        )}
        <span>{busy ? "Syncing" : "Sync now"}</span>
      </button>
    </div>
  );
}
