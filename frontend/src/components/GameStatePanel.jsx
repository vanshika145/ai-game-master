import HealthBar from "./HealthBar.jsx";
import Inventory from "./Inventory.jsx";

function formatLabel(id) {
  if (!id) return "Unknown";
  return id.replace(/_/g, " ");
}

export default function GameStatePanel({ state }) {
  if (!state) return null;

  const statusStyles =
    state.status === "won"
      ? "border-emerald-500/40 bg-emerald-950/50 text-emerald-300"
      : state.status === "lost"
      ? "border-rose-500/40 bg-rose-950/50 text-rose-300"
      : "border-amber-500/30 bg-amber-950/30 text-amber-200";

  const roomItems = state.room_items?.[state.room] || [];

  return (
    <aside className="flex flex-col gap-5 rounded-xl border border-stone-800 bg-stone-900/70 p-5">
      <div className="flex items-center justify-between border-b border-stone-800 pb-3.5">
        <div>
          <p className="text-xs font-medium uppercase tracking-wider text-stone-400">
            Location
          </p>
          <p className="mt-0.5 text-base font-semibold capitalize text-stone-100">
            {formatLabel(state.room)}
          </p>
        </div>
        <span
          className={`rounded-full border px-2.5 py-0.5 text-xs font-semibold uppercase tracking-wider ${statusStyles}`}
        >
          {state.status}
        </span>
      </div>

      <HealthBar health={state.health} />

      <div className="flex items-center justify-between rounded-lg border border-stone-800 bg-stone-950/60 px-3.5 py-2.5">
        <span className="text-xs font-medium uppercase tracking-wider text-stone-400">
          Coins
        </span>
        <span className="font-mono text-base font-semibold text-amber-300">
          {state.coins}
        </span>
      </div>

      <Inventory items={state.inventory} />

      {roomItems.length > 0 && (
        <div className="border-t border-stone-800 pt-4">
          <p className="text-xs font-medium uppercase tracking-wider text-stone-400">
            Visible Nearby
          </p>
          <div className="mt-2 flex flex-wrap gap-1.5">
            {roomItems.map((item) => (
              <span
                key={item}
                className="rounded border border-stone-700/80 bg-stone-950 px-2 py-0.5 text-xs capitalize text-stone-300"
              >
                {formatLabel(item)}
              </span>
            ))}
          </div>
        </div>
      )}
    </aside>
  );
}
