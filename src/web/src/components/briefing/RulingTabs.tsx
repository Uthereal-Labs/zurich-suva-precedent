// The header line of the Briefing: folder tabs on its bottom edge. The first tab is the list of rulings; each ruling
// that the lawyer opens gets a tab after it, with its case number and title. Drag a ruling tab to move it. The list
// tools stand at the right while the list is open.

import { TriangleAlert, X } from "lucide-react";
import { AnimatePresence, Reorder } from "motion/react";
import type { ReactNode } from "react";
import { useData } from "../../lib/data";
import { useI18n } from "../../lib/i18n";
import { movingSignals } from "../../lib/precedents";
import { useEase } from "../ui/Motion";

interface RulingTabsProps {
  tabs: string[];
  onReorder: (tabs: string[]) => void;
  /** The open ruling, or `null`. */
  active: string | null;
  showList: boolean;
  onList: () => void;
  onOpen: (caseNo: string) => void;
  onClose: (caseNo: string) => void;
  /** The list tools at the right. */
  children: ReactNode;
}

export function RulingTabs({ tabs, onReorder, active, showList, onList, onOpen, onClose, children }: RulingTabsProps) {
  const { t } = useI18n();
  const { byCase } = useData();
  const ease = useEase();
  return (
    <header className="flex h-16 flex-none items-end gap-4 border-b border-line bg-panel px-5" data-print="hide">
      <div role="tablist" aria-label={t("tabs.label")} className="-mb-px flex min-w-0 items-end gap-1">
        <button
          type="button"
          role="tab"
          aria-selected={showList}
          onClick={onList}
          className={`flex h-[50px] flex-none items-center rounded-t-xl border border-b-0 px-4 transition-colors duration-[120ms] ${
            showList ? "border-line bg-surface" : "border-transparent bg-line/70 hover:bg-line"
          }`}
        >
          <span className={`text-[22px] font-semibold leading-none tracking-[-0.025em] ${showList ? "text-ink" : "text-muted"}`}>{t("tabs.list")}</span>
        </button>
        <Reorder.Group as="div" axis="x" values={tabs} onReorder={onReorder} className="flex min-w-0 items-end gap-1 overflow-x-auto">
          <AnimatePresence initial={false}>
            {tabs.map((caseNo) => {
              const row = byCase.get(caseNo);
              const on = !showList && caseNo === active;
              return (
                <Reorder.Item
                  as="div"
                  key={caseNo}
                  value={caseNo}
                  whileDrag={{ scale: 1.03, zIndex: 10 }}
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  exit={{ opacity: 0, transition: ease(0.1) }}
                  transition={ease(0.18)}
                  className={`relative flex h-[42px] max-w-[260px] flex-none cursor-grab items-center rounded-t-lg border border-b-0 transition-colors duration-[120ms] active:cursor-grabbing ${
                    on ? "border-line bg-surface text-ink" : "border-transparent bg-line/70 text-text hover:bg-line"
                  }`}
                >
                  <button type="button" role="tab" aria-selected={on} onClick={() => onOpen(caseNo)} className="flex min-w-0 items-center gap-2 py-2 pl-3.5 pr-1 text-left">
                    {row && movingSignals(row).length > 0 && <TriangleAlert size={13} strokeWidth={2} className="flex-none text-bad" />}
                    <span className="case flex-none text-[12.5px] font-medium">{caseNo}</span>
                    <span className={`truncate text-[12.5px] ${on ? "text-text" : "text-muted"}`}>{row?.subject}</span>
                  </button>
                  <button
                    type="button"
                    className="mr-1.5 grid size-6 flex-none place-items-center rounded-full text-muted transition-colors duration-[120ms] hover:bg-ink/10 hover:text-ink"
                    aria-label={t("tabs.close", { c: caseNo })}
                    onClick={() => onClose(caseNo)}
                  >
                    <X size={13} strokeWidth={1.8} />
                  </button>
                </Reorder.Item>
              );
            })}
          </AnimatePresence>
        </Reorder.Group>
      </div>
      {showList && <div className="ml-auto flex flex-none items-center gap-2 self-center">{children}</div>}
    </header>
  );
}
