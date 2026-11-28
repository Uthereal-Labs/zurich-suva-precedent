// The optional note of the lawyer for a changed grade. It takes the focus when it opens.

import { useEffect, useRef } from "react";
import { useI18n } from "../../lib/i18n";
import { Button } from "../ui/Button";
import { TextArea } from "../ui/TextArea";

interface GradeNoteProps {
  note: string;
  setNote: (note: string) => void;
  onSave: () => void;
  onCancel: () => void;
}

export function GradeNote({ note, setNote, onSave, onCancel }: GradeNoteProps) {
  const { t } = useI18n();
  const field = useRef<HTMLTextAreaElement>(null);
  useEffect(() => field.current?.focus(), []);
  return (
    <form
      className="mt-3.5"
      onSubmit={(event) => {
        event.preventDefault();
        onSave();
      }}
    >
      <label htmlFor="grade-note" className="text-[12.5px] text-muted">{t("pane.correctHint")}</label>
      <TextArea ref={field} id="grade-note" className="mt-1.5" rows={2} value={note} onChange={(event) => setNote(event.target.value)} />
      <div className="mt-2 flex gap-2">
        <Button variant="primary" size="sm">{t("pane.save")}</Button>
        <Button type="button" size="sm" onClick={onCancel}>{t("pane.cancel")}</Button>
      </div>
    </form>
  );
}
