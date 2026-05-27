"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";

import { AppShell } from "@/components/app-shell";
import { ItemCard } from "@/components/item-card";
import { LoadingState } from "@/components/loading-state";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import type { Item } from "@/types";

export default function SavedPage() {
  const router = useRouter();
  const { token, loading } = useAuth();
  const [items, setItems] = useState<Item[]>([]);

  useEffect(() => {
    if (loading) {
      return;
    }
    if (!token) {
      router.push("/login");
      return;
    }
    api.savedItems(token).then((response) => setItems(response.items));
  }, [token, loading, router]);

  if (loading) {
    return (
      <AppShell>
        <LoadingState label="Loading saved items..." />
      </AppShell>
    );
  }

  return (
    <AppShell>
      <section className="mb-8 rounded-[2rem] border border-white/80 bg-white/90 p-8 shadow-card">
        <p className="text-sm uppercase tracking-[0.3em] text-ink/45">Library</p>
        <h1 className="mt-4 font-display text-5xl font-semibold text-ink">Your saved list</h1>
      </section>
      <div className="grid gap-5 md:grid-cols-2 xl:grid-cols-4">
        {items.map((item) => (
          <ItemCard key={item.id} item={item} />
        ))}
      </div>
      {items.length === 0 ? (
        <div className="rounded-[2rem] border border-dashed border-ink/20 bg-white/70 p-10 text-center text-ink/60">
          Save a few titles from the home feed to populate this list.
        </div>
      ) : null}
    </AppShell>
  );
}
