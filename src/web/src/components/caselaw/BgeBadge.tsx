// The mark of a ruling that the court plans to publish in its official collection (BGE, in French ATF).

import { Landmark } from "lucide-react";
import { useI18n } from "../../lib/i18n";
import { Tag } from "../ui/Tag";
import { Tip } from "../ui/Tip";

export function BgeBadge() {
  const { t } = useI18n();
  return (
    <Tip text={t("tip.bge")}>
      <Tag className="inline-flex items-center gap-1">
        <Landmark size={14} strokeWidth={1.6} />
        {t("tag.bge")}
      </Tag>
    </Tip>
  );
}
