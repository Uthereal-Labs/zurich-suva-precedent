// The corrections of the lawyer: changed grades and edited summaries, the newest first.

import { Link } from "react-router";
import type { Row } from "../../lib/data";
import { useI18n } from "../../lib/i18n";
import { correctionsOf } from "../../lib/rules";

export function Corrections({ rows }: { rows: Row[] }) {
  const { t, date } = useI18n();
  const corrections = correctionsOf(rows);
  return (
    <section>
      <h2 className="h-sec">{t("rules.corrections")}</h2>
      {corrections.length === 0 ? (
        <p className="mt-2 text-muted">{t("rules.noCorrections")}</p>
      ) : (
        <ul className="mt-2 border-t border-line">
          {corrections.map(({ row, decision, at }) => {
            const what = [
              decision.grade ? t("rules.corrGrade", { v: t(`grade.${decision.grade}`) }) : "",
              decision.text_de || decision.text_fr ? t("rules.corrText") : "",
            ].filter(Boolean);
            return (
              <li key={row.case} className="border-b border-line py-3">
                <div className="flex items-baseline justify-between gap-3">
                  <Link to={`/?u=${encodeURIComponent(row.case)}&f=all`} className="case font-medium text-topaz-ink hover:underline">
                    {row.case}
                  </Link>
                  {at && <span className="num text-[12.5px] text-muted">{date(at)}</span>}
                </div>
                <div className="mt-1 text-[13px] text-text">{what.join(" · ")}</div>
                {decision.note && <p className="mt-1.5 text-[13px] text-ink">«{decision.note}»</p>}
              </li>
            );
          })}
        </ul>
      )}
    </section>
  );
}
