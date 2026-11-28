import { describe, expect, it } from "vitest";
import { sendsQuestion, shortcutLabel } from "./keys";

describe("shortcutLabel", () => {
  it("shows ⌘K on Apple devices and Ctrl K elsewhere", () => {
    expect(["macOS", "MacIntel", "iPad", "Windows", "Win32", "Linux x86_64", ""].map(shortcutLabel)).toEqual([
      "⌘K", "⌘K", "⌘K", "Ctrl\u00a0K", "Ctrl\u00a0K", "Ctrl\u00a0K", "Ctrl\u00a0K",
    ]);
  });
});

describe("sendsQuestion", () => {
  it("sends on Enter, not on Shift+Enter or during an IME composition", () => {
    const presses = [
      { key: "Enter", shiftKey: false, isComposing: false },
      { key: "Enter", shiftKey: true, isComposing: false },
      { key: "Enter", shiftKey: false, isComposing: true },
      { key: "a", shiftKey: false, isComposing: false },
    ];
    expect(presses.map(sendsQuestion)).toEqual([true, false, false, false]);
  });
});
