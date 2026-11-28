// The grade of a ruling (1 to 4) is the one decision: 3 and 4 are accepted (the submitted list), 1 and 2 are rejected.

import type { Grade, RulingRow } from "../api/types";

/** The grades from the highest down: the order of the lists, the counts and the buttons. */
export const GRADES: Grade[] = [4, 3, 2, 1];

export function accepted(grade: Grade): boolean {
  return grade >= 3;
}

export function emptyCounts(): Record<Grade, number> {
  return { 4: 0, 3: 0, 2: 0, 1: 0 };
}

const ANGLE_ORDER = { direct: 0, indirect: 1, none: 2 } as const;

/** Inside grade 2: a direct angle of the gist first, then an indirect one, then the near signal. 0 for other grades. */
export function lookOrder(row: Pick<RulingRow, "angle" | "near">, grade: Grade): number {
  if (grade !== 2) return 0;
  return (row.angle ? ANGLE_ORDER[row.angle] : 2) * 2 + (row.near ? 0 : 1);
}

export type Division = "public" | "civil" | "criminal" | "social" | "other";

const DIVISIONS: Record<string, Division> = { "1": "public", "2": "public", "4": "civil", "5": "civil", "6": "criminal", "7": "criminal", "8": "social", "9": "social" };

/** The area of law of a court division, from the chamber of the case number: "7B" → criminal, "12T" → other. */
export function division(chamber: string): Division {
  return (/^\d\D/.test(chamber) && DIVISIONS[chamber[0]]) || "other";
}
