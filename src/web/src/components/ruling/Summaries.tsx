// The German and the French summary side by side; or the job that writes them.

import { FileText } from "lucide-react";
import { useStartJob, useJobs } from "../../api/jobs";
import type { DecisionInput, RulingDetail } from "../../api/types";
import type { Row } from "../../lib/data";
import { errorKey } from "../../lib/errors";
import { useI18n } from "../../lib/i18n";
import { latestJob } from "../../lib/jobs";
import { useToast } from "../shell/toastContext";
import { Button } from "../ui/Button";
import { JobState } from "./JobState";
import type { Cite } from "./RefLink";
import { Summary } from "./Summary";

// A summary stored as one block is shown in blocks. Paragraphs that the author wrote are shown as written.
const STRUCTURED = true;

interface SummariesProps extends Cite {
  row: Row;
  detail: RulingDetail;
  decide: (event: DecisionInput) => void;
  editing: boolean;
  setEditing: (editing: boolean) => void;
}

export function Summaries({ row, detail, decide, editing, setEditing, onRef, preview }: SummariesProps) {
  const { t } = useI18n();
  const toast = useToast();
  const decision = row.decision;
  const { data: jobs } = useJobs(row.id);
  const job = latestJob(jobs);
  const start = useStartJob({ onError: (error) => toast(t(errorKey(error))) });
  const summarise = () => {
    start.mutate({ ruling: row, kind: "summarise" });
    toast(t("toast.queued"));
  };

  if (!detail.summary)
    return (
      <div className="mt-[22px] flex items-center justify-between gap-6 bg-panel px-4 py-3.5">
        {job && job.status !== "done" ? (
          <JobState job={job} onRetry={summarise} />
        ) : (
          <>
            <span className="text-[13.5px] text-text">{t("pane.noSummary")}</span>
            <Button size="sm" data-print="hide" onClick={summarise}>
              <FileText size={15} strokeWidth={1.6} />
              {t("pane.summarise")}
            </Button>
          </>
        )}
      </div>
    );

  const languages = [
    { language: "de", original: detail.summary.text_de, edited: decision?.text_de },
    { language: "fr", original: detail.summary.text_fr, edited: decision?.text_fr },
  ] as const;
  return (
    <div className="mt-[22px]">
      <div className="mt-3 grid grid-cols-2 gap-7" data-print="stack">
        {languages.map(({ language, original, edited }) => (
          <Summary
            key={`${row.case}-${language}`}
            language={language}
            original={original}
            edited={edited ?? undefined}
            onRef={onRef}
            preview={preview}
            structured={STRUCTURED}
            editing={editing}
            setEditing={setEditing}
            onSave={(text) => {
              decide({ kind: "edit", language, text });
              toast(t("toast.saved"));
            }}
          />
        ))}
      </div>
    </div>
  );
}
