export default function ErrorBanner({ error, onRetry, onDismiss, isLoading }) {
  if (!error) return null;

  return (
    <div
      role="alert"
      className="mx-4 mt-4 flex items-center justify-between gap-4 rounded-lg border border-rose-500/40 bg-rose-950/50 px-4 py-3 text-sm text-rose-100"
    >
      <p>{error.message}</p>
      <div className="flex shrink-0 items-center gap-2">
        {error.canRetry && (
          <button
            type="button"
            onClick={onRetry}
            disabled={isLoading}
            className="rounded border border-rose-400/50 bg-rose-500/20 px-3 py-1 text-xs font-semibold text-rose-100 transition hover:bg-rose-500/30 disabled:opacity-50"
          >
            Retry
          </button>
        )}
        <button
          type="button"
          onClick={onDismiss}
          className="rounded px-2 py-1 text-xs text-rose-300 hover:bg-rose-900/40 hover:text-rose-100"
        >
          Dismiss
        </button>
      </div>
    </div>
  );
}
