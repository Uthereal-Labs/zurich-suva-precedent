// The jobs of a ruling: which one the pane shows, and when the ruling must be read again.

import type { Job } from "../api/types";

export function unfinished(job: Pick<Job, "status">): boolean {
  return job.status === "queued" || job.status === "running";
}

/** The newest job; the API lists the jobs newest first. */
export function latestJob(jobs: Job[] | undefined): Job | undefined {
  return jobs?.[0];
}

/** True when a job that was queued or running when last seen has ended now: its results are in the database.
 * `seen` holds the last status of each job and takes the new ones. */
export function jobEnded(seen: Map<number, Job["status"]>, jobs: Job[]): boolean {
  const ended = jobs.some((job) => {
    const before = seen.get(job.id);
    return !unfinished(job) && before !== undefined && unfinished({ status: before });
  });
  for (const job of jobs) seen.set(job.id, job.status);
  return ended;
}
