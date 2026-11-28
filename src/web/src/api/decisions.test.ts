import { describe, expect, it } from "vitest";
import { emptyDecision, fold, pendingEvent, recordedId } from "./decisions";

const ruling = { case: "8C_104/2024", id: "8C_104-2024" };

describe("fold", () => {
  it("keeps the newest grade and drops its note on a return to the system's grade", () => {
    const raised = fold(ruling, [pendingEvent({ kind: "grade", grade: 4, note: "BGE" }, 1)]);
    expect([raised.grade, raised.note]).toEqual([4, "BGE"]);
    const back = fold(ruling, [...raised.history, pendingEvent({ kind: "grade", grade: null }, 2)]);
    expect([back.grade, back.note]).toEqual([null, null]);
  });

  it("applies edits, approvals, requests and actions", () => {
    const decision = fold(ruling, [
      pendingEvent({ kind: "edit", language: "fr", text: "Texte" }, 1),
      pendingEvent({ kind: "approve" }, 2),
      pendingEvent({ kind: "action", action: "export" }, 3),
      pendingEvent({ kind: "unapprove" }, 5),
    ]);
    expect(decision.text_fr).toBe("Texte");
    expect(decision.text_de).toBeNull();
    expect(decision.approved_at).toBeNull();
    expect(decision.actions).toEqual(["export"]);
    expect(recordedId(decision, "approve")).toBe(2);
  });

  it("gives the empty decision for no events", () => {
    expect(fold(ruling, [])).toEqual(emptyDecision(ruling));
  });
});
