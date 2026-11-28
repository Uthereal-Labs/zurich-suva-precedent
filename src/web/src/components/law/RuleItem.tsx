// One rule of law of the quarter: its text, its novelty and concepts, the ruling and consideration that state it,
// and a button that copies it with its citation.

import { Copy } from "lucide-react";
import { Link } from "react-router";
import type { LegalRule } from "../../api/types";
import { useI18n, type TextKey } from "../../lib/i18n";
import { useToast } from "../shell/toastContext";
import { LinkButton } from "../ui/LinkButton";
import { Tag } from "../ui/Tag";

export function RuleItem({ rule, language }: { rule: LegalRule; language: string }) {
  const { t, date } = useI18n();
  const toast = useToast();
  const reference = rule.quotes.at(0)?.reference ?? "";
  const citation = t("claims.citation", { c: rule.case, d: date(rule.decided), r: reference });
  return (
    <li className="grid grid-cols-[minmax(0,1fr)_240px] gap-8 border-b border-line py-4">
      <div className="min-w-0">
        <p lang={language} className="text-[14px] leading-[1.55] text-ink">
          {rule.text}
        </p>
        <div className="mt-2 flex flex-wrap items-center gap-1.5">
          {rule.status && rule.status !== "restated" && <Tag tone="alert">{t(`novelty.${rule.status}`)}</Tag>}
          {rule.concepts.slice(0, 4).map((concept) => (
            <Tag key={concept} lang={language}>
              {concept}
            </Tag>
          ))}
        </div>
      </div>
      <div className="flex flex-col items-start gap-1.5 text-[13px]">
        <Link to={`/?u=${encodeURIComponent(rule.case)}&f=all`} className="case text-topaz-ink hover:underline">
          {rule.case}
          {reference && ` · ${reference}`}
        </Link>
        <span className="text-muted">{t(`reach.${rule.transferability || "none"}` as TextKey)}</span>
        <LinkButton
          className="mt-1 inline-flex items-center gap-1"
          onClick={() => void navigator.clipboard.writeText(`${rule.text} (${citation})`).then(() => toast(t("claims.copied")))}
        >
          <Copy size={14} strokeWidth={1.6} />
          {t("claims.copy")}
        </LinkButton>
      </div>
    </li>
  );
}
