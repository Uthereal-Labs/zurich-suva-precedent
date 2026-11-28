// Reads the newest quarter from the API and joins it with the lawyer's own decisions.

import { createContext, useContext, useState, type ReactNode } from "react";
import { useQuarters, useRulings } from "../api/queries";
import { useDecisions } from "../api/decisions";
import type { Decision, Grade, Quarter, RulingRow } from "../api/types";
import { accepted, emptyCounts } from "./grade";

/** The top of the score meters. The API gives no maximum score. */

export interface Row extends RulingRow {
  /** The grade after the lawyer's change: the lawyer's grade, else the grade of the system. */
  effective: Grade;
  decision?: Decision;
}

export interface Range {
  from: string;
  to: string;
}

interface Data {
  quarter: Quarter;
  rows: Row[];
  byCase: Map<string, Row>;
  counts: Record<Grade, number>;
  /** Counts by effective grade of the rulings inside the chosen period (the whole quarter when none). */
  periodCounts: Record<Grade, number>;
  listed: number;
  range: Range | null;
  setRange: (range: Range | null) => void;
  inRange: (row: Row) => boolean;
}

const Ctx = createContext<Data | null>(null);

/** A ruling that changes, specifies or sets case law, or carries a signal of principle. One rule for the page and its badge. */
export function isPrecedent(row: Row): boolean {
  return (
    accepted(row.effective) && (row.bge_planned || row.bench >= 5 || (Boolean(row.novelty) && row.novelty !== "restated"))
  );
}

/** A red alert: the court changes or specifies case law (suva.caselaw.ALERT). A BGE mark alone is no alert. One rule
 * for the badge in the menu and the Alerts of the page "Case-law changes". */
export function isAlert(row: Row): boolean {
  return row.alert;
}

export function points(score: number): number {
  return Math.round(score * 100);
}

/** The score that the lists show: the assessed score, or the baseline of the features when a rule excluded the ruling. */
export function scoreOf(row: RulingRow): number {
  return row.score ?? row.baseline;
}

export function DataProvider({ children }: { children: ReactNode }) {
  const { data: quarters } = useQuarters();
  // The API lists the quarters newest first.
  const quarter = quarters.at(0);
  if (!quarter) return <div className="grid h-full place-items-center text-muted">…</div>;
  return <QuarterData quarter={quarter}>{children}</QuarterData>;
}

function QuarterData({ quarter, children }: { quarter: Quarter; children: ReactNode }) {
  const { data: ledger } = useRulings(quarter.id);
  const [range, setRange] = useState<Range | null>(null);
  const { data: decisions } = useDecisions();

  const byDecision = new Map(decisions.map((decision) => [decision.case, decision]));
  const rows = ledger.map<Row>((row) => {
    const decision = byDecision.get(row.case);
    return { ...row, effective: decision?.grade ?? row.grade, decision };
  });
  const counts = emptyCounts();
  for (const row of rows) counts[row.effective] += 1;
  const inRange = (row: Row) => !range || (row.decided >= range.from && row.decided <= range.to);
  const periodCounts = emptyCounts();
  for (const row of rows) if (inRange(row)) periodCounts[row.effective] += 1;
  const value: Data = {
    quarter,
    rows,
    byCase: new Map(rows.map((row) => [row.case, row])),
    counts,
    periodCounts,
    listed: rows.filter((row) => row.published).length,
    range,
    setRange,
    inRange,
  };

  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useData(): Data {
  const value = useContext(Ctx);
  if (!value) throw new Error("DataProvider is missing");
  return value;
}
