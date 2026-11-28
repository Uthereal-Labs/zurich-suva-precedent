import { describe, expect, it } from "vitest";
import { pendingEvent } from "../api/decisions";
import { historyKey } from "./history";

describe("historyKey", () => {
  it("names the grade, also the return to the system's grade", () => {
    expect(historyKey(pendingEvent({ kind: "grade", grade: 4 }))).toBe("log.grade4");
    expect(historyKey(pendingEvent({ kind: "grade", grade: 1 }))).toBe("log.grade1");
    expect(historyKey(pendingEvent({ kind: "grade", grade: null }))).toBe("log.reset");
  });

  it("names the language of an edit and the step after the approval", () => {
    expect(historyKey(pendingEvent({ kind: "edit", language: "fr", text: "x" }))).toBe("log.editFr");
    expect(historyKey(pendingEvent({ kind: "action", action: "team" }))).toBe("log.team");
    expect(historyKey(pendingEvent({ kind: "request_summary" }))).toBe("log.queued");
  });
});
