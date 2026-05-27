"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";

import { AppShell } from "@/components/app-shell";
import { LoadingState } from "@/components/loading-state";
import { RailSection } from "@/components/rail-section";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import type { HomeRecommendations } from "@/types";

export default function HomePage() {
  const router = useRouter();
  const { token, user, loading } = useAuth();
  const [data, setData] = useState<HomeRecommendations | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadFeed = async (authToken: string) => {
    const response = await api.homeRecommendations(authToken);
    setData(response);
  };

  useEffect(() => {
    if (loading) {
      return;
    }
    if (!token) {
      router.push("/login");
      return;
    }
    if (user && user.preferred_genres.length === 0) {
      router.push("/onboarding");
      return;
    }
    loadFeed(token).catch((nextError) => setError(nextError instanceof Error ? nextError.message : "Unable to load recommendations"));
  }, [token, user, loading, router]);

  if (loading || !data && !error) {
    return (
      <AppShell>
        <LoadingState label="Computing your home feed..." />
      </AppShell>
    );
  }

  return (
    <AppShell>
      <section className="mb-10 rounded-[2.5rem] border border-white/70 bg-white/90 p-8 shadow-card">
        <p className="text-sm uppercase tracking-[0.3em] text-ink/45">Personalized Feed</p>
        <div className="mt-4 flex flex-wrap items-end justify-between gap-4">
          <div>
            <h1 className="font-display text-5xl font-semibold text-ink">Top picks, tuned for your taste.</h1>
            <p className="mt-3 max-w-2xl text-ink/65">
              Your current experiment variant is <span className="font-semibold text-surf">{data?.variant_key ?? "n/a"}</span>.
            </p>
          </div>
        </div>
      </section>
      {error ? <p className="rounded-3xl bg-red-50 p-5 text-red-700">{error}</p> : null}
      {data && data.rails.every((rail) => rail.items.length === 0) ? (
        <div className="rounded-[2rem] border border-white/70 bg-white/90 p-10 text-center shadow-card">
          <h2 className="font-display text-2xl font-semibold text-ink">No recommendations yet</h2>
          <p className="mt-3 text-sm text-ink/65">
            Rate a few items or update your genre preferences to help us personalize your feed.
          </p>
        </div>
      ) : (
        <div className="space-y-12">
          {data?.rails.map((rail) => (
            <RailSection key={rail.rail} rail={rail} onFeedbackSubmitted={token ? () => loadFeed(token) : undefined} />
          ))}
        </div>
      )}
    </AppShell>
  );
}
