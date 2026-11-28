// The answer of the assistant: its text with citation marks, then links to the next step in the app.

import { ArrowRight } from "lucide-react";
import { Link } from "react-router";
import type { AnswerCitation, AnswerLink } from "../../api/types";
import { appLink, blocks, blockText, caseOf, type Inline, inlineText, keyed } from "../../lib/answer";
import { Tip } from "../ui/Tip";

function CitationMark({ index, citation }: { index: number; citation: AnswerCitation | undefined }) {
  if (!citation) return <sup className="text-faint">[{index}]</sup>;
  const label = [caseOf(citation.ruling), citation.reference].filter(Boolean).join(", ");
  return (
    <Tip text={label} variant="card">
      <Link
        to={appLink({ ruling: citation.ruling, filter: "" })}
        className="mx-px inline-flex h-4 min-w-4 -translate-y-1 items-center justify-center rounded-full bg-topaz-soft px-1 text-[10px] font-semibold text-topaz-ink hover:bg-topaz hover:text-on-topaz"
      >
        {index}
      </Link>
    </Tip>
  );
}

function Inlines({ parts, citations }: { parts: Inline[]; citations: AnswerCitation[] }) {
  return keyed(parts, (part) => `${part.kind}:${inlineText(part)}`).map(({ key, item: part }) =>
    part.kind === "text" ? (
      <span key={key}>{part.text}</span>
    ) : part.kind === "strong" ? (
      <strong key={key} className="font-semibold text-ink">
        {part.text}
      </strong>
    ) : (
      <CitationMark key={key} index={part.index} citation={citations[part.index - 1]} />
    ),
  );
}

interface AnswerProps {
  text: string;
  citations: AnswerCitation[];
  links: AnswerLink[];
}

export function Answer({ text, citations, links }: AnswerProps) {
  return (
    <div className="space-y-2.5 text-[13.5px] leading-[1.6] text-text">
      {keyed(blocks(text), blockText).map(({ key, item: block }) =>
        block.kind === "paragraph" ? (
          <p key={key}>
            <Inlines parts={block.inlines} citations={citations} />
          </p>
        ) : (
          <ul key={key} className="list-disc space-y-1 pl-5">
            {keyed(block.items, (item) => item.map(inlineText).join("")).map(({ key: itemKey, item }) => (
              <li key={itemKey}>
                <Inlines parts={item} citations={citations} />
              </li>
            ))}
          </ul>
        ),
      )}
      {links.length > 0 && (
        <div className="flex flex-wrap gap-2 pt-1">
          {links.map((link) => (
            <Link
              key={link.label}
              to={appLink(link)}
              className="inline-flex items-center gap-1 rounded-full border border-line px-2.5 py-1 text-[12px] text-ink hover:border-topaz hover:text-topaz-ink"
            >
              {link.label}
              <ArrowRight size={14} strokeWidth={1.6} />
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
