// Query hooks: the only way that components read API data.

import { useQuery, useSuspenseQuery } from "@tanstack/react-query";
import { client, unwrap } from "./client";

export const keys = {
  quarters: ["quarters"] as const,
  rulings: (quarterId: string) => ["quarters", quarterId, "rulings"] as const,
  ruling: (rulingId: string) => ["rulings", rulingId] as const,
  jobs: (rulingId: string) => ["rulings", rulingId, "jobs"] as const,
  annotations: (rulingId: string) => ["rulings", rulingId, "annotations"] as const,
  decisions: ["decisions"] as const,
  rules: ["rules"] as const,
  trends: ["trends"] as const,
  legalRules: (quarterId: string) => ["quarters", quarterId, "legal-rules"] as const,
  lawWatch: (quarterId: string) => ["quarters", quarterId, "law-watch"] as const,
};

export function useQuarters() {
  return useSuspenseQuery({
    queryKey: keys.quarters,
    queryFn: async () => unwrap(await client.GET("/api/quarters")),
  });
}

export function useRulings(quarterId: string) {
  return useSuspenseQuery({
    queryKey: keys.rulings(quarterId),
    queryFn: async () => unwrap(await client.GET("/api/quarters/{quarter_id}/rulings", { params: { path: { quarter_id: quarterId } } })),
  });
}

/** One ruling. */
export function useRuling(rulingId: string) {
  return useQuery({
    queryKey: keys.ruling(rulingId),
    queryFn: async () => unwrap(await client.GET("/api/rulings/{ruling_id}", { params: { path: { ruling_id: rulingId } } })),
  });
}

export function useRules() {
  return useSuspenseQuery({
    queryKey: keys.rules,
    queryFn: async () => unwrap(await client.GET("/api/rules")),
  });
}

/** The trends over every quarter of the corpus. */
export function useTrends() {
  return useQuery({
    queryKey: keys.trends,
    queryFn: async () => unwrap(await client.GET("/api/trends")),
  });
}

export function useLegalRules(quarterId: string) {
  return useSuspenseQuery({
    queryKey: keys.legalRules(quarterId),
    queryFn: async () =>
      unwrap(await client.GET("/api/quarters/{quarter_id}/legal-rules", { params: { path: { quarter_id: quarterId } } })),
  });
}

export function useLawWatch(quarterId: string) {
  return useSuspenseQuery({
    queryKey: keys.lawWatch(quarterId),
    queryFn: async () =>
      unwrap(await client.GET("/api/quarters/{quarter_id}/law-watch", { params: { path: { quarter_id: quarterId } } })),
  });
}
