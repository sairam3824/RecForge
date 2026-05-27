"use client";

import { useState } from "react";

import { AppShell } from "@/components/app-shell";
import { ItemCard } from "@/components/item-card";
import { api } from "@/lib/api";
import type { Item } from "@/types";

export default function SearchPage() {
  const [query, setQuery] = useState("");
  const [items, setItems] = useState<Item[]>([]);

  const search = async (event: React.FormEvent) => {
    event.preventDefault();
    const response = await api.listItems(query);
    setItems(response.items);
  };

  return (
    <AppShell>
      <section className="rounded-[2rem] border border-white/80 bg-white/90 p-8 shadow-card">
        <p className="text-sm uppercase tracking-[0.3em] text-ink/45">Catalog Search</p>
        <h1 className="mt-4 font-display text-5xl font-semibold text-ink">Explore the item graph.</h1>
        <p className="mt-3 max-w-2xl text-ink/65">
          Search blends keyword matching with semantic similarity from the content embedding space when artifacts are available.
        </p>
        <form onSubmit={search} className="mt-6 flex flex-col gap-3 sm:flex-row">
          <input
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            placeholder="Search titles, plots, and themes"
            className="flex-1 rounded-full border border-ink/10 bg-sand/60 px-5 py-3 outline-none focus:border-surf"
          />
          <button type="submit" className="rounded-full bg-ink px-6 py-3 text-sm font-semibold text-white">
            Search
          </button>
        </form>
      </section>
      <section className="mt-10 grid gap-5 md:grid-cols-2 xl:grid-cols-4">
        {items.map((item) => (
          <ItemCard key={item.id} item={item} />
        ))}
      </section>
    </AppShell>
  );
}
