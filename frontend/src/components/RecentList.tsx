import Link from "next/link";
import { MODES } from "@/lib/catalog";
import type { RecentGeneration } from "@/lib/types";

export function RecentList({
  items,
  title = "Recent endings",
  note,
}: {
  items: RecentGeneration[];
  title?: string;
  note?: string;
}) {
  if (items.length === 0) return null;
  return (
    <section className="space-y-3">
      <div>
        <h2 className="text-sm font-medium text-muted">{title}</h2>
        {note && <p className="text-xs text-muted">{note}</p>}
      </div>
      <ul className="grid gap-2 sm:grid-cols-2 lg:grid-cols-4">
        {items.map((item) => (
          <li key={item.id}>
            <Link
              href={`/g/${item.id}`}
              className="block rounded-xl border border-edge bg-panel p-3 transition hover:border-muted"
            >
              <p className="truncate text-sm font-medium">{item.headline ?? item.title}</p>
              <p className="truncate text-xs text-muted">
                {item.title} · {MODES.find((m) => m.id === item.mode)?.label}
                {item.overall != null && ` · ${item.overall.toFixed(1)}/10`}
              </p>
            </Link>
          </li>
        ))}
      </ul>
    </section>
  );
}
