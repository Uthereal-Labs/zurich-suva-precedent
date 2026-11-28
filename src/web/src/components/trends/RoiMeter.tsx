// The live meter of expert hours saved: each month, every ruling screened and every summary drafted or approved,
// at the minutes in the two fields. An approval counts as soon as it happens.

import { useState } from "react";
import type { Trends } from "../../api/types";
import { useData } from "../../lib/data";
import { useI18n } from "../../lib/i18n";
import { minutesOf, monthlyHours } from "../../lib/trends";
import { Tip } from "../ui/Tip";
import { CountUp } from "./CountUp";
import { MinutesField } from "./MinutesField";

export function RoiMeter({ trends }: { trends: Trends }) {
  const { t, n, lang } = useI18n();
  const { rows } = useData();
  const [screenText, setScreenText] = useState("3");
  const [summaryText, setSummaryText] = useState("90");
  const screen = minutesOf(screenText);
  const summary = minutesOf(summaryText);
  const months = monthlyHours(trends.months, rows, screen, summary);
  const latest = months.at(-1);
  if (!latest) return null;
  const most = Math.max(1, ...months.map((month) => month.hours));
  const year = Math.round(months.reduce((sum, month) => sum + month.hours, 0));
  const locale = lang === "en" ? "en-GB" : lang === "fr" ? "fr-CH" : "de-CH";
  const monthName = (key: string, style: "long" | "short") =>
    new Date(key + "-15T12:00:00").toLocaleDateString(locale, { month: style, year: style === "long" ? "numeric" : undefined });

  return (
    <section>
      <div className="flex flex-wrap items-end gap-x-12 gap-y-5">
        <div>
          <p className="flex items-center gap-2 text-[13px] font-medium text-muted">
            <span className="relative flex size-2">
              <span className="absolute inline-flex size-full animate-ping rounded-full bg-ok opacity-60 motion-reduce:hidden" />
              <span className="relative inline-flex size-2 rounded-full bg-ok" />
            </span>
            {t("roi.live")}
          </p>
          <p className="mt-2 flex items-baseline gap-2">
            <span className="num text-[56px] font-semibold leading-none tracking-[-0.04em] text-ink">
              <CountUp value={Math.round(latest.hours)} />
            </span>
            <span className="text-muted">{t("roi.hoursIn", { m: monthName(latest.month, "long") })}</span>
          </p>
          <p className="num mt-2 text-[13px] text-muted">{t("roi.year", { h: n(year), m: n(months.length) })}</p>
        </div>
        <MinutesField id="minutes-screen" label={t("trends.perRuling")} text={screenText} onText={setScreenText} />
        <MinutesField id="minutes-summary" label={t("trends.perSummary")} text={summaryText} onText={setSummaryText} />
      </div>
      <div className="mt-6 flex h-28 items-end gap-1.5">
        {months.map((month) => (
          <Tip
            key={month.month}
            text={t("roi.monthTip", { m: monthName(month.month, "long"), h: n(Math.round(month.hours)), r: n(month.rulings), s: n(month.written) })}
          >
            <span className="flex h-full flex-1 cursor-default flex-col justify-end">
              <span
                className="flex flex-col justify-end transition-[height] duration-300 ease-[var(--ease-out-soft)]"
                style={{ height: `${(month.hours / most) * 100}%` }}
              >
                {month.written > 0 && <span className="block bg-orange" style={{ height: `${((month.written * summary) / 60 / month.hours) * 100}%` }} />}
                <span className="block flex-1 bg-ink/25 hover:bg-ink/40" />
              </span>
              <span className="num mt-1 text-center text-[11px] text-muted">{monthName(month.month, "short")}</span>
            </span>
          </Tip>
        ))}
      </div>
      <div className="mt-3 flex flex-wrap items-center gap-x-5 gap-y-1 text-[12.5px] text-muted">
        <span className="flex items-center gap-1.5">
          <i className="size-[9px] bg-ink/25" />
          {t("roi.screening")}
        </span>
        <span className="flex items-center gap-1.5">
          <i className="size-[9px] bg-orange" />
          {t("roi.summaries")}
        </span>
        <span>{t("roi.method", { s: n(screen), w: n(summary) })}</span>
      </div>
    </section>
  );
}
