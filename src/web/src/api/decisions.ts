// The decisions of the experts: read, record, undo and reset. A change shows at once in the cache of the list;
// the answer of the server then replaces it, and the list is read again when the last change is done.

import { useMutation, useQueryClient, useSuspenseQuery, type QueryClient } from "@tanstack/react-query";
import { client, unwrap } from "./client";
import { keys } from "./queries";
import type { Decision, DecisionEvent, DecisionInput } from "./types";

/** The ruling of a decision: its case number and its id in a URL. */
export type RulingRef = Pick<Decision, "case" | "id">;

interface Options {
  /** Shows an error. The cache is read again from the server. */
  onError?: (error: Error) => void;
}

export function emptyDecision(ruling: RulingRef): Decision {
  return {
    case: ruling.case,
    id: ruling.id,
    grade: null,
    note: null,
    text_de: null,
    text_fr: null,
    approved_at: null,
    summary_requested_at: null,
    actions: [],
    history: [],
  };
}

/** One event applied to a decision: the same rules as the fold of the server (suva.api.store). */
export function applyEvent(decision: Decision, event: DecisionEvent): Decision {
  const next = { ...decision, history: [...decision.history, event] };
  switch (event.kind) {
    case "grade":
      return { ...next, grade: event.grade, note: event.grade ? event.note : null };
    case "edit":
      return event.language === "de" ? { ...next, text_de: event.text } : { ...next, text_fr: event.text };
    case "approve":
      return { ...next, approved_at: event.at };
    case "unapprove":
      return { ...next, approved_at: null };
    case "request_summary":
      return { ...next, summary_requested_at: event.at };
    case "action":
      return event.action ? { ...next, actions: [...next.actions, event.action] } : next;
    default:
      return next;
  }
}

export function fold(ruling: RulingRef, history: DecisionEvent[]): Decision {
  return history.reduce(applyEvent, emptyDecision(ruling));
}

/** The event that the app shows until the server answers. Its id is negative: no event of the server has it. */
export function pendingEvent(input: DecisionInput, id = -Date.now()): DecisionEvent {
  const fields: Partial<DecisionEvent> = input;
  return {
    id,
    at: new Date().toISOString(),
    kind: input.kind,
    grade: fields.grade ?? null,
    language: fields.language ?? null,
    action: fields.action ?? null,
    note: fields.note ?? null,
    text: fields.text ?? null,
  };
}

/** The id of the newest event of a kind: the event that a recording added. */
export function recordedId(decision: Decision, kind: DecisionEvent["kind"]): number | undefined {
  return decision.history.findLast((event) => event.kind === kind)?.id;
}

function update(queryClient: QueryClient, change: (decisions: Decision[]) => Decision[]): void {
  queryClient.setQueryData<Decision[]>(keys.decisions, (decisions) => (decisions ? change(decisions) : decisions));
}

/** Show an event that the server records with another request (a job), until the decisions are read again. */
export function showPending(queryClient: QueryClient, ruling: RulingRef, input: DecisionInput): void {
  replace(queryClient, ruling, (decision) => applyEvent(decision, pendingEvent(input)));
}

function replace(queryClient: QueryClient, ruling: RulingRef, change: (decision: Decision) => Decision): void {
  update(queryClient, (decisions) => {
    const before = decisions.find((decision) => decision.case === ruling.case);
    const after = change(before ?? emptyDecision(ruling));
    return before ? decisions.map((decision) => (decision === before ? after : decision)) : [...decisions, after];
  });
}

/** Shared parts of each mutation: stop a running read, show the error, read the list again after the last change. */
function useCacheSteps(options: Options) {
  const queryClient = useQueryClient();
  const alone = () => queryClient.isMutating({ mutationKey: keys.decisions }) <= 1;
  return {
    queryClient,
    alone,
    start: () => queryClient.cancelQueries({ queryKey: keys.decisions }),
    steps: {
      mutationKey: keys.decisions,
      onError: (error: Error) => options.onError?.(error),
      onSettled: () => (alone() ? queryClient.invalidateQueries({ queryKey: keys.decisions }) : undefined),
    },
  };
}

/** The current decision of every ruling that an expert changed. */
export function useDecisions() {
  return useSuspenseQuery({
    queryKey: keys.decisions,
    queryFn: async () => unwrap(await client.GET("/api/decisions")),
    // Other experts change decisions: read them again when the window comes back.
    staleTime: 0,
    refetchOnWindowFocus: true,
  });
}

/** Record one decision of an expert. The result is the new decision of the ruling. */
export function useRecordEvent(options: Options = {}) {
  const { queryClient, alone, start, steps } = useCacheSteps(options);
  return useMutation({
    ...steps,
    mutationFn: async ({ ruling, event }: { ruling: RulingRef; event: DecisionInput }) =>
      unwrap(
        await client.POST("/api/rulings/{ruling_id}/events", { params: { path: { ruling_id: ruling.id } }, body: event }),
      ),
    onMutate: async ({ ruling, event }) => {
      await start();
      replace(queryClient, ruling, (decision) => applyEvent(decision, pendingEvent(event)));
    },
    onSuccess: (decision) => {
      // A later change of the same list is still open: its answer replaces the cache, not this one.
      if (alone()) replace(queryClient, decision, () => decision);
    },
  });
}

/** Undo one event (also a reset). */
export function useUndoEvent(options: Options = {}) {
  const { queryClient, start, steps } = useCacheSteps(options);
  return useMutation({
    ...steps,
    mutationFn: async (eventId: number) => {
      const result = await client.DELETE("/api/events/{event_id}", { params: { path: { event_id: eventId } } });
      if (!result.response.ok) unwrap(result);
    },
    onMutate: async (eventId) => {
      await start();
      update(queryClient, (decisions) =>
        decisions.map((decision) =>
          decision.history.some((event) => event.id === eventId)
            ? fold(decision, decision.history.filter((event) => event.id !== eventId))
            : decision,
        ),
      );
    },
  });
}

/** Set every ruling back to the grade of the system. The result is the id of the reset, for an undo. */
export function useResetDecisions(options: Options = {}) {
  const { queryClient, start, steps } = useCacheSteps(options);
  return useMutation({
    ...steps,
    mutationFn: async () => unwrap(await client.POST("/api/decisions/reset")).event_id,
    onMutate: async () => {
      await start();
      update(queryClient, () => []);
    },
  });
}
