// Law watch: which version of the watched acts is in force, what changed in the last two years, and what is coming
// (adopted Fedlex versions, business of the Federal Assembly). The API refreshes it from the sources every day. The
// lawyer shows one part (URL "s") and one act (URL "act").

import { useSearchParams } from "react-router";
import { useLawWatch } from "../api/queries";
import { ArticleChange } from "../components/law/ArticleChange";
import { actName } from "../components/law/actName";
import { WatchEntry } from "../components/law/WatchEntry";
import { Chip } from "../components/ui/Chip";
import { Segmented } from "../components/ui/Segmented";
import { SourceLink } from "../components/ui/SourceLink";
import { useData } from "../lib/data";
import { useI18n } from "../lib/i18n";
import { changesByAct, filterUpcoming } from "../lib/lawWatch";

type Section = "all" | "upcoming" | "recent";

export function LawWatch() {
  const { t, n, date, lang } = useI18n();
  const { quarter } = useData();
  const { data: watch } = useLawWatch(quarter.id);
  const [params, setParams] = useSearchParams();

  const rawSection = params.get("s");
  const section: Section = rawSection === "upcoming" || rawSection === "recent" ? rawSection : "all";
  const knownActs = watch.in_force.map((item) => item.act);
  const rawAct = params.get("act");
  const selectedAct = rawAct && knownActs.includes(rawAct) ? rawAct : null;

  const groups = changesByAct(watch.recent_changes, selectedAct ? [selectedAct] : knownActs);
  const filteredArticleCount = groups.reduce((sum, group) => sum + group.articles.length, 0);
  const filteredUpcoming = filterUpcoming(watch.upcoming, selectedAct);
  const pending = <p className="mt-3 text-muted">{t("watch.notChecked")}</p>;

  const setParam = (key: string, value: string | null) =>
    setParams(
      (prev) => {
        const search = new URLSearchParams(prev);
        if (value) search.set(key, value);
        else search.delete(key);
        return search;
      },
      { replace: true },
    );

  return (
    <div className="enter h-full overflow-auto">
      <div className="max-w-[1180px] px-7 py-6">
        <h1 className="h-page">{t("watch.title")}</h1>
        <p className="mt-1.5 max-w-[75ch] text-muted">{t("watch.lead")}</p>

        <section className="mt-8">
          <h2 className="h-sec">{t("watch.inForce")}</h2>
          {watch.in_force.length === 0 ? (
            pending
          ) : (
            <div className="mt-3 grid grid-cols-3 gap-3 lg:grid-cols-6">
              {watch.in_force.map((act) => (
                <div key={act.act} className="rounded-xl border border-line px-4 py-3">
                  <SourceLink href={lang === "fr" ? act.url_fr : act.url_de} className="text-[17px] font-semibold">
                    {actName(act.act, lang)}
                  </SourceLink>
                  <p className="num mt-0.5 text-[12.5px] text-muted">{t("watch.version", { d: date(act.version) })}</p>
                  <p className="num text-[12.5px] text-muted">{t("watch.articles", { n: n(act.articles) })}</p>
                </div>
              ))}
            </div>
          )}
          {watch.checked && <p className="num mt-2 text-[12px] text-faint">{t("watch.inForceSource", { d: date(watch.checked) })}</p>}
        </section>

        <div className="sticky top-0 z-10 -mx-7 mt-8 flex flex-wrap items-center justify-between gap-3 border-y border-line bg-surface/95 px-7 py-3 backdrop-blur-xs">
          <Segmented
            group="watch-section"
            value={section}
            onChange={(next) => setParam("s", next === "all" ? null : next)}
            options={[
              { id: "all", label: t("watch.section.all") },
              { id: "upcoming", label: t("watch.upcoming"), count: watch.checked ? n(filteredUpcoming.length) : undefined },
              { id: "recent", label: t("watch.section.recent"), count: watch.checked ? n(filteredArticleCount) : undefined },
            ]}
          />
          {watch.in_force.length > 0 && (
            <div className="flex flex-wrap items-center gap-1.5">
              <Chip pressed={selectedAct === null} onClick={() => setParam("act", null)}>
                {t("watch.allActs")}
              </Chip>
              {watch.in_force.map((item) => {
                const pressed = selectedAct === item.act;
                return (
                  <Chip key={item.act} pressed={pressed} onClick={() => setParam("act", pressed ? null : item.act)}>
                    {actName(item.act, lang)}
                  </Chip>
                );
              })}
            </div>
          )}
        </div>

        {(section === "all" || section === "upcoming") && (
          <section className="mt-8">
            <h2 className="h-sec">{t("watch.upcoming")}</h2>
            {!watch.checked ? (
              pending
            ) : filteredUpcoming.length === 0 ? (
              <p className="mt-3 text-muted">{t("watch.noUpcoming")}</p>
            ) : (
              <ul className="mt-3 border-t border-line">
                {filteredUpcoming.map((item) => (
                  <WatchEntry key={item.id} item={item} />
                ))}
              </ul>
            )}
          </section>
        )}

        {(section === "all" || section === "recent") && (
          <section className="mt-10">
            <h2 className="h-sec">{t("watch.recent")}</h2>
            {!watch.checked ? (
              pending
            ) : groups.length === 0 ? (
              <p className="mt-3 text-muted">{t("watch.noChanges")}</p>
            ) : (
              groups.map((group) => (
                <div key={group.act} className="mt-5">
                  <h3 className="text-[15px] font-semibold text-ink">{actName(group.act, lang)}</h3>
                  <ul className="mt-1 border-t border-line">
                    {group.articles.map((article) => (
                      <ArticleChange key={article.key} group={article} />
                    ))}
                  </ul>
                </div>
              ))
            )}
          </section>
        )}
      </div>
    </div>
  );
}
