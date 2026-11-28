// The legal rules of the period: the rules of law that the rulings state, ready to use in other open cases. Each
// rule carries its consideration, so the expert can cite it. Transferable rules come first.

import { useState } from "react";
import { useLegalRules } from "../api/queries";
import { RuleItem } from "../components/law/RuleItem";
import { Button } from "../components/ui/Button";
import { Field } from "../components/ui/Field";
import { Segmented } from "../components/ui/Segmented";
import { useData } from "../lib/data";
import { shownRules, type Reach } from "../lib/legalRules";
import { useI18n } from "../lib/i18n";

const REACH: Reach[] = ["all", "direct", "general_part", "indirect"];
const SHOWN = 120;

export function LegalRules() {
  const { t, n } = useI18n();
  const { quarter, byCase, inRange } = useData();
  const { data: rules } = useLegalRules(quarter.id);
  const [query, setQuery] = useState("");
  const [reach, setReach] = useState<Reach>("all");
  const [more, setMore] = useState(false);

  const inPeriod = (caseNo: string) => {
    const row = byCase.get(caseNo);
    return row !== undefined && inRange(row);
  };
  const shown = shownRules(rules, inPeriod, reach, query);

  return (
    <div className="enter h-full overflow-auto">
      <div className="max-w-[1180px] px-7 py-6">
        <h1 className="h-page">{t("claims.title")}</h1>
        <p className="mt-1.5 max-w-[75ch] text-muted">{t("claims.lead")}</p>

        {rules.length === 0 ? (
          <p className="mt-8 text-muted">{t("claims.pending")}</p>
        ) : (
          <>
            <div className="mt-6 flex flex-wrap items-center gap-x-5 gap-y-3">
              <Segmented
                group="rules-reach"
                value={reach}
                onChange={setReach}
                options={REACH.map((id) => ({ id, label: t(`reach.${id}`) }))}
              />
              <Field
                type="search"
                className="h-[30px] w-[300px] max-w-full rounded-[15px] text-[13px]"
                placeholder={t("claims.search")}
                aria-label={t("claims.search")}
                value={query}
                onChange={(event) => setQuery(event.target.value)}
              />
              <span className="num ml-auto text-muted">{t("claims.count", { n: n(shown.length) })}</span>
            </div>
            <ul className="mt-4 border-t border-line">
              {(more ? shown : shown.slice(0, SHOWN)).map((rule) => (
                <RuleItem key={`${rule.case}-${rule.id}`} rule={rule} language={byCase.get(rule.case)?.language ?? "de"} />
              ))}
            </ul>
            {!more && shown.length > SHOWN && (
              <Button size="sm" className="mt-4" onClick={() => setMore(true)}>
                {t("claims.more", { n: n(shown.length - SHOWN) })}
              </Button>
            )}
          </>
        )}
      </div>
    </div>
  );
}
