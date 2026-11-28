// One ruling on the page "Changes in case law": what it decides (its Knowledge objects) and its signs of case law,
// each with its consideration, its words and the precedents.

import { Link } from "react-router";
import type { Row } from "../../lib/data";
import { useI18n } from "../../lib/i18n";
import { BgeBadge } from "./BgeBadge";
import { SignalLine } from "./SignalLine";

export function PrecedentEntry({ row }: { row: Row }) {
  const { date } = useI18n();
  return (
    <li className="border-b border-line py-5">
      <div className="flex items-baseline gap-3 text-[13px] text-muted">
        <Link to={`/?u=${encodeURIComponent(row.case)}&f=all`} className="case text-topaz-ink hover:underline">
          {row.case}
        </Link>
        <span className="num">{date(row.decided)}</span>
        {row.bge_planned && <BgeBadge />}
      </div>
      <h3 className="mt-1 text-[15px] font-semibold leading-snug text-ink">{row.subject}</h3>
      {row.contribution && (
        <p lang={row.language} className="mt-1.5 max-w-[90ch] text-[14px] leading-[1.55] text-text">
          {row.contribution}
        </p>
      )}
      <ul className="mt-3 max-w-[90ch] space-y-2">
        {row.signals.map((signal) => (
          <SignalLine key={signal.kind} signal={signal} />
        ))}
      </ul>
    </li>
  );
}
