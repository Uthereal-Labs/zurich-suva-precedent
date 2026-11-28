// The period of the briefing: a glass pill under the strip title. It opens a picker with the latest week, the whole
// period, each month and each week, and two dates. Every choice stays inside the days that have data.

import { ChevronDown } from "lucide-react";
import { useState } from "react";
import { useData } from "../../lib/data";
import { useI18n } from "../../lib/i18n";
import { monthName, periodLabel } from "../../lib/period";
import { boundsOf, buildDays } from "../../lib/timeline";
import { Button } from "../ui/Button";
import { Chip } from "../ui/Chip";
import { Field } from "../ui/Field";
import { Popover } from "../ui/Popover";

export function Period() {
  const { t, lang, date } = useI18n();
  const { rows, range, setRange } = useData();
  const [open, setOpen] = useState(false);
  const [from, setFrom] = useState("");
  const [to, setTo] = useState("");
  const bounds = boundsOf(rows);
  const { months, weeks } = buildDays(rows);
  if (!bounds) return null;
  const month = (iso: string) => monthName(iso, lang);
  const title = range ? periodLabel(range, lang, month, date) : `${month(bounds.from)} – ${month(bounds.to)} ${bounds.to.slice(0, 4)}`;
  const pick = (next: { from: string; to: string } | null) => {
    setRange(next);
    setOpen(false);
  };
  const on = (option: { iso: string; end: string }) => range?.from === option.iso && range.to === option.end;
  const toggle = (option: { iso: string; end: string }) => pick(on(option) ? null : { from: option.iso, to: option.end });
  const latest = weeks.at(-1);
  const custom = from && to && from <= to ? { from, to } : null;

  return (
    <Popover
      open={open}
      onOpenChange={(next) => {
        setOpen(next);
        setFrom(range?.from ?? bounds.from);
        setTo(range?.to ?? bounds.to);
      }}
      align="start"
      trigger={
        <button
          type="button"
          data-tour="period"
          aria-label={`${title}. ${t("period.pick")}`}
          className="glass group flex h-8 items-center gap-1.5 rounded-full pl-3.5 pr-2.5 text-[13.5px] font-semibold text-on-ink transition-[border-color,transform] duration-150 ease-[var(--ease-out-soft)] hover:border-on-ink/60 active:scale-[0.97]"
        >
          {title}
          <ChevronDown size={15} strokeWidth={1.8} className="text-on-ink/80 transition-transform duration-150 group-data-[popup-open]:rotate-180" />
        </button>
      }
    >
      <p className="num text-[12px] text-muted">{t("period.bounds", { from: date(bounds.from), to: date(bounds.to) })}</p>
      <div className="mt-3 flex flex-wrap gap-1.5">
        {latest && (
          <Chip pressed={on(latest)} onClick={() => toggle(latest)}>
            {t("period.latest")}
          </Chip>
        )}
        <Chip pressed={!range} onClick={() => pick(null)}>
          {t("period.all")}
        </Chip>
      </div>
      <h3 className="h-sec mb-2 mt-4">{t("period.months")}</h3>
      <div className="flex flex-wrap gap-1.5">
        {months.map((option) => (
          <Chip key={option.iso} pressed={on(option)} onClick={() => toggle(option)}>
            {month(option.label)}
          </Chip>
        ))}
      </div>
      <h3 className="h-sec mb-2 mt-4">{t("period.weeks")}</h3>
      <div className="grid grid-cols-5 gap-1.5">
        {weeks.map((option) => (
          <Chip key={option.iso} className="px-0" pressed={on(option)} onClick={() => toggle(option)}>
            {t("strip.week", { n: option.number })}
          </Chip>
        ))}
      </div>
      <h3 className="h-sec mb-2 mt-4">{t("period.custom")}</h3>
      <form
        className="flex items-end gap-2"
        onSubmit={(event) => {
          event.preventDefault();
          if (custom) pick(custom);
        }}
      >
        <label className="flex-1 text-[12px] text-muted">
          {t("period.from")}
          <Field type="date" className="mt-1 h-8 text-[13px]" min={bounds.from} max={to || bounds.to} value={from} onChange={(event) => setFrom(event.target.value)} />
        </label>
        <label className="flex-1 text-[12px] text-muted">
          {t("period.to")}
          <Field type="date" className="mt-1 h-8 text-[13px]" min={from || bounds.from} max={bounds.to} value={to} onChange={(event) => setTo(event.target.value)} />
        </label>
        <Button variant="primary" size="sm" className="h-8" disabled={!custom}>
          {t("period.apply")}
        </Button>
      </form>
    </Popover>
  );
}
