// The visible toast. It rises 8 px in and fades out.

import { AnimatePresence, motion } from "motion/react";
import { useEase } from "../ui/Motion";
import type { ToastAction } from "./toastContext";

export interface ToastState {
  id: number;
  text: string;
  action?: ToastAction;
}

export function Toast({ toast, onClose }: { toast: ToastState | null; onClose: () => void }) {
  const ease = useEase();
  return (
    <AnimatePresence>
      {toast && (
        <motion.output
          key={toast.id}
          data-print="hide"
          initial={{ opacity: 0, y: 8 }}
          animate={{ opacity: 1, y: 0, transition: ease(0.18) }}
          exit={{ opacity: 0, y: 4, transition: ease(0.12) }}
          className="fixed bottom-[76px] right-7 z-50 flex items-center gap-4 rounded-full bg-ink px-4 py-2.5 text-[13.5px] font-medium text-on-ink shadow-lg"
        >
          {toast.text}
          {toast.action && (
            <button
              className="font-semibold text-on-ink hover:underline"
              onClick={() => {
                toast.action?.run();
                onClose();
              }}
            >
              {toast.action.label}
            </button>
          )}
        </motion.output>
      )}
    </AnimatePresence>
  );
}
