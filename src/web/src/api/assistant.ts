// The app assistant: ask a question, then follow the turn as server-sent events (each tool call, then the answer).

import { useMutation } from "@tanstack/react-query";
import { useEffect, useState } from "react";
import { API_BASE, client, unwrap } from "./client";
import type { Step, Turn } from "./types";

interface Question {
  conversation: string;
  question: string;
  language: "de" | "fr" | "en";
  quarter: string;
}

export function useAskAssistant() {
  return useMutation({
    mutationFn: async (body: Question) => unwrap(await client.POST("/api/assistant/turns", { body })),
  });
}

/** A turn as it runs: the steps arrive one by one, then the ended turn replaces the started one. */
export function useTurnStream(started: Turn): { turn: Turn; steps: Step[]; lost: boolean } {
  const [live, setLive] = useState<{ turn: Turn; steps: Step[]; lost: boolean }>({
    turn: started,
    steps: started.steps,
    lost: false,
  });
  const running = started.status === "running";

  useEffect(() => {
    if (!running) return;
    const source = new EventSource(`${API_BASE}/api/assistant/turns/${started.id}/events`);
    source.addEventListener("step", (event) => {
      const step = JSON.parse(event.data) as Step;
      setLive((current) => ({ ...current, steps: [...current.steps, step] }));
    });
    source.addEventListener("turn", (event) => {
      const turn = JSON.parse(event.data) as Turn;
      setLive({ turn, steps: turn.steps, lost: false });
      source.close();
    });
    // The server closes the stream after the turn; an error before that is a lost connection.
    source.addEventListener("error", () => {
      source.close();
      setLive((current) => (current.turn.status === "running" ? { ...current, lost: true } : current));
    });
    return () => source.close();
  }, [running, started.id]);

  return live;
}
