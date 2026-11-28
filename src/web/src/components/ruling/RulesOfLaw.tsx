// The rules of law of the ruling (Knowledge Objects), collapsed under one line. Each item opens its quote.

import { ChevronDown } from "lucide-react";
import { useState } from "react";
import type { RulingDetail } from "../../api/types";
import { guillemets, rulesOfLaw } from "../../lib/citations";
import { useI18n } from "../../lib/i18n";
import type { LawLang } from "../../lib/lawLinks";
import { QuoteCheck } from "../knowledge/QuoteCheck";
import { AutoHeight } from "../ui/Motion";
import { Tag } from "../ui/Tag";
import { LawText } from "./LawText";
import { RefLink, type Cite } from "./RefLink";

export function RulesOfLaw({ detail, language, onRef, preview }: { detail: RulingDetail; language: LawLang } & Cite) {
  const { t, n } = useI18n();
  const [open, setOpen] = useState(false);
  const [quoteOf, setQuoteOf] = useState<string | null>(null);
  const [showGaps, setShowGaps] = useState(false);
  const gaps = detail.knowledge?.gaps ?? [];
  const rules = rulesOfLaw(detail.knowledge?.claims ?? []);
  if (!rules.length && !gaps.length) return null;

  return (
    <div className="mt-5 border-b border-line pb-4">
      <div className="flex items-center gap-2">
        <button className="inline-flex items-center gap-1 font-medium text-ink hover:text-topaz-ink" aria-expanded={open} onClick={() => setOpen(!open)}>
          {t("ko.rules", { n: n(rules.length) })}
          <ChevronDown size={15} strokeWidth={1.6} className={`transition-transform duration-[180ms] ease-[var(--ease-out-soft)] ${open ? "rotate-180" : ""}`} />
        </button>
      </div>
      <AutoHeight duration={0.2}>
        {open && (
          <div className="mt-3">
            <ul className="border-t border-line">
              {rules.map((claim) => {
                const quote = claim.quotes[0];
                const shown = quoteOf === claim.id;
                return (
                  <li key={claim.id} className="grid grid-cols-[96px_minmax(0,1fr)] gap-x-3 border-b border-line py-2.5">
                    <span className="font-semibold text-ink">{claim.status ? t(`novelty.${claim.status}`) : ""}</span>
                    <div className="min-w-0">
                      <button
                        className="text-left text-[13.8px] leading-[1.5] text-text hover:text-ink"
                        lang={language}
                        aria-expanded={shown}
                        disabled={!quote}
                        onClick={() => setQuoteOf(shown ? null : claim.id)}
                      >
                        {claim.text}
                      </button>
                      <div className="mt-1 flex flex-wrap items-center gap-1.5 text-[12.5px]">
                        {quote && <RefLink part={quote.reference} context={claim.text} onRef={onRef} preview={preview} />}
                        {claim.norms.map((norm) => (
                          <Tag key={norm}>
                            <LawText text={norm} lang={language} />
                          </Tag>
                        ))}
                      </div>
                      {shown && quote && (
                        <div className="mt-2 text-[13px] text-muted">
                          <p lang={language}>{guillemets(quote.text)}</p>
                          <div className="mt-1 text-[12px]">
                            <QuoteCheck verified={quote.verified} />
                          </div>
                        </div>
                      )}
                    </div>
                  </li>
                );
              })}
            </ul>
            {gaps.length > 0 && (
              <div className="mt-2.5 text-[12.5px] text-muted">
                <button className="hover:text-ink hover:underline" aria-expanded={showGaps} onClick={() => setShowGaps(!showGaps)}>
                  {t("ko.gaps", { n: n(gaps.length) })}
                </button>
                {showGaps && (
                  <ul className="mt-1.5 flex flex-col gap-1">
                    {gaps.map((gap) => (
                      <li key={gap}>{gap}</li>
                    ))}
                  </ul>
                )}
              </div>
            )}
          </div>
        )}
      </AutoHeight>
    </div>
  );
}
