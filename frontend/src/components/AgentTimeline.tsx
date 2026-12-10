import { AGENT_INFO } from "@/lib/catalog";
import { AGENTS } from "@/lib/types";
import type { AgentState } from "@/lib/useGeneration";

const DOT: Record<AgentState["status"], string> = {
  pending: "border-edge bg-ink",
  running: "border-amber bg-amber animate-pulse",
  done: "border-amber bg-amber",
  failed: "border-red-500 bg-red-500",
};

export function AgentTimeline({ agents }: { agents: Record<string, AgentState> }) {
  return (
    <ol className="space-y-3" aria-label="Agent progress">
      {AGENTS.map((name) => {
        const agent = agents[name];
        const info = AGENT_INFO[name];
        return (
          <li key={name} className="flex gap-3">
            <span
              aria-hidden
              className={`mt-1.5 h-3 w-3 shrink-0 rounded-full border-2 ${DOT[agent.status]}`}
            />
            <div className="min-w-0">
              <p className="text-sm font-medium">
                {info.label}
                {agent.runs > 1 && (
                  <span className="ml-2 rounded bg-amber/15 px-1.5 py-0.5 text-xs text-amber">
                    run {agent.runs}
                  </span>
                )}
                {agent.durationMs != null && agent.status !== "running" && (
                  <span className="ml-2 text-xs text-muted">
                    {(agent.durationMs / 1000).toFixed(1)} s
                  </span>
                )}
              </p>
              <p
                className={`text-xs ${agent.status === "failed" ? "text-red-400" : "text-muted"}`}
              >
                {agent.summary ?? info.role}
              </p>
            </div>
          </li>
        );
      })}
    </ol>
  );
}
