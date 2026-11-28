// Ask Precedent: the assistant of the app, on frosted glass with a soft topaz glow behind it.
// Two modes. "float": a search card in the middle of the dimmed page, one large field on top and the example
// questions as search rows under it. "side": the same conversation as a chat docked to the right edge, over the page,
// with the field at the bottom; the page stays usable beside it. Each turn shows the assistant's steps live, then the
// answer with its sources. The foot names the language model that answers.

import { AppWindow, ArrowUp, BookOpen, Flag, PanelRight, Scale, Search, Sparkles, TriangleAlert, X } from "lucide-react";
import { type FormEvent, useEffect, useRef, useState } from "react";
import { useAskAssistant } from "../../api/assistant";
import type { Turn } from "../../api/types";
import { useI18n } from "../../lib/i18n";
import { SHORTCUT, sendsQuestion } from "../../lib/keys";
import { IconButton } from "../ui/IconButton";
import { Tip } from "../ui/Tip";
import { AssistantCredit } from "./AssistantCredit";
import { TurnView } from "./TurnView";

export type AskMode = "float" | "side";

const EXAMPLES = [
  { key: "assistant.example.read", icon: BookOpen },
  { key: "assistant.example.check", icon: Flag },
  { key: "assistant.example.caselaw", icon: Scale },
  { key: "assistant.example.changes", icon: TriangleAlert },
] as const;

interface AssistantPanelProps {
  quarter: string;
  /** The card is on the screen: the field takes the focus. */
  open: boolean;
  mode: AskMode;
  onMode: (mode: AskMode) => void;
  onClose: () => void;
}

