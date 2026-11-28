// Suva's results by topic or by lower court: win, partial and loss in one bar, the win rate and the count.

import type { Tally } from "../../api/types";
import { useI18n, type TextKey } from "../../lib/i18n";
import { winRate } from "../../lib/trends";
import { ColumnLabel } from "../ui/ColumnLabel";
import { Tip } from "../ui/Tip";

const PARTS: { key: keyof Tally; look: string }[] = [
  { key: "win", look: "bg-ok" },
  { key: "partial", look: "bg-faint" },
  { key: "loss", look: "bg-bad" },
];

export function TallyTable({ items, label }: { items: (Tally & { name: string })[]; label: TextKey }) {
  const { t, n } = useI18n();
  return (
    <table className="w-full border-collapse text-[13px]">
      <thead>
        <tr className="border-b border-line text-left">
          <th className="py-2 font-normal">
            <ColumnLabel>{t(label)}</ColumnLabel>
          </th>
          <th className="w-[46%] py-2 font-normal">
            <ColumnLabel>{t("trends.result")}</ColumnLabel>
          </th>
          <th className="py-2 text-right font-normal">
            <ColumnLabel>{t("trends.winRate")}</ColumnLabel>
          </th>
          <th className="py-2 pl-3 text-right font-normal">
            <ColumnLabel>n</ColumnLabel>
          </th>
        </tr>
      </thead>
      <tbody>
        {items.map((item) => (
          <tr key={item.name} className="border-b border-line">
            <td className="py-2 pr-3 text-ink">{item.name}</td>
            <td className="py-2 pr-3">
              <Tip text={`${t("trends.win")} ${n(item.win)} · ${t("trends.partial")} ${n(item.partial)} · ${t("trends.loss")} ${n(item.loss)}`}>
                <span className="flex h-[14px] w-full cursor-default gap-[2px]">
                  {PARTS.map(({ key, look }) => item[key] > 0 && <span key={key} className={look} style={{ flexGrow: item[key], flexBasis: 0 }} />)}
                </span>
              </Tip>
            </td>
            <td className="num w-[64px] py-2 text-right font-semibold text-ink">{winRate(item)}%</td>
            <td className="num w-[48px] py-2 pl-3 text-right text-muted">{n(item.win + item.partial + item.loss)}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
