// The bar at the bottom of the reading pane: approve or edit, then the steps after the approval.

import { Check, Pencil } from "lucide-react";
import { AnimatePresence, motion } from "motion/react";
import { recordedId, type useRecordEvent } from "../../api/decisions";
import type { Action } from "../../api/types";
import type { Row } from "../../lib/data";
import { useI18n } from "../../lib/i18n";
import { useKeyedState } from "../../lib/keyedState";
import { TeamDialog } from "../loop/TeamDialog";
import { useToast } from "../shell/toastContext";
import { Button } from "../ui/Button";
import { DrawCheck, useEase } from "../ui/Motion";
import { Tip } from "../ui/Tip";
import { ActionChips } from "./ActionChips";

interface ApprovalBarProps {
  row: Row;
  record: ReturnType<typeof useRecordEvent>;
  /** Gets the id of the approval, for an undo; `undefined` when the approval failed. */
  onApproved?: (approval: Promise<number | undefined>) => void;
  onEdit: () => void;
}

export function ApprovalBar({ row, record, onApproved, onEdit }: ApprovalBarProps) {
  const { t, date } = useI18n();
  const toast = useToast();
  const ease = useEase();
  const [justApproved, setJustApproved] = useKeyedState(row.case, false);
  const [informing, setInforming] = useKeyedState(row.case, false);
  const approved = row.decision?.approved_at;

  // The team step opens a dialog; the dialog records the step when the expert sends the message.
  const act = (action: Action) => {
    if (action === "team") setInforming(true);
  };

  return (
    <div className="@container flex flex-none items-center gap-2 border-t border-line bg-surface px-7 py-3" data-print="hide">
      <AnimatePresence initial={false} mode="popLayout">
        {approved ? (
          <motion.div key="approved" className="flex items-center" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0, transition: ease(0.1) }} transition={ease(0.16)}>
            <span className="flex h-9 items-center gap-1.5 whitespace-nowrap font-semibold text-ok">
              <DrawCheck draw={justApproved} />
              {t("pane.approved", { d: date(approved) })}
            </span>
            <button
              className="ml-2 whitespace-nowrap text-[12.5px] font-medium text-muted transition-colors duration-[120ms] hover:text-ink hover:underline"
              onClick={() => {
                setJustApproved(false);
                record.mutate({ ruling: row, event: { kind: "unapprove" } });
              }}
            >
              {t("pane.undo")}
            </button>
          </motion.div>
        ) : (
          <motion.div key="open" className="flex items-center gap-2" initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0, transition: ease(0.1) }} transition={ease(0.16)}>
            <Tip text={t("tip.approve")}>
              <Button
                variant="primary"
                onClick={() => {
                  setJustApproved(true);
                  // The hook shows an error; the undo then has no event.
                  const approval = record
                    .mutateAsync({ ruling: row, event: { kind: "approve" } })
                    .then((result) => recordedId(result, "approve"), () => undefined);
                  if (onApproved) onApproved(approval);
                  else toast(t("toast.approved"));
                }}
              >
                <Check size={16} strokeWidth={1.6} />
                {t("pane.approve")}
              </Button>
            </Tip>
            <Button onClick={onEdit}>
              <Pencil size={15} strokeWidth={1.6} />
              {t("pane.edit")}
            </Button>
          </motion.div>
        )}
      </AnimatePresence>
      {approved && <ActionChips done={row.decision?.actions ?? []} onAction={act} />}
      <TeamDialog
        open={informing}
        row={row}
        record={(note) => record.mutate({ ruling: row, event: { kind: "action", action: "team", note } })}
        onClose={() => setInforming(false)}
      />
    </div>
  );
}
