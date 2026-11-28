// How often the Federal Supreme Court reverses each lower court, fully or in part, the highest rate first.

import type { Trends } from "../../api/types";
import { useI18n } from "../../lib/i18n";
import { ColumnLabel } from "../ui/ColumnLabel";
import { Tip } from "../ui/Tip";

export function ReversalTable({ reversal }: { reversal: Trends["reversal"] }) {
  const { t, n } = useI18n();
  return (
    <table className="w-full max-w-[900px] border-collapse text-[13px]">
      <thead>
        <tr className="border-b border-line text-left">
          <th className="py-2 font-normal">
            <ColumnLabel>{t("trends.court")}</ColumnLabel>
          </th>
          <th className="w-[50%] py-2 font-normal">
            <ColumnLabel>{t("trends.reversed")}</ColumnLabel>
          </th>
          <th className="py-2 text-right font-normal">
            <ColumnLabel>{t("trends.reversalRate")}</ColumnLabel>
          </th>
          <th className="py-2 pl-3 text-right font-normal">
            <ColumnLabel>n</ColumnLabel>
          </th>
        </tr>
      </thead>
      <tbody>
        {reversal.map((court) => (
          <tr key={court.court} className="border-b border-line">
            <td className="py-2 font-medium text-ink">{court.court === "BVGer" ? t("court.BVGer") : court.court}</td>
            <td className="py-2 pr-3" aria-label={t("trends.reversed")}>
              <Tip text={t("trends.reversalTip", { a: n(court.allowed), p: n(court.partly_allowed), m: n(court.merits) })}>
                <span className="flex h-[14px] cursor-default gap-[2px] bg-panel">
                  <span className="bg-ink" style={{ width: `${(court.allowed / court.merits) * 100}%` }} />
                  <span className="bg-faint" style={{ width: `${(court.partly_allowed / court.merits) * 100}%` }} />
                </span>
              </Tip>
            </td>
            <td className="num py-2 text-right font-semibold text-ink">{Math.round(((court.allowed + court.partly_allowed) / court.merits) * 100)}%</td>
            <td className="num py-2 text-right text-muted">{n(court.merits)}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
