"use client";

import { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";

import { AppShell } from "@/components/app-shell";
import { ItemCard } from "@/components/item-card";
import { LoadingState } from "@/components/loading-state";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import type { Item, RecommendationItem } from "@/types";

export default function ItemDetailPage() {
  const params = useParams<{ id: string }>();
  const router = useRouter();
  const { token, loading } = useAuth();
  const [item, setItem] = useState<Item | null>(null);
  const [similar, setSimilar] = useState<RecommendationItem[]>([]);

  useEffect(() => {
    if (loading) {
      return;
    }
    api.getItem(params.id).then(setItem);
    if (token) {
      api.similarItems(token, params.id).then(setSimilar);
      api.saveInteraction(token, { item_id: Number(params.id), interaction_type: "view", metadata: { source: "detail" } }).catch(() => null);
    }
  }, [params.id, token, loading, router]);

  if (!item) {
    return (
      <AppShell>
        <LoadingState label="Loading item details..." />
      </AppShell>
    );
  }

  return (
    <AppShell>
      <section className="grid gap-8 lg:grid-cols-[320px_1fr]">
        <img src={item.poster_url} alt={item.title} className="w-full rounded-[2rem] border border-white/80 object-cover shadow-card" />
        <div className="rounded-[2rem] border border-white/80 bg-white/90 p-8 shadow-card">
          <p className="text-sm uppercase tracking-[0.3em] text-ink/45">{item.year}</p>
          <h1 className="mt-4 font-display text-5xl font-semibold text-ink">{item.title}</h1>
          <div className="mt-4 flex flex-wrap gap-2">
            {item.genres.map((genre) => (
              <span key={genre} className="rounded-full bg-sand px-3 py-1 text-sm font-semibold text-ink/65">
                {genre}
              </span>
            ))}
          </div>
          <p className="mt-6 max-w-3xl text-base leading-7 text-ink/75">{item.overview ?? item.description}</p>
          <div className="mt-6 grid gap-4 sm:grid-cols-2">
            <div>
              <p className="text-sm uppercase tracking-[0.2em] text-ink/45">Tags</p>
              <p className="mt-2 text-sm text-ink/75">{item.tags.join(", ")}</p>
            </div>
            <div>
              <p className="text-sm uppercase tracking-[0.2em] text-ink/45">Cast</p>
              <p className="mt-2 text-sm text-ink/75">{item.cast_members.join(", ")}</p>
            </div>
          </div>
        </div>
      </section>
      <section className="mt-12 space-y-5">
        <div>
          <p className="text-sm uppercase tracking-[0.3em] text-ink/45">Content-Based Rail</p>
          <h2 className="font-display text-3xl font-semibold text-ink">Similar Items</h2>
        </div>
        <div className="grid gap-5 md:grid-cols-2 xl:grid-cols-4">
          {similar.map((entry) => (
            <ItemCard key={entry.item.id} item={entry.item} recommendation={entry} />
          ))}
        </div>
      </section>
    </AppShell>
  );
}

