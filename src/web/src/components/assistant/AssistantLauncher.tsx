// The way into the assistant from every page: a button on the hero band of the top strip that opens the floating
// search card over the dimmed page, or the chat docked to the right edge when the lawyer chose that mode. It is
// darker than the other controls, and a soft glint sweeps across it every 15 seconds, so the lawyer finds it.
// ⌘K (Ctrl+K) opens it from anywhere; Esc, or a click beside the floating card, closes it. The floating card keeps
// the focus inside, like a dialog; the docked chat does not. The guided tour points at it (step "ask").

import { Sparkles } from "lucide-react";
import { useEffect, useEffectEvent, useRef, useState } from "react";
import { useData } from "../../lib/data";
import { useI18n } from "../../lib/i18n";
import { SHORTCUT } from "../../lib/keys";
import { AssistantPanel, type AskMode } from "./AssistantPanel";

export function AssistantLauncher() {
  const { t } = useI18n();
  const { quarter } = useData();
  const [open, setOpen] = useState(false);
  const [mode, setMode] = useState<AskMode>("float");
  const side = mode === "side";
  const layer = useRef<HTMLDivElement>(null);
  const launcher = useRef<HTMLButtonElement>(null);
  // Give the focus back to the button when it was in the assistant, so the keyboard user keeps the place.
  const close = () => {
    if (layer.current?.contains(document.activeElement)) launcher.current?.focus();
    setOpen(false);
  };
  const onKey = useEffectEvent((event: KeyboardEvent) => {
    if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === "k") {
      event.preventDefault();
      setOpen(true);
      return;
    }
    // Tab and Shift+Tab cycle inside the floating card.
    if (event.key === "Tab" && open && !side && layer.current) {
      const items = [...layer.current.querySelectorAll<HTMLElement>("a[href], button:not(:disabled), textarea")];
      const inside = layer.current.contains(document.activeElement);
      const edge = event.shiftKey ? items[0] : items.at(-1);
      if (inside && document.activeElement !== edge) return;
      event.preventDefault();
      (event.shiftKey ? items.at(-1) : items[0])?.focus();
      return;
    }
    // Esc closes the floating card. The docked chat sits beside a usable page: there, Esc closes it only from
    // inside, so an Esc for the page (a summary edit, a search) does not close the chat.
    if (event.key !== "Escape" || event.defaultPrevented || !open) return;
    if (side && !(event.target instanceof Node && layer.current?.contains(event.target))) return;
    close();
  });
  useEffect(() => {
    const listener = (event: KeyboardEvent) => onKey(event);
    window.addEventListener("keydown", listener);
    return () => window.removeEventListener("keydown", listener);
  }, []);
  return (
    <>
      {/* One layer for both modes: the panel keeps its place in the tree, so a change of mode keeps the conversation.
          It stays mounted when closed, so the conversation is still there when it opens again. */}
      <div ref={layer} data-print="hide" className="pointer-events-none fixed inset-0 z-50" inert={!open}>
        <div
          role="presentation"
          className={`absolute inset-0 bg-ink/25 backdrop-blur-[3px] transition-opacity duration-150 ease-[var(--ease-out-soft)] ${
            open && !side ? "pointer-events-auto opacity-100" : "opacity-0"
          }`}
          onClick={close}
        />
        <div
          className={`absolute transition-[opacity,transform] duration-200 ease-[var(--ease-out-soft)] ${
            side ? "bottom-3 right-3 top-3 w-[440px] max-w-[calc(100vw-24px)]" : "left-1/2 top-[12vh] -translate-x-1/2"
          } ${open ? "pointer-events-auto opacity-100" : side ? "translate-x-6 opacity-0" : "-translate-y-2 opacity-0"}`}
        >
          <AssistantPanel quarter={quarter.id} open={open} mode={mode} onMode={setMode} onClose={close} />
        </div>
      </div>
      <button
        ref={launcher}
        type="button"
        data-print="hide"
        data-tour="ask"
        aria-expanded={open}
        onClick={() => setOpen(true)}
        className="ask-glint relative inline-flex flex-none items-center whitespace-nowrap gap-1.5 overflow-hidden rounded-full bg-hero-shade/55 px-3.5 py-1.5 text-[12.5px] font-semibold text-on-ink backdrop-blur-md transition-[background-color,transform] duration-150 ease-[var(--ease-out-soft)] hover:bg-hero-shade/75 active:scale-[0.97]"
      >
        <Sparkles size={16} strokeWidth={1.6} />
        {t("assistant.open")}
        <kbd className="ml-0.5 rounded bg-on-ink/15 px-1 font-sans text-[10.5px] font-medium text-on-ink/80">{SHORTCUT}</kbd>
      </button>
    </>
  );
}
