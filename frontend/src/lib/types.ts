export type Mode = "butterfly" | "genre_swap" | "director_cut";

export const AGENTS = ["enrichment", "analyst", "writer", "critic", "formatter"] as const;
export type AgentName = (typeof AGENTS)[number];

export interface GenerationRequest {
  title: string;
  mode: Mode;
  director?: string;
  target_genre?: string;
  butterfly_change?: string;
  butterfly_moment?: string;
  synopsis?: string;
}

export interface Scores {
  coherence: number;
  creativity: number;
  fidelity: number;
  surprise: number;
  overall: number;
  feedback: string;
  plot_holes: string[];
  passed: boolean;
}

export interface DivergencePoint {
  moment: string;
  original_outcome: string;
  what_if: string;
}

export interface GenerationResult {
  headline: string;
  ending: string;
  word_count: number;
  mode: Mode;
  mode_label: string;
  premise: string;
  film: {
    title: string;
    year: string;
    genre: string;
    original_ending: string;
    source: string;
    source_url: string;
  };
  divergence_points: DivergencePoint[];
  scores: Scores | null;
  score_history: number[];
  revisions: number;
}

export interface Meta {
  model: string;
  /** True when the server has no LLM key and runs the scripted offline demo. */
  offline?: boolean;
  agents: AgentName[];
  modes: { id: Mode; label: string }[];
  directors: { id: string; name: string }[];
  genres: string[];
  limits: { per_hour: number; remaining: number | null };
}

export interface RecentGeneration {
  id: string;
  title: string;
  mode: Mode;
  headline: string | null;
  overall: number | null;
  created_at: string;
}

/** A run of the real pipeline recorded with `make e2e-record`. */
export interface ExampleSummary extends RecentGeneration {
  model: string;
}

export interface StoredGeneration extends RecentGeneration {
  status: "completed" | "failed";
  result: GenerationResult | null;
  error: string | null;
  model: string;
  duration_ms: number;
  revisions: number;
  steps: { agent: AgentName; summary: string; duration_ms: number }[];
}

/** Events streamed by POST /api/generations (Server-Sent Events). */
export type StreamEvent =
  | { event: "start"; data: { id: string; model: string } }
  | {
      event: "step";
      data: {
        agent: AgentName;
        status: "started" | "done" | "failed";
        summary?: string;
        duration_ms?: number;
        revision?: number;
      };
    }
  | { event: "token"; data: { text: string; revision: number } }
  | { event: "source"; data: { title: string; url: string } }
  | { event: "result"; data: { id: string; result: GenerationResult } }
  | { event: "error"; data: { id?: string; message: string } };
