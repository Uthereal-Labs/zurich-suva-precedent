// Interface text in German, French and English. Summaries keep their own language.
// TypeScript checks that French and English have every key of German.

import { createContext, useContext, useState, type ReactNode } from "react";
import { de, type BaseKey } from "./de";
import { deAssistant, type AssistantKey } from "./de-assistant";
import { deFrame, type FrameKey } from "./de-frame";
import { deLaw, type LawKey } from "./de-law";
import { dePages, type PagesKey } from "./de.pages";
import { en } from "./en";
import { enAssistant } from "./en-assistant";
import { enFrame } from "./en-frame";
import { enLaw } from "./en-law";
import { enPages } from "./en.pages";
import { fr } from "./fr";
import { frAssistant } from "./fr-assistant";
import { frFrame } from "./fr-frame";
import { frLaw } from "./fr-law";
import { frPages } from "./fr.pages";

export type Lang = "de" | "fr" | "en";
export type TextKey = BaseKey | AssistantKey | FrameKey | LawKey | PagesKey;

const dict: Record<Lang, Record<TextKey, string>> = {
  de: { ...de, ...deAssistant, ...deFrame, ...deLaw, ...dePages },
  fr: { ...fr, ...frAssistant, ...frFrame, ...frLaw, ...frPages },
  en: { ...en, ...enAssistant, ...enFrame, ...enLaw, ...enPages },
};
/** The locale of each language, for dates and numbers. */
export const LOCALE: Record<Lang, string> = { de: "de-CH", fr: "fr-CH", en: "en-GB" };

interface I18n {
  lang: Lang;
  setLang: (lang: Lang) => void;
  t: (key: TextKey, vars?: Record<string, string | number>) => string;
  date: (iso: string, long?: boolean) => string;
  n: (value: number) => string;
}

const Ctx = createContext<I18n | null>(null);

export function I18nProvider({ children }: { children: ReactNode }) {
  const [lang, setLangState] = useState<Lang>(() => (localStorage.getItem("regeste.lang") as Lang | null) ?? "de");
  const number = new Intl.NumberFormat("de-CH");
  const i18n: I18n = {
    lang,
    setLang: (next) => {
      localStorage.setItem("regeste.lang", next);
      document.documentElement.lang = next;
      setLangState(next);
    },
    t: (key, vars) => dict[lang][key].replace(/\{(\w+)\}/g, (_, name: string) => String(vars?.[name] ?? "")),
    date: (iso, long) => {
      if (!iso) return "";
      const d = new Date(iso.length === 10 ? iso + "T12:00:00" : iso);
      return long
        ? d.toLocaleDateString(LOCALE[lang], { day: "numeric", month: "long", year: "numeric" })
        : d.toLocaleDateString("de-CH", { day: "2-digit", month: "2-digit", year: "numeric" });
    },
    n: (value) => number.format(value),
  };
  return <Ctx.Provider value={i18n}>{children}</Ctx.Provider>;
}

export function useI18n(): I18n {
  const i18n = useContext(Ctx);
  if (!i18n) throw new Error("I18nProvider is missing");
  return i18n;
}
