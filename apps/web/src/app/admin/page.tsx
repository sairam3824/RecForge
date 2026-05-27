"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { Bot, DatabaseZap, FlaskConical, RefreshCcw, Sparkles, TrendingUp } from "lucide-react";

import { AdminChart } from "@/components/admin-chart";
import { AppShell } from "@/components/app-shell";
import { LoadingState } from "@/components/loading-state";
import { MetricCard } from "@/components/metric-card";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { titleCase } from "@/lib/utils";
import type {
  AdminExperimentsPayload,
  AnalyticsSummary,
  ExperimentSummary,
  ExplanationInspection,
  ModelRegistryEntry,
  VariantEvaluation
} from "@/types";

function formatPercent(value: number) {
  return `${Math.round(value * 100)}%`;
}

function formatMetricValue(key: string, value: number) {
  const percentLikeMetric = ["precision", "recall", "ndcg", "coverage", "diversity", "novelty", "ctr", "rate"].some((token) =>
    key.toLowerCase().includes(token)
  );
  if (percentLikeMetric) {
    return formatPercent(value);
  }
  return value.toFixed(value < 10 ? 3 : 1).replace(/\.?0+$/, "");
}

function formatWeightPayload(variantKey: string, weights: Record<string, number>) {
  return {
    variant_key: variantKey,
    collaborative: Number(weights.collaborative ?? 0),
    content: Number(weights.content ?? 0),
    popularity: Number(weights.popularity ?? 0),
    recency: Number(weights.recency ?? 0),
    genre_overlap: Number(weights.genre_overlap ?? 0),
    novelty: Number(weights.novelty ?? 0)
  };
}

