"use client";

import { useEffect, useMemo, useState } from "react";
import { useRouter } from "next/navigation";

import { AppShell } from "@/components/app-shell";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import type { Item } from "@/types";

const GENRES = ["Sci-Fi", "Thriller", "Drama", "Mystery", "Action", "Adventure", "Fantasy", "Comedy", "Romance", "Crime", "Horror"];

export default function OnboardingPage() {
  const router = useRouter();
  const { token, refreshUser } = useAuth();
  const [selected, setSelected] = useState<string[]>(["Sci-Fi", "Drama"]);
  const [items, setItems] = useState<Item[]>([]);
  const [likedItemIds, setLikedItemIds] = useState<number[]>([]);
  const [dislikedItemIds, setDislikedItemIds] = useState<number[]>([]);

  const canSubmit = useMemo(() => selected.length >= 2, [selected]);

  useEffect(() => {
    api.listItems().then((response) => setItems(response.items.slice(0, 8)));
  }, []);

  const toggleGenre = (genre: string) => {
    setSelected((current) => (current.includes(genre) ? current.filter((entry) => entry !== genre) : [...current, genre]));
  };

  const toggleItemPreference = (itemId: number, bucket: "like" | "dislike") => {
    if (bucket === "like") {
      setLikedItemIds((current) =>
        current.includes(itemId) ? current.filter((entry) => entry !== itemId) : [...current, itemId]
      );
      setDislikedItemIds((current) => current.filter((entry) => entry !== itemId));
      return;
    }
    setDislikedItemIds((current) =>
      current.includes(itemId) ? current.filter((entry) => entry !== itemId) : [...current, itemId]
    );
    setLikedItemIds((current) => current.filter((entry) => entry !== itemId));
  };

  const submit = async () => {
    if (!token || !canSubmit) {
      return;
    }
    await api.updatePreferences(token, selected, likedItemIds, dislikedItemIds);
    await refreshUser();
    router.push("/home");
  };

  return (
    <AppShell>
      <section className="mx-auto max-w-3xl rounded-[2.5rem] border border-white/80 bg-white/90 p-8 shadow-card">
        <p className="text-sm uppercase tracking-[0.3em] text-ink/45">Cold Start Onboarding</p>
        <h1 className="mt-4 font-display text-5xl font-semibold text-ink">Tell RecForge what to lean into.</h1>
        <p className="mt-3 text-ink/65">
          Pick at least two genres, then like or dislike a few titles so cold-start recommendations have stronger signals than popularity alone.
        </p>
        <div className="mt-8 flex flex-wrap gap-3">
          {GENRES.map((genre) => {
            const active = selected.includes(genre);
            return (
              <button
                key={genre}
                type="button"
                onClick={() => toggleGenre(genre)}
                className={`rounded-full px-4 py-3 text-sm font-semibold transition ${
                  active ? "bg-ink text-white" : "border border-ink/10 bg-sand/60 text-ink"
                }`}
              >
                {genre}
              </button>
            );
          })}
        </div>
        <div className="mt-10">
          <p className="text-sm uppercase tracking-[0.3em] text-ink/45">Optional Taste Calibration</p>
          <div className="mt-4 grid gap-4 md:grid-cols-2">
            {items.map((item) => (
              <div key={item.id} className="rounded-[1.5rem] border border-ink/10 bg-sand/40 p-4">
                <p className="font-display text-xl font-semibold text-ink">{item.title}</p>
                <p className="mt-1 text-sm text-ink/65">{item.genres.join(" · ")}</p>
                <div className="mt-4 flex flex-wrap gap-2">
                  <button
                    type="button"
                    onClick={() => toggleItemPreference(item.id, "like")}
                    className={`rounded-full px-4 py-2 text-xs font-semibold ${
                      likedItemIds.includes(item.id) ? "bg-ink text-white" : "border border-ink/10 bg-white text-ink"
                    }`}
                  >
                    Like this
                  </button>
                  <button
                    type="button"
                    onClick={() => toggleItemPreference(item.id, "dislike")}
                    className={`rounded-full px-4 py-2 text-xs font-semibold ${
                      dislikedItemIds.includes(item.id) ? "bg-ember text-white" : "border border-ink/10 bg-white text-ink"
                    }`}
                  >
                    Not for me
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>
        <button
          type="button"
          onClick={submit}
          disabled={!canSubmit}
          className="mt-8 rounded-full bg-surf px-6 py-3 text-sm font-semibold text-white disabled:opacity-60"
        >
          Save preferences
        </button>
      </section>
    </AppShell>
  );
}
