// The considerations of a ruling: links from the text to the original, their previews and their quotes.

import type { Claim, Paragraph, Quote, RulingDetail } from "../api/types";

/** A citation of one or more considerations, such as "E. 4.1", "Erw. 3 und 5" or "consid. 2.2-2.4". */
export const REF_RE = /((?:E\.|Erw\.|consid\.)\s?\d+(?:\.\d+)*(?:(?:\s?(?:,|und|et|bis|à|-|–)\s?)\d+(?:\.\d+)*)*)/g;
const FIRST_NUMBER_RE = /\d+(?:\.\d+)*/;
const NUMBER_RE = /\d+(?:\.\d+)*/g;
const RANGE_RE = /[-–]|bis|à/;
const MAX_CITED = 6;
/** A key of `laws_cited` that reads as an act abbreviation (for example UVG, ATSG, AufRBGer). */
const ACT_RE = /^\p{Lu}\p{L}{1,7}$/u;

/** The considerations that a citation points to, and the checked quote of a claim for the first of them. */
export interface Preview {
  paragraphs: Paragraph[];
  quote?: Quote;
}

/** The number that a citation points to: "4.1" for "E. 4.1 und 5". */
export function firstNumber(citation: string): string {
  return FIRST_NUMBER_RE.exec(citation)?.[0] ?? "";
}

function cites(reference: string, number: string): boolean {
  return reference === `E. ${number}` || reference.startsWith(`E. ${number}.`);
}

/** The considerations that a citation such as "E. 4.1", "E. 4 und 5" or "E. 5.4.2–5.4.3" points to, six at most. */
export function cited(detail: RulingDetail, citation: string): Paragraph[] {
  const numbers = citation.match(NUMBER_RE) ?? [];
  const considerations = detail.paragraphs.filter((paragraph) => paragraph.section === "considerations");
  if (numbers.length === 2 && RANGE_RE.test(citation)) {
    const from = considerations.findIndex((paragraph) => cites(paragraph.reference, numbers[0]));
    const to = considerations.findLastIndex((paragraph) => cites(paragraph.reference, numbers[1]));
    if (from >= 0 && to >= from) return considerations.slice(from, to + 1).slice(0, MAX_CITED);
  }
  return considerations.filter((paragraph) => numbers.some((number) => cites(paragraph.reference, number))).slice(0, MAX_CITED);
}

function claimRank(claim: Claim): number {
  return claim.kind === "rule_of_law" ? 0 : claim.principal ? 1 : 2;
}

/** The quote of a claim for a consideration such as "4.2": rules of law first, then principal claims. */
export function claimQuote(detail: RulingDetail | null | undefined, number: string): Quote | undefined {
  const hits: { claim: Claim; quote: Quote }[] = [];
  for (const claim of detail?.knowledge?.claims ?? [])
    for (const quote of claim.quotes) if (cites(quote.reference, number)) hits.push({ claim, quote });
  return hits.toSorted((a, b) => claimRank(a.claim) - claimRank(b.claim))[0]?.quote;
}

/** The cited considerations and the quote of a claim for them; null when the ruling has no such consideration. */
export function previewOf(detail: RulingDetail | null | undefined, citation: string): Preview | null {
  const paragraphs = detail ? cited(detail, citation) : [];
  return paragraphs.length ? { paragraphs, quote: claimQuote(detail, firstNumber(citation)) } : null;
}

/** A quote in Swiss quotation marks, cut after `max` characters. */
export function guillemets(text: string, max = Infinity): string {
  return `«${text.length > max ? `${text.slice(0, max).trimEnd()}…` : text}»`;
}

/** The rules of law of the ruling: principal ones first, else in the order of the ruling. */
export function rulesOfLaw(claims: Claim[]): Claim[] {
  return claims
    .map((claim, at) => ({ claim, at }))
    .filter(({ claim }) => claim.kind === "rule_of_law")
    .toSorted((a, b) => Number(b.claim.principal) - Number(a.claim.principal) || a.at - b.at)
    .map(({ claim }) => claim);
}

/** The eight acts that the ruling cites most, with the number of citations. */
export function actsCited(laws: Record<string, number>): [string, number][] {
  return Object.entries(laws)
    .filter(([law]) => ACT_RE.test(law))
    .toSorted((a, b) => b[1] - a[1])
    .slice(0, 8);
}

/** The paragraphs of the original text in runs of the same section. */
export function sections(paragraphs: Paragraph[]): { section: Paragraph["section"]; items: Paragraph[] }[] {
  const out: { section: Paragraph["section"]; items: Paragraph[] }[] = [];
  for (const paragraph of paragraphs) {
    const last = out.at(-1);
    if (last && last.section === paragraph.section) last.items.push(paragraph);
    else out.push({ section: paragraph.section, items: [paragraph] });
  }
  return out;
}
