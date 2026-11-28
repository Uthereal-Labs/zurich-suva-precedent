// A floating panel that opens from a trigger: the period picker, the cited passage of a consideration.
// It opens on click, and with `hover` also after a short hover. It stays inside the window.

import { Popover as Base } from "@base-ui/react/popover";
import type { ReactElement, ReactNode } from "react";

const WIDTH = { sm: "w-[380px]", md: "w-[480px]" };

interface PopoverProps {
  /** The trigger element; it gets the props of the trigger. */
  trigger: ReactElement;
  children: ReactNode;
  open?: boolean;
  onOpenChange?: (open: boolean) => void;
  side?: "top" | "bottom";
  align?: "start" | "center";
  size?: keyof typeof WIDTH;
  /** Open after a short hover too, as a preview. */
  hover?: boolean;
  /** "pad": the panel has its own padding; "bare": the content draws its own sections. */
  layout?: "pad" | "bare";
}

export function Popover({ trigger, children, open, onOpenChange, side = "bottom", align = "center", size = "sm", hover, layout = "pad" }: PopoverProps) {
  return (
    <Base.Root open={open} onOpenChange={onOpenChange}>
      <Base.Trigger openOnHover={hover} delay={350} closeDelay={150} render={trigger} />
      <Base.Portal>
        <Base.Positioner side={side} align={align} sideOffset={8} collisionPadding={12} positionMethod="fixed" className="z-50">
          <Base.Popup
            className={`float-pop ${WIDTH[size]} max-w-[calc(100vw-24px)] rounded-xl border border-line bg-surface shadow-float outline-none ${layout === "pad" ? "p-4" : ""}`}
          >
            {children}
          </Base.Popup>
        </Base.Positioner>
      </Base.Portal>
    </Base.Root>
  );
}
