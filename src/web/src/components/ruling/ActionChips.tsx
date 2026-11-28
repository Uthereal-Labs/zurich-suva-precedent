// The step after an approval: tell the team. It shows only after
// the approval: before it they cannot be used and only add noise.

import { Check, Send } from "lucide-react";
import type { Action, Decision } from "../../api/types";
import { useI18n, type TextKey } from "../../lib/i18n";
import { Tip } from "../ui/Tip";

const ACTIONS = ["team"] as const satisfies readonly Action[];
const ICONS = { team: Send } as const;
const LABELS: Record<(typeof ACTIONS)[number], TextKey> = { team: "pane.team" };

interface ActionChipsProps {
  done: Decision["actions"];
  onAction: (action: Action) => void;
}

export function ActionChips({ done, onAction }: ActionChipsProps) {
  const { t } = useI18n();
  return (
    <div className="ml-auto flex items-center gap-1.5 whitespace-nowrap text-[12.5px] text-muted">
      <span className="mr-0.5 @max-[900px]:hidden">{t("pane.after")}</span>
      {ACTIONS.map((key) => {
        const Icon = ICONS[key];
        const label = t(LABELS[key]);
        // In a narrow pane the chips show their icon only, so the tooltip always names the action.
        return (
          <Tip key={key} text={label}>
            <button
              type="button"
              aria-label={label}
              onClick={() => onAction(key)}
              className={`inline-flex h-7 items-center gap-1 rounded-full border border-line px-2.5 text-[12.5px] font-medium text-ink transition-[border-color,background-color,transform] duration-150 ease-[var(--ease-out-soft)] active:scale-[0.97] ${
                done.includes(key) ? "bg-panel" : "hover:border-ink"
              }`}
            >
              {done.includes(key) ? (
                <Check size={14} strokeWidth={1.6} />
              ) : (
                <Icon size={14} strokeWidth={1.6} />
              )}
              <span className="@max-[900px]:hidden">{label}</span>
            </button>
          </Tip>
        );
      })}
    </div>
  );
}
