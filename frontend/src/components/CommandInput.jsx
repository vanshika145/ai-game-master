import { useEffect, useRef } from "react";

export default function CommandInput({
  value,
  onChange,
  onSubmit,
  isLoading,
  isGameOver,
}) {
  const inputRef = useRef(null);
  const wasLoadingRef = useRef(false);

  useEffect(() => {
    if (wasLoadingRef.current && !isLoading && !isGameOver) {
      inputRef.current?.focus();
    }
    wasLoadingRef.current = isLoading;
  }, [isLoading, isGameOver]);

  useEffect(() => {
    if (!isGameOver && !isLoading) {
      inputRef.current?.focus();
    }
  }, [isGameOver]);

  const handleSubmit = (e) => {
    e.preventDefault();
    const trimmed = value.trim();
    if (!trimmed || isLoading || isGameOver) return;
    onSubmit(trimmed);
  };

  return (
    <form
      onSubmit={handleSubmit}
      className="border-t border-stone-800 bg-stone-900/90 p-4"
    >
      <label htmlFor="command-input" className="sr-only">
        Enter your command
      </label>
      <div className="flex gap-3">
        <input
          id="command-input"
          ref={inputRef}
          type="text"
          value={value}
          onChange={(e) => onChange(e.target.value)}
          disabled={isLoading || isGameOver}
          placeholder={
            isGameOver
              ? "This adventure has ended. Start a New Game to play again."
              : "Try: take the lantern and go north"
          }
          autoComplete="off"
          className="flex-1 rounded-lg border border-stone-700 bg-stone-950 px-4 py-2.5 text-sm text-stone-100 placeholder-stone-500 transition focus:border-amber-500 focus:outline-none focus:ring-2 focus:ring-amber-500/30 disabled:cursor-not-allowed disabled:opacity-50"
        />
        <button
          type="submit"
          disabled={isLoading || isGameOver || !value.trim()}
          className="rounded-lg bg-amber-500 px-5 py-2.5 text-sm font-semibold text-stone-950 transition hover:bg-amber-400 focus:outline-none focus:ring-2 focus:ring-amber-300 disabled:cursor-not-allowed disabled:opacity-50"
        >
          {isLoading ? "Sending..." : "Send"}
        </button>
      </div>
    </form>
  );
}
