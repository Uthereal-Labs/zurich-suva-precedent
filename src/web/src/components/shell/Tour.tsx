// The guided tour for a new user: one step for each main element of the Briefing, in the order of the weekly job.
// It starts on the first visit of a session and again from the profile menu. A step whose element is not on the
// screen is skipped.

import { ArrowLeft, ArrowRight } from "lucide-react";
import { useEffect, useLayoutEffect, useRef, useState, type CSSProperties } from "react";
import { useI18n, type TextKey } from "../../lib/i18n";
import { Button } from "../ui/Button";
import { LinkButton } from "../ui/LinkButton";
import { markTourSeen, onTourStart, tourSeen } from "./coverSeen";

const STEPS = ["period", "timeline", "legend", "filter", "list", "relevance", "summaries", "actions", "ask", "nav"] as const;
const CARD = 340;
const GAP = 14;
const PAD = 6;
const MARGIN = 12;

function target(step: number): Element | null {
  return document.querySelector(`[data-tour="${STEPS[step]}"]`);
}

/** The next step from `from` in direction `by` whose element is on the screen, or -1. */
function nearest(from: number, by: 1 | -1): number {
  for (let step = from; step >= 0 && step < STEPS.length; step += by) if (target(step)) return step;
  return -1;
}

/** The step to show: none when `nearest` found no step. The tour counts as seen once it has started. */
function open(step: number): number | null {
  if (step < 0) return null;
  markTourSeen();
  return step;
}

/** Place the card beside a tall element, else below it, else above it; always inside the window. */
function place(rect: DOMRect, height: number): CSSProperties {
  const width = window.innerWidth;
  const tall = rect.height > window.innerHeight * 0.45;
  let left: number;
  let top: number;
  if (tall) {
    left = rect.right + GAP + CARD < width ? rect.right + GAP : rect.left - GAP - CARD;
    top = rect.top + 24;
  } else {
    left = rect.left;
    top = rect.bottom + GAP + height < window.innerHeight ? rect.bottom + GAP : rect.top - GAP - height;
  }
  return {
    left: Math.max(MARGIN, Math.min(left, width - CARD - MARGIN)),
    top: Math.max(MARGIN, Math.min(top, window.innerHeight - height - MARGIN)),
  };
}

export function Tour() {
  const { t } = useI18n();
  const [step, setStep] = useState<number | null>(null);
  const [rect, setRect] = useState<DOMRect | null>(null);
  const [cardStyle, setCardStyle] = useState<CSSProperties>({ visibility: "hidden" });
  const card = useRef<HTMLDivElement>(null);
  const next = useRef<HTMLButtonElement>(null);
  /** Go to a step, or end the tour when there is none (-1). */
  const go = (to: number) => setStep(open(to));

  // First visit: start after the cover page is gone and the steps find their elements. Start anyway after 3 s.
  useEffect(() => {
    const stopListening = onTourStart(() => setStep(open(nearest(0, 1))));
    let tries = 0;
    let timer = 0;
    const wait = () => {
      tries += 1;
      if (document.querySelector("[data-cover]")) timer = window.setTimeout(wait, 300);
      else if (STEPS.every((_, index) => target(index)) || tries > 15) setStep(open(nearest(0, 1)));
      else timer = window.setTimeout(wait, 200);
    };
    if (!tourSeen()) timer = window.setTimeout(wait, 600);
    return () => {
      stopListening();
      window.clearTimeout(timer);
    };
  }, []);

  // Keep the light on the element while the window or a list scrolls.
  useLayoutEffect(() => {
    // Each step is chosen with `nearest`, so its element was on the screen.
    const element = step === null ? null : target(step);
    if (!element) return;
    element.scrollIntoView({ block: "nearest" });
    // Only the visible part is lit: a long block such as the summaries runs below the window.
    const measure = () => {
      const box = element.getBoundingClientRect();
      const top = Math.max(box.top, PAD);
      const bottom = Math.min(box.bottom, window.innerHeight - PAD);
      setRect(new DOMRect(box.left, top, box.width, Math.max(0, bottom - top)));
    };
    measure();
    window.addEventListener("resize", measure);
    window.addEventListener("scroll", measure, true);
    return () => {
      window.removeEventListener("resize", measure);
      window.removeEventListener("scroll", measure, true);
    };
  }, [step]);

  useLayoutEffect(() => {
    if (rect && card.current) setCardStyle(place(rect, card.current.offsetHeight));
  }, [rect]);

  const visible = step !== null && rect !== null;
  useEffect(() => {
    if (visible) next.current?.focus({ preventScroll: true });
  }, [visible]);

  // The tour owns the keys while it is open, wherever the focus is.
  useEffect(() => {
    if (!visible || step === null) return;
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") setStep(null);
      else if (event.key === "ArrowRight") setStep(open(nearest(step + 1, 1)));
      else if (event.key === "ArrowLeft" && nearest(step - 1, -1) >= 0) setStep(nearest(step - 1, -1));
      else return;
      event.preventDefault();
      event.stopPropagation();
    };
    window.addEventListener("keydown", onKey, true);
    return () => window.removeEventListener("keydown", onKey, true);
  }, [visible, step]);

  if (step === null || !rect) return null;
  const shown = STEPS.filter((_, index) => target(index));
  const position = shown.indexOf(STEPS[step]) + 1;
  const after = nearest(step + 1, 1);
  const before = nearest(step - 1, -1);
  const id = STEPS[step];

  return (
    <dialog
      open
      aria-modal="true"
      aria-labelledby="tour-title"
      aria-describedby="tour-body"
      data-print="hide"
      className="fixed inset-0 z-[60] m-0 size-full max-h-none max-w-none border-0 bg-transparent p-0"
    >
      <div className="tour-spot" style={{ top: rect.top - PAD, left: rect.left - PAD, width: rect.width + PAD * 2, height: rect.height + PAD * 2 }} />
      <div ref={card} className="float-pop fixed z-[61] rounded-xl border border-line bg-surface p-4 shadow-float" style={{ width: CARD, ...cardStyle }}>
        <div className="flex items-baseline justify-between gap-3">
          <h2 id="tour-title" className="text-[15px] font-semibold text-ink">
            {t(`tour.${id}.title` as TextKey)}
          </h2>
          <span className="num whitespace-nowrap text-[12px] text-muted">{t("tour.count", { n: position, total: shown.length })}</span>
        </div>
        <p id="tour-body" className="mt-1.5 text-[13.5px] leading-[1.5] text-text">
          {t(`tour.${id}.body` as TextKey)}
        </p>
        <div className="mt-3 h-[3px] bg-line">
          <i className="block h-full bg-orange transition-[width] duration-200 ease-[var(--ease-out-soft)]" style={{ width: `${(position / shown.length) * 100}%` }} />
        </div>
        <div className="mt-3 flex items-center gap-2">
          <LinkButton onClick={() => go(-1)}>{t("tour.skip")}</LinkButton>
          {before >= 0 && (
            <Button size="sm" className="ml-auto" onClick={() => go(before)}>
              <ArrowLeft size={14} strokeWidth={1.6} />
              {t("tour.back")}
            </Button>
          )}
          <Button ref={next} size="sm" variant="primary" className={before >= 0 ? "" : "ml-auto"} onClick={() => go(after)}>
            {after >= 0 ? t("tour.next") : t("tour.done")}
            {after >= 0 && <ArrowRight size={14} strokeWidth={1.6} />}
          </Button>
        </div>
      </div>
    </dialog>
  );
}
