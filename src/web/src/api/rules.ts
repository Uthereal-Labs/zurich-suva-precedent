// The rules of the grade: save the points and thresholds of the experts, or go back to the rules of the pipeline.
// The grades of all rulings follow, so the rules, the quarters, their lists and the open rulings are read again.

import { useMutation, useQueryClient } from "@tanstack/react-query";
import { client, unwrap } from "./client";
import { keys } from "./queries";
import type { Rules, RulesInput } from "./types";

interface Options {
  /** Shows an error. */
  onError?: (error: Error) => void;
}

function useRulesMutation<T>(send: (input: T) => Promise<Rules>, options: Options) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: send,
    onSuccess: (rules) => {
      queryClient.setQueryData(keys.rules, rules);
      void queryClient.invalidateQueries({ queryKey: keys.quarters });
      void queryClient.invalidateQueries({ queryKey: ["rulings"] });
    },
    onError: (error) => options.onError?.(error),
  });
}

export function useSaveRules(options: Options = {}) {
  return useRulesMutation(async (body: RulesInput) => unwrap(await client.PUT("/api/rules", { body })), options);
}

export function useResetRules(options: Options = {}) {
  return useRulesMutation(async () => unwrap(await client.DELETE("/api/rules")), options);
}
