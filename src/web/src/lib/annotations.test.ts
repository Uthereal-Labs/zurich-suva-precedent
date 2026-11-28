import { describe, expect, it } from "vitest";
import { markPieces } from "./annotations";
import { lawPieces } from "./lawLinks";

describe("markPieces", () => {
  it("cuts the text and the links at the highlights and joins overlapping highlights", () => {
    const pieces = lawPieces("Nach Art. 6 UVG haftet der Versicherer.", "de");
    const marked = markPieces(pieces, [
      { start: 9, end: 20 },
      { start: 16, end: 22 },
    ]);
    expect(marked.map((piece) => [piece.text, piece.mark, Boolean(piece.href)])).toEqual([
      ["Nach ", false, false],
      ["Art.", false, true],
      [" 6 UVG", true, true],
      [" haftet", true, false],
      [" der Versicherer.", false, false],
    ]);
    expect(marked.map((piece) => piece.text).join("")).toBe("Nach Art. 6 UVG haftet der Versicherer.");
  });
});
