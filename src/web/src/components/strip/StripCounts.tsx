// The legend of the strip as four tiles below the timeline: the count of each grade in the period, with the
// count of the quarter as its scale when a period is chosen. A four-step meter in each tile shows the place of the
// grade on the scale; a hairline splits the grades on the list (4, 3) from the others (2, 1). The tiles have a
// fuller, darker fill of the band colour and no border. The folded strip shows them small, in one line.

import { Fragment } from "react";
import { useData } from "../../lib/data";
import { GRADES } from "../../lib/grade";
import { useI18n } from "../../lib/i18n";
import type { Grade } from "../../api/types";
import { Roll } from "../ui/Motion";
import { StatusSquare } from "../ui/StatusSquare";
import { Tip } from "../ui/Tip";

/** Four bars of rising height, filled up to the grade: the place of the grade on the scale. */
function GradeMeter({ grade }: { grade: Grade }) {
  return (
    <span aria-hidden className="flex flex-none items-end gap-[2px]">
      {[1, 2, 3, 4].map((step) => (
        <i key={step} className={`block w-[3px] rounded-[1px] ${step <= grade ? "bg-on-ink/90" : "bg-on-ink/25"}`} style={{ height: 3 + step * 2 }} />
      ))}
    </span>
  );
}

/** `tour`: the guided tour points at this legend (the one on the screen when the strip has two). */
export function StripCounts({ compact = false, tour = true }: { compact?: boolean; tour?: boolean }) {
  const { t, n } = useI18n();
  const { counts, periodCounts, range } = useData();
  return (
    <div data-tour={tour ? "legend" : undefined} className={`flex gap-2 ${compact ? "flex-none" : "mt-3"}`}>
      {GRADES.map((grade) => (
        <Fragment key={grade}>
          {/* The hairline between the grades on the list (4, 3) and the grades off it (2, 1). */}
          {grade === 2 && <span aria-hidden className="mx-1 w-px flex-none self-stretch bg-on-ink/30" />}
          <Tip text={t(`tip.grade${grade}`)}>
            <button
              type="button"
              className={`flex cursor-default items-center gap-2.5 bg-hero-shade/30 px-3.5 text-left backdrop-blur-md transition-colors duration-[120ms] hover:bg-hero-shade/40 ${compact ? "h-[38px] rounded-[19px]" : "min-w-0 flex-1 py-2.5"}`}
            >
              <StatusSquare grade={grade} tone="hero" />
              <span className="truncate text-[13px] text-on-ink/85">{t(`grade.${grade}`)}</span>
              <span className="ml-auto flex items-center gap-2.5">
                {!compact && <GradeMeter grade={grade} />}
                <b className="num text-[17px] font-semibold tracking-[-0.01em] text-on-ink">
                  <Roll value={n(periodCounts[grade])} />
                </b>
              </span>
              {range && <span className="num text-[12px] text-on-ink/65">{t("pane.of", { n: n(counts[grade]) })}</span>}
            </button>
          </Tip>
        </Fragment>
      ))}
    </div>
  );
}
