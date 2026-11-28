// The answer of the assistant, from its Markdown: paragraphs and lists, bold text, and citation marks [n].
// The assistant writes only this small part of Markdown, so the app needs no Markdown library.

import type { AnswerLink } from "../api/types";

export type Inline = { kind: "text"; text: string } | { kind: "strong"; text: string } | { kind: "cite"; index: number };
export type Block = { kind: "paragraph"; inlines: Inline[] } | { kind: "list"; items: Inline[][] };

const ITEM = /^\s*(?:[-*]|\d+\.)\s+/;
const TOKEN = /(\*\*[^*]+\*\*|\[\d+\])/;

export function inlines(text: string): Inline[] {
  return text
    .split(TOKEN)
    .filter((part) => part !== "")
    .map((part): Inline => {
      if (part.startsWith("**") && part.endsWith("**")) return { kind: "strong", text: part.slice(2, -2) };
      const cite = /^\[(\d+)\]$/.exec(part);
      return cite ? { kind: "cite", index: Number(cite[1]) } : { kind: "text", text: part };
    });
}

export function blocks(markdown: string): Block[] {
  return markdown
    .split(/\n\s*\n/)
    .map((chunk) => chunk.split("\n").filter((line) => line.trim() !== ""))
    .filter((lines) => lines.length > 0)
    .map((lines): Block =>
      lines.every((line) => ITEM.test(line))
        ? { kind: "list", items: lines.map((line) => inlines(line.replace(ITEM, ""))) }
        : { kind: "paragraph", inlines: inlines(lines.join(" ")) },
    );
}

/** Seconds with one decimal below ten seconds: "0.4 s", "12 s". */
export function seconds(ms: number): string {
  const value = ms / 1000;
  return `${value < 10 ? value.toFixed(1) : Math.round(value)} s`;
}

/** The arguments of a tool call that say something: no empty strings, no nulls, no zero offset. */
export function shownArguments(args: Record<string, string | number | boolean | null>): [string, string][] {
  return Object.entries(args)
    .filter(([name, value]) => value !== null && value !== "" && !(name === "offset" && value === 0))
    .map(([name, value]) => [name, String(value)]);
}

/** The case number of a ruling id: "8C_107-2026" → "8C_107/2026". */
export function caseOf(rulingId: string): string {
  return rulingId.replace(/-(\d{4})$/, "/$1");
}

/** The Briefing address that opens a ruling, or a list filter. */
export function appLink(link: Pick<AnswerLink, "ruling" | "filter">): string {
  if (link.ruling) return `/?u=${encodeURIComponent(caseOf(link.ruling))}`;
  return `/?f=${link.filter || "all"}`;
}

/** Each item with a key from its content; a repeated content gets "#2", "#3", … so that keys stay unique. */
export function keyed<T>(items: T[], content: (item: T) => string): { key: string; item: T }[] {
  const seen = new Map<string, number>();
  return items.map((item) => {
    const base = content(item);
    const count = (seen.get(base) ?? 0) + 1;
    seen.set(base, count);
    return { key: count === 1 ? base : `${base}#${count}`, item };
  });
}

export function inlineText(part: Inline): string {
  return part.kind === "cite" ? `[${part.index}]` : part.text;
}

export function blockText(block: Block): string {
  return block.kind === "paragraph" ? block.inlines.map(inlineText).join("") : block.items.map((item) => item.map(inlineText).join("")).join("\n");
}
