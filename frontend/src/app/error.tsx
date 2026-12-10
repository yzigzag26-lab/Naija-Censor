"use client";

import { useEffect } from "react";
import { RotateCcw, TriangleAlert } from "lucide-react";

export default function GlobalError({
  error,
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  useEffect(() => {
    console.error("[naijacensor] render error:", error);
  }, [error]);

  return (
    <div className="shell flex min-h-[60vh] items-center justify-center py-20">
      <div className="panel max-w-lg p-7">
        <span className="inline-flex rounded-xl border border-danger/30 bg-danger/10 p-2">
          <TriangleAlert className="h-5 w-5 text-danger" aria-hidden />
        </span>
        <h1 className="mt-4 text-[22px] font-semibold tracking-tight">Something interrupted the read</h1>
        <p className="mt-2 text-[12.5px] leading-relaxed text-white/50">
          The live snapshot could not be rendered. The ticker is deterministic — retrying will
          re-fetch the same UTC anchor.
        </p>
        {error.digest && (
          <p className="mt-3 font-mono text-[10.5px] uppercase tracking-[0.12em] text-white/45">
            digest {error.digest}
          </p>
        )}
        <button type="button" onClick={reset} className="btn-primary mt-5 !px-4 !py-2.5">
          <RotateCcw className="h-3.5 w-3.5" aria-hidden />
          Retry
        </button>
      </div>
    </div>
  );
}
