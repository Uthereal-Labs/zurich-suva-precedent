// A short explanation on hover or keyboard focus. The child element becomes the trigger.
// The variant "card" is the larger preview of a citation.

import { Tooltip } from "@base-ui/react/tooltip";
import type { ReactElement, ReactNode } from "react";

const POPUP = {
  tip: "tip float-pop",
  card: "float-pop max-w-[380px] rounded-lg border border-line bg-surface px-3.5 py-3 text-[12.5px] leading-[1.5] text-text shadow-float",
};

interface TipProps {
  text: ReactNode;
  children: ReactElement;
  disabled?: boolean;
  side?: "top" | "bottom" | "left" | "right";
  /** Milliseconds before the tip opens; the provider's delay when not given. */
  delay?: number;
  variant?: keyof typeof POPUP;
}

export function Tip({ text, children, disabled, side, delay, variant = "tip" }: TipProps) {
  return (
    <Tooltip.Root disabled={disabled}>
      <Tooltip.Trigger delay={delay} render={children} />
      <Tooltip.Portal>
        <Tooltip.Positioner side={side} sideOffset={6} className="z-50">
          <Tooltip.Popup className={POPUP[variant]}>{text}</Tooltip.Popup>
        </Tooltip.Positioner>
      </Tooltip.Portal>
    </Tooltip.Root>
  );
}
