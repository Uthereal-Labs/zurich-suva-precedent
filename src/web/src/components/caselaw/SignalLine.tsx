// One sign that a ruling moves case law: its kind, its consideration, the words of the court (or of the movement
// check), and the precedents at that consideration.

import type { Signal } from "../../api/types";
import { useI18n } from "../../lib/i18n";

export function SignalLine({ signal }: { signal: Signal }) {
  const { t } = useI18n();
  return (
    <li className="text-[13.5px]">
      <span className="inline-flex items-center gap-1.5 font-semibold text-ink">
        {t(`signal.${signal.kind}`)}
      </span>
      {signal.reference && <span className="case ml-2 text-muted">{signal.reference}</span>}
      {signal.quote && signal.source === "wording" && <p className="mt-0.5 text-text">«{signal.quote}»</p>}
      {signal.quote && signal.source === "movement" && <p className="mt-0.5 text-text">{signal.quote}</p>}
      {(!signal.quote || signal.source === "movement") && <p className="mt-0.5 text-[12.5px] text-muted">{t(`signal.source.${signal.source}`)}</p>}
      {signal.precedents.length > 0 && (
        <p className="mt-0.5 text-[12.5px] text-muted">
          {t("signal.precedents")} <span className="case">{signal.precedents.join(", ")}</span>
        </p>
      )}
    </li>
  );
}
