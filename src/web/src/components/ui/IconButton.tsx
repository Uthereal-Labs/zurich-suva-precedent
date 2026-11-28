// A round button with an icon only. Its tooltip names the action.

import type { ComponentProps } from "react";
import { Tip } from "./Tip";

interface IconButtonProps extends ComponentProps<"button"> {
  /** The accessible name of the button. */
  label: string;
  /** The tooltip text; the label when not given. */
  tip?: string;
  /** The button holds an open state, such as an open search field. */
  active?: boolean;
}

export function IconButton({ label, tip, active, className = "", ...props }: IconButtonProps) {
  return (
    <Tip text={tip ?? label}>
      <button
        className={`${className} grid size-[30px] place-items-center rounded-full text-muted transition-transform duration-150 ease-[var(--ease-out-soft)] hover:bg-panel hover:text-ink active:scale-[0.97] ${active ? "bg-panel text-ink" : ""}`}
        aria-label={label}
        {...props}
      />
    </Tip>
  );
}
