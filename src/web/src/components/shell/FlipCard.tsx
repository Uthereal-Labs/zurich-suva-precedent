// One card of the clock: two digits in dark Suva teal on a white card with a thin split across the middle, like a
// classic flip clock. A new value rolls gently down into place while the old one slides on and fades, so the
// seconds change smoothly. Reduced motion shows the new value at once.

import { AnimatePresence, motion, useReducedMotion } from "motion/react";

const ROLL = { duration: 0.45, ease: [0.22, 1, 0.36, 1] } as const;

/** `short`: the smaller card of the folded strip. */
export function FlipCard({ value, short = false }: { value: string; short?: boolean }) {
  const reduce = useReducedMotion();
  return (
    <span className={`relative inline-block overflow-hidden rounded-[4px] bg-on-ink ${short ? "h-[24px] w-[30px]" : "h-[30px] w-[36px]"}`}>
      <AnimatePresence initial={false}>
        <motion.span
          key={value}
          className={`case num absolute inset-0 grid place-items-center font-semibold leading-none text-topaz-ink ${short ? "text-[14px]" : "text-[17px]"}`}
          initial={reduce ? false : { y: "-55%", opacity: 0 }}
          animate={{ y: "0%", opacity: 1 }}
          exit={reduce ? { opacity: 0, transition: { duration: 0 } } : { y: "55%", opacity: 0 }}
          transition={ROLL}
        >
          {value}
        </motion.span>
      </AnimatePresence>
      {/* The split of the card. */}
      <span aria-hidden className="pointer-events-none absolute inset-x-0 top-1/2 h-px -translate-y-1/2 bg-topaz-ink/15" />
    </span>
  );
}
