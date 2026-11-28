// The name of the period that the top strip shows.

import type { Range } from "./data";
import { LOCALE, type Lang } from "./i18n";

/** "Mai 2026" for a whole month, "7. April 2026" for one day, "1.–15. Mai 2026" inside one month, else two dates. */
export function periodLabel(range: Range, lang: Lang, month: (iso: string) => string, date: (iso: string, long?: boolean) => string): string {
  const { from, to } = range;
  if (from === to) return date(from, true);
  const sameMonth = from.slice(0, 7) === to.slice(0, 7);
  const lastDay = new Date(Number(to.slice(0, 4)), Number(to.slice(5, 7)), 0).getDate();
  const year = to.slice(0, 4);
  if (sameMonth && from.endsWith("-01") && Number(to.slice(8)) === lastDay) return `${month(from)} ${year}`;
  if (sameMonth) {
    const a = Number(from.slice(8));
    const b = Number(to.slice(8));
    return lang === "de" ? `${a}.–${b}. ${month(from)} ${year}` : `${a}–${b} ${month(from)} ${year}`;
  }
  return `${date(from)} – ${date(to)}`;
}

/** The name of the month of a date ("2026-05-04") or of a month ("2026-05"), in the language of the interface. */
export function monthName(iso: string, lang: Lang): string {
  const day = iso.length === 7 ? `${iso}-15` : iso;
  return new Date(day + "T12:00:00").toLocaleDateString(LOCALE[lang], { month: "long" });
}
