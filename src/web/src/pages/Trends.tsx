// Case-law trends over every quarter of the corpus, and the hours the experts save. Every figure comes from the API
// (suva.trends) and the rulings of the quarter; nothing here is typed in by hand.

import type { ReactNode } from "react";
import { useTrends } from "../api/queries";
import type { Tally } from "../api/types";
import { MedicalEvidence } from "../components/trends/MedicalEvidence";
import { ReversalTable } from "../components/trends/ReversalTable";
import { RoiMeter } from "../components/trends/RoiMeter";
import { TallyTable } from "../components/trends/TallyTable";
import { TopicGrowth } from "../components/trends/TopicGrowth";
import { errorKey } from "../lib/errors";
import { useI18n, type TextKey } from "../lib/i18n";
import { winRate } from "../lib/trends";

/** The reversal watch ranks a court from this many rulings on the merits (suva.trends.MIN_COURT). */
const MIN_COURT = 5;
const MAX_COURTS = 10;

function size(tally: Tally): number {
  return tally.win + tally.partial + tally.loss;
}

function Section({ title, lead, children }: { title: TextKey; lead: TextKey; children: ReactNode }) {
  const { t } = useI18n();
  return (
    <section className="mt-12">
      <h2 className="text-[15px] font-semibold text-ink">{t(title)}</h2>
      <p className="mt-0.5 max-w-[80ch] text-[13px] text-muted">{t(lead)}</p>
      <div className="mt-4">{children}</div>
    </section>
  );
}

export function Trends() {
  const { t, n } = useI18n();
  const trends = useTrends();
  if (trends.isPending) return <div className="m-7 h-60 animate-pulse rounded bg-panel" />;
  if (trends.isError) return <p className="m-7 text-muted">{t(errorKey(trends.error))}</p>;
  const data = trends.data;
  const total = data.suva_topics.reduce(
    (sum, item) => ({ win: sum.win + item.win, partial: sum.partial + item.partial, loss: sum.loss + item.loss }),
    { win: 0, partial: 0, loss: 0 },
  );
  const topics = data.suva_topics.toSorted((a, b) => size(b) - size(a)).map((item) => ({ ...item, name: t(`topic.${item.topic}`) }));
  const courts = data.suva_courts
    .filter((item) => item.court !== "unknown")
    .toSorted((a, b) => size(b) - size(a))
    .slice(0, MAX_COURTS)
    .map((item) => ({ ...item, name: item.court === "BVGer" ? t("court.BVGer") : item.court }));

  return (
    <div className="enter h-full overflow-auto">
      <div className="max-w-[1180px] px-7 py-6">
        <h1 className="h-page">{t("trends.title")}</h1>
        <p className="mt-1 max-w-[80ch] text-muted">{t("trends.lead2", { span: `${data.quarters[0]} – ${data.quarters.at(-1)}` })}</p>

        <div className="mt-6">
          <RoiMeter trends={data} />
        </div>

        <Section title="trends.suvaTitle" lead="trends.suvaLead">
          <p className="flex items-baseline gap-3">
            <span className="num text-[40px] font-semibold leading-none tracking-[-0.03em] text-ink">{winRate(total)}%</span>
            <span className="text-muted">{t("trends.suvaRate", { n: n(size(total)) })}</span>
          </p>
          <div className="mt-2 flex gap-5 text-[12.5px] text-muted">
            <span className="flex items-center gap-1.5">
              <i className="size-[9px] bg-ok" />
              {t("trends.win")}
            </span>
            <span className="flex items-center gap-1.5">
              <i className="size-[9px] bg-faint" />
              {t("trends.partial")}
            </span>
            <span className="flex items-center gap-1.5">
              <i className="size-[9px] bg-bad" />
              {t("trends.loss")}
            </span>
          </div>
          <div className="mt-5 grid gap-x-12 gap-y-8 lg:grid-cols-2">
            <TallyTable items={topics} label="trends.byTopic" />
            <TallyTable items={courts} label="trends.byCourt" />
          </div>
        </Section>

        <Section title="trends.growthTitle" lead="trends.growthLead">
          <TopicGrowth topics={data.topics} />
        </Section>

        <Section title="trends.medicalTitle" lead="trends.medicalLead">
          <MedicalEvidence trends={data} />
        </Section>

        <Section title="trends.reversalTitle" lead="trends.reversalLead">
          <ReversalTable reversal={data.reversal} />
          <p className="mt-2 text-[12.5px] text-muted">{t("trends.reversalNote", { n: MIN_COURT })}</p>
        </Section>
      </div>
    </div>
  );
}
