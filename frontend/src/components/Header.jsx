export default function Header({ isOnline, hasActiveGame, onNewGame, isLoading }) {
  return (
    <header className="border-b border-stone-800 bg-stone-900/90 px-6 py-3.5">
      <div className="mx-auto flex max-w-7xl items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <span className="text-lg font-semibold tracking-wide text-amber-300">
            The Sunstone of Virelia Manor
          </span>
          <span className="hidden text-xs uppercase tracking-widest text-stone-500 sm:inline">
            AI Game Master
          </span>
        </div>

        <div className="flex items-center gap-4">
          <div
            className="flex items-center gap-2 rounded-full border border-stone-800 bg-stone-950/70 px-3 py-1 text-xs"
            aria-live="polite"
          >
            <span
              className={`h-2 w-2 rounded-full ${
                isOnline === null
                  ? "bg-stone-500"
                  : isOnline
                  ? "bg-emerald-400"
                  : "bg-rose-500"
              }`}
            />
            <span className="text-stone-300">
              {isOnline === null
                ? "Checking server..."
                : isOnline
                ? "Game Master online"
                : "Server unavailable"}
            </span>
          </div>

          {hasActiveGame && (
            <button
              type="button"
              onClick={onNewGame}
              disabled={isLoading}
              className="rounded-md border border-amber-500/40 bg-amber-500/10 px-3.5 py-1.5 text-sm font-medium text-amber-200 transition hover:bg-amber-500/20 focus:outline-none focus:ring-2 focus:ring-amber-400/60 disabled:cursor-not-allowed disabled:opacity-50"
            >
              New Game
            </button>
          )}
        </div>
      </div>
    </header>
  );
}
