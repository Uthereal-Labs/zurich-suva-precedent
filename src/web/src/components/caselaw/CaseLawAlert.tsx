// The red alert in the reading pane of a ruling that moves case law: what the court did, in its own words. It shows
// only when the court changes or specifies case law; a BGE mark alone shows as a badge in the header.

import { TriangleAlert } from "lucide-react";
import type { Row } from "../../lib/data";
import { useI18n } from "../../lib/i18n";
import { movingSignals } from "../../lib/precedents";
import { SignalLine } from "./SignalLine";

export function CaseLawAlert({ row }: { row: Row }) {
  const { t } = useI18n();
  const signals = movingSignals(row);
  if (signals.length === 0) return null;
  return (
    <section className="mt-[18px] rounded-lg bg-bad-soft px-4 py-3.5" aria-label={t("alert.title")}>
      <div className="flex items-start gap-2.5">
        <TriangleAlert size={18} strokeWidth={1.8} className="mt-px flex-none text-bad" />
        <div className="min-w-0 flex-1">
          <p className="font-semibold text-bad">{t("alert.moves")}</p>
          <ul className="mt-2 space-y-2">
            {signals.map((signal) => (
              <SignalLine key={signal.kind} signal={signal} />
            ))}
          </ul>
        </div>
      </div>
    </section>
  );
}
