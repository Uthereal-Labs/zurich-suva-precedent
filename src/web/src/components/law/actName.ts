// The name of a Swiss act in the language of the interface: French has its own abbreviations.

import type { Lang } from "../../lib/i18n";

const FRENCH: Record<string, string> = { UVG: "LAA", UVV: "OLAA", ATSG: "LPGA", ATSV: "OPGA", IVG: "LAI", IVV: "RAI" };

export function actName(act: string, lang: Lang): string {
  return lang === "fr" ? (FRENCH[act] ?? act) : act;
}
