// One article that a version of an act changed: the article and its date in force, then each changed paragraph
// as a word diff, in the language of the interface (German for English). The article links to Fedlex.

import type { ArticleChanges } from "../../lib/lawWatch";
import { useI18n } from "../../lib/i18n";
import { diffPieces } from "../../lib/reading";
import { SourceLink } from "../ui/SourceLink";
import { Tag } from "../ui/Tag";
import { WordDiff } from "../ui/WordDiff";

export function ArticleChange({ group }: { group: ArticleChanges }) {
  const { t, date, lang } = useI18n();
  const language = lang === "fr" ? "fr" : "de";
  const [first] = group.paragraphs;
  return (
    <li className="grid grid-cols-[180px_minmax(0,1fr)] gap-6 border-b border-line py-3.5">
      <div className="text-[13px]">
        <SourceLink href={language === "fr" ? first.url_fr : first.url_de} className="font-semibold">
          {t("watch.article", { a: group.article })}
        </SourceLink>
        <p className="num text-muted">{t("watch.inForceSince", { d: date(group.inForce) })}</p>
      </div>
      <ul className="flex min-w-0 flex-col gap-2.5">
        {group.paragraphs.map((change) => {
          const before = language === "fr" ? change.fr_before : change.de_before;
          const after = language === "fr" ? change.fr_after : change.de_after;
          return (
            <li key={`${change.paragraph}|${change.kind}`} lang={language} className="max-w-[80ch] text-[13.5px] leading-[1.55] text-text">
              <span className="mr-2 inline-flex items-center gap-1.5">
                {change.paragraph && <b className="font-semibold text-ink">{t("watch.paragraph", { p: change.paragraph })}</b>}
                <Tag>{t(`watch.change.${change.kind}`)}</Tag>
              </span>
              {change.kind === "changed" ? <WordDiff pieces={diffPieces(before, after)} /> : change.kind === "added" ? after : <del className="text-faint">{before}</del>}
            </li>
          );
        })}
      </ul>
    </li>
  );
}
