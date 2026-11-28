// Small motion parts. Motion explains a change of state or confirms an action; it never decorates.
// Everything is off when the system asks for reduced motion.

import { AnimatePresence, motion, useReducedMotion, type Transition } from "motion/react";
import { useLayoutEffect, useRef, useState, type ReactNode } from "react";

export const EASE = [0.23, 1, 0.32, 1] as const;

/** A transition with the house easing, or none when the user asks for reduced motion. */
export function useEase(): (duration: number, delay?: number) => Transition {
  const reduce = useReducedMotion();
  return (duration, delay = 0) => (reduce ? { duration: 0 } : { duration, delay, ease: EASE });
}

/** A number that rolls to its new value. */
export function Roll({ value, className = "" }: { value: ReactNode; className?: string }) {
  const ease = useEase();
  return (
    <span className={`relative inline-flex overflow-hidden ${className}`}>
      <AnimatePresence initial={false} mode="popLayout">
        <motion.span
          key={String(value)}
          className="inline-block"
          initial={{ y: "60%", opacity: 0 }}
          animate={{ y: 0, opacity: 1 }}
          exit={{ y: "-60%", opacity: 0, transition: ease(0.14) }}
          transition={ease(0.2)}
        >
          {value}
        </motion.span>
      </AnimatePresence>
    </span>
  );
}

/** A block whose height follows its content smoothly, so the page does not jump. */
export function AutoHeight({ children, duration = 0.18 }: { children: ReactNode; duration?: number }) {
  const ease = useEase();
  const inner = useRef<HTMLDivElement>(null);
  const [height, setHeight] = useState<number | "auto">("auto");
  const [moving, setMoving] = useState(false);
  useLayoutEffect(() => {
    const element = inner.current;
    if (!element) return;
    const observer = new ResizeObserver(() => setHeight(element.offsetHeight));
    observer.observe(element);
    return () => observer.disconnect();
  }, []);
  return (
    <motion.div
      initial={false}
      animate={{ height }}
      transition={ease(duration)}
      style={{ overflow: moving ? "hidden" : "visible" }}
      onAnimationStart={() => setMoving(true)}
      onAnimationComplete={() => setMoving(false)}
    >
      <div ref={inner}>{children}</div>
    </motion.div>
  );
}

/** A check mark that draws itself once, to confirm an approval. */
export function DrawCheck({ size = 17, draw }: { size?: number; draw: boolean }) {
  const ease = useEase();
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2.2} strokeLinecap="round" strokeLinejoin="round" aria-hidden>
      <motion.path d="M20 6 9 17l-5-5" initial={draw ? { pathLength: 0 } : false} animate={{ pathLength: 1 }} transition={ease(0.22)} />
    </svg>
  );
}
