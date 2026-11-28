// The state of a job of the pipeline on the open ruling: queued, running or failed, with a retry after a failure.

import { Loader2 } from "lucide-react";
import type { Job } from "../../api/types";
import { useI18n } from "../../lib/i18n";
import { Button } from "../ui/Button";

export function JobState({ job, onRetry }: { job: Job; onRetry: () => void }) {
  const { t } = useI18n();
  if (job.status === "done") return null;
  return (
    <span className="flex items-center gap-2 text-[13px] text-muted" aria-live="polite">
      {job.status === "failed" ? (
        <>
          <span className="text-bad">{t(`job.${job.kind}.failed`)}</span>
          <Button size="sm" data-print="hide" onClick={onRetry}>
            {t("job.retry")}
          </Button>
        </>
      ) : (
        <>
          <Loader2 size={15} strokeWidth={1.6} className="animate-spin text-topaz motion-reduce:animate-none" />
          {t(`job.${job.kind}.${job.status}`)}
        </>
      )}
    </span>
  );
}
