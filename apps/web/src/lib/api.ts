import type {
  AdminExperimentsPayload,
  AnalyticsSummary,
  ExperimentSummary,
  ExplanationInspection,
  HomeRecommendations,
  Item,
  ModelRegistryEntry,
  RecommendationItem,
  User,
  VariantEvaluation
} from "@/types";

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

type FetchOptions = {
  method?: "GET" | "POST" | "PUT";
  token?: string | null;
  body?: unknown;
};

export async function apiFetch<T>(path: string, options: FetchOptions = {}): Promise<T> {
  const response = await fetch(`${API_URL}${path}`, {
    method: options.method ?? "GET",
    headers: {
      "Content-Type": "application/json",
      ...(options.token ? { Authorization: `Bearer ${options.token}` } : {})
    },
    body: options.body ? JSON.stringify(options.body) : undefined,
    cache: "no-store"
  });

  if (!response.ok) {
    if (response.status === 401 && options.token) {
      if (typeof window !== "undefined") {
        window.localStorage.removeItem("recforge.token");
        window.localStorage.removeItem("recforge.user");
        window.localStorage.removeItem("recforge.token_issued");
        window.location.href = "/login";
      }
    }
    const errorBody = await response.text();
    let message = `Request failed with ${response.status}`;
    try {
      const parsed = JSON.parse(errorBody);
      message = parsed.detail ?? parsed.message ?? message;
    } catch {
      if (errorBody) message = errorBody;
    }
    throw new Error(message);
  }
  return response.json() as Promise<T>;
}

export const api = {
  register: (payload: { email: string; full_name: string; password: string }) =>
    apiFetch<{ access_token: string; user: User }>("/auth/register", { method: "POST", body: payload }),
  login: (payload: { email: string; password: string }) =>
    apiFetch<{ access_token: string; user: User }>("/auth/login", { method: "POST", body: payload }),
  me: (token: string) => apiFetch<User>("/users/me", { token }),
  updatePreferences: (token: string, preferred_genres: string[], liked_item_ids: number[] = [], disliked_item_ids: number[] = []) =>
    apiFetch<User>("/users/me/preferences", { method: "PUT", token, body: { preferred_genres, liked_item_ids, disliked_item_ids } }),
  listItems: (query = "") => apiFetch<{ items: Item[]; total: number }>(`/items${query ? `?q=${encodeURIComponent(query)}` : ""}`),
  getItem: (id: string) => apiFetch<Item>(`/items/${id}`),
  homeRecommendations: (token: string, debug = false) =>
    apiFetch<HomeRecommendations>(`/recommendations/home?debug=${String(debug)}`, { token }),
  similarItems: (token: string, id: string) =>
    apiFetch<RecommendationItem[]>(`/recommendations/similar/${id}`, { token }),
  recommendationExplanation: (token: string, itemId: number) =>
    apiFetch<{ status: string; detail: string; payload: ExplanationInspection }>(`/recommendations/explanations/${itemId}`, { token }),
  saveInteraction: (token: string, payload: Record<string, unknown>) =>
    apiFetch<{ detail: string }>("/interactions", { method: "POST", token, body: payload }),
  rateItem: (token: string, item_id: number, rating: number, variant_key?: string | null) =>
    apiFetch<{ detail: string }>("/ratings", { method: "POST", token, body: { item_id, rating, variant_key } }),
  savedItems: (token: string) => apiFetch<{ items: Item[]; total: number }>("/users/me/saved", { token }),
  currentExperiment: (token: string) => apiFetch<ExperimentSummary>("/experiments/current", { token }),
  analyticsSummary: (token: string) => apiFetch<AnalyticsSummary>("/analytics/summary", { token }),
  adminSeed: (token: string) => apiFetch("/admin/seed", { method: "POST", token }),
  adminTrain: (token: string) => apiFetch("/admin/train/collaborative", { method: "POST", token }),
  adminRebuildFaiss: (token: string) => apiFetch("/admin/rebuild/faiss", { method: "POST", token }),
  adminExperiments: (token: string) =>
    apiFetch<{ status: string; detail: string; payload: AdminExperimentsPayload }>("/admin/experiments", { token }),
  adminUpdateWeights: (token: string, payload: Record<string, unknown>) =>
    apiFetch("/admin/weights", { method: "POST", token, body: payload }),
  adminCreateExperiment: (token: string, payload: { key: string; name: string; description: string }) =>
    apiFetch("/admin/experiments/create", { method: "POST", token, body: payload }),
  adminUpdateExperimentStatus: (token: string, experimentKey: string, status: string) =>
    apiFetch(`/admin/experiments/${experimentKey}/status`, { method: "POST", token, body: { status } }),
  adminModels: (token: string) =>
    apiFetch<{ status: string; detail: string; payload: { models: ModelRegistryEntry[] } }>("/admin/models", { token }),
  adminVariantEvaluation: (token: string) =>
    apiFetch<{ status: string; detail: string; payload: { experiment_key: string; variants: VariantEvaluation[] } }>("/admin/evaluation/variants", { token }),
  adminInspectExplanation: (token: string, itemId: number, userId?: number) =>
    apiFetch<ExplanationInspection>(`/admin/explanations/${itemId}${userId ? `?user_id=${userId}` : ""}`, { token })
};
