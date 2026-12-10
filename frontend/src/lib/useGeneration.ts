"use client";

import { useCallback, useReducer, useRef } from "react";
import { streamGeneration } from "./api";
import {
  AGENTS,
  type AgentName,
  type GenerationRequest,
  type GenerationResult,
  type StreamEvent,
} from "./types";

export type AgentStatus = "pending" | "running" | "done" | "failed";

export interface AgentState {
  status: AgentStatus;
  summary?: string;
  durationMs?: number;
  runs: number;
}

export interface GenerationState {
  phase: "idle" | "running" | "done" | "failed";
  id?: string;
  model?: string;
  agents: Record<AgentName, AgentState>;
  draft: string;
  revision: number;
  source?: { title: string; url: string };
  result?: GenerationResult;
  error?: string;
}

type Action =
  | { type: "start" }
  | { type: "event"; event: StreamEvent }
  | { type: "fail"; message: string };

function freshAgents(): Record<AgentName, AgentState> {
  return Object.fromEntries(AGENTS.map((a) => [a, { status: "pending", runs: 0 }])) as Record<
    AgentName,
    AgentState
  >;
}

export const initialState: GenerationState = {
  phase: "idle",
  agents: freshAgents(),
  draft: "",
  revision: 0,
};

export function reducer(state: GenerationState, action: Action): GenerationState {
  switch (action.type) {
    case "start":
      return { ...initialState, agents: freshAgents(), phase: "running" };
    case "fail":
      return { ...state, phase: "failed", error: action.message };
    case "event":
      return applyEvent(state, action.event);
  }
}

function applyEvent(state: GenerationState, { event, data }: StreamEvent): GenerationState {
  switch (event) {
    case "start":
      return { ...state, id: data.id, model: data.model };
    case "source":
      return { ...state, source: data };
    case "token":
      return data.revision === state.revision
        ? { ...state, draft: state.draft + data.text }
        : { ...state, draft: data.text, revision: data.revision };
    case "step": {
      const previous = state.agents[data.agent];
      const status: AgentStatus = data.status === "started" ? "running" : data.status;
      const agent: AgentState = {
        status,
        runs: data.status === "started" ? previous.runs + 1 : previous.runs,
        summary: data.status === "started" ? previous.summary : data.summary,
        durationMs: data.duration_ms ?? previous.durationMs,
      };
      const next = { ...state, agents: { ...state.agents, [data.agent]: agent } };
      // A new writer run is a revision: restart the draft from scratch.
      if (data.agent === "writer" && data.status === "started") {
        return { ...next, draft: "", revision: data.revision ?? state.revision };
      }
      return next;
    }
    case "result":
      return { ...state, phase: "done", id: data.id, result: data.result };
    case "error":
      return { ...state, phase: "failed", error: data.message };
  }
}

export function useGeneration() {
  const [state, dispatch] = useReducer(reducer, initialState);
  const controller = useRef<AbortController | null>(null);

  const start = useCallback(async (request: GenerationRequest) => {
    controller.current?.abort();
    controller.current = new AbortController();
    dispatch({ type: "start" });
    try {
      await streamGeneration(
        request,
        (event) => dispatch({ type: "event", event }),
        controller.current.signal,
      );
    } catch (error) {
      if ((error as Error).name === "AbortError") return;
      dispatch({
        type: "fail",
        message:
          error instanceof TypeError
            ? "Cannot reach the CineAgent API. Is the backend running?"
            : (error as Error).message,
      });
    }
  }, []);

  const cancel = useCallback(() => {
    controller.current?.abort();
    dispatch({ type: "fail", message: "Cancelled." });
  }, []);

  return { state, start, cancel };
}
