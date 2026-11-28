// The tab "Zusammenfassung": the notice, the grade and its reasons, the rules of law and the summaries.

import type { DecisionInput, Grade, RulingDetail } from "../../api/types";
import type { Row } from "../../lib/data";
import { useI18n } from "../../lib/i18n";
import { useKeyedState } from "../../lib/keyedState";
import { useToast } from "../shell/toastContext";
import { CaseLawAlert } from "../caselaw/CaseLawAlert";
import { GistBlock } from "./GistBlock";
import { GradeControl } from "./GradeControl";
import { GradeNote } from "./GradeNote";
import { Reasons } from "./Reasons";
import type { Cite } from "./RefLink";
import { RulesOfLaw } from "./RulesOfLaw";
import { Summaries } from "./Summaries";

interface SummaryTabProps extends Cite {
  row: Row;
  detail: RulingDetail;
  decide: (event: DecisionInput) => void;
  editing: boolean;
  setEditing: (editing: boolean) => void;
}

export function SummaryTab({ row, detail, decide, editing, setEditing, onRef, preview }: SummaryTabProps) {
  const { t } = useI18n();
  const toast = useToast();
  const [correcting, setCorrecting] = useKeyedState<Grade | null>(row.case, null);
  const [note, setNote] = useKeyedState(row.case, "");
  const decision = row.decision;

  const onGrade = (grade: Grade) => {
    if (grade === row.grade) {
      // Back to the grade of the system: an undo of the correction, no note needed.
      setCorrecting(null);
      decide({ kind: "grade", grade: null });
      toast(t("log.reset"));
      return;
    }
    setNote("");
    setCorrecting(grade);
  };

  return (
    <>
      <CaseLawAlert row={row} />

      <div className="mt-5 grid grid-cols-[184px_minmax(0,1fr)] gap-[26px] border-b border-line pb-5">
        <GradeControl row={row} pending={correcting} onGrade={onGrade} />
        <Reasons row={row} detail={detail} onRef={onRef} preview={preview}>
          {decision?.note && !correcting && <p className="mt-3 border-l-2 border-topaz pl-3 text-[13px] text-ink">{decision.note}</p>}
          {correcting && (
            <GradeNote
              note={note}
              setNote={setNote}
              onSave={() => {
                decide({ kind: "grade", grade: correcting, note: note.trim() || null });
                setCorrecting(null);
                toast(t("toast.grade"));
              }}
              onCancel={() => setCorrecting(null)}
            />
          )}
        </Reasons>
      </div>

      {detail.gist && <GistBlock gist={detail.gist} onRef={onRef} preview={preview} />}

      {detail.knowledge && <RulesOfLaw detail={detail} language={row.language} onRef={onRef} preview={preview} />}

      <Summaries
        row={row}
        detail={detail}
        decide={decide}
        editing={editing}
        setEditing={setEditing}
        onRef={onRef}
        preview={preview}
      />
    </>
  );
}
