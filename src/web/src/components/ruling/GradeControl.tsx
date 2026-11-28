// The grade of the open ruling: four buttons, the pressed one is the grade in force. A press on another grade asks
// for an optional note; a press on the grade of the system takes the lawyer's grade back.

import type { Grade } from "../../api/types";
import type { Row } from "../../lib/data";
import { accepted, GRADES } from "../../lib/grade";
import { useI18n } from "../../lib/i18n";
import { StatusSquare } from "../ui/StatusSquare";

interface GradeControlProps {
  row: Row;
  /** The grade that waits for its note, if any. */
  pending: Grade | null;
  onGrade: (grade: Grade) => void;
}

export function GradeControl({ row, pending, onGrade }: GradeControlProps) {
  const { t } = useI18n();
  const shown = pending ?? row.effective;
  return (
    <div>
      <fieldset className="flex flex-col gap-0.5">
        <legend className="h-sec mb-2">{t("pane.relevance")}</legend>
        {GRADES.map((grade) => {
          const on = shown === grade;
          return (
            <button
              key={grade}
              type="button"
              aria-pressed={on}
              onClick={() => {
                if (!on) onGrade(grade);
              }}
              className={`flex items-center gap-2 rounded-lg px-2.5 py-1.5 text-left text-[13px] transition-colors duration-[120ms] active:scale-[0.97] ${
                on ? "bg-topaz-soft font-semibold text-ink" : "text-muted hover:bg-panel hover:text-ink"
              }`}
            >
              <StatusSquare grade={grade} />
              <span className="truncate">{t(`grade.${grade}`)}</span>
            </button>
          );
        })}
      </fieldset>
      <p className="mt-2 text-[12.5px] text-muted">
        {t(accepted(row.effective) ? "pane.accepted" : "pane.rejected")}
        {row.decision?.grade ? ` · ${t("pane.systemGrade", { g: t(`grade.${row.grade}`) })}` : ""}
      </p>
    </div>
  );
}
