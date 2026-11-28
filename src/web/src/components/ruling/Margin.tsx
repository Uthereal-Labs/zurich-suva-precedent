// The right margin of the original ruling: the file data on top (the parties, the lower court and the bench one click
// away), then the highlights and comments of the experts in the order of the text. A click on a reference jumps to
// its paragraph.

import { ChevronDown, Trash2 } from "lucide-react";
import { useState } from "react";
import type { Annotation, Paragraph, RulingDetail } from "../../api/types";
import { actsCited } from "../../lib/citations";
import { useI18n } from "../../lib/i18n";
import { useKeyedState } from "../../lib/keyedState";
import { Button } from "../ui/Button";
import { IconButton } from "../ui/IconButton";
import { Tag } from "../ui/Tag";
import { TextArea } from "../ui/TextArea";

/** A highlight or a comment that the expert is writing. */
export interface Draft {
  paragraph: Paragraph;
  quote?: string;
  start?: number;
  end?: number;
}

/** The order of two lists of numbers: the first difference decides. */
function compare(a: number[], b: number[]): number {
  return a.map((value, index) => value - b[index]).find((difference) => difference !== 0) ?? 0;
}

interface MarginProps {
  detail: RulingDetail;
  ecli: string;
  annotations: Annotation[];
  draft: Draft | null;
  busy: boolean;
  onSave: (draft: Draft, note: string) => void;
  onCancel: () => void;
  onDelete: (id: number) => void;
  onJump: (paragraphId: string) => void;
}

export function Margin({ detail, ecli, annotations, draft, busy, onSave, onCancel, onDelete, onJump }: MarginProps) {
  const { t } = useI18n();
  const [parties, setParties] = useState(false);
  // Each draft starts with an empty note.
  const [note, setNote] = useKeyedState(draft ? `${draft.paragraph.id}:${draft.start ?? ""}` : "", "");
  const order = new Map(detail.paragraphs.map((paragraph, index) => [paragraph.id, index]));
  const reference = new Map(detail.paragraphs.map((paragraph) => [paragraph.id, paragraph.reference]));
  const place = (annotation: Annotation) => [order.get(annotation.paragraph) ?? 0, annotation.start ?? -1, annotation.id];
  const sorted = annotations.toSorted((a, b) => compare(place(a), place(b)));
  const ready = Boolean(draft?.quote) || note.trim() !== "";
  const close = () => {
    setNote("");
    onCancel();
  };

  return (
    <aside className="min-w-0 border-l border-line pl-5 text-[13px] lg:sticky lg:top-0 lg:max-h-[calc(100vh-210px)] lg:self-start lg:overflow-y-auto">
      <dl className="grid grid-cols-[minmax(0,1fr)] gap-y-0.5 border-b border-line pb-4">
        <dt className="text-muted">ECLI</dt>
        <dd className="case mb-2 break-all">{ecli}</dd>
        <dt className="text-muted">{t("pane.laws")}</dt>
        <dd className="mb-2 flex flex-wrap gap-1.5">
          {actsCited(detail.laws_cited).map(([law, count]) => (
            <Tag key={law}>
              {law} <span className="num text-muted">{count}</span>
            </Tag>
          ))}
        </dd>
        <dt>
          <button className="inline-flex items-center gap-1 text-left text-muted hover:text-ink" aria-expanded={parties} onClick={() => setParties(!parties)}>
            {t("orig.parties")}
            <ChevronDown size={14} strokeWidth={1.6} className={`shrink-0 transition-transform duration-[180ms] ease-[var(--ease-out-soft)] ${parties ? "rotate-180" : ""}`} />
          </button>
        </dt>
        {parties && (
          <dd className="mt-1">
            <dl className="grid grid-cols-[minmax(0,1fr)] gap-y-0.5">
              <dt className="text-faint">{t("pane.parties")}</dt>
              <dd className="mb-2">{detail.parties}</dd>
              <dt className="text-faint">{t("pane.lower")}</dt>
              <dd className="mb-2">{detail.lower_court}</dd>
              <dt className="text-faint">{t("pane.bench")}</dt>
              <dd>{detail.judges}</dd>
            </dl>
          </dd>
        )}
      </dl>

      <section aria-label={t("orig.notes")} data-print="hide" className="pt-4">
        <h3 className="h-sec flex items-baseline justify-between">
          {t("orig.notes")}
          <span className="num font-normal text-muted">{sorted.length}</span>
        </h3>
        {draft && (
          <div className="mt-3 rounded border border-line bg-panel p-2.5">
            <span className="num text-[12px] font-medium text-ink">{draft.paragraph.reference}</span>
            {draft.quote && <p className="mt-1.5 rounded-[2px] bg-topaz-soft px-1.5 py-1 leading-snug text-ink">«{draft.quote}»</p>}
            <TextArea
              rows={3}
              value={note}
              onChange={(event) => setNote(event.target.value)}
              placeholder={t("orig.notePlaceholder")}
              aria-label={t("orig.notePlaceholder")}
              className="mt-2 w-full"
            />
            <div className="mt-2 flex justify-end gap-1.5">
              <Button size="sm" onClick={close}>
                {t("pane.cancel")}
              </Button>
              <Button
                size="sm"
                variant="primary"
                disabled={busy || !ready}
                onClick={() => {
                  onSave(draft, note.trim());
                  setNote("");
                }}
              >
                {t("orig.saveNote")}
              </Button>
            </div>
          </div>
        )}
        {sorted.length === 0 && !draft && <p className="mt-2 leading-snug text-muted">{t("orig.noNotes")}</p>}
        <ul className="mt-3 space-y-2.5">
          {sorted.map((annotation) => (
            <li key={annotation.id} className="rounded border border-line p-2.5">
              <div className="flex items-center justify-between gap-2">
                <button type="button" onClick={() => onJump(annotation.paragraph)} className="num text-[12px] font-medium text-topaz-ink hover:underline">
                  {reference.get(annotation.paragraph) ?? annotation.paragraph}
                </button>
                <IconButton label={t("orig.deleteNote")} onClick={() => onDelete(annotation.id)}>
                  <Trash2 size={14} strokeWidth={1.6} />
                </IconButton>
              </div>
              {annotation.quote && <p className="mt-1.5 rounded-[2px] bg-topaz-soft px-1.5 py-1 leading-snug text-ink">«{annotation.quote}»</p>}
              {annotation.note && <p className="mt-1.5 whitespace-pre-wrap leading-snug text-text">{annotation.note}</p>}
            </li>
          ))}
        </ul>
      </section>
    </aside>
  );
}
