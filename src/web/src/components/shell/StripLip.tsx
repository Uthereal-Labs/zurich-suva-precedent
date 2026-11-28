// The lip on the bottom edge of the hero band, half over the page: it folds the timeline into one summary line and
// unfolds it again. A light fill with a hairline, so it does not weigh on the band: orange marks only relevance and
// the wordmark.

import { ChevronDown, ChevronUp } from "lucide-react";
import { useI18n } from "../../lib/i18n";
import { Tip } from "../ui/Tip";

export function StripLip({ collapsed, onToggle }: { collapsed: boolean; onToggle: () => void }) {
  const { t } = useI18n();
  const label = t(collapsed ? "strip.expand" : "strip.collapse");
  return (
    <Tip text={label}>
      <button
        type="button"
        data-print="hide"
        aria-expanded={!collapsed}
        aria-label={label}
        onClick={onToggle}
        className="absolute left-1/2 top-0 z-30 grid h-[14px] w-24 -translate-x-1/2 -translate-y-1/2 place-items-center rounded-full border border-line bg-surface text-ink transition-[background-color,transform] duration-150 ease-[var(--ease-out-soft)] hover:bg-panel active:scale-[0.97]"
      >
        {collapsed ? <ChevronDown size={12} strokeWidth={2.6} /> : <ChevronUp size={12} strokeWidth={2.6} />}
      </button>
    </Tip>
  );
}
