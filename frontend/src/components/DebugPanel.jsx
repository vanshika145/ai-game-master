import { useState } from "react";

export default function DebugPanel({ sessionId, state, lastTurn }) {
  const [isOpen, setIsOpen] = useState(false);

  return (
    <section className="mx-auto w-full max-w-7xl px-6 pb-6">
      <div className="rounded-xl border border-stone-800 bg-stone-900/50">
        <button
          type="button"
          onClick={() => setIsOpen((prev) => !prev)}
          aria-expanded={isOpen}
          className="flex w-full items-center justify-between px-4 py-2.5 text-left text-xs font-semibold uppercase tracking-wider text-stone-400 transition hover:text-stone-200"
        >
          <span>Developer Debug</span>
          <span className="font-mono text-[11px] text-stone-500">
            {isOpen ? "Hide ▲" : "Show ▼"}
          </span>
        </button>

        {isOpen && (
          <div className="border-t border-stone-800 p-4 text-xs text-stone-300">
            <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
              <div className="rounded-lg border border-stone-800 bg-stone-950/70 p-3">
                <p className="font-semibold uppercase tracking-wider text-stone-400">
                  Session &amp; Status
                </p>
                <dl className="mt-2 space-y-1 font-mono">
                  <div className="flex justify-between gap-2">
                    <dt className="text-stone-500">session_id:</dt>
                    <dd className="truncate text-stone-200">{sessionId || "none"}</dd>
                  </div>
                  <div className="flex justify-between gap-2">
                    <dt className="text-stone-500">status:</dt>
                    <dd className="text-stone-200">{state?.status || "n/a"}</dd>
                  </div>
                  <div className="flex justify-between gap-2">
                    <dt className="text-stone-500">needs_clarification:</dt>
                    <dd className="text-stone-200">
                      {lastTurn ? String(Boolean(lastTurn.needs_clarification)) : "n/a"}
                    </dd>
                  </div>
                  <div className="flex justify-between gap-2">
                    <dt className="text-stone-500">room:</dt>
                    <dd className="text-stone-200">{state?.room || "n/a"}</dd>
                  </div>
                </dl>
              </div>

              <div className="rounded-lg border border-stone-800 bg-stone-950/70 p-3 lg:col-span-2">
                <p className="font-semibold uppercase tracking-wider text-stone-400">
                  Last Executed Actions
                </p>
                {!lastTurn?.actions?.length ? (
                  <p className="mt-2 font-mono text-stone-500">
                    No actions recorded for the latest turn.
                  </p>
                ) : (
                  <div className="mt-2 space-y-2">
                    {lastTurn.actions.map((act, idx) => (
                      <div
                        key={idx}
                        className="rounded border border-stone-800 bg-stone-900/70 p-2 font-mono"
                      >
                        <div className="flex flex-wrap items-center justify-between gap-2">
                          <span className="text-amber-300">
                            {act.type}({JSON.stringify(act.args)})
                          </span>
                          <span
                            className={
                              act.valid ? "text-emerald-400" : "text-rose-400"
                            }
                          >
                            valid={String(act.valid)}
                          </span>
                        </div>
                        <p className="mt-1 text-stone-400">reason: {act.reason}</p>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>

            {state?.flags && (
              <div className="mt-3 rounded-lg border border-stone-800 bg-stone-950/70 p-3">
                <p className="font-semibold uppercase tracking-wider text-stone-400">
                  World Flags
                </p>
                <div className="mt-2 flex flex-wrap gap-2 font-mono">
                  {Object.entries(state.flags).map(([k, v]) => (
                    <span
                      key={k}
                      className={`rounded border px-2 py-0.5 ${
                        v
                          ? "border-emerald-500/40 bg-emerald-950/30 text-emerald-300"
                          : "border-stone-800 bg-stone-900 text-stone-500"
                      }`}
                    >
                      {k}: {String(v)}
                    </span>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}
      </div>
    </section>
  );
}
