import CommandInput from "./CommandInput.jsx";
import ErrorBanner from "./ErrorBanner.jsx";
import GameOver from "./GameOver.jsx";
import GameStatePanel from "./GameStatePanel.jsx";
import NarrationPanel from "./NarrationPanel.jsx";

export default function GameLayout({
  entries,
  state,
  commandInput,
  onCommandChange,
  onSubmitCommand,
  isLoading,
  error,
  onRetry,
  onDismissError,
  onNewGame,
}) {
  const isGameOver = state?.status === "won" || state?.status === "lost";
  const lastNarration = [...entries]
    .reverse()
    .find((e) => e.kind === "narration")?.text;

  return (
    <main className="mx-auto grid w-full max-w-7xl flex-1 grid-cols-1 gap-6 px-6 py-6 lg:grid-cols-12">
      <section className="flex h-[68vh] min-h-[460px] flex-col overflow-hidden rounded-xl border border-stone-800 bg-stone-900/60 lg:col-span-8">
        <ErrorBanner
          error={error}
          onRetry={onRetry}
          onDismiss={onDismissError}
          isLoading={isLoading}
        />

        <NarrationPanel entries={entries} isLoading={isLoading} />

        {isGameOver && (
          <GameOver
            state={state}
            finalNarration={lastNarration}
            onNewGame={onNewGame}
            isLoading={isLoading}
          />
        )}

        <CommandInput
          value={commandInput}
          onChange={onCommandChange}
          onSubmit={onSubmitCommand}
          isLoading={isLoading}
          isGameOver={isGameOver}
        />
      </section>

      <div className="lg:col-span-4">
        <GameStatePanel state={state} />
      </div>
    </main>
  );
}
