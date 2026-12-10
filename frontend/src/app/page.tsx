"use client";

import { useEffect, useState } from "react";
import { AgentTimeline } from "@/components/AgentTimeline";
import { EndingResult, StreamingDraft } from "@/components/EndingView";
import { GenerateForm } from "@/components/GenerateForm";
import { RecentList } from "@/components/RecentList";
import { getMeta, getRecent } from "@/lib/api";
import type { Meta, RecentGeneration } from "@/lib/types";
import { useGeneration } from "@/lib/useGeneration";

const PIPELINE = ["Context", "Analyst", "Writer", "Critic", "Formatter"];

export default function Home() {
  const { state, start, cancel } = useGeneration();
  const [meta, setMeta] = useState<Meta | null>(null);
  const [recent, setRecent] = useState<RecentGeneration[]>([]);
  const [apiDown, setApiDown] = useState(false);

  useEffect(() => {
    getMeta()
      .then(setMeta)
      .catch(() => setApiDown(true));
  }, []);

  // Refresh the quota and the recent list whenever a run finishes.
  useEffect(() => {
    if (state.phase === "running") return;
    getRecent()
      .then(setRecent)
      .catch(() => undefined);
    if (state.phase !== "idle") {
      getMeta()
        .then(setMeta)
        .catch(() => undefined);
    }
  }, [state.phase]);

  const running = state.phase === "running";

  return (
    <div className="space-y-10">
      <section className="max-w-3xl space-y-3 pt-6">
        <h1 className="text-4xl font-semibold tracking-tight sm:text-5xl">
          Reimagine any film&apos;s ending.
        </h1>
        <p className="text-lg text-muted">
          Five AI agents chained with LangGraph look the film up, plan a twist, write the new
          ending, critique it and revise it. You watch them work live.
        </p>
      </section>

      {apiDown && (
        <p role="alert" className="rounded-lg border border-red-500/40 bg-red-500/10 p-3 text-sm">
          The CineAgent API is not reachable right now. Start the backend (
          <code>make dev-backend</code>) or try again later.
        </p>
      )}

      <div className="grid gap-8 lg:grid-cols-[400px_1fr]">
        <div className="space-y-6">
          <GenerateForm meta={meta} running={running} onSubmit={start} onCancel={cancel} />
          {state.phase !== "idle" && (
            <section className="rounded-2xl border border-edge bg-panel p-5">
              <h2 className="mb-4 text-sm font-medium text-muted">Writers&apos; room</h2>
              <AgentTimeline agents={state.agents} />
              {state.model && <p className="mt-4 text-xs text-muted">Model: {state.model}</p>}
            </section>
          )}
        </div>

        <section className="min-h-[320px] rounded-2xl border border-edge bg-panel/60 p-6 sm:p-8">
          {state.phase === "idle" && (
            <div className="space-y-6 text-muted">
              <p className="text-sm uppercase tracking-widest text-amber">How it works</p>
              <ol className="flex flex-wrap items-center gap-2 text-sm">
                {PIPELINE.map((name, i) => (
                  <li key={name} className="flex items-center gap-2">
                    <span className="rounded-full border border-edge px-3 py-1 text-white">
                      {name}
                    </span>
                    {i < PIPELINE.length - 1 && <span aria-hidden>→</span>}
                  </li>
                ))}
              </ol>
              <p className="max-w-xl text-sm leading-relaxed">
                If the Critic scores a draft below 6/10, the graph loops back to the Writer
                with its feedback before formatting. Film facts come from Wikipedia, so the
                agents work from the actual plot rather than from memory.
              </p>
            </div>
          )}
          {running && <StreamingDraft draft={state.draft} revision={state.revision} />}
          {state.phase === "done" && state.result && (
            <EndingResult result={state.result} id={state.id} />
          )}
          {state.phase === "failed" && (
            <div role="alert" className="space-y-3">
              <p className="font-medium text-red-400">The run stopped.</p>
              <p className="text-sm text-muted">{state.error}</p>
            </div>
          )}
        </section>
      </div>

      <RecentList items={recent} />
    </div>
  );
}
