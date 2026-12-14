"use client";

import Link from "next/link";
import { useState } from "react";
import type { GenerationResult } from "@/lib/types";
import { ScoreBars } from "./ScoreBars";

/** Split "# Title\n\nbody" into its parts (the title line may still be streaming). */
export function splitDraft(draft: string): { title: string; body: string } {
  if (!draft.startsWith("#")) return { title: "", body: draft };
  const newline = draft.indexOf("\n");
  if (newline === -1) return { title: draft.replace(/^#+\s*/, ""), body: "" };
  return { title: draft.slice(0, newline).replace(/^#+\s*/, ""), body: draft.slice(newline + 1) };
}

function Prose({ text, streaming }: { text: string; streaming: boolean }) {
  const paragraphs = text.trim().split(/\n{2,}/).filter(Boolean);
  return (
    <div className="space-y-4 font-serif text-[1.06rem] leading-relaxed text-[#e8e4ee]">
      {paragraphs.map((p, i) => (
        <p key={i} className={streaming && i === paragraphs.length - 1 ? "cursor" : undefined}>
          {p}
        </p>
      ))}
      {streaming && paragraphs.length === 0 && <p className="cursor" />}
    </div>
  );
}

export function StreamingDraft({ draft, revision }: { draft: string; revision: number }) {
  const { title, body } = splitDraft(draft);
  return (
    <article className="space-y-4" aria-live="polite" aria-busy="true">
      <p className="text-xs uppercase tracking-widest text-amber">
        {revision > 0 ? `Revision ${revision} — rewriting after the critique` : "Writing…"}
      </p>
      {title && <h2 className="font-serif text-3xl font-semibold">{title}</h2>}
      <Prose text={body} streaming />
    </article>
  );
}

export function EndingResult({ result, id }: { result: GenerationResult; id?: string }) {
  const [copied, setCopied] = useState(false);

  async function copy() {
    await navigator.clipboard.writeText(`# ${result.headline}\n\n${result.ending}`);
    setCopied(true);
    setTimeout(() => setCopied(false), 1500);
  }

  return (
    <div className="space-y-8">
      <article className="space-y-5">
        <div className="space-y-2">
          <p className="text-xs uppercase tracking-widest text-amber">{result.mode_label}</p>
          <h2 className="font-serif text-3xl font-semibold">{result.headline}</h2>
          <p className="text-sm text-muted">
            <em>{result.film.title}</em>
            {result.film.year && ` (${result.film.year})`} — {result.premise}
          </p>
        </div>
        <Prose text={result.ending} streaming={false} />
        <div className="flex flex-wrap gap-4 border-t border-edge pt-4 text-sm">
          <button type="button" onClick={copy} className="text-amber hover:underline">
            {copied ? "Copied" : "Copy text"}
          </button>
          {id && (
            <Link href={`/g/${id}`} className="text-amber hover:underline">
              Permalink
            </Link>
          )}
          {result.film.source_url && (
            <a href={result.film.source_url} className="text-muted hover:text-white">
              Source: Wikipedia
            </a>
          )}
          <span className="text-muted">{result.word_count} words</span>
        </div>
        {result.film.original_ending && (
          <details className="rounded-lg border border-edge p-3 text-sm">
            <summary className="cursor-pointer text-muted">How the film really ends</summary>
            <p className="mt-2 text-muted">{result.film.original_ending}</p>
          </details>
        )}
      </article>
      <aside className="space-y-5">
        {result.scores && <ScoreBars scores={result.scores} history={result.score_history} />}
        {result.scores && result.scores.plot_holes.length > 0 && (
          <div className="text-sm">
            <p className="mb-1 font-medium">Plot holes flagged</p>
            <ul className="list-disc space-y-1 pl-5 text-muted">
              {result.scores.plot_holes.map((hole) => (
                <li key={hole}>{hole}</li>
              ))}
            </ul>
          </div>
        )}
      </aside>
    </div>
  );
}
