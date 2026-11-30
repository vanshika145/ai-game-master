export default function HealthBar({ health }) {
  const safeHealth = typeof health === "number" ? Math.max(0, Math.min(100, health)) : 0;
  const barColor =
    safeHealth > 60
      ? "bg-emerald-500"
      : safeHealth > 30
      ? "bg-amber-500"
      : "bg-rose-500";

  return (
    <div>
      <div className="flex items-center justify-between text-xs">
        <span className="font-medium uppercase tracking-wider text-stone-400">
          Health
        </span>
        <span className="font-mono font-semibold text-stone-200">{safeHealth} HP</span>
      </div>
      <div
        className="mt-2 h-2.5 w-full overflow-hidden rounded-full bg-stone-800"
        role="progressbar"
        aria-valuenow={safeHealth}
        aria-valuemin={0}
        aria-valuemax={100}
        aria-label="Player health"
      >
        <div
          className={`h-full rounded-full transition-all duration-300 ${barColor}`}
          style={{ width: `${safeHealth}%` }}
        />
      </div>
    </div>
  );
}
