import { ItemCard } from "@/components/item-card";
import { titleCase } from "@/lib/utils";
import type { RecommendationRail } from "@/types";

export function RailSection({
  rail,
  onFeedbackSubmitted
}: {
  rail: RecommendationRail;
  onFeedbackSubmitted?: () => void | Promise<void>;
}) {
  return (
    <section className="space-y-5">
      <div className="flex items-end justify-between">
        <div>
          <p className="text-sm uppercase tracking-[0.3em] text-ink/50">Recommendations</p>
          <h2 className="font-display text-3xl font-semibold text-ink">{titleCase(rail.rail)}</h2>
        </div>
        <p className="text-sm text-ink/60">{rail.items.length} picks</p>
      </div>
      <div className="grid gap-5 md:grid-cols-2 xl:grid-cols-4">
        {rail.items.map((entry) => (
          <ItemCard
            key={`${rail.rail}-${entry.item.id}`}
            item={entry.item}
            recommendation={entry}
            onFeedbackSubmitted={onFeedbackSubmitted}
          />
        ))}
      </div>
    </section>
  );
}
