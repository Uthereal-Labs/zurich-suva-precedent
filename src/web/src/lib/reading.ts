// Display blocks for a summary. Only the display changes; the stored text stays as it is.

import { diffWords, type Change } from "diff";

const CUES: Record<"de" | "fr", string[]> = {
  de: ["Das Bundesgericht", "Nach dem Gesagten", "Streitig", "Zum ", "Zur ", "Anmerkung"],
  fr: ["Le Tribunal fédéral", "S'agissant", "Quant ", "Était litigieu", "Étaient litigieu", "Sur le vu", "Remarque"],
};
const ABBREVIATIONS = new Set(
  ["Art", "Abs", "lit", "E", "Erw", "Nr", "vgl", "Ziff", "S", "ff", "bzw", "consid", "al", "let", "ch", "cf", "p", "art"].map((word) =>
    word.toLowerCase(),
  ),
);
const UPPER_RE = /\p{Lu}/u;
const WORD_BEFORE_RE = /([\p{L}\d]+)$/u;

/** The positions of the full stops that end a sentence: not in brackets, not after an ordinal or an abbreviation. */
function sentenceEnds(paragraph: string): number[] {
  const ends: number[] = [];
  let depth = 0;
  let start = 0;
  for (let i = 0; i < paragraph.length; i += 1) {
    const char = paragraph[i];
    if (char === "(") depth += 1;
    else if (char === ")") depth = Math.max(0, depth - 1);
    if (char !== "." || depth > 0 || paragraph[i + 1] !== " " || !UPPER_RE.test(paragraph[i + 2] ?? "")) continue;
    const word = WORD_BEFORE_RE.exec(paragraph.slice(start, i))?.[1] ?? "";
    // An ordinal such as "1. Januar" is one or two digits on its own; a year or "E. 4.1" may end a sentence.
    const ordinal = /^\d{1,2}$/.test(word) && paragraph[i - word.length - 1] !== ".";
    if (ordinal || ABBREVIATIONS.has(word.toLowerCase())) continue;
    ends.push(i);
    start = i + 2;
  }
  return ends;
}

function splitAt(paragraph: string, ends: number[]): string[] {
  const parts = ends.map((end, index) => paragraph.slice(index ? ends[index - 1] + 2 : 0, end + 1).trim());
  parts.push(paragraph.slice(ends.length ? ends[ends.length - 1] + 2 : 0).trim());
  return parts.filter(Boolean);
}

/** Split one paragraph where the next sentence opens a new step of the ruling (a cue). */
function splitParagraph(paragraph: string, language: "de" | "fr"): string[] {
  return splitAt(
    paragraph,
    sentenceEnds(paragraph).filter((end) => CUES[language].some((cue) => paragraph.slice(end + 2).startsWith(cue))),
  );
}

/** The paragraphs to show: the stored paragraphs, or the cue-led blocks of a summary stored as one block. */
export function displayBlocks(text: string, language: "de" | "fr", structured: boolean): string[] {
  const paragraphs = text.split(/\n+/).filter((paragraph) => paragraph.trim());
  // Paragraphs that the author wrote stay as written. Only a summary stored as one block is split for reading.
  return structured && paragraphs.length === 1 ? splitParagraph(paragraphs[0], language) : paragraphs;
}

export interface Piece {
  text: string;
  /** A key that stays the same while the text stays the same: the position of the piece in the text. */
  at: number;
  /** The piece is a match of the split pattern (an odd part of `String.split` with a capture group). */
  match: boolean;
  /** The text of the piece before, or "" for the first piece. */
  before: string;
  last: boolean;
}

/** The parts of `String.split` with their positions, so that a list of them has stable keys. */
export function pieces(parts: string[]): Piece[] {
  let at = 0;
  return parts.map((text, index) => {
    const piece = { text, at, match: index % 2 === 1, before: parts[index - 1] ?? "", last: index === parts.length - 1 };
    at += text.length + 1;
    return piece;
  });
}

/** The word changes from the original summary to the edited one, each with a stable key. */
export function diffPieces(original: string, edited: string): { part: Change; at: number }[] {
  const parts = diffWords(original, edited);
  const positions = pieces(parts.map((part) => part.value));
  return parts.map((part, index) => ({ part, at: positions[index].at }));
}

/** The sentences of a text. */
export function sentences(text: string): string[] {
  return splitAt(text, sentenceEnds(text));
}

// Where a consideration says what a citing sentence says. The match is on shared words and numbers, so the expert
// sees the passage at once; it does not judge whether the citing text is exact.
const WORD_RE = /[\p{L}\d][\p{L}\d%]*/gu;
const STOP = new Set(
  "dass nicht sich eine einer eines einem einen wird werden wurde wurden oder auch kann dies diese dieser dieses bereits haben hatte sind nach über unter durch sowie wenn aber noch nur zwar ihre ihrer seine seiner dans pour avec être sont cette leur leurs elle elles mais plus comme sans selon ainsi avait était dont fait également".split(
    " ",
  ),
);

function words(text: string): Set<string> {
  const out = new Set<string>();
  for (const word of text.toLowerCase().match(WORD_RE) ?? []) {
    // Numbers count only as amounts or articles: a year or a single digit of a reference matches too often.
    const number = /\d/.test(word);
    if (number ? word.length >= 2 && !/^(19|20)\d\d$/.test(word) : word.length >= 4 && !STOP.has(word)) out.add(word);
  }
  return out;
}

/** For each text, the indexes of the sentences that best match the citing text. Empty when no sentence matches well. */
export function matchingSentences(texts: string[], citing: string): Set<number>[] {
  const wanted = words(citing);
  const scored = texts.flatMap((text, t) =>
    sentences(text).map((sentence, at) => {
      const own = words(sentence);
      const hits = [...own].filter((word) => wanted.has(word)).length;
      return { t, at, hits, score: hits / Math.sqrt(own.size || 1) };
    }),
  );
  const best = Math.max(0, ...scored.map((sentence) => sentence.score));
  const marked = texts.map(() => new Set<number>());
  for (const sentence of scored.toSorted((a, b) => b.score - a.score).slice(0, 2))
    if (sentence.hits >= 3 && sentence.score >= best * 0.75) marked[sentence.t].add(sentence.at);
  return marked;
}
