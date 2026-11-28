// Legal text with each cited article of a federal act as a link to Fedlex. With `nowrap`, a citation or a case number
// does not break across lines (the summaries). `marks` are the highlights of the experts (the original ruling).

import { Fragment, type ReactNode } from "react";
import { markPieces, type Span } from "../../lib/annotations";
import { lawPieces, type LawLang } from "../../lib/lawLinks";
import { pieces } from "../../lib/reading";

const NOWRAP_RE = /(\b\d[A-Z]_\d+\/\d{4}\b|\b(?:Art\.|art\.)\s?\d+[a-z]*(?:\s(?:Abs\.|al\.)\s?\d+[a-z]*)?)/g;

interface LawTextProps {
  text: string;
  lang: LawLang;
  nowrap?: boolean;
  marks?: Span[];
}

export function LawText({ text, lang, nowrap = false, marks = [] }: LawTextProps) {
  return markPieces(lawPieces(text, lang), marks).map((piece) => {
    const content: ReactNode = piece.mark ? <mark className="rounded-[2px] bg-topaz-soft text-ink">{piece.text}</mark> : piece.text;
    if (piece.href)
      return (
        <a
          key={piece.at}
          href={piece.href}
          target="_blank"
          rel="noreferrer"
          className={`text-topaz-ink underline decoration-line underline-offset-2 hover:decoration-topaz ${nowrap ? "whitespace-nowrap [hyphens:none]" : ""}`}
        >
          {content}
        </a>
      );
    if (!nowrap) return <Fragment key={piece.at}>{content}</Fragment>;
    return (
      <Fragment key={piece.at}>
        {pieces(piece.text.split(NOWRAP_RE)).map((part) =>
          part.match ? (
            <span key={part.at} className="whitespace-nowrap [hyphens:none]">
              {part.text}
            </span>
          ) : (
            <Fragment key={part.at}>{part.text}</Fragment>
          ),
        )}
      </Fragment>
    );
  });
}
