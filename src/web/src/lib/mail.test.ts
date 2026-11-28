import { describe, expect, it } from "vitest";
import { mailtoOf } from "./mail";

describe("mailtoOf", () => {
  it("encodes the subject and the body, so a case number and line breaks survive", () => {
    expect(mailtoOf("8C_1/2026 & mehr", "Zeile 1\nZeile 2")).toBe("mailto:?subject=8C_1%2F2026%20%26%20mehr&body=Zeile%201%0AZeile%202");
  });
});
