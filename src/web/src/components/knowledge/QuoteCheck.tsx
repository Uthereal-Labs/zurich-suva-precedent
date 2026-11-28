// "Wörtliches Zitat, geprüft" or "Zitat nicht wörtlich gefunden" for one quote.

import { Check } from "lucide-react";
import { useI18n } from "../../lib/i18n";

export function QuoteCheck({ verified }: { verified: boolean }) {
  const { t } = useI18n();
  return verified ? (
    <span className="inline-flex items-center gap-1 text-text">
      {t("ko.verified")}
      <Check size={13} strokeWidth={2} className="text-ok" />
    </span>
  ) : (
    <span className="text-muted">{t("ko.unverified")}</span>
  );
}
