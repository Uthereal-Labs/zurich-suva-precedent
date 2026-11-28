// A small mark beside the column "Grade": on hover or focus it explains the four grades, with the square of
// each grade, its name and what it means. "Relevant" and "Probably relevant" go on the list; the others do not.

import { Info } from "lucide-react";
import { GRADES } from "../../lib/grade";
import { useI18n } from "../../lib/i18n";
import { StatusSquare } from "../ui/StatusSquare";
import { Tip } from "../ui/Tip";

export function GradeScale() {
  const { t } = useI18n();
  return (
    <Tip
      variant="card"
      side="bottom"
      text={
        <>
          <div className="mb-2 font-semibold text-ink">{t("grade.scale")}</div>
          <ul className="flex flex-col gap-2">
            {GRADES.map((grade) => (
              <li key={grade} className="grid grid-cols-[16px_minmax(0,1fr)] gap-x-2">
                <StatusSquare grade={grade} className="mt-[3px]" />
                <span>
                  <span className="font-medium text-ink">{t(`grade.${grade}`)}</span>
                  <span className="block text-muted">{t(`tip.grade${grade}`)}</span>
                </span>
              </li>
            ))}
          </ul>
          <div className="mt-2.5 border-t border-line pt-2 text-muted">{t("grade.scaleNote")}</div>
        </>
      }
    >
      <button
        type="button"
        aria-label={t("grade.scale")}
        className="-ml-1 grid size-5 place-items-center rounded-full text-faint transition-colors duration-[120ms] hover:bg-surface hover:text-topaz-ink"
      >
        <Info size={13} strokeWidth={1.8} />
      </button>
    </Tip>
  );
}
