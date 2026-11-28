// The table of contents of an original ruling: its sections, the letters of the facts ("A") and the considerations
// to two levels ("4", "4.1"), also when the ruling starts a consideration at its first part. Each paragraph belongs
// to the last entry above it.

import type { Paragraph } from "../api/types";
import { sections } from "./citations";

export interface TocEntry {
  id: string;
  /** The element that a click scrolls to. */
  target: string;
  label: string;
  level: 0 | 1 | 2;
}

const FACT_RE = /^([A-Z])(?:\.|$)/;
const CONSIDERATION_RE = /^(\d+)(?:\.(\d+))?/;

function levels(label: string): string[] {
  const match = CONSIDERATION_RE.exec(label);
  if (!match) return [];
  return match[2] ? [match[1], `${match[1]}.${match[2]}`] : [match[1]];
}

export function tableOfContents(
  paragraphs: Paragraph[],
  sectionLabel: (section: Paragraph["section"]) => string,
): { entries: TocEntry[]; entryOf: Map<string, string> } {
  const entries: TocEntry[] = [];
  const entryOf = new Map<string, string>();
  const seen = new Set<string>();
  for (const group of sections(paragraphs)) {
    if (group.section === "header") continue;
    let current = `sec-${group.section}`;
    if (!seen.has(current)) {
      seen.add(current);
      entries.push({ id: current, target: current, label: sectionLabel(group.section), level: 0 });
    }
    for (const paragraph of group.items) {
      const label = paragraph.reference.replace(/^E\.\s*/, "");
      // A fact letter ("A", also for "A.a"), or a consideration and its first part ("4" and "4.1", also for "4.1.2").
      const parts = group.section === "facts" ? (FACT_RE.exec(label)?.slice(1, 2) ?? []) : group.section === "considerations" ? levels(label) : [];
      parts.forEach((part, index) => {
        current = `toc-${group.section}-${part}`;
        if (seen.has(current)) return;
        seen.add(current);
        entries.push({ id: current, target: `para-${paragraph.id}`, label: part, level: index === 0 ? 1 : 2 });
      });
      entryOf.set(paragraph.id, current);
    }
  }
  return { entries, entryOf };
}
