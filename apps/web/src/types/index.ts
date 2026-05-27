export type User = {
  id: number;
  email: string;
  full_name: string;
  preferred_genres: string[];
  is_admin: boolean;
};

export type Item = {
  id: number;
  slug: string;
  title: string;
  description: string;
  genres: string[];
  tags: string[];
  cast_members: string[];
  year: number;
  poster_url: string;
  language: string;
  overview?: string | null;
};

export type RecommendationItem = {
  item: Item;
  score: number;
  strategy: string;
  variant_key: string;
  explanation: string;
  reason_codes: string[];
  debug?: Record<string, number> | null;
};

export type RecommendationRail = {
  rail: string;
  items: RecommendationItem[];
};

export type HomeRecommendations = {
  request_id: string;
  variant_key: string;
  rails: RecommendationRail[];
};

export type AnalyticsSummary = {
  totals: Record<string, number>;
  ctr_by_variant: Array<{ key: string; impressions: number; clicks: number; ctr: number }>;
  funnel_by_variant: Array<{
    key: string;
    impressions: number;
    clicks: number;
    saves: number;
    ratings: number;
    hides: number;
    not_interested: number;
    ctr: number;
    save_rate: number;
    rating_rate: number;
    hide_rate: number;
  }>;
  offline_metrics: Record<string, number>;
  experiment_assignment_counts: Record<string, number>;
  recent_training_runs: Array<{
    id: number;
    job_type: string;
    status: string;
    started_at: string;
    completed_at?: string | null;
    metrics: Record<string, number>;
    notes?: string | null;
  }>;
};

export type ExperimentVariantConfig = {
  llm_enabled?: boolean;
  strategy?: string;
  weights?: Record<string, number>;
};

export type ExperimentSummary = {
  key: string;
  name: string;
  description: string;
  status: string;
  assignment_variant?: string | null;
  variants: Array<{
    key: string;
    name: string;
    config: ExperimentVariantConfig;
    is_control: boolean;
  }>;
};

export type AdminExperiment = {
  key: string;
  name: string;
  description: string;
  status: string;
  variants: ExperimentSummary["variants"];
};

export type AdminExperimentsPayload = {
  active_experiment_key: string;
  experiments: AdminExperiment[];
};

export type ExplanationInspection = {
  user_id: number;
  item_id: number;
  variant_key: string;
  title: string;
  explanation: string;
  reason_codes: string[];
  contributions: Record<string, number>;
  excluded: boolean;
};

export type ModelRegistryEntry = {
  id: number;
  model_type: string;
  version: string;
  artifact_path: string;
  metrics: Record<string, number>;
  status: string;
  created_at: string;
};

export type VariantEvaluation = {
  variant_key: string;
  variant_name: string;
  metrics: Record<string, number>;
};
