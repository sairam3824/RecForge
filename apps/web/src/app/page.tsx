import Link from "next/link";
import { ArrowRight, Database, FlaskConical, Sparkles } from "lucide-react";

import { AppShell } from "@/components/app-shell";

export default function LandingPage() {
  return (
    <AppShell>
      <section className="grid items-center gap-10 lg:grid-cols-[1.1fr_0.9fr]">
        <div>
          <p className="text-sm uppercase tracking-[0.35em] text-ink/45">Recommendation Platform MVP</p>
          <h1 className="mt-5 max-w-3xl font-display text-6xl font-semibold leading-[1.02] text-ink">
            Build confidence in every recommendation.
          </h1>
          <p className="mt-6 max-w-2xl text-lg text-ink/70">
            RecForge blends collaborative filtering, FAISS-powered content retrieval, hybrid ranking, and optional
            LLM reranking into a production-style platform with analytics, experiments, and explainability.
          </p>
          <div className="mt-8 flex flex-wrap gap-4">
            <Link href="/login" className="inline-flex items-center gap-2 rounded-full bg-ink px-6 py-3 text-sm font-semibold text-white">
              Explore the app
              <ArrowRight className="h-4 w-4" />
            </Link>
            <Link href="/admin" className="rounded-full border border-ink/15 px-6 py-3 text-sm font-semibold text-ink">
              Open admin dashboard
            </Link>
          </div>
        </div>
        <div className="grid gap-5">
          {[
            {
              icon: Sparkles,
              title: "Hybrid Recommendations",
              body: "Merge collaborative, metadata, popularity, novelty, and recency into one configurable ranker."
            },
            {
              icon: FlaskConical,
              title: "Deterministic Experiments",
              body: "Bucket users into A/B/C variants and compare CTR, saves, and downstream engagement."
            },
            {
              icon: Database,
              title: "Operational ML",
              body: "Train artifacts offline, serve online, inspect explanations, and rebuild indices from the admin panel."
            }
          ].map((entry) => {
            const Icon = entry.icon;
            return (
              <article key={entry.title} className="rounded-[2rem] border border-white/80 bg-white/90 p-6 shadow-card">
                <Icon className="h-8 w-8 text-ember" />
                <h2 className="mt-4 font-display text-2xl font-semibold text-ink">{entry.title}</h2>
                <p className="mt-2 text-sm text-ink/65">{entry.body}</p>
              </article>
            );
          })}
        </div>
      </section>
    </AppShell>
  );
}
