// The language switch of the cover page and the top strip: three short codes on frosted glass, without a border. A
// white pill slides to the chosen language. The interface changes at once; the summaries keep their own language.

import { motion } from "motion/react";
import { useI18n, type Lang } from "../../lib/i18n";
import { useEase } from "../ui/Motion";

const LANGS: { id: Lang; name: string }[] = [
  { id: "de", name: "Deutsch" },
  { id: "fr", name: "Français" },
  { id: "en", name: "English" },
];

/** `group`: a name unique on the screen, so the pill slides only inside its own switch. */
export function LanguageSwitch({ group = "cover-lang" }: { group?: string }) {
  const { t, lang, setLang } = useI18n();
  const ease = useEase();
  return (
    <fieldset aria-label={t("tip.lang")} className="flex items-center rounded-full bg-on-ink/[0.12] p-[3px] backdrop-blur-md">
      {LANGS.map(({ id, name }) => {
        const on = lang === id;
        return (
          <button
            key={id}
            type="button"
            aria-pressed={on}
            aria-label={name}
            lang={id}
            onClick={() => setLang(id)}
            className={`relative isolate h-7 min-w-[38px] rounded-full px-2.5 text-[11.5px] font-semibold uppercase tracking-[0.08em] transition-colors duration-150 ${
              on ? "text-topaz-ink" : "text-on-ink/75 hover:text-on-ink"
            }`}
          >
            {on && <motion.span layoutId={group} className="absolute inset-0 -z-10 rounded-full bg-on-ink" transition={ease(0.22)} aria-hidden />}
            {id}
          </button>
        );
      })}
    </fieldset>
  );
}
