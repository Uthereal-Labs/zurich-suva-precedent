// The identity tags under the title of a ruling: its ECLI (a click copies it), its decision date, the BGE mark, its
// topic and the acts it cites most.

import { Copy } from "lucide-react";
import type { RulingDetail } from "../../api/types";
import { actsCited } from "../../lib/citations";
import type { Row } from "../../lib/data";
import { useI18n } from "../../lib/i18n";
import { BgeBadge } from "../caselaw/BgeBadge";
import { useToast } from "../shell/toastContext";
import { Tag } from "../ui/Tag";
import { Tip } from "../ui/Tip";

/** Procedure and constitution: nearly every ruling cites them, so they say nothing about the topic. */
const COMMON = new Set(["BGG", "BV"]);

export function RulingTags({ row, detail }: { row: Row; detail: RulingDetail | null | undefined }) {
  const { t, date } = useI18n();
  const toast = useToast();
  const laws = detail ? actsCited(detail.laws_cited).filter(([law]) => !COMMON.has(law)).slice(0, 3) : [];
  return (
    <div className="mt-2 flex flex-wrap items-center gap-1.5">
      <Tip text={t("tip.ecli")}>
        <button
          type="button"
          className="tag case inline-flex items-center gap-1 hover:text-ink"
          onClick={() => void navigator.clipboard.writeText(row.ecli).then(() => toast(t("toast.ecli")))}
        >
          {row.ecli}
          <Copy size={12} strokeWidth={1.6} />
        </button>
      </Tip>
      <Tag className="num">{date(row.decided)}</Tag>
      {row.bge_planned && <BgeBadge />}
      {row.topic !== "other" && <Tag>{t(`topic.${row.topic}`)}</Tag>}
      {laws.map(([law]) => (
        <Tag key={law}>{law}</Tag>
      ))}
    </div>
  );
}
