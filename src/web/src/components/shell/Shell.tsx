// The frame of every page: one hero band across the brand cell and the top strip, the rail, the page, the toast,
// the cover page and the guided tour. The lip on the band edge folds the timeline into one summary line; the full
// timeline is the default on every load.

import { motion } from "motion/react";
import { useRef, useState, type ReactNode } from "react";
import { useLocation, useSearchParams } from "react-router";
import { AssistantLauncher } from "../assistant/AssistantLauncher";
import { MiniTimeline } from "../strip/MiniTimeline";
import { StripCounts } from "../strip/StripCounts";
import { StripTitle } from "../strip/StripTitle";
import { Timeline } from "../strip/Timeline";
import { useEase } from "../ui/Motion";
import { TipProvider } from "../ui/TipProvider";
import { BrandCell } from "./BrandCell";
import { Cover } from "./Cover";
import { coverSeen } from "./coverSeen";
import { ErrorBoundary } from "./ErrorBoundary";
import { LanguageSwitch } from "./LanguageSwitch";
import { ProfileMenu } from "./ProfileMenu";
import { Rail } from "./Rail";
import { StripLip } from "./StripLip";
import { Toast, type ToastState } from "./Toast";
import { ToastContext, type ToastAction } from "./toastContext";
import { Tour } from "./Tour";

export function Shell({ children }: { children: ReactNode }) {
  const [params] = useSearchParams();
  const { pathname } = useLocation();
  const [cover, setCover] = useState(() => !coverSeen());
  // Each landing of the cover mounts the timeline again, so its wave plays in front of the user.
  const [landed, setLanded] = useState(0);
  const [toast, setToast] = useState<ToastState | null>(null);
  const [collapsed, setCollapsed] = useState(false);
  const ease = useEase();
  const timer = useRef<number>(0);
  const show = (text: string, action?: ToastAction) => {
    window.clearTimeout(timer.current);
    setToast({ id: Date.now(), text, action });
    timer.current = window.setTimeout(() => setToast(null), action ? 8000 : 5000);
  };

  return (
    <ToastContext.Provider value={show}>
      <TipProvider>
        <div className="grid h-full grid-cols-[208px_minmax(0,1fr)] grid-rows-[auto_minmax(0,1fr)]" data-print="flow">
          {/* One hero surface behind the brand cell and the top strip, so the band runs across the whole width. */}
          <div aria-hidden data-band data-print="hide" className="hero col-span-2 col-start-1 row-start-1" />
          <BrandCell onCover={() => setCover(true)} collapsed={collapsed} />

          <header data-print="hide" data-strip className={`relative col-start-2 row-start-1 flex min-w-0 flex-col overflow-hidden px-7 pb-4 text-on-ink transition-[padding] duration-200 ease-[var(--ease-out-soft)] ${collapsed ? "pt-4" : "pt-5"}`}>
            <div className="flex items-start gap-6">
              <StripTitle compact={collapsed} play={landed} />
              <div className="ml-auto flex flex-none items-center gap-3">
                <AssistantLauncher />
                <LanguageSwitch group="strip-lang" />
                <ProfileMenu />
              </div>
            </div>
            {/* Both views stay mounted. The summary grows while the timeline shrinks, so the band edge moves in one motion. */}
            <motion.div
              initial={false}
              animate={{ height: collapsed ? "auto" : 0, opacity: collapsed ? 1 : 0 }}
              transition={ease(0.2)}
              className="overflow-hidden"
              aria-hidden={!collapsed}
              inert={!collapsed}
            >
              <div className="flex items-center gap-2 pt-3">
                <MiniTimeline onExpand={() => setCollapsed(false)} />
                <StripCounts compact tour={collapsed} />
              </div>
            </motion.div>
            <motion.div
              initial={false}
              animate={{ height: collapsed ? 0 : "auto", opacity: collapsed ? 0 : 1 }}
              transition={ease(0.2)}
              className="overflow-hidden"
              aria-hidden={collapsed}
              inert={collapsed}
            >
              <div data-tour={collapsed ? undefined : "timeline"} className="pt-4">
                <Timeline key={landed} selected={params.get("u")} wave={landed > 0} />
              </div>
              <StripCounts tour={!collapsed} />
            </motion.div>
          </header>

          <Rail />

          <main className="relative col-start-2 row-start-2 min-h-0 min-w-0" data-print="flow">
            <StripLip collapsed={collapsed} onToggle={() => setCollapsed(!collapsed)} />
            {/* A new page resets the boundary, so the rail still leads out of an error. */}
            <ErrorBoundary key={pathname}>{children}</ErrorBoundary>
          </main>
        </div>

        <Toast
          toast={toast}
          onClose={() => {
            window.clearTimeout(timer.current);
            setToast(null);
          }}
        />
        <Tour />
        {cover && <Cover onLanded={() => setLanded((count) => count + 1)} onEntered={() => setCover(false)} />}
      </TipProvider>
    </ToastContext.Provider>
  );
}
