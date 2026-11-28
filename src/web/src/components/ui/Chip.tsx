// A small pill that toggles one choice, such as a month or a week of the period picker. Pressed: topaz.

import type { ComponentProps } from "react";

interface ChipProps extends ComponentProps<"button"> {
  pressed: boolean;
}

export function Chip({ pressed, className = "", ...props }: ChipProps) {
  return (
    <button
      type="button"
      aria-pressed={pressed}
      className={`num h-7 rounded-full border px-2.5 text-[12.5px] font-medium transition-colors duration-[120ms] active:scale-[0.97] ${
        pressed ? "border-topaz bg-topaz text-on-topaz" : "border-line text-ink hover:border-topaz hover:text-topaz-ink"
      } ${className}`}
      {...props}
    />
  );
}
