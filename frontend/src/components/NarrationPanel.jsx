import { useEffect, useRef } from "react";

function ActionChips({ actions }) {
  if (!actions || actions.length === 0) return null;

  return (
    <div className="mt-2.5 flex flex-wrap gap-2">
      {actions.map((act, idx) =>
        act.valid ? (
          <span
            key={idx}
            className="inline-flex items-center gap-1.5 rounded border border-stone-700/70 bg-stone-900/70 px-2 py-0.5 text-xs text-stone-400"
          >
            <span className="text-emerald-400">✓</span>
            <span>{act.reason || act.type}</span>
          </span>
        ) : (
          <span
            key={idx}
            className="inline-flex items-center gap-1.5 rounded border border-rose-500/40 bg-rose-950/50 px-2.5 py-1 text-xs font-medium text-rose-200"
          >
            <span className="text-rose-400">✕</span>
            <span>{act.reason || "That action failed."}</span>
          </span>
        )
      )}
    </div>
  );
}

export default function NarrationPanel({ entries, isLoading }) {
  const bottomRef = useRef(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [entries, isLoading]);

  return (
    <div
      className="flex-1 overflow-y-auto px-5 py-4 space-y-4"
      aria-live="polite"
      aria-label="Game narration history"
    >
      {entries.map((entry) => {
        if (entry.kind === "player") {
          return (
            <div key={entry.id} className="flex justify-end">
              <div className="max-w-[80%] rounded-lg border border-amber-500/30 bg-amber-950/30 px-4 py-2 text-sm text-amber-100">
                <span className="mr-2 font-mono text-xs text-amber-400">&gt;</span>
                {entry.text}
              </div>
            </div>
          );
        }

        if (entry.kind === "clarification") {
          return (
            <div
              key={entry.id}
              className="rounded-lg border border-sky-500/40 bg-sky-950/30 px-4 py-3 text-sm"
            >
              <p className="text-xs font-semibold uppercase tracking-wider text-sky-300">
                Clarification Needed — The Game Master needs a little more information
              </p>
              <p className="mt-1.5 leading-relaxed text-sky-100">{entry.text}</p>
            </div>
          );
        }

        if (entry.kind === "error") {
          return (
            <div
              key={entry.id}
              className="rounded-lg border border-rose-500/40 bg-rose-950/30 px-4 py-3 text-sm text-rose-200"
            >
              {entry.text}
            </div>
          );
        }

        const hasRejected = entry.actions?.some((a) => !a.valid);

        return (
          <div
            key={entry.id}
            className={`rounded-lg border px-4 py-3 text-sm ${
              hasRejected
                ? "border-stone-700 bg-stone-900/80"
                : "border-stone-800 bg-stone-900/60"
            }`}
          >
            <p className="leading-relaxed text-stone-200">{entry.text}</p>
            <ActionChips actions={entry.actions} />
          </div>
        );
      })}

      {isLoading && (
        <div className="flex items-center gap-2.5 rounded-lg border border-stone-800 bg-stone-900/50 px-4 py-3 text-sm text-amber-300">
          <span className="h-2 w-2 animate-pulse rounded-full bg-amber-400" />
          <span>Game Master is thinking...</span>
        </div>
      )}

      <div ref={bottomRef} />
    </div>
  );
}
