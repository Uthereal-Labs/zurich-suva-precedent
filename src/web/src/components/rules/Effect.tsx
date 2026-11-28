// What the weights change: the counts of each grade today and with the setting, and the first rulings that change grade.

import { ArrowRight } from "lucide-react";
import { motion } from "motion/react";
import { Link } from "react-router";
import type { Grade } from "../../api/types";
import { GRADES } from "../../lib/grade";
import { useI18n } from "../../lib/i18n";
import type { Move } from "../../lib/rules";
import { Roll, useEase } from "../ui/Motion";
import { StatusSquare } from "../ui/StatusSquare";
import { Tip } from "../ui/Tip";

const SHOWN = 12;

interface EffectProps {
  before: Record<Grade, number>;
  after: Record<Grade, number>;
  moves: Move[];
}

export function Effect({ before, after, moves }: EffectProps) {
  const { t, n } = useI18n();
  const ease = useEase();
  const figures = (label: string, counts: Record<Grade, number>) => (
    <div className="grid grid-cols-[120px_repeat(4,minmax(0,1fr))] items-center gap-4 border-b border-line py-3">
      <span className="font-medium text-ink">{label}</span>
      {GRADES.map((grade) => (
        <span key={grade} className="flex min-w-0 items-center gap-2 text-[13px] text-muted">
          <StatusSquare grade={grade} />
          <span className="truncate">{t(`grade.${grade}`)}</span>
          <b className="num ml-auto pr-2 font-semibold text-ink">
            <Roll value={n(counts[grade])} />
          </b>
        </span>
      ))}
    </div>
  );

  return (
    <section>
      <h2 className="h-sec">{t("rules.effect")}</h2>
      <div className="mt-2 border-t border-line">
        {figures(t("rules.now"), before)}
        {figures(t("rules.then"), after)}
      </div>
      {moves.length > 0 && (
        <ul className="mt-4">
          {moves.slice(0, SHOWN).map(({ row, from, to }, at) => (
            <motion.li
              key={row.case}
              initial={{ opacity: 0, y: 4 }}
              animate={{ opacity: 1, y: 0 }}
              transition={ease(0.18, at * 0.03)}
              className="grid grid-cols-[110px_minmax(0,1fr)_auto] items-center gap-4 border-b border-line py-2 text-[13px]"
            >
              <Link to={`/?u=${encodeURIComponent(row.case)}&f=all`} className="case font-medium text-topaz-ink hover:underline">
                {row.case}
              </Link>
              <Tip text={row.subject}>
                <span className="truncate text-text">{row.subject}</span>
              </Tip>
              <span className="flex items-center gap-2 whitespace-nowrap text-muted">
                <StatusSquare grade={from} />
                <span className="num">{from}</span> {t(`grade.${from}`)}
                <ArrowRight size={14} strokeWidth={1.6} className="text-faint" />
                <StatusSquare grade={to} />
                <span className="text-ink">
                  <span className="num">{to}</span> {t(`grade.${to}`)}
                </span>
              </span>
            </motion.li>
          ))}
          {moves.length > SHOWN && (
            <li className="num py-2 text-[13px] text-muted">
              +{n(moves.length - SHOWN)} {t("rules.more")}
            </li>
          )}
        </ul>
      )}
    </section>
  );
}
