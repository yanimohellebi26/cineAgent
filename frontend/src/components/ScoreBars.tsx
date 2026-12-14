import type { Scores } from "@/lib/types";

const AXES: { key: keyof Pick<Scores, "coherence" | "creativity" | "fidelity" | "surprise">; label: string }[] =
  [
    { key: "coherence", label: "Coherence" },
    { key: "creativity", label: "Creativity" },
    { key: "fidelity", label: "Fidelity" },
    { key: "surprise", label: "Surprise" },
  ];

function tone(score: number) {
  if (score >= 7) return "bg-emerald-400";
  if (score >= 4) return "bg-amber";
  return "bg-red-400";
}

export function ScoreBars({ scores, history }: { scores: Scores; history: number[] }) {
  return (
    <section aria-label="Critic scores" className="space-y-3">
      <div className="flex items-baseline gap-2">
        <span className="text-3xl font-semibold text-amber">{scores.overall.toFixed(1)}</span>
        <span className="text-sm text-muted">/ 10 from the Critic</span>
      </div>
      {history.length > 1 && (
        <p className="text-xs text-muted">
          Draft scores: {history.map((s) => s.toFixed(1)).join(" → ")}
        </p>
      )}
      <dl className="space-y-2">
        {AXES.map(({ key, label }) => (
          <div key={key}>
            <div className="flex justify-between text-xs">
              <dt className="text-muted">{label}</dt>
              <dd>{scores[key].toFixed(1)}</dd>
            </div>
            <div className="mt-1 h-1.5 rounded-full bg-edge">
              <div
                className={`h-1.5 rounded-full ${tone(scores[key])}`}
                style={{ width: `${scores[key] * 10}%` }}
              />
            </div>
          </div>
        ))}
      </dl>
      {scores.feedback && <p className="text-sm italic text-muted">“{scores.feedback}”</p>}
    </section>
  );
}
