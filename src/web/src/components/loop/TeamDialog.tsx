// Inform a team after an approval: choose the teams and write the message. "Send" opens the message in the expert's
// mail program; the history of the ruling keeps the teams and the message.

import { useState } from "react";
import type { Row } from "../../lib/data";
import { useI18n, type TextKey } from "../../lib/i18n";
import { mailtoOf } from "../../lib/mail";
import { useToast } from "../shell/toastContext";
import { Button } from "../ui/Button";
import { Dialog } from "../ui/Dialog";
import { TextArea } from "../ui/TextArea";

const TEAMS = ["claims", "underwriting", "legal", "recourse", "medical", "prevention"] as const;

interface TeamDialogProps {
  open: boolean;
  row: Row;
  /** Record the step in the history of the ruling, with the teams and the message. */
  record: (note: string) => void;
  onClose: () => void;
}

export function TeamDialog({ open, row, record, onClose }: TeamDialogProps) {
  const { t } = useI18n();
  return (
    <Dialog open={open} onOpenChange={(next) => !next && onClose()} title={t("loop.teamTitle")} closeLabel={t("pane.cancel")} size="md">
      <TeamForm key={row.case} row={row} record={record} onClose={onClose} />
    </Dialog>
  );
}

function TeamForm({ row, record, onClose }: Omit<TeamDialogProps, "open">) {
  const { t } = useI18n();
  const toast = useToast();
  const [teams, setTeams] = useState<string[]>(["claims"]);
  const [message, setMessage] = useState(() => t("loop.message", { case: row.case, ecli: row.ecli, title: row.subject }));
  const names = teams.map((team) => t(`team.${team}` as TextKey)).join(", ");
  const toggle = (team: string) => setTeams((current) => (current.includes(team) ? current.filter((id) => id !== team) : [...current, team]));
  return (
    <>
      <fieldset className="mt-4">
        <legend className="h-sec mb-2">{t("loop.teams")}</legend>
        <div className="flex flex-wrap gap-2">
          {TEAMS.map((team) => (
            <label
              key={team}
              className={`flex cursor-pointer items-center gap-2 rounded-full border px-3 py-1.5 text-[13px] ${
                teams.includes(team) ? "border-topaz bg-topaz-soft text-topaz-ink" : "border-line text-ink"
              }`}
            >
              <input type="checkbox" className="accent-topaz" checked={teams.includes(team)} onChange={() => toggle(team)} />
              {t(`team.${team}` as TextKey)}
            </label>
          ))}
        </div>
      </fieldset>
      <label className="mt-4 block text-[12.5px] text-muted" htmlFor="loop-message">
        {t("loop.messageLabel")}
      </label>
      <TextArea id="loop-message" className="mt-1.5" rows={6} value={message} onChange={(event) => setMessage(event.target.value)} />
      <div className="mt-6 flex justify-end gap-2.5">
        <Button onClick={onClose}>{t("pane.cancel")}</Button>
        <Button
          variant="primary"
          disabled={teams.length === 0 || !message.trim()}
          onClick={() => {
            record(`${names}: ${message.trim()}`);
            window.location.href = mailtoOf(`${row.case}: ${row.subject}`, message.trim());
            toast(t("toast.teamTo", { teams: names }));
            onClose();
          }}
        >
          {t("loop.send")}
        </Button>
      </div>
    </>
  );
}
