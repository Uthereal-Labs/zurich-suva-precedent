// Changes in case law: the rulings of the period that change, specify or confirm case law, or set a new leading
// case. A ruling that changes or specifies case law raises a red alert; a BGE mark alone does not. The lawyer filters
// by the kind of sign (URL "k") and searches.

import { TriangleAlert } from "lucide-react";
import { useState } from "react";
import { useSearchParams } from "react-router";
import { PrecedentEntry } from "../components/caselaw/PrecedentEntry";
import { Field } from "../components/ui/Field";
import { Segmented } from "../components/ui/Segmented";
import { isAlert, useData, type Row } from "../lib/data";
import { useI18n } from "../lib/i18n";
import { findsPrecedent, hasSignal, precedents, SIGNAL_ORDER, signalFilter, type SignalFilter } from "../lib/precedents";

function Entries({ rows, empty }: { rows: Row[]; empty: string }) {
  return rows.length === 0 ? (
    <p className="mt-3 text-muted">{empty}</p>
  ) : (
    <ul className="mt-3 border-t border-line">
      {rows.map((row) => (
        <PrecedentEntry key={row.case} row={row} />
      ))}
    </ul>
  );
}

export function Precedents() {
  const { t, n } = useI18n();
  const { rows, inRange } = useData();
  const [params, setParams] = useSearchParams();
  const [query, setQuery] = useState("");
  const kind = signalFilter(params.get("k"));
  const found = precedents(rows.filter(inRange)).filter((row) => findsPrecedent(row, query));
  const list = found.filter((row) => hasSignal(row, kind));
  const alerts = list.filter(isAlert);
  const confirmed = list.filter((row) => !isAlert(row));
  const setKind = (next: SignalFilter) =>
    setParams(
      (prev) => {
        const search = new URLSearchParams(prev);
        if (next === "all") search.delete("k");
        else search.set("k", next);
        return search;
      },
      { replace: true },
    );

  return (
    <div className="enter h-full overflow-auto">
      <div className="max-w-[1180px] px-7 py-6">
        <h1 className="h-page">{t("prec.title")}</h1>
        <p className="mt-1.5 max-w-[70ch] text-muted">{t("prec.lead")}</p>

        <div className="mt-6 flex flex-wrap items-center gap-x-5 gap-y-3">
          <Segmented
            group="precedent-kind"
            value={kind}
            onChange={setKind}
            options={(["all", ...SIGNAL_ORDER] as const).map((id) => ({
              id,
              label: t(`prec.filter.${id}`),
              count: n(found.filter((row) => hasSignal(row, id)).length),
            }))}
          />
          <Field
            type="search"
            className="h-[30px] w-[300px] rounded-[15px] text-[13px]"
            value={query}
            placeholder={t("prec.search")}
            aria-label={t("prec.search")}
            onChange={(event) => setQuery(event.target.value)}
          />
        </div>

        {kind === "all" ? (
          <>
            <section className="mt-8">
              <h2 className="flex items-center gap-2 text-[15px] font-semibold text-bad">
                <TriangleAlert size={17} strokeWidth={1.8} />
                {t("prec.alerts")}
              </h2>
              <Entries rows={alerts} empty={query ? t("empty.none") : t("prec.noAlerts")} />
            </section>
            <section className="mt-10">
              <h2 className="h-sec">
                {t("prec.confirmed")} <span className="num ml-1 font-normal text-muted">{n(confirmed.length)}</span>
              </h2>
              <Entries rows={confirmed} empty={t("empty.none")} />
            </section>
          </>
        ) : (
          <section className="mt-8">
            <Entries rows={list} empty={t("empty.none")} />
          </section>
        )}
      </div>
    </div>
  );
}