export function AssistantPanel({ quarter, open, mode, onMode, onClose }: AssistantPanelProps) {
  const { t, lang } = useI18n();
  const [conversation] = useState(() => crypto.randomUUID());
  const [turns, setTurns] = useState<Turn[]>([]);
  const [question, setQuestion] = useState("");
  const field = useRef<HTMLTextAreaElement>(null);
  const ask = useAskAssistant();
  const side = mode === "side";

  // The field moves with the mode (top of the card, or bottom of the chat): focus it again after a change.
  useEffect(() => {
    if (open) field.current?.focus({ preventScroll: side });
  }, [open, side]);

  const send = (text: string) => {
    const trimmed = text.trim();
    if (!trimmed || ask.isPending) return;
    ask.mutate(
      { conversation, question: trimmed, language: lang, quarter },
      { onSuccess: (turn) => setTurns((current) => [...current, turn]) },
    );
    setQuestion("");
  };
  const submit = (event: FormEvent) => {
    event.preventDefault();
    send(question);
  };

  const modeButton = (
    <IconButton type="button" label={t(side ? "assistant.float" : "assistant.side")} onClick={() => onMode(side ? "float" : "side")} className="flex-none">
      {side ? <AppWindow size={16} strokeWidth={1.6} /> : <PanelRight size={16} strokeWidth={1.6} />}
    </IconButton>
  );
  const form = (
    <form
      onSubmit={submit}
      className={`flex flex-none items-center gap-3 ${side ? "field m-3 h-auto w-auto rounded-2xl py-2 pl-4 pr-2" : "py-3 pl-5 pr-3"}`}
    >
      {!side && <Sparkles size={16} strokeWidth={1.6} className="flex-none text-topaz-ink" />}
      <textarea
        ref={field}
        rows={1}
        value={question}
        onChange={(event) => setQuestion(event.target.value)}
        onKeyDown={(event) => {
          if (!sendsQuestion(event.nativeEvent)) return;
          event.preventDefault();
          send(question);
        }}
        maxLength={2000}
        placeholder={t(side ? "assistant.placeholder" : "assistant.search")}
        aria-label={t("assistant.search")}
        className={`field-sizing-content max-h-40 min-w-0 flex-1 resize-none bg-transparent py-1.5 text-ink outline-none placeholder:text-faint ${side ? "text-[14.5px]" : "text-[17px]"}`}
      />
      {!side && modeButton}
      <Tip text={t("assistant.send")}>
        <button
          type="submit"
          aria-label={t("assistant.send")}
          disabled={!question.trim() || ask.isPending}
          className="grid size-10 flex-none place-items-center rounded-full bg-topaz-ink text-on-ink transition-[background-color,opacity,transform] duration-150 hover:bg-ink active:scale-[0.97] disabled:opacity-25"
        >
          <ArrowUp size={16} strokeWidth={1.6} />
        </button>
      </Tip>
    </form>
  );

  return (
    <div className={`relative ${side ? "h-full w-full" : "w-[min(720px,calc(100vw-32px))]"}`}>
      {/* The glow behind the glass: two soft blots of topaz. */}
      <div aria-hidden className="pointer-events-none absolute -inset-6 -z-10">
        <div className="absolute left-[8%] top-[5%] size-[46%] rounded-full bg-topaz/60 blur-3xl" />
        <div className="absolute bottom-[5%] right-[6%] size-[40%] rounded-full bg-topaz-ink/35 blur-3xl" />
      </div>
      <section
        aria-label={t("assistant.title")}
        className={`relative flex flex-col overflow-hidden border border-on-ink/70 bg-surface/90 shadow-dialog backdrop-blur-2xl ${
          side ? "h-full rounded-3xl" : "max-h-[76vh] rounded-[28px]"
        }`}
      >
        {/* A thin topaz line along the top edge. */}
        <div aria-hidden className="h-[3px] flex-none bg-topaz" />
        {side ? (
          <header className="flex flex-none items-center gap-2.5 border-b border-line/70 px-4 py-3">
            <Sparkles size={16} strokeWidth={1.6} className="text-topaz-ink" />
            <h2 className="text-[15px] font-semibold text-ink">{t("assistant.title")}</h2>
            <span className="ml-auto flex items-center gap-1">
              {modeButton}
              <IconButton type="button" label={t("assistant.close")} onClick={onClose}>
                <X size={16} strokeWidth={1.6} />
              </IconButton>
            </span>
          </header>
        ) : (
          form
        )}

        {turns.length === 0 ? (
          <div className={`border-t border-line/70 py-2 ${side ? "min-h-0 flex-1 overflow-y-auto" : ""}`}>
            {side && <p className="px-5 pb-2 pt-2 text-[13px] leading-[1.55] text-muted">{t("assistant.intro")}</p>}
            {EXAMPLES.map(({ key, icon: Icon }) => (
              <button
                key={key}
                type="button"
                onClick={() => send(t(key))}
                className="flex w-full items-center gap-3.5 px-5 py-2.5 text-left transition-colors duration-[120ms] hover:bg-topaz-soft/70"
              >
                <Search size={16} strokeWidth={1.6} className="flex-none text-faint" />
                <span className={`min-w-0 flex-1 text-[14px] text-ink ${side ? "" : "truncate"}`}>{t(key)}</span>
                <Icon size={16} strokeWidth={1.6} className="flex-none text-topaz-ink" />
              </button>
            ))}
          </div>
        ) : (
          <div className="min-h-0 flex-1 space-y-6 overflow-y-auto border-t border-line/70 px-5 py-5">
            {turns.map((turn) => (
              <TurnView key={turn.id} started={turn} />
            ))}
          </div>
        )}
        {ask.isError && <p className="px-5 pb-2 text-[12.5px] text-bad">{t("assistant.failed")}</p>}

        {side && form}
        <div className="flex flex-none items-center gap-3 border-t border-line/70 bg-panel/90 pl-5">
          <p className="min-w-0 flex-1 py-2 text-[11.5px] leading-snug text-muted">{t("assistant.keys", { shortcut: SHORTCUT })}</p>
          <AssistantCredit />
        </div>
      </section>
    </div>
  );
}
