// The history of a ruling: the steps of the pipeline, then each decision of the lawyer. Each step has its icon on a
// line; a step that is still pending has a dashed ring.

import { Download, FileText, Gauge, ListChecks, Quote, UserRound } from "lucide-react";
import type { ReactNode } from "react";
import type { RulingDetail } from "../../api/types";
import { points, scoreOf, type Row } from "../../lib/data";
import { historyKey } from "../../lib/history";
import { useI18n } from "../../lib/i18n";

interface Step {
  key: string;
  title: string;
  detail: string;
  note?: string;
  done: boolean;
  you?: boolean;
  icon: ReactNode;
}

const ICON = { size: 13, strokeWidth: 1.6 };

export function Trace({ row, detail }: { row: Row; detail: RulingDetail }) {
  const { t, date, lang, n } = useI18n();
  const knowledge = detail.knowledge;
  const quotes = knowledge?.claims.flatMap((claim) => claim.quotes) ?? [];
  const steps: Step[] = [
    { key: "crawl", title: t("trace.crawl"), detail: t("trace.crawlD"), done: true, icon: <Download {...ICON} /> },
    {
      key: "listed",
      title: t("trace.listed"),
      detail: row.published ? t("trace.listedD", { d: date(row.published) }) : t("trace.notListed"),
      done: true,
      icon: <ListChecks {...ICON} />,
    },
    knowledge
      ? {
          key: "objects",
          title: t("trace.objects"),
          detail: t("ko.trace", {
            n: n(knowledge.claims.length),
            v: n(quotes.filter((quote) => quote.verified).length),
            q: n(quotes.length),
            g: n(knowledge.gaps.length),
          }),
          done: true,
          icon: <Quote {...ICON} />,
        }
      : { key: "objects", title: t("trace.objects"), detail: t("trace.objectsD", { n: detail.paragraphs.length }), done: true, icon: <FileText {...ICON} /> },
    {
      key: "triage",
      title: t("trace.triage"),
      detail: detail.assessment ? t("trace.triageD", { n: points(scoreOf(row)) }) : `${t("trace.triageD", { n: points(scoreOf(row)) })} · ${t("trace.noAgent")}`,
      done: true,
      icon: <Gauge {...ICON} />,
    },
    {
      key: "summary",
      title: t("trace.summary"),
      detail: detail.summary ? t("trace.summaryD") : t("trace.pending"),
      done: Boolean(detail.summary),
      icon: <FileText {...ICON} />,
    },
    ...(row.decision?.history ?? []).map((entry) => ({
      key: `event-${entry.id}`,
      title: `${t("trace.you")}: ${t(historyKey(entry))}`,
      detail: new Date(entry.at).toLocaleString(lang === "fr" ? "fr-CH" : lang === "en" ? "en-GB" : "de-CH", { dateStyle: "short", timeStyle: "short" }),
      note: entry.note ?? undefined,
      done: true,
      you: true,
      icon: <UserRound {...ICON} />,
    })),
  ];
  return (
    <ol>
      {steps.map((step, index) => (
        <li key={step.key} className="relative grid grid-cols-[24px_minmax(0,1fr)] gap-x-3 pb-5 last:pb-0">
          {index < steps.length - 1 && <span aria-hidden className="absolute bottom-0 left-[11.5px] top-6 w-px bg-line" />}
          <span
            className={`flex size-6 items-center justify-center rounded-full border ${
              step.you ? "border-topaz bg-topaz-soft text-topaz-ink" : step.done ? "border-line bg-surface text-ink" : "border-dashed border-line-dashed bg-surface text-faint"
            }`}
          >
            {step.icon}
          </span>
          <div className="pt-0.5">
            <div className={`font-medium ${step.done ? "text-ink" : "text-muted"}`}>{step.title}</div>
            <div className="text-[13px] text-muted">{step.detail}</div>
            {step.note && <p className="mt-1 border-l-2 border-line pl-2.5 text-[13px] text-text">{step.note}</p>}
          </div>
        </li>
      ))}
    </ol>
  );
}
