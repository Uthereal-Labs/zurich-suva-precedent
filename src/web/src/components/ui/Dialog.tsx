// A modal dialog: a title, a close button with a tooltip, and the content. The backdrop fades; the popup scales from 0.98.

import { Dialog as Base } from "@base-ui/react/dialog";
import { X } from "lucide-react";
import type { ReactNode, RefObject } from "react";
import { Tip } from "./Tip";

const WIDTH = { sm: "w-[480px]", md: "w-[520px]" };

interface DialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
  title: ReactNode;
  /** A mark next to the title. */
  aside?: ReactNode;
  description?: ReactNode;
  closeLabel: string;
  size?: keyof typeof WIDTH;
  /** The element that gets the focus when the dialog opens; the first element that takes the focus when not given. */
  initialFocus?: RefObject<HTMLElement | null>;
  /** The element that gets the focus when the dialog closes. */
  finalFocus?: () => HTMLElement | null;
  children: ReactNode;
}

export function Dialog(props: DialogProps) {
  const { open, onOpenChange, title, aside, description, closeLabel, size = "sm", initialFocus, finalFocus, children } = props;
  const heading = <Base.Title className="h-page">{title}</Base.Title>;
  return (
    <Base.Root open={open} onOpenChange={onOpenChange}>
      <Base.Portal>
        <Base.Backdrop className="fixed inset-0 z-40 bg-ink/25 transition-opacity duration-150 ease-[var(--ease-out-soft)] data-[ending-style]:opacity-0 data-[starting-style]:opacity-0" />
        <Base.Popup
          initialFocus={initialFocus}
          finalFocus={finalFocus}
          className={`fixed left-1/2 top-[22%] z-50 ${WIDTH[size]} max-w-[calc(100vw-32px)] -translate-x-1/2 rounded-2xl bg-surface p-6 shadow-dialog outline-none transition-[opacity,transform] duration-[180ms] ease-[var(--ease-out-soft)] data-[ending-style]:duration-[120ms] data-[ending-style]:scale-[0.98] data-[starting-style]:scale-[0.98] data-[ending-style]:opacity-0 data-[starting-style]:opacity-0`}
        >
          <div className="flex items-start justify-between">
            {aside ? (
              <div className="flex items-center gap-2.5">
                {heading}
                {aside}
              </div>
            ) : (
              heading
            )}
            <Tip text={closeLabel}>
              <Base.Close
                className="-mr-1 -mt-1 grid size-8 place-items-center rounded-full text-muted hover:bg-panel hover:text-ink"
                aria-label={closeLabel}
              >
                <X size={16} strokeWidth={1.6} />
              </Base.Close>
            </Tip>
          </div>
          {description && <Base.Description className="mt-1.5 text-muted">{description}</Base.Description>}
          {children}
        </Base.Popup>
      </Base.Portal>
    </Base.Root>
  );
}
