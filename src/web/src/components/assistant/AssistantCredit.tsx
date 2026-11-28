// "Powered by Apertus": the language model that answers, with its logo and a link to its website.

import apertusLogo from "../../assets/apertus.svg";
import { useI18n } from "../../lib/i18n";
import { Tip } from "../ui/Tip";

export function AssistantCredit() {
  const { t } = useI18n();
  return (
    <div className="flex shrink-0 items-center gap-2 px-4 py-2.5">
      <span className="text-[11px] font-medium leading-none text-muted">{t("brand.powered")}</span>
      <Tip text={t("brand.apertusLink")}>
        <a href="https://apertus-ai.org/" target="_blank" rel="noreferrer" className="-mx-1 rounded px-1 py-1 transition-colors duration-[120ms] hover:bg-panel">
          <img src={apertusLogo} alt="Apertus" className="h-[11px] w-auto" />
        </a>
      </Tip>
    </div>
  );
}
