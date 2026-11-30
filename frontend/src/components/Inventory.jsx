function formatItemName(itemId) {
  return itemId.replace(/_/g, " ");
}

export default function Inventory({ items = [] }) {
  return (
    <div>
      <div className="flex items-center justify-between text-xs">
        <span className="font-medium uppercase tracking-wider text-stone-400">
          Inventory
        </span>
        <span className="font-mono text-stone-400">{items.length} carried</span>
      </div>

      {items.length === 0 ? (
        <p className="mt-2 rounded-md border border-dashed border-stone-800 bg-stone-950/40 px-3 py-2.5 text-xs text-stone-500">
          Your pack is empty.
        </p>
      ) : (
        <ul className="mt-2 space-y-1.5">
          {items.map((item, idx) => (
            <li
              key={`${item}-${idx}`}
              className="flex items-center justify-between rounded-md border border-stone-800 bg-stone-950/70 px-3 py-1.5 text-sm capitalize text-stone-200"
            >
              <span>{formatItemName(item)}</span>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
