// One summary (German or French): read with its citations, compare an edit with the original, or edit it.

import { Copy, Pencil } from "lucide-react";
import { AnimatePresence, motion } from "motion/react";
import { useEffect, useRef, useState, type ReactNode } from "react";
import { useKeyedState } from "../../lib/keyedState";
import { useI18n } from "../../lib/i18n";
import { diffPieces, displayBlocks } from "../../lib/reading";
import { useToast } from "../shell/toastContext";
import { Button } from "../ui/Button";
import { LinkButton } from "../ui/LinkButton";
import { AutoHeight, useEase } from "../ui/Motion";
import { TextArea } from "../ui/TextArea";
import { Tip } from "../ui/Tip";
import { WordDiff } from "../ui/WordDiff";
import { LegalText } from "./LegalText";
import type { Cite } from "./RefLink";

interface SummaryProps extends Cite {
  language: "de" | "fr";
  original: string;
  edited?: string;
  structured: boolean;
  onSave: (text: string) => void;
  editing: boolean;
  setEditing: (editing: boolean) => void;
}

/** "Edit" and "Copy" show their icon only; the tooltip names them. */
function action(label: string, icon: ReactNode, run: () => void) {
  return (
    <Tip text={label}>
      <LinkButton className="inline-flex items-center" aria-label={label} onClick={run}>
        {icon}
      </LinkButton>
    </Tip>
  );
}

export function Summary({ language, original, edited, onRef, preview, structured, onSave, editing, setEditing }: SummaryProps) {
  const { t } = useI18n();
  const toast = useToast();
  const ease = useEase();
  const current = edited ?? original;
  // Each edit starts from the current text.
  const [draft, setDraft] = useKeyedState(`${editing}|${current}`, current);
  const [showDiff, setShowDiff] = useState(false);
  // The German field takes the focus when the edit starts.
  const field = useRef<HTMLTextAreaElement>(null);
  useEffect(() => {
    if (editing && language === "de") field.current?.focus();
  }, [editing, language]);

  return (
    <article lang={language} className="min-w-0">
      <header className="mb-2 flex items-baseline justify-between gap-3 whitespace-nowrap">
        <h3 className="text-[13px] font-semibold text-ink">{language === "de" ? "Deutsch" : "Français"}</h3>
        <span className="flex items-center gap-2 text-[12.5px] text-muted" data-print="hide">
          {edited && (
            <button className={`mr-0.5 font-medium ${showDiff ? "text-ink" : "text-topaz-ink"}`} aria-pressed={showDiff} onClick={() => setShowDiff(!showDiff)}>
              {t("pane.diff")}
            </button>
          )}
          {edited && t("state.edited")}
          {!editing && (
            <>
              {action(t("pane.edit"), <Pencil size={14} strokeWidth={1.6} />, () => setEditing(true))}
              {action(t("pane.copy"), <Copy size={14} strokeWidth={1.6} />, () =>
                navigator.clipboard.writeText(current).then(() => toast(t("toast.copiedText"))),
              )}
            </>
          )}
        </span>
      </header>
      <AutoHeight>
        <AnimatePresence initial={false}>
          <motion.div key={editing ? "edit" : showDiff && edited ? "diff" : "text"} initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={ease(0.12)}>
            {editing ? (
              <div>
                <TextArea
                  ref={field}
                  id={`summary-${language}`}
                  className="text-[13.8px]"
                  rows={Math.max(10, Math.ceil(draft.length / 44))}
                  value={draft}
                  onChange={(event) => setDraft(event.target.value)}
                  onKeyDown={(event) => {
                    if (event.key !== "Escape") return;
                    event.preventDefault();
                    setEditing(false);
                  }}
                />
                <div className="mt-2 flex gap-2">
                  <Button
                    variant="primary"
                    size="sm"
                    onClick={() => {
                      if (draft.trim() !== current.trim()) onSave(draft.trim());
                      setEditing(false);
                    }}
                  >
                    {t("pane.save")}
                  </Button>
                  <Button size="sm" onClick={() => setEditing(false)}>
                    {t("pane.cancel")}
                  </Button>
                </div>
              </div>
            ) : showDiff && edited ? (
              <div className="prose-legal">
                <p>
                  <WordDiff pieces={diffPieces(original, edited)} />
                </p>
              </div>
            ) : (
              <div className={`prose-legal summary-text ${structured ? "summary-blocks" : ""}`}>
                <LegalText
                  text={current}
                  lang={language}
                  blocks={displayBlocks(current, language, structured)}
                  structured={structured}
                  onRef={onRef}
                  preview={preview}
                />
              </div>
            )}
          </motion.div>
        </AnimatePresence>
      </AutoHeight>
    </article>
  );
}
