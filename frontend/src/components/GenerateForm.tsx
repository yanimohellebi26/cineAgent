"use client";

import { useState } from "react";
import { EXAMPLES, FALLBACK_DIRECTORS, FALLBACK_GENRES, MODES } from "@/lib/catalog";
import type { GenerationRequest, Meta, Mode } from "@/lib/types";

interface Props {
  meta: Meta | null;
  running: boolean;
  onSubmit: (request: GenerationRequest) => void;
  onCancel: () => void;
}

const chip = (active: boolean) =>
  `rounded-full border px-3 py-1.5 text-sm capitalize transition ${
    active
      ? "border-amber bg-amber/15 text-amber"
      : "border-edge text-muted hover:border-muted hover:text-white"
  }`;

export function GenerateForm({ meta, running, onSubmit, onCancel }: Props) {
  const [title, setTitle] = useState("");
  const [mode, setMode] = useState<Mode>("butterfly");
  const [change, setChange] = useState("");
  const [moment, setMoment] = useState("");
  const [genre, setGenre] = useState("");
  const [director, setDirector] = useState("");
  const [synopsis, setSynopsis] = useState("");

  const directors = meta?.directors ?? FALLBACK_DIRECTORS;
  const genres = meta?.genres ?? FALLBACK_GENRES;

  const ready =
    title.trim().length > 0 &&
    ((mode === "butterfly" && change.trim()) ||
      (mode === "genre_swap" && genre) ||
      (mode === "director_cut" && director));

  function submit(event: React.FormEvent) {
    event.preventDefault();
    if (!ready || running) return;
    const request: GenerationRequest = { title: title.trim(), mode };
    if (mode === "butterfly") {
      request.butterfly_change = change.trim();
      if (moment.trim()) request.butterfly_moment = moment.trim();
    }
    if (mode === "genre_swap") request.target_genre = genre;
    if (mode === "director_cut") request.director = director;
    if (synopsis.trim()) request.synopsis = synopsis.trim();
    onSubmit(request);
  }

  function applyExample(index: number) {
    const example = EXAMPLES[index];
    setTitle(example.title);
    setMode(example.mode);
    setChange(example.change ?? "");
    setGenre(example.genre ?? "");
    setDirector(example.director ?? "");
  }

  return (
    <form onSubmit={submit} className="space-y-5 rounded-2xl border border-edge bg-panel p-5">
      <div>
        <label htmlFor="title" className="mb-1.5 block text-sm font-medium">
          Film
        </label>
        <input
          id="title"
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          placeholder="e.g. The Matrix"
          maxLength={200}
          autoComplete="off"
          className="w-full rounded-lg border border-edge bg-ink px-3 py-2.5 text-base outline-none focus:border-amber"
        />
        <p className="mt-2 text-xs text-muted">
          Try:{" "}
          {EXAMPLES.map((example, i) => (
            <button
              key={example.title}
              type="button"
              onClick={() => applyExample(i)}
              className="mr-2 underline decoration-dotted underline-offset-2 hover:text-white"
            >
              {example.title}
            </button>
          ))}
        </p>
      </div>

      <fieldset>
        <legend className="mb-1.5 text-sm font-medium">Twist</legend>
        <div className="grid gap-2 sm:grid-cols-3">
          {MODES.map((m) => (
            <button
              key={m.id}
              type="button"
              aria-pressed={mode === m.id}
              onClick={() => setMode(m.id)}
              className={`rounded-xl border p-3 text-left transition ${
                mode === m.id ? "border-amber bg-amber/10" : "border-edge hover:border-muted"
              }`}
            >
              <span aria-hidden className="text-xl">
                {m.icon}
              </span>
              <span className="mt-1 block text-sm font-semibold">{m.label}</span>
              <span className="block text-xs text-muted">{m.blurb}</span>
            </button>
          ))}
        </div>
      </fieldset>

      {mode === "butterfly" && (
        <div className="space-y-3">
          <div>
            <label htmlFor="change" className="mb-1.5 block text-sm font-medium">
              What changes?
            </label>
            <input
              id="change"
              value={change}
              onChange={(e) => setChange(e.target.value)}
              placeholder="e.g. Neo takes the blue pill"
              maxLength={400}
              className="w-full rounded-lg border border-edge bg-ink px-3 py-2 outline-none focus:border-amber"
            />
          </div>
          <div>
            <label htmlFor="moment" className="mb-1.5 block text-sm text-muted">
              At which moment? <span className="text-xs">(optional, the analyst picks one)</span>
            </label>
            <input
              id="moment"
              value={moment}
              onChange={(e) => setMoment(e.target.value)}
              placeholder="e.g. Morpheus offers the two pills"
              maxLength={400}
              className="w-full rounded-lg border border-edge bg-ink px-3 py-2 outline-none focus:border-amber"
            />
          </div>
        </div>
      )}

      {mode === "genre_swap" && (
        <fieldset>
          <legend className="mb-1.5 text-sm font-medium">New genre</legend>
          <div className="flex flex-wrap gap-2">
            {genres.map((g) => (
              <button
                key={g}
                type="button"
                aria-pressed={genre === g}
                onClick={() => setGenre(g)}
                className={chip(genre === g)}
              >
                {g}
              </button>
            ))}
          </div>
        </fieldset>
      )}

      {mode === "director_cut" && (
        <fieldset>
          <legend className="mb-1.5 text-sm font-medium">Director</legend>
          <div className="flex flex-wrap gap-2">
            {directors.map((d) => (
              <button
                key={d.id}
                type="button"
                aria-pressed={director === d.id}
                onClick={() => setDirector(d.id)}
                className={chip(director === d.id)}
              >
                {d.name}
              </button>
            ))}
          </div>
        </fieldset>
      )}

      <details className="text-sm">
        <summary className="cursor-pointer text-muted hover:text-white">
          Film not on Wikipedia? Paste a synopsis
        </summary>
        <textarea
          value={synopsis}
          onChange={(e) => setSynopsis(e.target.value)}
          rows={4}
          maxLength={6000}
          placeholder="A few sentences covering the whole plot, ending included."
          className="mt-2 w-full rounded-lg border border-edge bg-ink px-3 py-2 outline-none focus:border-amber"
        />
      </details>

      <div className="flex items-center gap-3">
        <button
          type="submit"
          disabled={!ready || running}
          className="rounded-lg bg-amber px-5 py-2.5 font-semibold text-ink transition hover:bg-amber-dim disabled:cursor-not-allowed disabled:opacity-40"
        >
          {running ? "Agents at work…" : "Write the new ending"}
        </button>
        {running && (
          <button type="button" onClick={onCancel} className="text-sm text-muted hover:text-white">
            Cancel
          </button>
        )}
        {meta?.limits.remaining != null && (
          <span className="ml-auto text-xs text-muted">
            {meta.limits.remaining}/{meta.limits.per_hour} generations left this hour
          </span>
        )}
      </div>
    </form>
  );
}
