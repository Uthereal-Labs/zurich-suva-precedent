// One question and its turn: the question, the live steps of the assistant, then the answer (or the error).

import type { Turn } from "../../api/types";
import { useTurnStream } from "../../api/assistant";
import { useI18n } from "../../lib/i18n";
import { AgentTrace } from "./AgentTrace";
import { Answer } from "./Answer";

export function TurnView({ started }: { started: Turn }) {
  const { t } = useI18n();
  const { turn, steps, lost } = useTurnStream(started);
  const running = turn.status === "running" && !lost;
  return (
    <article className="space-y-2.5">
      <p className="ml-auto w-fit max-w-[85%] rounded-2xl rounded-br-md bg-topaz-ink whitespace-pre-wrap px-3.5 py-2 text-[13.5px] leading-snug text-on-ink">{turn.question}</p>
      <AgentTrace steps={steps} running={running} startedAt={turn.created_at} finishedAt={turn.finished_at} />
      {turn.answer && <Answer text={turn.answer.answer} citations={turn.answer.citations} links={turn.answer.links} />}
      {(turn.status === "failed" || lost) && <p className="text-[13px] text-bad">{t("assistant.failed")}</p>}
    </article>
  );
}
