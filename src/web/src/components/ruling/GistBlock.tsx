// The gist of an excluded ruling near Suva's areas (suva.gist): what the case is about, the legal question, the
// holding with the court's words and its consideration, and the angle for Suva. It lets the lawyer judge the
// exclusion without reading the ruling. The quote carries the check against the text.

import { CircleCheck, CircleHelp } from "lucide-react";
import type { Gist } from "../../api/types";
import { useI18n } from "../../lib/i18n";
import { Tag } from "../ui/Tag";
import { LegalText } from "./LegalText";
import { type Cite, RefLink } from "./RefLink";

const ANGLE_TONE = { direct: "bad", indirect: "alert", none: "default" } as const;

interface GistBlockProps extends Cite {
  gist: Gist;
}

export function GistBlock({ gist, onRef, preview }: GistBlockProps) {
  const { t, lang } = useI18n();
  const text = lang === "fr" ? gist.gist_fr : gist.gist_de;
  return (
    <section className="mt-5 border-b border-line pb-5" aria-labelledby="gist-title">
      <div className="mb-2 flex flex-wrap items-center gap-2">
        <h3 id="gist-title" className="h-sec">
          {t("gist.title")}
        </h3>
        <Tag tone={ANGLE_TONE[gist.suva_angle]}>{t(`gist.angle.${gist.suva_angle}`)}</Tag>
        {lang === "en" && <Tag>{t("tag.deOnly")}</Tag>}
      </div>
      <div className="prose-legal text-[13.8px] leading-[1.58] text-text">
        <LegalText text={text} lang={lang === "fr" ? "fr" : "de"} onRef={onRef} preview={preview} />
      </div>
      <dl className="mt-3 grid grid-cols-[auto_minmax(0,1fr)] gap-x-4 gap-y-2 text-[13px]">
        <dt className="font-semibold text-ink">{t("gist.question")}</dt>
        <dd className="text-text">{gist.question}</dd>
        <dt className="font-semibold text-ink">{t("gist.holding")}</dt>
        <dd className="text-text">
          {gist.holding}
          <blockquote className="mt-1.5 border-l-2 border-line pl-3 text-muted">
            «{gist.holding_quote}» (
            <RefLink part={gist.holding_reference} context={gist.holding_quote} onRef={onRef} preview={preview} />)
            <span className={`ml-2 inline-flex items-center gap-1 text-[12px] ${gist.verified ? "text-ok" : "text-faint"}`}>
              {gist.verified ? <CircleCheck size={13} /> : <CircleHelp size={13} />}
              {t(gist.verified ? "gist.verified" : "gist.unverified")}
            </span>
          </blockquote>
        </dd>
        <dt className="font-semibold text-ink">{t("gist.suva")}</dt>
        <dd className="text-text">{gist.suva_note}</dd>
      </dl>
    </section>
  );
}
