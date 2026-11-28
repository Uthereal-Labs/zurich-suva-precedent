// Jobs of the pipeline on one ruling: start one, and follow the jobs of a ruling until they end. When a job ends,
// the ruling, the list and the decisions are read again, so its results show at once.

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { jobEnded, unfinished } from "../lib/jobs";
import { client, unwrap } from "./client";
import { showPending, type RulingRef } from "./decisions";
import { keys } from "./queries";
import type { Job } from "./types";

const POLL_MS = 2000;
/** The last status that the app saw of each job. A read that a later read replaces still updates it, so the end of
 * a job causes one new read of the ruling, not one for each read of the jobs. */
const seen = new Map<number, Job["status"]>();

/** The jobs of a ruling, newest first. The query reads them again while one is queued or running. */
export function useJobs(rulingId: string) {
  const queryClient = useQueryClient();
  return useQuery({
    queryKey: keys.jobs(rulingId),
    queryFn: async () => {
      const jobs = unwrap(await client.GET("/api/rulings/{ruling_id}/jobs", { params: { path: { ruling_id: rulingId } } }));
      if (jobEnded(seen, jobs)) {
        // Exact: the key of the jobs starts with the key of the ruling.
        void queryClient.invalidateQueries({ queryKey: keys.ruling(rulingId), exact: true });
        void queryClient.invalidateQueries({ queryKey: ["quarters"] });
        void queryClient.invalidateQueries({ queryKey: keys.decisions });
      }
      return jobs;
    },
    staleTime: 0,
    refetchInterval: (query) => (query.state.data?.some(unfinished) ? POLL_MS : false),
  });
}

/** Start a job. The API records the request in the history of the ruling ("request_summary"). */
export function useStartJob(options: { onError?: (error: Error) => void } = {}) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async ({ ruling, kind }: { ruling: RulingRef; kind: Job["kind"] }) =>
      unwrap(await client.POST("/api/rulings/{ruling_id}/jobs", { params: { path: { ruling_id: ruling.id } }, body: { kind } })),
    onMutate: async ({ ruling }) => {
      await queryClient.cancelQueries({ queryKey: keys.decisions });
      showPending(queryClient, ruling, { kind: "request_summary" });
    },
    onSuccess: (job, { ruling }) => {
      seen.set(job.id, job.status);
      queryClient.setQueryData<Job[]>(keys.jobs(ruling.id), (jobs = []) => [job, ...jobs.filter((old) => old.id !== job.id)]);
      void queryClient.invalidateQueries({ queryKey: keys.decisions });
    },
    onError: (error) => {
      options.onError?.(error);
      void queryClient.invalidateQueries({ queryKey: keys.decisions });
    },
  });
}
