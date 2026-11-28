// The views of an open ruling as three compact tabs: the summary, the original ruling and the history. Each tab has a
// small icon, its name and a short grey hint of what it holds; the chosen tab has a topaz edge and a soft topaz
// fill. The link to the ruling on bger.ch closes the row.

import { ArrowUpRight, FileText, History, ScrollText } from "lucide-react";
import { useRef, type KeyboardEvent } from "react";
import type { RulingDetail } from "../../api/types";
import { stateOf } from "../../lib/briefing";
import type { Row } from "../../lib/data";
import { useI18n } from "../../lib/i18n";

export type Tab = "summary" | "original" | "trace";
const TABS: Tab[] = ["summary", "original", "trace"];
const ICONS = { summary: FileText, original: ScrollText, trace: History } as const;
/** The steps of the pipeline that the history always shows before the lawyer's own. */
const PIPELINE_STEPS = 5;

interface PaneTabsProps {
  tab: Tab;
  setTab: (tab: Tab) => void;
  row: Row;
  /** The ruling in full; `undefined` while it loads, `null` on an error. */
  detail: RulingDetail | null | undefined;
}

export function PaneTabs({ tab, setTab, row, detail }: PaneTabsProps) {
  const { t, n } = useI18n();
  const tabRefs = useRef<(HTMLButtonElement | null)[]>([]);
  const onTabKey = (event: KeyboardEvent<HTMLButtonElement>, at: number) => {
    const step = event.key === "ArrowRight" ? 1 : event.key === "ArrowLeft" ? -1 : 0;
    if (!step) return;
    event.preventDefault();
    const next = (at + step + TABS.length) % TABS.length;
    setTab(TABS[next]);
    tabRefs.current[next]?.focus();
  };

  // What each view holds, in one line.
  const state = stateOf(row);
  const considerations = detail?.paragraphs.filter((paragraph) => paragraph.section === "considerations").length;
  const yours = row.decision?.history.length ?? 0;
  const hints: Record<Tab, string> = {
    summary: state === "rejected" ? t(`grade.${row.effective}`) : t(`state.${state}`),
    original: considerations === undefined ? "…" : n(considerations),
    trace: n(PIPELINE_STEPS + yours),
  };
  const titles: Record<Tab, string> = {
    summary: "",
    original: considerations === undefined ? "" : t("view.considerations", { n: n(considerations) }),
    trace: `${t("view.steps", { n: n(PIPELINE_STEPS + yours) })}${yours ? t("view.yours", { n: n(yours) }) : ""}`,
  };

  return (
    <div className="flex h-[47px] flex-none items-center gap-1.5 border-b border-line px-7" data-print="hide">
      <div className="flex items-center gap-1.5" role="tablist">
        {TABS.map((id, at) => {
          const Icon = ICONS[id];
          const on = tab === id;
          return (
            <button
              key={id}
              ref={(element) => {
                tabRefs.current[at] = element;
              }}
              id={`pane-tab-${id}`}
              role="tab"
              aria-selected={on}
              aria-controls={`pane-panel-${id}`}
              tabIndex={on ? 0 : -1}
              onKeyDown={(event) => onTabKey(event, at)}
              onClick={() => setTab(id)}
              title={titles[id] || undefined}
              className={`flex h-8 items-center gap-1.5 whitespace-nowrap rounded-lg border px-3 text-[13.5px] font-medium transition-colors duration-[120ms] ${
                on ? "border-topaz bg-topaz-soft text-ink" : "border-transparent text-muted hover:bg-panel hover:text-ink"
              }`}
            >
              <Icon size={15} strokeWidth={1.7} className={on ? "text-topaz-ink" : ""} />
              {t(`tab.${id}`)}
              <span className={`num text-[12px] font-normal ${on ? "text-topaz-ink" : "text-faint"}`}>{hints[id]}</span>
            </button>
          );
        })}
      </div>
      <a href={row.bger_url} target="_blank" rel="noreferrer" className="ml-auto flex items-center gap-0.5 text-[13px] font-medium text-topaz-ink hover:underline">
        bger.ch <ArrowUpRight size={14} strokeWidth={1.8} />
      </a>
    </div>
  );
}
