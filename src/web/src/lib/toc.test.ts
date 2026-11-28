import { describe, expect, it } from "vitest";
import type { Paragraph } from "../api/types";
import { tableOfContents } from "./toc";

const paragraph = (id: string, section: Paragraph["section"], reference: string): Paragraph => ({ id, section, reference, text: "" });

describe("tableOfContents", () => {
  it("lists the sections, the fact letters and two levels of considerations, also without the first level", () => {
    const paragraphs = [
      paragraph("p0", "header", ""),
      paragraph("p1", "facts", "A"),
      paragraph("p2", "facts", "A.a"),
      paragraph("p3", "facts", "B"),
      paragraph("p4", "considerations", "E. 1"),
      paragraph("p5", "considerations", "E. 4.1"),
      paragraph("p6", "considerations", "E. 4.1.2"),
      paragraph("p7", "considerations", "E. 4.1"),
      paragraph("p8", "operative", ""),
    ];
    const { entries, entryOf } = tableOfContents(paragraphs, (section) => section);
    expect(entries.map((entry) => [entry.label, entry.level, entry.target])).toEqual([
      ["facts", 0, "sec-facts"],
      ["A", 1, "para-p1"],
      ["B", 1, "para-p3"],
      ["considerations", 0, "sec-considerations"],
      ["1", 1, "para-p4"],
      ["4", 1, "para-p5"],
      ["4.1", 2, "para-p5"],
      ["operative", 0, "sec-operative"],
    ]);
    expect(entryOf.get("p2")).toBe("toc-facts-A");
    expect(entryOf.get("p6")).toBe("toc-considerations-4.1");
    expect(entryOf.get("p7")).toBe("toc-considerations-4.1");
    expect(entryOf.has("p0")).toBe(false);
  });
});
