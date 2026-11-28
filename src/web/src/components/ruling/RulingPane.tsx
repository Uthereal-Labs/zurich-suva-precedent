// The reading pane of one ruling: why it is relevant, both summaries, the original text and the history.
// The content swaps at once when another ruling opens. Only the score rolls and its meter moves.

import { AnimatePresence, motion } from "motion/react";
import { useEffect, useRef } from "react";
import { useRecordEvent } from "../../api/decisions";
import { useRuling } from "../../api/queries";
import type { DecisionInput } from "../../api/types";
import { previewOf } from "../../lib/citations";
import type { Row } from "../../lib/data";
import { errorKey } from "../../lib/errors";
import { useI18n } from "../../lib/i18n";
import { useKeyedState } from "../../lib/keyedState";
import { useToast } from "../shell/toastContext";
import { useEase } from "../ui/Motion";
import { ApprovalBar } from "./ApprovalBar";
import { Original, type Focus } from "./Original";
import { PaneTabs, type Tab } from "./PaneTabs";
import { RulingTags } from "./RulingTags";
import { SummaryTab } from "./SummaryTab";
import { Trace } from "./Trace";

interface RulingPaneProps {
  row: Row;
  /** Gets the id of the approval, for an undo; `undefined` when the approval failed. */
  onApproved?: (approval: Promise<number | undefined>) => void;
}

export function RulingPane({ row, onApproved }: RulingPaneProps) {
  const ease = useEase();
  const { t } = useI18n();
  const toast = useToast();
  const record = useRecordEvent({ onError: (error) => toast(t(errorKey(error))) });
  const decide = (event: DecisionInput) => record.mutate({ ruling: row, event });
  const ruling = useRuling(row.id);
  // undefined while the ruling loads; null when the API gave an error.
  const detail = ruling.isError ? null : ruling.data;
  const [tab, setTab] = useKeyedState<Tab>(row.case, "summary");
  const [focus, setFocus] = useKeyedState<Focus | null>(row.case, null);
  const [editing, setEditing] = useKeyedState(row.case, false);

  // Another ruling starts at the top of the pane.
  const scroller = useRef<HTMLDivElement>(null);
  const shownCase = useRef(row.case);
  useEffect(() => {
    if (shownCase.current === row.case) return;
    shownCase.current = row.case;
    scroller.current?.scrollTo(0, 0);
  });

  const jump = (id: string) => {
    setTab("original");
    setFocus({ id, at: Date.now() });
  };
  const preview = (citation: string) => previewOf(detail, citation);

  return (
    <section className="flex h-full min-h-0 min-w-0 flex-col" aria-label={row.case} data-print="flow">
      <PaneTabs tab={tab} setTab={setTab} row={row} detail={detail} />

      <div ref={scroller} className="min-h-0 flex-1 overflow-auto px-7 pb-7 pt-[22px]" data-print="flow">
        <div>
          <h2 className="text-[19px] font-semibold leading-[1.28] tracking-[-0.018em] text-ink">{row.subject}</h2>
          <RulingTags row={row} detail={detail} />

          {detail === undefined && <div className="mt-8 h-40 animate-pulse rounded bg-panel" />}
          {detail === null && <p className="mt-6 text-muted">{t(errorKey(ruling.error))}</p>}

          <AnimatePresence initial={false}>
            <motion.div
              key={tab}
              id={`pane-panel-${tab}`}
              role="tabpanel"
              aria-labelledby={`pane-tab-${tab}`}
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              transition={ease(0.12)}
            >
              {detail && tab === "summary" && (
                <SummaryTab
                  row={row}
                  detail={detail}
                  decide={decide}
                  editing={editing}
                  setEditing={setEditing}
                  onRef={jump}
                  preview={preview}
                />
              )}
              {detail && tab === "original" && (
                <div className="mt-5">
                  <Original detail={detail} focus={focus} id={row.ecli} rulingId={row.id} scroller={scroller} />
                </div>
              )}
              {detail && tab === "trace" && (
                <div className="mt-6">
                  <Trace row={row} detail={detail} />
                </div>
              )}
            </motion.div>
          </AnimatePresence>
        </div>
      </div>

      {detail?.summary && (
        <ApprovalBar
          row={row}
          record={record}
          onApproved={onApproved}
          onEdit={() => {
            setTab("summary");
            setEditing(true);
          }}
        />
      )}
    </section>
  );
}
