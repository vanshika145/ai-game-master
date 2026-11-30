const EXAMPLE_COMMANDS = [
  "take the lantern and go north",
  "look around",
  "go east",
];

export default function IntroScreen({ onStartGame, onSelectExample, isLoading, isOnline }) {
  return (
    <div className="mx-auto flex max-w-2xl flex-col items-center justify-center px-6 py-16 text-center">
      <div className="w-full rounded-xl border border-stone-800 bg-stone-900/70 p-8 shadow-xl">
        <p className="text-xs font-semibold uppercase tracking-[0.2em] text-amber-400">
          Interactive Text Adventure
        </p>
        <h1 className="mt-2 text-3xl font-bold tracking-tight text-stone-100">
          The Sunstone of Virelia Manor
        </h1>
        <p className="mt-4 text-base leading-relaxed text-stone-300">
          Mist curls across the mossy flagstones of an abandoned alchemist&apos;s estate.
          Locked chambers, a shrewd bazaar tinkerer, and a flooded sulfur cellar stand
          between you and the Starlit Observatory.
        </p>

        <div className="mt-6 rounded-lg border border-stone-800 bg-stone-950/60 p-4 text-left text-sm text-stone-300">
          <p className="font-medium text-amber-200">Your Objective</p>
          <p className="mt-1 text-stone-400">
            Explore the manor, gather keys and supplies, recover the{" "}
            <span className="text-stone-200">Sunstone Amulet</span> from the dark cellar,
            and place it upon the Altar of Dawn in the Observatory before your health
            runs out.
          </p>
        </div>

        <div className="mt-8">
          <button
            type="button"
            onClick={onStartGame}
            disabled={isLoading || isOnline === false}
            className="w-full rounded-lg bg-amber-500 px-6 py-3 text-base font-semibold text-stone-950 transition hover:bg-amber-400 focus:outline-none focus:ring-2 focus:ring-amber-300 disabled:cursor-not-allowed disabled:opacity-50 sm:w-auto"
          >
            {isLoading ? "Starting Adventure..." : "Start Game"}
          </button>
        </div>

        <div className="mt-8 border-t border-stone-800 pt-6">
          <p className="text-xs font-medium uppercase tracking-wider text-stone-400">
            Or try an opening command
          </p>
          <div className="mt-3 flex flex-wrap justify-center gap-2">
            {EXAMPLE_COMMANDS.map((cmd) => (
              <button
                key={cmd}
                type="button"
                onClick={() => onSelectExample(cmd)}
                disabled={isLoading || isOnline === false}
                className="rounded-md border border-stone-700 bg-stone-800/80 px-3 py-1.5 text-sm text-stone-200 transition hover:border-amber-500/50 hover:text-amber-200 focus:outline-none focus:ring-2 focus:ring-amber-400/50 disabled:cursor-not-allowed disabled:opacity-50"
              >
                &ldquo;{cmd}&rdquo;
              </button>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
