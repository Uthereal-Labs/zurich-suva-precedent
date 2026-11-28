import { describe, expect, it } from "vitest";
import { diffPieces, displayBlocks, matchingSentences, pieces, sentences } from "./reading";

describe("reading", () => {
  it("splits a summary stored as one block where a new step of the ruling starts", () => {
    const text = "Streitig ist die Rente. Das Bundesgericht hält fest, dass Art. 18 Abs. 1 UVG gilt. Nach dem Gesagten ist die Beschwerde abzuweisen.";
    expect(displayBlocks(text, "de", true)).toEqual([
      "Streitig ist die Rente.",
      "Das Bundesgericht hält fest, dass Art. 18 Abs. 1 UVG gilt.",
      "Nach dem Gesagten ist die Beschwerde abzuweisen.",
    ]);
    expect(displayBlocks("Eins.\nZwei.", "de", true)).toEqual(["Eins.", "Zwei."]);
  });

  it("gives each piece of a split a distinct position, also to empty pieces", () => {
    const parts = "E. 4 und mehr".split(/(E\. \d)/);
    expect(parts).toEqual(["", "E. 4", " und mehr"]);
    expect(pieces(parts).map((piece) => [piece.at, piece.match, piece.before, piece.last])).toEqual([
      [0, false, "", false],
      [1, true, "", false],
      [6, false, "E. 4", true],
    ]);
  });

  it("marks the words that an edit added and removed", () => {
    const parts = diffPieces("Die Rente ist zu kürzen.", "Die Rente ist nicht zu kürzen.").map(({ part }) => [part.value, Boolean(part.added)]);
    expect(parts).toContainEqual(["nicht ", true]);
  });

  it("marks the sentence of a consideration that says what the citing sentence says", () => {
    const consideration = "Der Sachverhalt ist unbestritten. Der Tabellenlohn ist um zehn Prozent zu kürzen, weil die Behinderung wirkt.";
    expect(sentences(consideration)).toHaveLength(2);
    const marked = matchingSentences([consideration], "Das Gericht kürzt den Tabellenlohn wegen der Behinderung um zehn Prozent.");
    expect([...marked[0]]).toEqual([1]);
    expect([...matchingSentences([consideration], "Die Frist ist verpasst.")[0]]).toEqual([]);
  });
});
