// The cited considerations in a popover. The checked quote of a Knowledge object is marked as written; else the
// sentences that best match the citing sentence. The panel scrolls to the first mark.

import { ArrowRight } from "lucide-react";
import type { Paragraph, Quote } from "../../api/types";
import { useI18n } from "../../lib/i18n";
import { matchingSentences, pieces, sentences } from "../../lib/reading";
import { QuoteCheck } from "../knowledge/QuoteCheck";

const MARK = "rounded-[2px] bg-topaz-soft text-ink";

function CitedParagraph({ paragraph, quote, marked }: { paragraph: Paragraph; quote?: Quote; marked: Set<number> }) {
  const at = quote ? paragraph.text.indexOf(quote.text) : -1;
  return (
    <div className="grid grid-cols-[44px_minmax(0,1fr)] gap-x-2 py-1">
      <span className="num pt-0.5 text-[11.5px] text-faint">{paragraph.reference.replace("E. ", "")}</span>
      <p className="text-[13px] leading-[1.55] text-text">
        {quote && at >= 0 ? (
          <>
            {paragraph.text.slice(0, at)}
            <mark className={MARK}>{quote.text}</mark>
            {paragraph.text.slice(at + quote.text.length)}
          </>
        ) : (
          pieces(sentences(paragraph.text)).map((sentence, index) => (
            <span key={sentence.at}>
              {index > 0 && " "}
              {marked.has(index) ? <mark className={MARK}>{sentence.text}</mark> : sentence.text}
            </span>
          ))
        )}
      </p>
    </div>
  );
}

interface CitePopupProps {
  paragraphs: Paragraph[];
  quote?: Quote;
  context: string;
  onShow: (id: string) => void;
}

export function CitePopup({ paragraphs, quote, context, onShow }: CitePopupProps) {
  const { t } = useI18n();
  const quoted = quote ? paragraphs.find((paragraph) => paragraph.text.includes(quote.text)) : undefined;
  const marked = quoted ? paragraphs.map(() => new Set<number>()) : matchingSentences(paragraphs.map((paragraph) => paragraph.text), context);
  const first = quoted ? paragraphs.indexOf(quoted) : marked.findIndex((set) => set.size > 0);
  const last = paragraphs[paragraphs.length - 1];
  return (
    <>
      <div className="flex items-baseline gap-2 border-b border-line px-4 py-2.5">
        <span className="case font-medium text-ink">
          {last.reference === paragraphs[0].reference ? last.reference : `${paragraphs[0].reference} – ${last.reference.replace("E. ", "")}`}
        </span>
        <span className="ml-auto text-[12px] text-muted">{first >= 0 ? t("cite.marked") : t("sec.considerations")}</span>
      </div>
      <div
        className="relative max-h-[300px] overflow-auto px-4 py-3"
        ref={(element) => {
          const mark = element?.querySelector("mark");
          if (element && mark) element.scrollTop = mark.offsetTop - 48;
        }}
      >
        {paragraphs.map((paragraph, index) => (
          <CitedParagraph key={paragraph.id} paragraph={paragraph} quote={paragraph === quoted ? quote : undefined} marked={marked[index]} />
        ))}
      </div>
      <div className="flex items-center gap-3 border-t border-line px-4 py-2 text-[12px]">
        {quoted && quote && (
          <QuoteCheck verified={quote.verified} />
        )}
        <button
          type="button"
          className="ml-auto inline-flex items-center gap-1 text-[12.5px] font-medium text-topaz-ink hover:underline"
          onClick={() => onShow(paragraphs[Math.max(0, first)].id)}
        >
          {t("cite.show")}
          <ArrowRight size={14} strokeWidth={1.6} />
        </button>
      </div>
    </>
  );
}
