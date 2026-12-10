"use client";

import Link from "next/link";
import { use, useEffect, useState } from "react";
import { EndingResult } from "@/components/EndingView";
import { getGeneration } from "@/lib/api";
import type { StoredGeneration } from "@/lib/types";

export default function GenerationPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const [generation, setGeneration] = useState<StoredGeneration | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    getGeneration(id)
      .then(setGeneration)
      .catch((e: Error) => setError(e.message));
  }, [id]);

  return (
    <div className="space-y-6 pt-6">
      <Link href="/" className="text-sm text-muted hover:text-white">
        ← Write another ending
      </Link>
      <section className="rounded-2xl border border-edge bg-panel/60 p-6 sm:p-8">
        {error && <p role="alert">{error}</p>}
        {!error && !generation && <p className="text-muted">Loading…</p>}
        {generation?.result && <EndingResult result={generation.result} />}
        {generation && !generation.result && (
          <p className="text-muted">This run failed: {generation.error}</p>
        )}
      </section>
      {generation && (
        <section className="text-xs text-muted">
          <p className="mb-2">
            Generated with {generation.model} in {(generation.duration_ms / 1000).toFixed(0)} s.
          </p>
          <ol className="space-y-1">
            {generation.steps.map((step, i) => (
              <li key={i}>
                <span className="text-white">{step.agent}</span> —{" "}
                {(step.duration_ms / 1000).toFixed(1)} s — {step.summary}
              </li>
            ))}
          </ol>
        </section>
      )}
    </div>
  );
}
