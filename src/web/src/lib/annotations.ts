// The highlights of the experts in the text of a paragraph: the pieces of the text cut at the edges of each highlight.

import type { LawPiece } from "./lawLinks";

export interface Span {
  start: number;
  end: number;
}

/** The pieces cut at the highlights; `mark` is true inside one. Overlapping highlights join. */
export function markPieces(pieces: LawPiece[], spans: Span[]): (LawPiece & { mark: boolean })[] {
  const joined: Span[] = [];
  for (const span of spans.toSorted((a, b) => a.start - b.start)) {
    const last = joined.at(-1);
    if (last && span.start <= last.end) last.end = Math.max(last.end, span.end);
    else joined.push({ ...span });
  }
  const edges = joined.flatMap((span) => [span.start, span.end]);
  const marked = (at: number) => joined.some((span) => span.start <= at && at < span.end);
  return pieces.flatMap((piece) => {
    const end = piece.at + piece.text.length;
    const cuts = [piece.at, ...edges.filter((edge) => edge > piece.at && edge < end), end];
    return cuts.slice(0, -1).map((at, index) => ({
      ...piece,
      text: piece.text.slice(at - piece.at, cuts[index + 1] - piece.at),
      at,
      mark: marked(at),
    }));
  });
}

/** The quote that the reader selected in a paragraph, with its place in the paragraph text; null for no selection. */
export function selectedQuote(paragraph: HTMLElement, text: string): (Span & { quote: string }) | null {
  const selection = window.getSelection();
  if (!selection || selection.isCollapsed || selection.rangeCount === 0) return null;
  const range = selection.getRangeAt(0);
  if (!paragraph.contains(range.startContainer) || !paragraph.contains(range.endContainer)) return null;
  const before = document.createRange();
  before.selectNodeContents(paragraph);
  before.setEnd(range.startContainer, range.startOffset);
  const selected = range.toString();
  const quote = selected.trim();
  const start = before.toString().length + selected.indexOf(quote);
  const end = start + quote.length;
  return quote && text.slice(start, end) === quote ? { start, end, quote } : null;
}
