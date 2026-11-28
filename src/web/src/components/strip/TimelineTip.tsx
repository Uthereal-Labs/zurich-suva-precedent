// The tooltip of the timeline: the ruling under the pointer, the period of a drag, or the figures of one day.

import type { Row } from "../../lib/data";
import { useI18n } from "../../lib/i18n";
import type { Day } from "../../lib/timeline";

interface Figures {
  kept: number;
  look: number;
  rejected: number;
}

interface TipProps {
  ruling: Row | null;
  period: (Figures & { days: number; from: string; to: string }) | null;
  day: Day | null;
}

export function useFigures() {
  const { t, n } = useI18n();
  return (counts: Figures) =>
    `${n(counts.kept)} ${t("grade.accepted")} · ${n(counts.look)} ${t("grade.2").toLocaleLowerCase()} · ${n(counts.rejected)} ${t("grade.rejected")}`;
}

export function TimelineTip({ ruling, period, day }: TipProps) {
  const { date, t } = useI18n();
  const figures = useFigures();
  if (ruling) {
    return (
      <>
        <div className="flex items-baseline gap-2 whitespace-nowrap">
          <b className="case font-semibold">{ruling.case}</b>
          <span className="num opacity-80">
            {t(`grade.${ruling.effective}`)}
          </span>
        </div>
        <div className="mt-0.5 line-clamp-2 opacity-90">{ruling.subject}</div>
      </>
    );
  }
  if (period) {
    return (
      <div className="whitespace-nowrap">
        <b className="font-semibold">
          {date(period.from)} – {date(period.to)}
        </b>
        <span className="num ml-2 opacity-80">
          {t("strip.days", { n: period.days })} · {figures(period)}
        </span>
      </div>
    );
  }
  if (!day) return null;
  return (
    <div className="whitespace-nowrap">
      <b className="font-semibold">{date(day.iso)}</b>
      <span className="num ml-2 opacity-80">{figures({ kept: day.kept.length, look: day.look.length, rejected: day.rejected })}</span>
      <div className="mt-0.5 opacity-70">{t("strip.hint")}</div>
    </div>
  );
}
