"use client";

import { useState } from "react";
import Link from "next/link";
import { AlertCircle, Bookmark, EyeOff, Sparkles, Star, ThumbsDown } from "lucide-react";

import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { scoreToPercent } from "@/lib/utils";
import type { Item, RecommendationItem } from "@/types";

type ItemCardProps = {
  item: Item;
  recommendation?: RecommendationItem;
  onFeedbackSubmitted?: () => void | Promise<void>;
};

export function ItemCard({ item, recommendation, onFeedbackSubmitted }: ItemCardProps) {
  const { token } = useAuth();
  const [message, setMessage] = useState<string | null>(null);
  const [whyThis, setWhyThis] = useState<string | null>(null);
  const [busyAction, setBusyAction] = useState<string | null>(null);

  const logAction = async (interactionType: string, metadata: Record<string, unknown> = {}) => {
    if (!token) {
      return;
    }
    setBusyAction(interactionType);
    try {
      await api.saveInteraction(token, {
        item_id: item.id,
        interaction_type: interactionType,
        variant_key: recommendation?.variant_key ?? null,
        metadata: {
          source: recommendation?.strategy ?? "catalog",
          genres: item.genres,
          title: item.title,
          ...metadata
        }
      });
      if (onFeedbackSubmitted) {
        await onFeedbackSubmitted();
      }
    } finally {
      setBusyAction(null);
    }
  };

  const saveItem = async () => {
    await logAction("save");
    setMessage("Saved to your list.");
  };

  const rateItem = async (rating: number) => {
    if (!token) {
      return;
    }
    setBusyAction(`rate-${rating}`);
    try {
      await api.rateItem(token, item.id, rating, recommendation?.variant_key ?? null);
      if (onFeedbackSubmitted) {
        await onFeedbackSubmitted();
      }
      setMessage(`Rated ${rating} stars.`);
    } finally {
      setBusyAction(null);
    }
  };

  const fetchWhyThis = async () => {
    if (!token || !recommendation) {
      return;
    }
    setBusyAction("why");
    try {
      const response = await api.recommendationExplanation(token, item.id);
      const payload = response.payload;
      const topSignals = Object.entries(payload.contributions ?? {})
        .filter(([key]) => key !== "hybrid_score")
        .sort((left, right) => Number(right[1]) - Number(left[1]))
        .slice(0, 2)
        .map(([key, value]) => `${key.replaceAll("_", " ")} ${Math.round(Number(value) * 100)}%`)
        .join(" · ");
      setWhyThis(`${payload.explanation}${topSignals ? ` Top signals: ${topSignals}.` : ""}`);
    } finally {
      setBusyAction(null);
    }
  };

  return (
    <article className="group flex h-full flex-col overflow-hidden rounded-[2rem] border border-white/80 bg-white/90 shadow-card transition duration-300 hover:-translate-y-1 hover:shadow-2xl">
      <div className="relative aspect-[3/4] overflow-hidden bg-gradient-to-br from-surf/20 via-white to-ember/20">
        <Link href={`/items/${item.id}`} onClick={() => logAction("click")}>
          <img src={item.poster_url} alt={item.title} className="h-full w-full object-cover transition duration-500 group-hover:scale-105" />
        </Link>
        <div className="absolute left-4 top-4 rounded-full bg-white/85 px-3 py-1 text-xs font-semibold text-ink">
          {item.year}
        </div>
      </div>
      <div className="flex flex-1 flex-col gap-4 p-5">
        <div>
          <div className="mb-2 flex flex-wrap gap-2">
            {item.genres.slice(0, 2).map((genre) => (
              <span key={genre} className="rounded-full bg-sand px-3 py-1 text-xs font-semibold text-ink/70">
                {genre}
              </span>
            ))}
          </div>
          <Link href={`/items/${item.id}`} className="font-display text-xl font-semibold text-ink" onClick={() => logAction("click")}>
            {item.title}
          </Link>
          <p className="mt-2 line-clamp-3 text-sm text-ink/70">{item.overview ?? item.description}</p>
        </div>
        {recommendation ? (
          <div className="rounded-2xl bg-surf/10 p-3 text-sm text-ink/80">
            <p className="font-semibold text-surf">{scoreToPercent(recommendation.score)}</p>
            <p>{recommendation.explanation}</p>
          </div>
        ) : null}
        {whyThis ? (
          <div className="rounded-2xl border border-ink/10 bg-white/80 p-3 text-sm text-ink/75">
            <p className="font-semibold text-ink">Why this recommendation?</p>
            <p className="mt-1">{whyThis}</p>
          </div>
        ) : null}
        {message ? <p className="rounded-2xl bg-pine/10 px-3 py-2 text-sm text-pine">{message}</p> : null}
        <div className="mt-auto flex items-center justify-between gap-2">
          <button
            type="button"
            onClick={saveItem}
            className="inline-flex items-center gap-2 rounded-full border border-ink/10 px-4 py-2 text-sm font-semibold text-ink transition hover:bg-sand disabled:opacity-60"
            disabled={Boolean(busyAction)}
          >
            <Bookmark className="h-4 w-4" />
            Save
          </button>
          <div className="flex gap-1">
            {[1, 2, 3, 4, 5].map((rating) => (
              <button
                key={rating}
                type="button"
                onClick={() => rateItem(rating)}
                title={`Rate ${rating} star${rating > 1 ? "s" : ""}`}
                className={`inline-flex items-center gap-1 rounded-full px-2.5 py-2 text-sm font-semibold disabled:opacity-60 ${
                  rating >= 4
                    ? "bg-ink text-white"
                    : rating === 3
                      ? "bg-ink/70 text-white"
                      : "bg-ink/40 text-white"
                }`}
                disabled={Boolean(busyAction)}
              >
                <Star className="h-3.5 w-3.5" />
                {rating}
              </button>
            ))}
          </div>
        </div>
        {recommendation ? (
          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              onClick={fetchWhyThis}
              className="inline-flex items-center gap-2 rounded-full border border-ink/10 px-3 py-2 text-xs font-semibold text-ink/80"
              disabled={Boolean(busyAction)}
            >
              <Sparkles className="h-3.5 w-3.5" />
              Why this?
            </button>
            <button
              type="button"
              onClick={async () => {
                await logAction("not_interested");
                setMessage("We will show fewer picks like this.");
              }}
              className="inline-flex items-center gap-2 rounded-full border border-ink/10 px-3 py-2 text-xs font-semibold text-ink/80"
              disabled={Boolean(busyAction)}
            >
              <ThumbsDown className="h-3.5 w-3.5" />
              Not interested
            </button>
            <button
              type="button"
              onClick={async () => {
                await logAction("show_less_like_this");
                setMessage("We will tone down similar genres.");
              }}
              className="inline-flex items-center gap-2 rounded-full border border-ink/10 px-3 py-2 text-xs font-semibold text-ink/80"
              disabled={Boolean(busyAction)}
            >
              <AlertCircle className="h-3.5 w-3.5" />
              Show less like this
            </button>
            <button
              type="button"
              onClick={async () => {
                await logAction("hide");
                setMessage("Hidden from your feed.");
              }}
              className="inline-flex items-center gap-2 rounded-full border border-ink/10 px-3 py-2 text-xs font-semibold text-ink/80"
              disabled={Boolean(busyAction)}
            >
              <EyeOff className="h-3.5 w-3.5" />
              Hide
            </button>
          </div>
        ) : null}
      </div>
    </article>
  );
}
