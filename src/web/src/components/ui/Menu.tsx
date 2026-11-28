// A menu that opens from a trigger. The tooltip of the trigger names the menu.

import { Menu as Base } from "@base-ui/react/menu";
import type { ReactNode } from "react";
import { Tip } from "./Tip";

const WIDTH = { sm: "min-w-[160px]", md: "min-w-[230px]" };

interface MenuProps {
  /** The accessible name and the tooltip of the trigger. */
  label: string;
  trigger: ReactNode;
  triggerClassName: string;
  tipSide?: "top" | "bottom";
  size?: keyof typeof WIDTH;
  children: ReactNode;
}

export function Menu({ label, trigger, triggerClassName, tipSide, size = "sm", children }: MenuProps) {
  return (
    <Base.Root>
      <Tip text={label} side={tipSide}>
        <Base.Trigger className={triggerClassName} aria-label={label}>
          {trigger}
        </Base.Trigger>
      </Tip>
      <Base.Portal>
        <Base.Positioner align="end" sideOffset={8} className="z-50">
          <Base.Popup className={`${WIDTH[size]} rounded-xl border border-line bg-surface p-1.5 shadow-float outline-none menu-pop`}>
            {children}
          </Base.Popup>
        </Base.Positioner>
      </Base.Portal>
    </Base.Root>
  );
}
