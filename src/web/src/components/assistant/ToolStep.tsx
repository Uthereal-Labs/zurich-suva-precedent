// One tool call of the assistant: what it looked up, with which arguments, how long it took and what it found.
// Open it to see the full arguments and the result.

import { Check, ChevronRight, LoaderCircle, TriangleAlert } from "lucide-react";
import { useState } from "react";
import type { Step } from "../../api/types";
import { seconds, shownArguments } from "../../lib/answer";
import { useI18n } from "../../lib/i18n";
import type { TextKey } from "../../lib/i18n";

const TOOLS = new Set(["quarters", "exclusions", "rulings", "ruling", "considerations", "decisions", "app_guide", "today", "line", "cited_by", "precedent", "search_holdings"]);

export function toolLabel(tool: string): TextKey {
  return (TOOLS.has(tool) ? `assistant.tool.${tool}` : "assistant.tool.other") as TextKey;
}

export function ToolStep({ step }: { step: Step }) {
  const { t } = useI18n();
  const [open, setOpen] = useState(false);
  const args = shownArguments(step.arguments);
  return (
    <li className="text-[12.5px]">
      <button
        type="button"
        aria-expanded={open}
        onClick={() => setOpen(!open)}
        className="flex w-full items-center gap-2 rounded-md px-1.5 py-1 text-left hover:bg-panel"
      >
        {step.status === "done" ? <Check size={14} strokeWidth={1.6} className="shrink-0 text-ok" /> : <TriangleAlert size={14} strokeWidth={1.6} className="shrink-0 text-bad" />}
        <span className="shrink-0 font-medium text-ink">{t(toolLabel(step.tool))}</span>
        <span className="min-w-0 flex-1 truncate text-muted">{args.map(([, value]) => value).join(" · ")}</span>
        <span className="shrink-0 text-faint">{step.summary}</span>
        <span className="shrink-0 tabular-nums text-faint">{seconds(step.end_ms - step.start_ms)}</span>
        <ChevronRight size={14} strokeWidth={1.6} className={`shrink-0 text-faint transition-transform ${open ? "rotate-90" : ""}`} />
      </button>
      {open && (
        <div className="mb-1 ml-6 space-y-1.5 rounded-md border border-line bg-panel px-2.5 py-2 font-mono text-[11px] text-text">
          <div className="text-faint">{step.tool}</div>
          {args.length > 0 && (
            <dl className="grid grid-cols-[auto_1fr] gap-x-3">
              {args.map(([name, value]) => (
                <div key={name} className="contents">
                  <dt className="text-muted">{name}</dt>
                  <dd className="break-all">{value}</dd>
                </div>
              ))}
            </dl>
          )}
          <pre className="max-h-48 overflow-auto whitespace-pre-wrap break-all">{step.result}</pre>
        </div>
      )}
    </li>
  );
}

/** The row of a step that runs: the model thinks or calls the next tool. */
export function RunningStep({ elapsed }: { elapsed: number }) {
  const { t } = useI18n();
  return (
    <li className="flex items-center gap-2 px-1.5 py-1 text-[12.5px] text-muted">
      <LoaderCircle size={14} strokeWidth={1.6} className="shrink-0 animate-spin text-topaz-ink" />
      <span>{t("assistant.working")}</span>
      <span className="ml-auto tabular-nums text-faint">{seconds(elapsed)}</span>
    </li>
  );
}
