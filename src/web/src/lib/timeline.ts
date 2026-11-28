// The columns of the top strip: one for each working day with data, with a small gap before each Monday.
// The axis runs from the first decision to the last one, so it has no empty ends. A month or a week
// that the data cuts short covers only its days with data.

import type { Range, Row } from "./data";
import { accepted } from "./grade";

export interface Day {
  iso: string;
  position: number;
  /** The accepted rulings (grade 4, then 3): one square each, from the axis up. */
  kept: Row[];
  /** The rulings worth a look (grade 2): the bright upper part of the bar below the axis. */
  look: Row[];
  /** The other rejected rulings (grade 1): the faint lower part of the bar below the axis. */
  rejected: number;
}

export interface Month {
  /** The first day of the month with data. */
  iso: string;
  /** The first day of the calendar month, for its name. */
  label: string;
  position: number;
  /** The last day of the month with data. */
  end: string;
}

export interface Week {
  iso: string;
  position: number;
  end: string;
  number: number;
}

export function isoDay(date: Date): string {
  return `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, "0")}-${String(date.getDate()).padStart(2, "0")}`;
}

/** The ISO 8601 week number: the week with the year's first Thursday is week 1. */
export function isoWeek(date: Date): number {
  const thursday = new Date(Date.UTC(date.getFullYear(), date.getMonth(), date.getDate()));
  thursday.setUTCDate(thursday.getUTCDate() + 4 - (thursday.getUTCDay() || 7));
  const yearStart = Date.UTC(thursday.getUTCFullYear(), 0, 1);
  return Math.ceil(((thursday.getTime() - yearStart) / 86_400_000 + 1) / 7);
}

/** The first and the last day of decision, or `null` when there is no ruling. */
export function boundsOf(rows: Row[]): Range | null {
  const dates = rows.map((row) => row.decided);
  if (!dates.length) return null;
  return { from: dates.reduce((a, b) => (b < a ? b : a)), to: dates.reduce((a, b) => (b > a ? b : a)) };
}

/** The days, months and weeks of the axis, and the width of all columns in column units. */
export function buildDays(rows: Row[]): { days: Day[]; span: number; months: Month[]; weeks: Week[] } {
  const bounds = boundsOf(rows);
  if (!bounds) return { days: [], span: 1, months: [], weeks: [] };
  const inside = (from: string, to: string) => ({ from: from < bounds.from ? bounds.from : from, to: to > bounds.to ? bounds.to : to });
  const byDay = new Map<string, Day>();
  const days: Day[] = [];
  const months: Month[] = [];
  const weeks: Week[] = [];
  let position = 0;
  const end = new Date(bounds.to + "T12:00:00");
  for (
    let cursor = new Date(bounds.from + "T12:00:00");
    cursor <= end;
    cursor = new Date(cursor.getFullYear(), cursor.getMonth(), cursor.getDate() + 1, 12)
  ) {
    const weekday = cursor.getDay();
    if (cursor.getDate() === 1 || !months.length) {
      const label = isoDay(new Date(cursor.getFullYear(), cursor.getMonth(), 1, 12));
      const { from, to } = inside(label, isoDay(new Date(cursor.getFullYear(), cursor.getMonth() + 1, 0, 12)));
      months.push({ iso: from, label, position, end: to });
    }
    if (weekday === 0 || weekday === 6) continue;
    if (weekday === 1 && position > 0) position += 0.45;
    if (weekday === 1 || !weeks.length) {
      const friday = new Date(cursor.getFullYear(), cursor.getMonth(), cursor.getDate() + 5 - weekday, 12);
      const { from, to } = inside(isoDay(cursor), isoDay(friday));
      weeks.push({ iso: from, position, end: to, number: isoWeek(cursor) });
    }
    const day: Day = { iso: isoDay(cursor), position, kept: [], look: [], rejected: 0 };
    byDay.set(day.iso, day);
    days.push(day);
    position += 1;
  }
  for (const row of rows) {
    const day = byDay.get(row.decided);
    if (!day) continue;
    if (accepted(row.effective)) day.kept.push(row);
    else if (row.effective === 2) day.look.push(row);
    else day.rejected += 1;
  }
  for (const day of days) day.kept.sort((a, b) => b.effective - a.effective);
  return { days, span: Math.max(position, 1), months, weeks };
}

/** The ruling whose square is under a point of a column, counted from the axis up; `null` between squares. */
export function squareAt(day: Day, fromAxis: number, size: number, gap: number): Row | null {
  if (fromAxis < 0) return null;
  const index = Math.floor(fromAxis / (size + gap));
  const within = fromAxis - index * (size + gap);
  if (within > size) return null;
  return day.kept[index] ?? null;
}

/** The figures of the days inside a period: what the tooltip shows while the lawyer drags. */
export function sumDays(days: Day[], period: Range): { days: number; kept: number; look: number; rejected: number } {
  const inside = days.filter((day) => day.iso >= period.from && day.iso <= period.to);
  return {
    days: inside.length,
    kept: inside.reduce((total, day) => total + day.kept.length, 0),
    look: inside.reduce((total, day) => total + day.look.length, 0),
    rejected: inside.reduce((total, day) => total + day.rejected, 0),
  };
}

/** The two ends of a drag in date order. */
export function ordered(a: string, b: string): Range {
  return a <= b ? { from: a, to: b } : { from: b, to: a };
}

/** The rulings whose grade differs between two versions of the rows. */
export function changedCases(before: Row[], after: Row[]): Set<string> {
  const was = new Map(before.map((row) => [row.case, row.effective]));
  return new Set(after.filter((row) => was.get(row.case) !== row.effective).map((row) => row.case));
}
