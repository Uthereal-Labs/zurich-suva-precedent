import { describe, expect, it } from "vitest";
import { division } from "./grade";

describe("division", () => {
  it("maps the chamber of a case number to its area of law", () => {
    const chambers = ["1C", "2D", "4A", "5F", "6B", "7B", "8C", "9C", "12T", "11Z"];
    expect(chambers.map(division)).toEqual([
      "public", "public", "civil", "civil", "criminal", "criminal", "social", "social", "other", "other",
    ]);
  });
});
