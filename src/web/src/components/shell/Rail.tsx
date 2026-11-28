// The left rail under the hero band: the pages with their counts, the guide to deploy on Azure, and the credit of
// Apertus.

import { Cloud, Gavel, Landmark, Rows3, Scale, SlidersHorizontal, TrendingUp } from "lucide-react";
import { NavLink } from "react-router";
import apertusLogo from "../../assets/apertus.svg";
import { useData } from "../../lib/data";
import { useI18n, type TextKey } from "../../lib/i18n";
import { Tip } from "../ui/Tip";

const NAV: { to: string; key: TextKey; icon: typeof Rows3 }[] = [
  { to: "/", key: "nav.briefing", icon: Rows3 },
  { to: "/regeln", key: "nav.rules", icon: SlidersHorizontal },
  { to: "/praxis", key: "nav.precedents", icon: Scale },
  { to: "/rechtssaetze", key: "nav.claims", icon: Gavel },
  { to: "/gesetzgebung", key: "nav.watch", icon: Landmark },
  { to: "/trends", key: "nav.trends", icon: TrendingUp },
];

export function Rail() {
  const { t } = useI18n();
  const { rows } = useData();
  const corrections = rows.filter((row) => row.decision?.grade || row.decision?.text_de || row.decision?.text_fr).length;

  return (
    <aside data-print="hide" className="col-start-1 row-start-2 flex min-h-0 flex-col border-r border-line bg-surface px-3 pt-3">
      <nav data-tour="nav" className="flex flex-col gap-0.5">
        {NAV.map(({ to, key, icon: Icon }) => (
          <NavLink
            key={to}
            to={to}
            end={to === "/"}
            className={({ isActive }) =>
              `flex h-[38px] items-center gap-2.5 whitespace-nowrap rounded-lg px-2.5 font-medium transition-colors ${
                isActive ? "bg-panel text-ink" : "text-muted hover:text-ink"
              }`
            }
          >
            <Icon size={18} strokeWidth={1.6} />
            {t(key)}
            {to === "/regeln" && corrections > 0 && <em className="num ml-auto text-xs font-semibold not-italic text-orange-ink">{corrections}</em>}
          </NavLink>
        ))}
      </nav>
      <Tip text={t("brand.azureLink")}>
        <a
          href="https://github.com/Uthereal-Labs/zurich-suva-precedent/blob/main/infra/azure/README.md"
          target="_blank"
          rel="noreferrer"
          className="mb-2 mt-auto flex h-[38px] items-center gap-2 whitespace-nowrap rounded-lg px-2.5 text-[13px] font-medium text-muted transition-colors hover:text-ink"
        >
          <Cloud size={16} strokeWidth={1.6} className="flex-none" />
          {t("brand.azure")}
        </a>
      </Tip>
      {/* The footer has the height of the footers of the Briefing (61 px), so the bottom line runs across. */}
      <div className="-mx-3 grid h-[61px] flex-none grid-cols-[auto_minmax(0,1fr)] content-center items-center gap-x-2.5 gap-y-1.5 border-t border-line px-[18px]">
        <span className="text-[11px] font-medium leading-none text-muted">{t("brand.model")}</span>
        <Tip text={t("brand.apertusLink")}>
          <a href="https://apertus-ai.org/" target="_blank" rel="noreferrer" className="-mx-1 justify-self-start rounded px-1 py-1 transition-colors duration-[120ms] hover:bg-panel">
            <img src={apertusLogo} alt="Apertus" className="h-[11px] w-auto" />
          </a>
        </Tip>
      </div>
    </aside>
  );
}
