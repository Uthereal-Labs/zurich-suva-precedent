// The steps of a turn as they happen: each tool call, and a running row while the assistant works.
// When the answer is there, the trace folds to one line that opens it again.

import { ChevronRight } from "lucide-react";
import { useEffect, useState } from "react";
import type { Step } from "../../api/types";
import { seconds } from "../../lib/answer";
import { useI18n } from "../../lib/i18n";
import { RunningStep, ToolStep } from "./ToolStep";

interface AgentTraceProps {
  steps: Step[];
  running: boolean;
  startedAt: string;
  finishedAt: string | null;
}

/** Milliseconds since `since`, updated every 100 ms while `running`. */
function useElapsed(since: string, running: boolean): number {
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => {
    if (!running) return;
    const timer = setInterval(() => setNow(Date.now()), 100);
    return () => clearInterval(timer);
  }, [running]);
  return Math.max(0, now - Date.parse(since));
}

export function AgentTrace({ steps, running, startedAt, finishedAt }: AgentTraceProps) {
  const { t } = useI18n();
  const [open, setOpen] = useState(false);
  const elapsed = useElapsed(startedAt, running);
  const total = finishedAt ? Date.parse(finishedAt) - Date.parse(startedAt) : elapsed;

  if (!running && !open) {
    return (
      <button type="button" onClick={() => setOpen(true)} className="flex items-center gap-1.5 text-[12px] text-muted hover:text-ink">
        <ChevronRight size={14} strokeWidth={1.6} />
        {t("assistant.steps", { count: steps.length, time: seconds(total) })}
      </button>
    );
  }
  return (
    <div>
      {!running && (
        <button type="button" onClick={() => setOpen(false)} className="mb-1 flex items-center gap-1.5 text-[12px] text-muted hover:text-ink">
          <ChevronRight size={14} strokeWidth={1.6} className="rotate-90" />
          {t("assistant.steps", { count: steps.length, time: seconds(total) })}
        </button>
      )}
      <ol aria-live="polite" className="border-l border-line pl-2">
        {steps.map((step) => (
          <ToolStep key={`${step.tool}-${step.start_ms}`} step={step} />
        ))}
        {running && <RunningStep elapsed={elapsed} />}
      </ol>
    </div>
  );
}
