import { describe, expect, it } from "vitest";
import type { Job } from "../api/types";
import { jobEnded, latestJob } from "./jobs";

const job = (id: number, kind: Job["kind"], status: Job["status"]) =>
  ({ id, kind, status, case: "8C_1/2026", created_at: "", finished_at: null, error: null }) as Job;

describe("jobs", () => {
  it("shows the newest job", () => {
    const jobs = [job(2, "summarise", "failed"), job(1, "summarise", "done")];
    expect(latestJob(jobs)?.id).toBe(2);
    expect(latestJob(undefined)).toBeUndefined();
  });

  it("reads the ruling again once, when a job that it saw running has ended", () => {
    const seen = new Map<number, Job["status"]>([[1, "queued"]]);
    expect(jobEnded(seen, [job(1, "summarise", "running")])).toBe(false);
    expect(jobEnded(seen, [job(1, "summarise", "done")])).toBe(true);
    expect(jobEnded(seen, [job(1, "summarise", "done")])).toBe(false);
    expect(jobEnded(new Map(), [job(2, "summarise", "done")])).toBe(false);
  });
});
