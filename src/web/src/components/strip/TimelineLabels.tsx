// The labels under the axis of the timeline: one button for each month and, where they fit, one for each week.

import { useI18n } from "../../lib/i18n";
import { monthName } from "../../lib/period";
import type { Month, Week } from "../../lib/timeline";
import type { Range } from "../../lib/data";

const MONTH_LABEL = 64;
const WEEK_LABEL = 30;

interface LabelsProps {
  months: Month[];
  weeks: Week[];
  step: number;
  range: Range | null;
  onToggle: (period: Range) => void;
}

export function TimelineLabels({ months, weeks, step, range, onToggle }: LabelsProps) {
  const { lang, t } = useI18n();
  const on = (from: string, to: string) => range?.from === from && range.to === to;
  return (
    <>
      {weeks.map((week) => {
        const x = week.position * step;
        const nearMonth = months.some((month) => x >= month.position * step - 48 && x < month.position * step + MONTH_LABEL);
        if (nearMonth || 5.45 * step < WEEK_LABEL) return null;
        const pressed = on(week.iso, week.end);
        return (
          <button
            key={week.iso}
            type="button"
            aria-pressed={pressed}
            className={`num absolute bottom-0 h-4 whitespace-nowrap rounded-[3px] px-0.5 text-[10px] leading-4 transition-colors duration-[120ms] hover:text-on-ink ${
              pressed ? "font-semibold text-on-ink" : "text-on-ink/55"
            }`}
            style={{ left: x + 1 }}
            onClick={() => onToggle({ from: week.iso, to: week.end })}
          >
            {t("strip.week", { n: week.number })}
          </button>
        );
      })}
      {months.map((month) => {
        const pressed = on(month.iso, month.end);
        return (
          <button
            key={month.iso}
            type="button"
            aria-pressed={pressed}
            className={`absolute bottom-0 h-4 whitespace-nowrap rounded-[3px] px-1 text-[11px] leading-4 transition-colors duration-[120ms] hover:text-on-ink ${
              pressed ? "font-semibold text-on-ink" : "font-medium text-on-ink/80"
            }`}
            style={{ left: Math.max(0, month.position * step - 1) + 2 }}
            onClick={() => onToggle({ from: month.iso, to: month.end })}
          >
            {monthName(month.label, lang)}
          </button>
        );
      })}
    </>
  );
}
