// One ruling in the Briefing list. It reads like a note of the lawyer: the grade, the ruling and its court, what the
// ruling decides (the gist that the Knowledge objects state) with its acts, and its topic. The
// row is a link: a click opens the ruling in its tab; Cmd or Ctrl and click opens a new browser tab.

import { ArrowRight, Eye, TriangleAlert } from "lucide-react";
import { Link } from "react-router";
import { mainActs, needsCheck } from "../../lib/briefing";
import type { Row } from "../../lib/data";
import { accepted } from "../../lib/grade";
import { useI18n } from "../../lib/i18n";
import { movingSignals } from "../../lib/precedents";
import { BgeBadge } from "../caselaw/BgeBadge";
import { buttonClass } from "../ui/buttonClass";
import { StatusSquare } from "../ui/StatusSquare";
import { Tag } from "../ui/Tag";

/** The columns of the list; the header of the list uses the same. */
export const ROW_COLUMNS = "grid-cols-[72px_136px_minmax(0,1fr)_minmax(0,190px)_88px]";

interface ListRowProps {
  row: Row;
  selected: boolean;
  /** The query string of the Briefing with this ruling open in its tab. */
  search: string;
}

export function ListRow({ row, selected, search }: ListRowProps) {
  const { t, date } = useI18n();
  const kept = accepted(row.effective);
  const moving = movingSignals(row)[0];
  // An accepted ruling shows what it decides, or "pending" before its Knowledge objects exist. A rejected ruling
  // shows why: the lawyer's grade, the reason of the rules, or the basis of its grade.
  const gist = kept
    ? (row.contribution ?? t("trace.pending"))
    : row.decision?.grade
      ? t("reason.expert")
      : row.reason
        ? t(`reason.${row.reason}`)
        : t(`basis.${row.basis}`);
  return (
    <Link
      to={{ search }}
      aria-current={selected || undefined}
      className={`group relative grid cursor-pointer ${ROW_COLUMNS} gap-x-5 border-b border-line px-7 py-4 transition-colors duration-[120ms] ${
        selected ? "bg-topaz-soft" : "hover:bg-panel"
      }`}
    >
      {selected && <span className="absolute inset-y-0 left-0 w-[3px] bg-topaz" />}
      <div>
        <div className="flex items-start gap-2">
          <StatusSquare grade={row.effective} className="mt-[4px] flex-none" />
          <span className={`text-[13px] font-medium leading-[1.35] ${kept ? "text-ink" : "text-muted"}`}>{t(`grade.${row.effective}`)}</span>
        </div>
      </div>
      <div className="flex flex-col text-xs text-muted">
        <span className="case text-[12.5px] font-medium text-ink">{row.case}</span>
        <span className="num mt-[3px]">{date(row.decided)}</span>
        <span className="mt-[3px]">
          {row.chamber} · {t("list.bench", { n: row.bench })} · {row.language.toUpperCase()}
        </span>
        <span className="num mt-[3px] text-faint">{row.published ? t("list.published", { d: date(row.published) }) : t("list.unpublished")}</span>
      </div>
      <div className="min-w-0">
        <div className={`line-clamp-1 font-medium ${kept ? "text-ink" : "text-muted"}`}>{row.subject}</div>
        <p lang={kept && row.contribution ? row.language : undefined} className="mt-1 line-clamp-2 text-[13px] leading-[1.5] text-text">
          {gist}
        </p>
        <div className="mt-2 flex flex-wrap items-center gap-1.5">
          {needsCheck(row) && (
            <Tag tone="check">
              <Eye size={12} strokeWidth={2} />
              {t("list.check")}
            </Tag>
          )}
          {moving ? (
            <Tag tone="bad">
              <TriangleAlert size={12} strokeWidth={2} />
              {t(`signal.${moving.kind}`)}
            </Tag>
          ) : (
            row.novelty && row.novelty !== "restated" && <Tag tone="alert">{t(`novelty.${row.novelty}`)}</Tag>
          )}
          {row.bge_planned && <BgeBadge />}
          <Tag>{t(`outcome.${row.outcome}`)}</Tag>
          {mainActs(row.laws_cited).map((act) => (
            <Tag key={act}>{act}</Tag>
          ))}
        </div>
      </div>
      <div className="min-w-0 text-[12.5px] leading-[1.45]">
        <div className="line-clamp-2 font-medium text-ink">{t(`topic.${row.topic}`)}</div>
        {row.suva_party && <div className="mt-1 text-muted">{t("list.suva")}</div>}
      </div>
      <div className="flex items-start justify-end">
        {/* The whole row is the link; this is its visible action. */}
        <span aria-hidden className={buttonClass("default", "sm", "whitespace-nowrap bg-surface group-hover:border-topaz group-hover:text-topaz-ink")}>
          {t("list.open")}
          <ArrowRight size={14} strokeWidth={1.8} />
        </span>
      </div>
    </Link>
  );
}
