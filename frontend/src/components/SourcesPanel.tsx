import { Database } from "lucide-react";
import type { SourceStatus } from "@/lib/types";
import { timeAgo } from "@/lib/format";

const DOT: Record<string, string> = {
  ok: "bg-naija-400",
  fallback: "bg-sand-300",
  error: "bg-danger",
};

const TEXT: Record<string, string> = {
  ok: "text-naija-300",
  fallback: "text-sand-200",
  error: "text-danger",
};

export function SourcesPanel({ sources }: { sources: SourceStatus[] }) {
  return (
    <section aria-labelledby="sources-heading" className="panel p-5">
      <div className="flex items-center justify-between">
        <div>
          <p className="eyebrow">Ingestion health</p>
          <h2 id="sources-heading" className="mt-2 text-[17px] font-semibold tracking-tight">
            Source pipeline
          </h2>
        </div>
        <Database className="h-4 w-4 text-white/45" aria-hidden />
      </div>

      <ul className="mt-4 space-y-3">
        {sources.map((source) => (
          <li key={source.source_name}>
            <div className="flex items-center justify-between gap-3">
              <span className="flex min-w-0 items-center gap-2">
                <span
                  className={`h-1.5 w-1.5 shrink-0 rounded-full ${DOT[source.status] ?? "bg-white/30"}`}
                  aria-hidden
                />
                <span className="truncate text-[11.5px] text-white/70">{source.source_name}</span>
              </span>
              <span className={`shrink-0 font-mono text-[9.5px] uppercase tracking-[0.12em] ${TEXT[source.status] ?? "text-white/40"}`}>
                {source.status}
              </span>
            </div>
            <p className="mt-1 line-clamp-2 pl-3.5 text-[10px] leading-relaxed text-white/40">
              {source.message ?? "no message"} · {timeAgo(source.fetched_at)}
            </p>
          </li>
        ))}
        {sources.length === 0 && (
          <li className="text-[11px] text-white/45">No sync attempts recorded yet.</li>
        )}
      </ul>

      <p className="mt-4 border-t border-line pt-3 text-[10px] leading-relaxed text-white/40">
        A failed fetch never breaks the ticker: the last bundled snapshot stays in force and the
        attempt is audited.
      </p>
    </section>
  );
}
