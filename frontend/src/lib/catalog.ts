import type { AgentName, Mode } from "./types";

export const MODES: { id: Mode; label: string; blurb: string; icon: string }[] = [
  {
    id: "butterfly",
    label: "Butterfly Effect",
    blurb: "Change one moment and follow the consequences.",
    icon: "🦋",
  },
  {
    id: "genre_swap",
    label: "Genre Swap",
    blurb: "Same characters, the ending in another genre.",
    icon: "🎭",
  },
  {
    id: "director_cut",
    label: "Director's Cut",
    blurb: "The ending as a famous director would shoot it.",
    icon: "🎬",
  },
];

/** Used until /api/meta answers (kept in sync with backend/app/agents/catalog.py). */
export const FALLBACK_DIRECTORS = [
  { id: "nolan", name: "Christopher Nolan" },
  { id: "tarantino", name: "Quentin Tarantino" },
  { id: "wes_anderson", name: "Wes Anderson" },
  { id: "miyazaki", name: "Hayao Miyazaki" },
  { id: "kubrick", name: "Stanley Kubrick" },
  { id: "villeneuve", name: "Denis Villeneuve" },
  { id: "coppola", name: "Francis Ford Coppola" },
  { id: "lynch", name: "David Lynch" },
];

export const FALLBACK_GENRES = [
  "horror",
  "comedy",
  "romance",
  "science fiction",
  "thriller",
  "musical",
  "western",
  "film noir",
  "fairy tale",
  "documentary",
];

export const AGENT_INFO: Record<AgentName, { label: string; role: string }> = {
  enrichment: { label: "Context", role: "Finds the film on Wikipedia and extracts the facts" },
  analyst: { label: "Story Analyst", role: "Maps the acts and plans the new ending" },
  writer: { label: "Writer", role: "Writes the ending, streamed live" },
  critic: { label: "Critic", role: "Scores it and sends it back if it is weak" },
  formatter: { label: "Formatter", role: "Assembles the final result" },
};

export const EXAMPLES = [
  { title: "The Matrix", mode: "butterfly" as Mode, change: "Neo takes the blue pill" },
  { title: "Titanic", mode: "genre_swap" as Mode, genre: "comedy" },
  { title: "Spirited Away", mode: "director_cut" as Mode, director: "lynch" },
];