export default function AdminPage() {
  const router = useRouter();
  const { token, user, loading } = useAuth();
  const [analytics, setAnalytics] = useState<AnalyticsSummary | null>(null);
  const [experiment, setExperiment] = useState<ExperimentSummary | null>(null);
  const [experimentsPayload, setExperimentsPayload] = useState<AdminExperimentsPayload | null>(null);
  const [models, setModels] = useState<ModelRegistryEntry[]>([]);
  const [variantEvaluations, setVariantEvaluations] = useState<VariantEvaluation[]>([]);
  const [actionState, setActionState] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [weightDrafts, setWeightDrafts] = useState<Record<string, Record<string, number>>>({});
  const [newExperiment, setNewExperiment] = useState({
    key: "home_feed_v2",
    name: "Home Feed Variant Test",
    description: "Follow-up comparison for tuning weight balance and reranking."
  });
  const [inspectorUserId, setInspectorUserId] = useState("2");
  const [inspectorItemId, setInspectorItemId] = useState("1");
  const [inspection, setInspection] = useState<ExplanationInspection | null>(null);

  const loadDashboard = async (authToken: string) => {
    setError(null);
    try {
      const [analyticsData, experimentData, experimentsData, modelsData, evaluationData] = await Promise.all([
        api.analyticsSummary(authToken),
        api.currentExperiment(authToken),
        api.adminExperiments(authToken),
        api.adminModels(authToken),
        api.adminVariantEvaluation(authToken)
      ]);
      setAnalytics(analyticsData);
      setExperiment(experimentData);
      setExperimentsPayload(experimentsData.payload);
      setModels(modelsData.payload.models);
      setVariantEvaluations(evaluationData.payload.variants);
      setWeightDrafts(
        Object.fromEntries(
          experimentData.variants.map((variant) => [variant.key, { ...(variant.config.weights ?? {}) }])
        )
      );
    } catch (nextError) {
      setError(nextError instanceof Error ? nextError.message : "Unable to load admin dashboard");
    }
  };

  useEffect(() => {
    if (loading) {
      return;
    }
    if (!token) {
      router.push("/login");
      return;
    }
    if (!user?.is_admin) {
      router.push("/home");
      return;
    }
    loadDashboard(token);
  }, [token, user, loading, router]);

  if (error && (!analytics || !experiment)) {
    return (
      <AppShell>
        <section className="rounded-[2rem] bg-red-50 px-6 py-5 text-sm font-medium text-red-700">{error}</section>
      </AppShell>
    );
  }

  if (!analytics || !experiment || !experimentsPayload) {
    return (
      <AppShell>
        <LoadingState label="Loading admin analytics..." />
      </AppShell>
    );
  }

  const runAction = async (action: "seed" | "train" | "faiss") => {
    if (!token) {
      return;
    }
    setActionState(action);
    setError(null);
    try {
      if (action === "seed") {
        await api.adminSeed(token);
      }
      if (action === "train") {
        await api.adminTrain(token);
      }
      if (action === "faiss") {
        await api.adminRebuildFaiss(token);
      }
      await loadDashboard(token);
    } catch (nextError) {
      setError(nextError instanceof Error ? nextError.message : "Admin action failed");
    } finally {
      setActionState(null);
    }
  };

  const saveWeights = async (variantKey: string) => {
    if (!token) {
      return;
    }
    setActionState(`weights-${variantKey}`);
    try {
      await api.adminUpdateWeights(token, formatWeightPayload(variantKey, weightDrafts[variantKey] ?? {}));
      await loadDashboard(token);
    } catch (nextError) {
      setError(nextError instanceof Error ? nextError.message : "Unable to update weights");
    } finally {
      setActionState(null);
    }
  };

  const createExperiment = async () => {
    if (!token) {
      return;
    }
    setActionState("create-experiment");
    try {
      await api.adminCreateExperiment(token, newExperiment);
      await loadDashboard(token);
    } catch (nextError) {
      setError(nextError instanceof Error ? nextError.message : "Unable to create experiment");
    } finally {
      setActionState(null);
    }
  };

  const updateStatus = async (experimentKey: string, status: string) => {
    if (!token) {
      return;
    }
    setActionState(`status-${experimentKey}-${status}`);
    try {
      await api.adminUpdateExperimentStatus(token, experimentKey, status);
      await loadDashboard(token);
    } catch (nextError) {
      setError(nextError instanceof Error ? nextError.message : "Unable to update experiment status");
    } finally {
      setActionState(null);
    }
  };

  const inspectExplanation = async () => {
    if (!token) {
      return;
    }
    setActionState("inspect");
    try {
      const payload = await api.adminInspectExplanation(token, Number(inspectorItemId), Number(inspectorUserId));
      setInspection(payload);
    } catch (nextError) {
      setError(nextError instanceof Error ? nextError.message : "Unable to inspect explanation");
    } finally {
      setActionState(null);
    }
  };

  const summaryCards = [
    { label: "Users", value: analytics.totals.users, hint: "Registered accounts across demo and seeded profiles." },
    { label: "Items", value: analytics.totals.items, hint: "Catalog entries available for ranking and retrieval." },
    { label: "Ratings", value: analytics.totals.ratings, hint: "Explicit feedback powering collaborative filtering." },
    { label: "Impressions", value: analytics.totals.impressions, hint: "Recommendation exposures logged by rail." },
    { label: "Clicks", value: analytics.totals.clicks ?? 0, hint: "Primary online engagement signal for CTR tracking." },
    { label: "Saves", value: analytics.totals.saves ?? 0, hint: "High-intent signal for future ranking improvements." }
  ];

  const offlineMetricCards = Object.entries(analytics.offline_metrics).sort(([left], [right]) => left.localeCompare(right));
  const activeExperimentRecord = experimentsPayload.experiments.find((entry) => entry.key === experimentsPayload.active_experiment_key);

  return (
    <AppShell>
      <section className="mb-10 flex flex-wrap items-end justify-between gap-6 rounded-[2.5rem] border border-white/80 bg-white/90 p-8 shadow-card">
        <div>
          <p className="text-sm uppercase tracking-[0.3em] text-ink/45">Operations Console</p>
          <h1 className="mt-4 font-display text-5xl font-semibold text-ink">Recommendation health at a glance.</h1>
          <p className="mt-3 max-w-2xl text-ink/65">
            Operate the ranking stack, compare variants, inspect explanations, and tune experiments without leaving the UI.
          </p>
        </div>
        <div className="flex flex-wrap gap-3">
          <button
            onClick={() => runAction("seed")}
            className="rounded-full border border-ink/10 px-5 py-3 text-sm font-semibold text-ink"
            disabled={Boolean(actionState)}
          >
            Seed data
          </button>
          <button
            onClick={() => runAction("train")}
            className="inline-flex items-center gap-2 rounded-full bg-ink px-5 py-3 text-sm font-semibold text-white disabled:opacity-70"
            disabled={Boolean(actionState)}
          >
            <Sparkles className="h-4 w-4" />
            {actionState === "train" ? "Training..." : "Train models"}
          </button>
          <button
            onClick={() => runAction("faiss")}
            className="inline-flex items-center gap-2 rounded-full bg-surf px-5 py-3 text-sm font-semibold text-white disabled:opacity-70"
            disabled={Boolean(actionState)}
          >
            <DatabaseZap className="h-4 w-4" />
            {actionState === "faiss" ? "Rebuilding..." : "Rebuild FAISS"}
          </button>
        </div>
      </section>

      {error ? <div className="mb-8 rounded-[2rem] bg-red-50 px-5 py-4 text-sm font-medium text-red-700">{error}</div> : null}

      <section className="grid gap-5 md:grid-cols-2 xl:grid-cols-3">
        {summaryCards.map((card) => (
          <MetricCard key={card.label} label={card.label} value={card.value} hint={card.hint} />
        ))}
      </section>

      <section className="mt-10 grid gap-6 xl:grid-cols-2">
        <AdminChart data={analytics.ctr_by_variant} dataKey="ctr" color="#4c8da8" title="CTR by Variant" />
        <AdminChart
          data={analytics.funnel_by_variant.map((entry) => ({ key: entry.key, value: entry.save_rate }))}
          dataKey="value"
          color="#5f7d66"
          title="Save Rate by Variant"
        />
      </section>

      <section className="mt-10 grid gap-6 lg:grid-cols-[1.2fr_0.8fr]">
        <article className="rounded-[2rem] border border-white/80 bg-white/90 p-6 shadow-card">
          <div className="flex items-center gap-3">
            <TrendingUp className="h-5 w-5 text-surf" />
            <p className="text-sm uppercase tracking-[0.3em] text-ink/45">Offline Metrics</p>
          </div>
          <div className="mt-5 grid gap-4 sm:grid-cols-2">
            {offlineMetricCards.map(([key, value]) => (
              <div key={key} className="rounded-2xl bg-sand/70 p-4">
                <p className="text-xs uppercase tracking-[0.2em] text-ink/45">{key}</p>
                <p className="mt-2 text-2xl font-semibold text-ink">{formatMetricValue(key, Number(value))}</p>
              </div>
            ))}
          </div>
        </article>
        <article className="rounded-[2rem] border border-white/80 bg-white/90 p-6 shadow-card">
          <div className="flex items-center gap-3">
            <Bot className="h-5 w-5 text-ember" />
            <p className="text-sm uppercase tracking-[0.3em] text-ink/45">Active Experiment</p>
          </div>
          <h2 className="mt-4 font-display text-3xl font-semibold text-ink">{experiment.name}</h2>
          <p className="mt-2 text-sm text-ink/65">{experiment.description}</p>
          <div className="mt-5 space-y-3">
            {experiment.variants.map((variant) => (
              <div key={variant.key} className="rounded-[1.5rem] border border-surf/10 bg-surf/10 p-4">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div>
                    <p className="font-semibold text-ink">
                      {variant.key}: {variant.name}
                    </p>
                    <p className="mt-1 text-sm text-ink/65">
                      Strategy: {variant.config.strategy ?? "hybrid"} · LLM rerank: {variant.config.llm_enabled ? "On" : "Off"}
                    </p>
                  </div>
                  <span className="rounded-full bg-white/80 px-3 py-1 text-xs font-semibold uppercase tracking-[0.2em] text-ink/60">
                    {variant.is_control ? "Control" : "Variant"}
                  </span>
                </div>
                <div className="mt-4 grid gap-2 sm:grid-cols-2">
                  {Object.entries(weightDrafts[variant.key] ?? variant.config.weights ?? {}).map(([weightKey, weightValue]) => (
                    <label key={weightKey} className="rounded-2xl bg-white/70 px-3 py-3 text-sm text-ink/70">
                      <span className="mb-2 block font-semibold text-ink">{titleCase(weightKey)}</span>
                      <input
                        type="number"
                        step="0.01"
                        min="0"
                        max="1"
                        value={weightValue}
                        onChange={(event) =>
                          setWeightDrafts((current) => ({
                            ...current,
                            [variant.key]: {
                              ...(current[variant.key] ?? {}),
                              [weightKey]: Number(event.target.value)
                            }
                          }))
                        }
                        className="w-full rounded-xl border border-ink/10 bg-white px-3 py-2 outline-none focus:border-surf"
                      />
                    </label>
                  ))}
                </div>
                <button
                  type="button"
                  onClick={() => saveWeights(variant.key)}
                  className="mt-4 rounded-full bg-ink px-4 py-2 text-sm font-semibold text-white disabled:opacity-60"
                  disabled={Boolean(actionState)}
                >
                  {actionState === `weights-${variant.key}` ? "Saving..." : `Save ${variant.key} Weights`}
                </button>
              </div>
            ))}
          </div>
        </article>
      </section>

      <section className="mt-10 grid gap-6 xl:grid-cols-2">
        <article className="rounded-[2rem] border border-white/80 bg-white/90 p-6 shadow-card">
          <div className="flex items-center gap-3">
            <FlaskConical className="h-5 w-5 text-ember" />
            <p className="text-sm uppercase tracking-[0.3em] text-ink/45">Experiment Controls</p>
          </div>
          <div className="mt-5 space-y-4">
            {experimentsPayload.experiments.map((entry) => (
              <div key={entry.key} className="rounded-[1.5rem] border border-ink/10 bg-sand/30 p-4">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <p className="font-semibold text-ink">
                      {entry.name} <span className="text-ink/45">({entry.key})</span>
                    </p>
                    <p className="mt-1 text-sm text-ink/65">{entry.description}</p>
                  </div>
                  <span className="rounded-full bg-white/80 px-3 py-1 text-xs font-semibold uppercase tracking-[0.2em] text-ink/60">
                    {entry.status}
                  </span>
                </div>
                <div className="mt-4 flex flex-wrap gap-2">
                  <button
                    type="button"
                    onClick={() => updateStatus(entry.key, "active")}
                    className="rounded-full bg-ink px-4 py-2 text-xs font-semibold text-white disabled:opacity-60"
                    disabled={Boolean(actionState)}
                  >
                    Activate
                  </button>
                  <button
                    type="button"
                    onClick={() => updateStatus(entry.key, "paused")}
                    className="rounded-full border border-ink/10 px-4 py-2 text-xs font-semibold text-ink disabled:opacity-60"
                    disabled={Boolean(actionState)}
                  >
                    Pause
                  </button>
                </div>
              </div>
            ))}
          </div>
          <div className="mt-6 rounded-[1.5rem] border border-ink/10 bg-white/70 p-4">
            <p className="font-semibold text-ink">Create Follow-up Experiment</p>
            <div className="mt-4 grid gap-3">
              <input
                value={newExperiment.key}
                onChange={(event) => setNewExperiment((current) => ({ ...current, key: event.target.value }))}
                className="rounded-xl border border-ink/10 bg-white px-4 py-3 outline-none focus:border-surf"
                placeholder="experiment key"
              />
              <input
                value={newExperiment.name}
                onChange={(event) => setNewExperiment((current) => ({ ...current, name: event.target.value }))}
                className="rounded-xl border border-ink/10 bg-white px-4 py-3 outline-none focus:border-surf"
                placeholder="experiment name"
              />
              <textarea
                value={newExperiment.description}
                onChange={(event) => setNewExperiment((current) => ({ ...current, description: event.target.value }))}
                className="min-h-28 rounded-xl border border-ink/10 bg-white px-4 py-3 outline-none focus:border-surf"
                placeholder="what does this experiment test?"
              />
            </div>
            <button
              type="button"
              onClick={createExperiment}
              className="mt-4 rounded-full bg-surf px-4 py-2 text-sm font-semibold text-white disabled:opacity-60"
              disabled={Boolean(actionState)}
            >
              {actionState === "create-experiment" ? "Creating..." : "Create Experiment"}
            </button>
          </div>
        </article>

        <article className="rounded-[2rem] border border-white/80 bg-white/90 p-6 shadow-card">
          <div className="flex items-center gap-3">
            <Sparkles className="h-5 w-5 text-surf" />
            <p className="text-sm uppercase tracking-[0.3em] text-ink/45">Explanation Inspector</p>
          </div>
          <div className="mt-5 grid gap-3 sm:grid-cols-2">
            <input
              value={inspectorUserId}
              onChange={(event) => setInspectorUserId(event.target.value)}
              className="rounded-xl border border-ink/10 bg-white px-4 py-3 outline-none focus:border-surf"
              placeholder="User ID"
            />
            <input
              value={inspectorItemId}
              onChange={(event) => setInspectorItemId(event.target.value)}
              className="rounded-xl border border-ink/10 bg-white px-4 py-3 outline-none focus:border-surf"
              placeholder="Item ID"
            />
          </div>
          <button
            type="button"
            onClick={inspectExplanation}
            className="mt-4 rounded-full bg-ink px-4 py-2 text-sm font-semibold text-white disabled:opacity-60"
            disabled={Boolean(actionState)}
          >
            {actionState === "inspect" ? "Inspecting..." : "Inspect Explanation"}
          </button>
          {inspection ? (
            <div className="mt-5 rounded-[1.5rem] bg-sand/40 p-4">
              <p className="font-semibold text-ink">
                {inspection.title} for user {inspection.user_id} · variant {inspection.variant_key}
              </p>
              <p className="mt-2 text-sm text-ink/70">{inspection.explanation}</p>
              <p className="mt-3 text-xs uppercase tracking-[0.2em] text-ink/45">Reason Codes</p>
              <div className="mt-2 flex flex-wrap gap-2">
                {inspection.reason_codes.map((code) => (
                  <span key={code} className="rounded-full bg-white px-3 py-1 text-xs font-semibold text-ink/70">
                    {titleCase(code)}
                  </span>
                ))}
              </div>
              <div className="mt-4 grid gap-2 sm:grid-cols-2">
                {Object.entries(inspection.contributions).map(([key, value]) => (
                  <div key={key} className="rounded-xl bg-white px-3 py-2 text-sm text-ink/75">
                    <span className="font-semibold text-ink">{titleCase(key)}</span>: {formatMetricValue(key, Number(value))}
                  </div>
                ))}
              </div>
              {inspection.excluded ? (
                <p className="mt-3 text-sm font-medium text-ember">This item is currently suppressed or excluded from the active feed.</p>
              ) : null}
            </div>
          ) : null}
        </article>
      </section>

      <section className="mt-10 grid gap-6 xl:grid-cols-2">
        <article className="rounded-[2rem] border border-white/80 bg-white/90 p-6 shadow-card">
          <div className="flex items-center gap-3">
            <TrendingUp className="h-5 w-5 text-pine" />
            <p className="text-sm uppercase tracking-[0.3em] text-ink/45">Variant Comparison</p>
          </div>
          <div className="mt-5 space-y-3">
            {variantEvaluations.map((variant) => (
              <div key={variant.variant_key} className="rounded-[1.5rem] border border-ink/10 bg-sand/30 p-4">
                <p className="font-semibold text-ink">
                  {variant.variant_key}: {variant.variant_name}
                </p>
                <div className="mt-3 grid gap-2 sm:grid-cols-2">
                  {Object.entries(variant.metrics).map(([metricKey, metricValue]) => (
                    <div key={metricKey} className="rounded-xl bg-white px-3 py-2 text-sm text-ink/70">
                      <span className="font-semibold text-ink">{titleCase(metricKey)}</span>: {formatMetricValue(metricKey, Number(metricValue))}
                    </div>
                  ))}
                </div>
              </div>
            ))}
          </div>
        </article>

        <article className="rounded-[2rem] border border-white/80 bg-white/90 p-6 shadow-card">
          <div className="flex items-center gap-3">
            <DatabaseZap className="h-5 w-5 text-surf" />
            <p className="text-sm uppercase tracking-[0.3em] text-ink/45">Model Registry</p>
          </div>
          <div className="mt-5 overflow-x-auto">
            <table className="min-w-full text-left text-sm">
              <thead>
                <tr className="border-b border-ink/10 text-ink/50">
                  <th className="pb-3 pr-6">Type</th>
                  <th className="pb-3 pr-6">Version</th>
                  <th className="pb-3 pr-6">Artifact</th>
                  <th className="pb-3 pr-6">Status</th>
                </tr>
              </thead>
              <tbody>
                {models.map((model) => (
                  <tr key={model.id} className="border-b border-ink/5">
                    <td className="py-3 pr-6 font-semibold text-ink">{model.model_type}</td>
                    <td className="py-3 pr-6">{model.version}</td>
                    <td className="py-3 pr-6 text-ink/65">{model.artifact_path}</td>
                    <td className="py-3 pr-6">{model.status}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </article>
      </section>

      <section className="mt-10 rounded-[2rem] border border-white/80 bg-white/90 p-6 shadow-card">
        <div className="flex items-center gap-3">
          <RefreshCcw className="h-5 w-5 text-pine" />
          <p className="text-sm uppercase tracking-[0.3em] text-ink/45">Recent Training Runs</p>
        </div>
        <div className="mt-5 overflow-x-auto">
          <table className="min-w-full text-left text-sm">
            <thead>
              <tr className="border-b border-ink/10 text-ink/50">
                <th className="pb-3 pr-6">Run</th>
                <th className="pb-3 pr-6">Job</th>
                <th className="pb-3 pr-6">Status</th>
                <th className="pb-3 pr-6">Started</th>
                <th className="pb-3 pr-6">Completed</th>
                <th className="pb-3 pr-6">Headline Metrics</th>
              </tr>
            </thead>
            <tbody>
              {analytics.recent_training_runs.map((run) => (
                <tr key={run.id} className="border-b border-ink/5">
                  <td className="py-3 pr-6 font-semibold text-ink">{run.id}</td>
                  <td className="py-3 pr-6">{run.job_type}</td>
                  <td className="py-3 pr-6">{run.status}</td>
                  <td className="py-3 pr-6">{new Date(run.started_at).toLocaleString()}</td>
                  <td className="py-3 pr-6">{run.completed_at ? new Date(run.completed_at).toLocaleString() : "Running"}</td>
                  <td className="py-3 pr-6 text-ink/65">
                    {Object.entries(run.metrics)
                      .slice(0, 3)
                      .map(([key, value]) => `${titleCase(key)} ${formatMetricValue(key, Number(value))}`)
                      .join(" · ")}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      {activeExperimentRecord ? (
        <section className="mt-10 rounded-[2rem] border border-white/80 bg-white/90 p-6 shadow-card">
          <p className="text-sm uppercase tracking-[0.3em] text-ink/45">Funnel by Variant</p>
          <div className="mt-5 grid gap-4 md:grid-cols-3">
            {analytics.funnel_by_variant.map((entry) => (
              <div key={entry.key} className="rounded-[1.5rem] bg-sand/40 p-4">
                <p className="font-semibold text-ink">{entry.key}</p>
                <p className="mt-2 text-sm text-ink/70">CTR {formatPercent(entry.ctr)}</p>
                <p className="text-sm text-ink/70">Save rate {formatPercent(entry.save_rate)}</p>
                <p className="text-sm text-ink/70">Rating rate {formatPercent(entry.rating_rate)}</p>
                <p className="text-sm text-ink/70">Hide rate {formatPercent(entry.hide_rate)}</p>
              </div>
            ))}
          </div>
        </section>
      ) : null}
    </AppShell>
  );
}
