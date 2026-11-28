// Legal text with its considerations as links to the original and its article citations as links to Fedlex.

import { Fragment } from "react";
import { REF_RE } from "../../lib/citations";
import type { LawLang } from "../../lib/lawLinks";
import { pieces, sentences } from "../../lib/reading";
import { LawText } from "./LawText";
import { RefLink, type Cite } from "./RefLink";

const OUTCOME_MAX = 200;

interface LegalTextProps extends Cite {
  text: string;
  lang: LawLang;
  /** Summary display blocks; when given, case numbers and article citations do not break. */
  blocks?: string[];
  structured?: boolean;
}

export function LegalText({ text, lang, onRef, preview, blocks, structured }: LegalTextProps) {
  return (
    <>
      {pieces(blocks ?? text.split(/\n+/)).map((paragraph) => (
        <p
          key={paragraph.at}
          className={structured && paragraph.last && paragraph.at > 0 && paragraph.text.length < OUTCOME_MAX ? "font-medium text-ink" : undefined}
        >
          {pieces(paragraph.text.split(REF_RE)).map((piece) => {
            if (piece.match) {
              const context = sentences(paragraph.text).find((sentence) => sentence.includes(piece.text)) ?? paragraph.text;
              const link = <RefLink part={piece.text} context={context} onRef={onRef} preview={preview} />;
              // An opening bracket stays on the same line as the citation that follows it.
              return piece.before.endsWith("(") ? (
                <span key={piece.at} className="whitespace-nowrap">
                  ({link}
                </span>
              ) : (
                <Fragment key={piece.at}>{link}</Fragment>
              );
            }
            const plain = !piece.last && piece.text.endsWith("(") ? piece.text.slice(0, -1) : piece.text;
            return <LawText key={piece.at} text={plain} lang={lang} nowrap={Boolean(blocks)} />;
          })}
        </p>
      ))}
    </>
  );
}
