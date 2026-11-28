// The head of the strip on the hero band: "Rulings Timeline", then how many rulings of the period are accepted (grades 4 and 3), the
// period pill and the proof that every ruling is counted. The title rises into place, and a band of orange sweeps
// across it, when the app opens and each time the cover lands (`play` changes).

import { Check } from "lucide-react";
import { motion } from "motion/react";
import { useData } from "../../lib/data";
import { useI18n } from "../../lib/i18n";
import { useEase } from "../ui/Motion";
import { Period } from "./Period";

/** `compact`: the smaller title of the folded strip. `play`: a new value plays the entrance of the title again. */
export function StripTitle({ compact = false, play = 0 }: { compact?: boolean; play?: number }) {
  const { t, n } = useI18n();
  const ease = useEase();
  const { rows, range, setRange, periodCounts } = useData();
  const accepted = periodCounts[4] + periodCounts[3];
  // The count stands in orange before its words; "none" is one phrase.
  const title =
    accepted === 0 ? (
      t("strip.titleNone")
    ) : (
      <>
        <span className="text-orange">{n(accepted)}</span> {t(accepted === 1 ? "strip.titleOne" : "strip.title")}
      </>
    );
  return (
    <div className="min-w-0">
      <motion.h1
        key={play}
        initial={{ opacity: 0, y: 8 }}
        animate={{ opacity: 1, y: 0 }}
        transition={ease(0.45)}
        className={`title-swoosh font-semibold leading-[1.05] tracking-[-0.03em] transition-[font-size] duration-200 ease-[var(--ease-out-soft)] ${compact ? "text-[22px]" : "text-[30px]"}`}
      >
        {/* On a narrow screen the count goes to a second line; it never breaks inside. */}
        <span className="whitespace-nowrap font-normal text-on-ink/60">{t("strip.timeline")}</span>
        <span className="mx-2.5 font-normal text-on-ink/35" aria-hidden>
          ·
        </span>
        <wbr />
        <span className="whitespace-nowrap">{title}</span>
      </motion.h1>
      <p className="mt-2.5 flex items-center gap-1.5 whitespace-nowrap text-[13px] text-on-ink/80">
        <Period />
        <span className="mx-1.5 h-4 w-px bg-on-ink/25" aria-hidden />
        <Check size={14} strokeWidth={2.2} className="text-on-ink" />
        {t("strip.accounted", { n: n(rows.length) })}
        {range && (
          <button type="button" className="ml-2 font-medium text-on-ink underline-offset-2 hover:underline" onClick={() => setRange(null)}>
            {t("strip.clear")}
          </button>
        )}
      </p>
    </div>
  );
}
