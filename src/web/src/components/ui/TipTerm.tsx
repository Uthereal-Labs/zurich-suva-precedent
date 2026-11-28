// A word, a figure or a mark with a tooltip that explains it. It is a button, so the keyboard reaches the tooltip.

import type { ReactNode } from "react";
import { Tip } from "./Tip";

interface TipTermProps {
  tip: ReactNode;
  /** "help" marks a term of the field; "default" a figure or a word that the tooltip only explains. */
  cursor?: "default" | "help";
  className?: string;
  children: ReactNode;
}

export function TipTerm({ tip, cursor = "default", className = "", children }: TipTermProps) {
  return (
    <Tip text={tip}>
      <button type="button" className={`${cursor === "help" ? "cursor-help" : "cursor-default"} ${className}`}>
        {children}
      </button>
    </Tip>
  );
}
