// The top of the rail. It sits on the hero band, in the grid row of the top strip, so the band ends on one line
// across the whole width. It opens the cover page again. The strip alone sets the height of the band row: the cell
// follows it, and its two logos cross-fade when the strip folds, so the band edge moves in one motion. The live
// clock stands at the bottom of the band, on the line of the grade tiles.

import { AnimatePresence, motion } from "motion/react";
import { useI18n } from "../../lib/i18n";
import { useEase } from "../ui/Motion";
import { Brand } from "./Brand";
import { LiveClock } from "./LiveClock";

export function BrandCell({ onCover, collapsed = false }: { onCover: () => void; collapsed?: boolean }) {
  const { t } = useI18n();
  const ease = useEase();
  return (
    <div data-print="hide" className="relative col-start-1 row-start-1 border-r border-on-ink/15 text-on-ink">
      <div className="absolute inset-0 flex flex-col items-center overflow-hidden px-3 pb-4 pt-6 text-center">
        {/* The logos cross-fade inside a box whose height follows the fold, so the clock under them moves smoothly. */}
        <div className={`relative w-full flex-none transition-[height] duration-200 ease-[var(--ease-out-soft)] ${collapsed ? "h-7" : "h-[124px]"}`}>
        <AnimatePresence initial={false}>
          <motion.button
            key={collapsed ? "line" : "stack"}
            type="button"
            className="absolute inset-x-0 top-0 flex flex-col items-center rounded-lg px-1"
            aria-label={t("cover.open")}
            onClick={onCover}
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0, transition: ease(0.1) }}
            transition={ease(0.18)}
          >
            <Brand tone="dark" size={collapsed ? "md" : "stack"} />
            {!collapsed && <span className="mt-3 text-[12.5px] leading-[1.4] text-on-ink/80">{t("brand.tagline")}</span>}
          </motion.button>
        </AnimatePresence>
        </div>
        <div className="mt-auto w-full">
          <LiveClock tile short={collapsed} />
        </div>
      </div>
    </div>
  );
}
