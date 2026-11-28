// A number that counts up to its value, and again from the shown number when the value changes.

import { animate, motion, useMotionValue, useReducedMotion, useTransform } from "motion/react";
import { useEffect } from "react";
import { useI18n } from "../../lib/i18n";
import { EASE } from "../ui/Motion";

export function CountUp({ value }: { value: number }) {
  const { n } = useI18n();
  const reduce = useReducedMotion();
  const shown = useMotionValue(0);
  const text = useTransform(shown, (latest) => n(Math.round(latest)));
  useEffect(() => {
    const controls = animate(shown, value, { duration: reduce ? 0 : 1.1, ease: EASE });
    return () => controls.stop();
  }, [shown, value, reduce]);
  return <motion.span>{text}</motion.span>;
}
