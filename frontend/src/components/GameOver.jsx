export default function GameOver({ state, finalNarration, onNewGame, isLoading }) {
  if (!state || state.status === "playing") return null;

  const isWon = state.status === "won";

  return (
    <div
      className={`mx-4 mb-4 rounded-xl border p-5 ${
        isWon
          ? "border-emerald-500/40 bg-emerald-950/30"
          : "border-rose-500/40 bg-rose-950/30"
      }`}
    >
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <p
            className={`text-xs font-semibold uppercase tracking-[0.18em] ${
              isWon ? "text-emerald-300" : "text-rose-300"
            }`}
          >
            {isWon ? "Victory" : "Defeat"}
          </p>
          <h2 className="mt-1 text-xl font-bold text-stone-100">
            {isWon
              ? "The Sunstone Awakens Virelia Manor"
              : "Your Adventure Has Ended"}
          </h2>
          {finalNarration && (
            <p className="mt-2 max-w-2xl text-sm leading-relaxed text-stone-300">
              {finalNarration}
            </p>
          )}
        </div>

        <button
          type="button"
          onClick={onNewGame}
          disabled={isLoading}
          className="rounded-lg bg-amber-500 px-4 py-2 text-sm font-semibold text-stone-950 transition hover:bg-amber-400 focus:outline-none focus:ring-2 focus:ring-amber-300 disabled:opacity-50"
        >
          New Game
        </button>
      </div>

      <div className="mt-4 flex flex-wrap gap-6 border-t border-stone-800/80 pt-3 text-xs text-stone-300">
        <span>
          Final Health: <strong className="text-stone-100">{state.health} HP</strong>
        </span>
        <span>
          Final Coins: <strong className="text-amber-300">{state.coins}</strong>
        </span>
        <span>
          Final Inventory:{" "}
          <strong className="capitalize text-stone-100">
            {state.inventory?.length
              ? state.inventory.map((i) => i.replace(/_/g, " ")).join(", ")
              : "Empty"}
          </strong>
        </span>
      </div>
    </div>
  );
}
