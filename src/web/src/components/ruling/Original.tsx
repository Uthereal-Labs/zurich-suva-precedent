// The original ruling in three columns: the table of contents, the paragraphs, and the margin with the file data
// and the highlights and comments of the experts. A citation jump highlights its paragraph. A selection in a
// paragraph offers "Highlight" and "Comment"; each paragraph has its own "Comment".

import { Highlighter, MessageSquarePlus, X } from "lucide-react";
import { useReducedMotion } from "motion/react";
import { useEffect, useRef, type RefObject } from "react";
import { useAddAnnotation, useAnnotations, useDeleteAnnotation } from "../../api/annotations";
import type { RulingDetail } from "../../api/types";
import { selectedQuote, type Span } from "../../lib/annotations";
import { sections } from "../../lib/citations";
import { errorKey } from "../../lib/errors";
import { useI18n } from "../../lib/i18n";
import { useKeyedState } from "../../lib/keyedState";
import { tableOfContents } from "../../lib/toc";
import { useToast } from "../shell/toastContext";
import { Button } from "../ui/Button";
import { IconButton } from "../ui/IconButton";
import { LawText } from "./LawText";
import { Margin, type Draft } from "./Margin";
import { TocProgress } from "./TocProgress";

/** The paragraph of the last citation jump; `at` makes each jump flash again. */
export interface Focus {
  id: string;
  at: number;
}

interface OriginalProps {
  detail: RulingDetail;
  focus: Focus | null;
  id: string;
  rulingId: string;
  /** The scroll container of the pane: the table of contents follows it. */
  scroller: RefObject<HTMLDivElement | null>;
}

export function Original({ detail, focus, id, rulingId, scroller }: OriginalProps) {
  const { t } = useI18n();
  const toast = useToast();
  const reduced = useReducedMotion();
  const onError = (error: Error) => toast(t(errorKey(error)));
  const annotations = useAnnotations(rulingId).data ?? [];
  const add = useAddAnnotation(rulingId, { onError });
  const remove = useDeleteAnnotation(rulingId, { onError });
  // The selection in a paragraph, and the highlight or comment that the margin shows to write.
  const [selection, setSelection] = useKeyedState<Draft | null>(rulingId, null);
  const [draft, setDraft] = useKeyedState<Draft | null>(rulingId, null);
  const text = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (focus) document.getElementById(`para-${focus.id}`)?.scrollIntoView({ block: "center" });
  }, [focus]);

  useEffect(() => {
    const container = text.current;
    if (!container) return;
    const byId = new Map(detail.paragraphs.map((paragraph) => [paragraph.id, paragraph]));
    const onSelect = (event: Event) => {
      if (event.target instanceof Element && event.target.closest("[data-selection-bar]")) return;
      const node = window.getSelection()?.anchorNode;
      const element = (node instanceof Element ? node : node?.parentElement)?.closest<HTMLElement>("[data-para]");
      const paragraph = element && byId.get(element.dataset.para ?? "");
      const picked = element && paragraph ? selectedQuote(element, paragraph.text) : null;
      setSelection(paragraph && picked ? { paragraph, ...picked } : null);
    };
    container.addEventListener("mouseup", onSelect);
    container.addEventListener("keyup", onSelect);
    return () => {
      container.removeEventListener("mouseup", onSelect);
      container.removeEventListener("keyup", onSelect);
    };
  }, [detail.paragraphs, setSelection]);

  const toc = tableOfContents(detail.paragraphs, (section) => t(`sec.${section}`));
  const marks = new Map<string, Span[]>();
  for (const annotation of annotations) {
    if (annotation.start === null || annotation.end === null) continue;
    marks.set(annotation.paragraph, [...(marks.get(annotation.paragraph) ?? []), { start: annotation.start, end: annotation.end }]);
  }
  const save = (target: Draft, note: string) => {
    add.mutate({ paragraph: target.paragraph.id, quote: target.quote ?? null, start: target.start ?? null, end: target.end ?? null, note: note || null });
    setSelection(null);
    setDraft(null);
    window.getSelection()?.removeAllRanges();
  };
  const comment = (target: Draft) => {
    setDraft(target);
    setSelection(null);
    window.getSelection()?.removeAllRanges();
  };
  const jump = (paragraphId: string) =>
    document.getElementById(`para-${paragraphId}`)?.scrollIntoView({ behavior: reduced ? "auto" : "smooth", block: "center" });

  return (
    <div className="grid grid-cols-1 gap-6 lg:grid-cols-[168px_minmax(0,1fr)_264px]">
      <TocProgress key={detail.case} entries={toc.entries} scroller={scroller} label={t("orig.toc")} />
      <div ref={text} className="min-w-0">
        {sections(detail.paragraphs)
          .filter((group) => group.section !== "header")
          .map((group, index) => (
            <section key={group.items[0].id} id={`sec-${group.section}`} className={index > 0 ? "mt-6" : ""}>
              <h3 className="h-sec mb-3">{t(`sec.${group.section}`)}</h3>
              {group.items.map((paragraph) => (
                <div
                  key={`${paragraph.id}-${focus?.id === paragraph.id ? focus.at : 0}`}
                  id={`para-${paragraph.id}`}
                  data-toc-id={toc.entryOf.get(paragraph.id)}
                  className={`group grid grid-cols-[52px_minmax(0,1fr)_30px] gap-x-3 py-1 pl-1 ${focus?.id === paragraph.id ? "flash" : ""}`}
                >
                  <span className="num pt-0.5 text-[12px] text-faint">{paragraph.reference.replace("E. ", "")}</span>
                  <div className="min-w-0">
                    <p data-para={paragraph.id} className="original-text text-[13.8px] leading-[1.58] text-text">
                      <LawText text={paragraph.text} lang={detail.language} marks={marks.get(paragraph.id)} />
                    </p>
                    {selection?.paragraph.id === paragraph.id && (
                      <div data-selection-bar="" data-print="hide" className="mt-1.5 inline-flex items-center gap-1.5 rounded border border-line bg-surface px-2 py-1 shadow-float">
                        <Button size="sm" disabled={add.isPending} onClick={() => save(selection, "")}>
                          <Highlighter size={14} strokeWidth={1.6} />
                          {t("orig.highlight")}
                        </Button>
                        <Button size="sm" onClick={() => comment(selection)}>
                          <MessageSquarePlus size={14} strokeWidth={1.6} />
                          {t("orig.comment")}
                        </Button>
                        <IconButton label={t("pane.cancel")} onClick={() => setSelection(null)}>
                          <X size={14} strokeWidth={1.6} />
                        </IconButton>
                      </div>
                    )}
                  </div>
                  <div data-print="hide" className="opacity-0 transition-opacity duration-[120ms] group-focus-within:opacity-100 group-hover:opacity-100">
                    <IconButton label={t("orig.comment")} onClick={() => comment({ paragraph })}>
                      <MessageSquarePlus size={14} strokeWidth={1.6} />
                    </IconButton>
                  </div>
                </div>
              ))}
            </section>
          ))}
      </div>
      <Margin
        detail={detail}
        ecli={id}
        annotations={annotations}
        draft={draft}
        busy={add.isPending}
        onSave={save}
        onCancel={() => setDraft(null)}
        onDelete={(annotationId) => remove.mutate(annotationId)}
        onJump={jump}
      />
    </div>
  );
}
