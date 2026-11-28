// A button inside a popover that closes it.

import { Popover as Base } from "@base-ui/react/popover";
import type { ReactNode } from "react";

export function PopoverClose({ className, onClick, children }: { className?: string; onClick?: () => void; children: ReactNode }) {
  return (
    <Base.Close className={className} onClick={onClick}>
      {children}
    </Base.Close>
  );
}
