// "Warum": the legal reason for the grade first (suva.why, or a fixed sentence for grade 1). One muted line holds the
// facts of the system (the exclusion, the score and its parts); the full reasoning is one click away.

import { Fragment, type ReactNode } from "react";
import { useRules } from "../../api/queries";
import type { RulingDetail } from "../../api/types";
import { points, scoreOf, type Row } from "../../lib/data";
import { division } from "../../lib/grade";
import { useI18n } from "../../lib/i18n";
import { useKeyedState } from "../../lib/keyedState";
import { featureFigures, scoreParts } from "../../lib/relevance";
import { LinkButton } from "../ui/LinkButton";
import { AutoHeight } from "../ui/Motion";
import { Tag } from "../ui/Tag";
import { TipTerm } from "../ui/TipTerm";
import { LegalText } from "./LegalText";
import type { Cite } from "./RefLink";

interface ReasonsProps extends Cite {
  row: Row;
  detail: RulingDetail;
  /** The note or the correction form of the lawyer, below the reasons. */
  children: ReactNode;
}

export function Reasons({ row, detail, onRef, preview, children }: ReasonsProps) {
  const { t, lang } = useI18n();
  const [more, setMore] = useKeyedState(row.case, false);
  const { data: rules } = useRules();
  const cap = points(rules.feature_cap);
  const { met, unmet, featureSum, featurePoints, agentPoints } = scoreParts(scoreOf(row), detail.features, cap);
  // A rule decided the grade: the AI assessment adds no points.
  const counts = detail.assessment !== null && row.score !== null;
  const fixed = row.reason !== null && row.reason !== "low_score" ? row.reason : null;
  const why = detail.why
    ? lang === "fr"
      ? detail.why.why_fr
      : detail.why.why_de
    : detail.grade === 1
      ? t(`why.far.${division(row.chamber)}`)
      : t("why.pending");

  return (
    <div className="min-w-0">
      <h3 className="h-sec mb-2">{t("pane.why")}</h3>
      <p className="text-[13.8px] leading-[1.58] text-ink">{why}</p>
      {/* The facts of the system: the exclusion rule, or the score with its parts. */}
      <p className="num mt-1.5 text-[12.5px] text-muted">
        {`${t("pane.details")} `}
        {fixed ? (
          t(`reason.${fixed}`)
        ) : (
          <>
            {row.score !== null && (
              <>
                <TipTerm tip={t("tip.score", { f: cap, a: points(rules.agent_weight) })}>{t("pane.score", { n: points(row.score) })}</TipTerm>{" "}
                {t("pane.of", { n: points(rules.score_scale) })} · {t("pane.from", { n: points(rules.cut_off) })} ·{" "}
              </>
            )}
            {t("pane.features")} {featurePoints}
            {counts && ` + ${t("feat.agent")} ${agentPoints}`}
          </>
        )}
      </p>
      <AutoHeight duration={0.2}>
        {more && !fixed && (
          <div className="mt-2 border-t border-line pt-3 text-[13px]">
            <p className="mb-2 text-text">{t(`basis.${row.basis}`)}</p>
            {detail.assessment ? (
              <div lang="de" className="prose-legal [&>p]:mb-2 [&>p]:[hyphens:manual]">
                <LegalText text={detail.assessment.explanation} lang="de" onRef={onRef} preview={preview} />
              </div>
            ) : (
              <p className="text-muted">{t("pane.agentPending")}</p>
            )}
            <div className="mt-2 grid grid-cols-[minmax(0,1fr)_auto] gap-x-4">
              <span className="font-semibold text-ink">{t("pane.features")}</span>
              <span className="num font-semibold text-ink">{featurePoints}</span>
              <div className="col-span-2 mt-1 text-muted">
                {met.map((feature, at) => (
                  <Fragment key={feature.name}>
                    {at > 0 && " · "}
                    <TipTerm tip={t(`featwhy.${feature.name}`, featureFigures(feature.name, rules))} className="num whitespace-nowrap">
                      {t(`feat.${feature.name}`)} {points(feature.points)}
                    </TipTerm>
                  </Fragment>
                ))}
                {featureSum > cap && ` (${t("pane.capped", { n: cap })})`}
              </div>
              {unmet.length > 0 && (
                <p className="col-span-2 mt-1 text-[12.5px] text-muted">
                  {`${t("pane.unmet")}: ${unmet.map((feature) => t(`feat.${feature.name}`)).join(" · ")}.`}
                </p>
              )}
              {counts && (
                <>
                  <TipTerm tip={t("featwhy.agent", { n: points(rules.agent_weight) })} className="mt-3 justify-self-start font-semibold text-ink">
                    {t("feat.agent")}
                  </TipTerm>
                  <span className="num mt-3 font-semibold text-ink">{agentPoints}</span>
                </>
              )}
              {detail.assessment && detail.assessment.topics.length > 0 && (
                <div className="col-span-2 mt-1.5 flex flex-wrap gap-1.5">
                  {detail.assessment.topics.map((topic) => (
                    <Tag key={topic}>{topic}</Tag>
                  ))}
                </div>
              )}
            </div>
          </div>
        )}
      </AutoHeight>
      {!fixed && (
        <LinkButton className="mt-1 text-[12.5px]" aria-expanded={more} onClick={() => setMore(!more)} data-print="hide">
          {more ? t("pane.less") : t("pane.more")}
        </LinkButton>
      )}
      {children}
    </div>
  );
}
