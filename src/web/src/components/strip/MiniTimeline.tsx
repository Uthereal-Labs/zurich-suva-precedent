// The folded timeline: one thin bar for each day of the axis, the accepted rulings (grade 3 or 4) in orange, on the
// decision dates like the timeline. Days outside the chosen period fade. A click unfolds the strip.

import { useData } from "../../lib/data";
import { useI18n } from "../../lib/i18n";
import { buildDays } from "../../lib/timeline";
import { Tip } from "../ui/Tip";

export function MiniTimeline({ onExpand }: { onExpand: () => void }) {
  const { t } = useI18n();
  const { rows, range } = useData();
  const { days } = buildDays(rows);
  const most = Math.max(...days.map((day) => day.kept.length), 1);
  return (
    <Tip text={t("strip.expand")}>
      <button
        type="button"
        onClick={onExpand}
        aria-label={t("strip.expand")}
        className="glass flex h-[38px] min-w-0 flex-1 items-end gap-[2px] rounded-[19px] px-4 py-2"
      >
        {days.map((day) => (
          <span
            key={day.iso}
            className={`flex h-full min-w-[2px] flex-1 flex-col justify-end ${!range || (day.iso >= range.from && day.iso <= range.to) ? "" : "opacity-30"}`}
          >
            <i className="block bg-orange" style={{ height: `${(day.kept.length / most) * 100}%` }} />
          </span>
        ))}
      </button>
    </Tip>
  );
}
