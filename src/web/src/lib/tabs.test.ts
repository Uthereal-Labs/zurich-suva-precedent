import { describe, expect, it } from "vitest";
import { closeTab, openTab } from "./tabs";

describe("ruling tabs", () => {
  it("adds a new ruling after the open tabs and keeps a ruling that is open", () => {
    expect(openTab(["a"], "b")).toEqual(["a", "b"]);
    expect(openTab(["a", "b"], "a")).toEqual(["a", "b"]);
  });

  it("puts the next ruling in the place of the tab that it leaves", () => {
    expect(openTab(["a", "b", "c"], "x", "b")).toEqual(["a", "x", "c"]);
    expect(openTab(["a"], "x", "gone")).toEqual(["a", "x"]);
  });

  it("closes a tab and shows its neighbour, or the list after the last one", () => {
    expect(closeTab(["a", "b", "c"], "b")).toEqual({ tabs: ["a", "c"], next: "c" });
    expect(closeTab(["a", "b"], "b")).toEqual({ tabs: ["a"], next: "a" });
    expect(closeTab(["a"], "a")).toEqual({ tabs: [], next: null });
  });
});
