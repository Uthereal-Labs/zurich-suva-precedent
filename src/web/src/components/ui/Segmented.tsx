// A group of options; one is pressed. The dark pill slides to the pressed option.

import { motion } from "motion/react";
import type { ReactNode } from "react";
import { useEase } from "./Motion";

interface Option<T extends string> {
  id: T;
  label: ReactNode;
  /** A figure after the label, such as the number of rows of the option. */
  count?: ReactNode;
}

interface SegmentedProps<T extends string> {
  options: Option<T>[];
  value: T;
  onChange: (value: T) => void;
  /** A name unique on the page: the pill slides only inside its own group. */
  group: string;
}

export function Segmented<T extends string>({ options, value, onChange, group }: SegmentedProps<T>) {
  const ease = useEase();
  return (
    <fieldset className="seg">
      {options.map((option) => (
        <button key={option.id} type="button" aria-pressed={value === option.id} onClick={() => onChange(option.id)}>
          {value === option.id && <motion.span layoutId={group} className="seg-pill" transition={ease(0.18)} aria-hidden />}
          {option.label}
          {option.count !== undefined && <b className="num">{option.count}</b>}
        </button>
      ))}
    </fieldset>
  );
}
