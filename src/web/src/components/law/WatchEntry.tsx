// One upcoming change of the law: an adopted version on Fedlex or a business of the Federal Assembly, with its
// status, its date, the watched acts it names and a link to the source.

import { CalendarClock, FileText, Landmark, ScrollText } from "lucide-react";
import type { UpcomingItem } from "../../api/types";
import { useI18n } from "../../lib/i18n";
import { SourceLink } from "../ui/SourceLink";
import { Tag } from "../ui/Tag";
import { actName } from "./actName";

const KIND_ICONS = {
  fedlex: ScrollText,
  bill: Landmark,
  initiative: Landmark,
  motion: Landmark,
  postulate: FileText,
  interpellation: FileText,
} as const;

export function WatchEntry({ item }: { item: UpcomingItem }) {
  const { t, date, lang } = useI18n();
  const Icon = KIND_ICONS[item.kind];
  const french = lang === "fr";
  const fedlex = item.kind === "fedlex";
  const status = fedlex ? t("watch.adopted") : french ? item.status_fr : item.status_de;
  return (
    <li className="border-b border-line py-4">
      <div className="flex flex-wrap items-center gap-2 text-[13px] text-muted">
        <span className="inline-flex items-center gap-1.5 font-medium text-ink">
          <Icon size={15} strokeWidth={1.6} />
          {t(`watch.kind.${item.kind}`)}
        </span>
        {item.number && <span className="case">{item.number}</span>}
        <span aria-hidden>·</span>
        <span>{status}</span>
        <span className="num inline-flex items-center gap-1">
          <CalendarClock size={13} strokeWidth={1.6} />
          {t(fedlex ? "watch.inForceFrom" : "watch.submitted", { d: date(item.date) })}
        </span>
      </div>
      <h3 className="mt-1.5 max-w-[90ch] text-[15px] font-semibold leading-snug text-ink">{french ? item.title_fr : item.title_de}</h3>
      {item.articles.length > 0 && (
        <p className="mt-1 text-[13px] text-text">{t("watch.changedArticles", { a: item.articles.join(", ") })}</p>
      )}
      <div className="mt-2 flex flex-wrap items-center gap-1.5">
        {item.acts.map((act) => (
          <Tag key={act}>{actName(act, lang)}</Tag>
        ))}
        <SourceLink href={french ? item.url_fr : item.url_de} className="ml-2 text-[13px] font-medium">
          {t(fedlex ? "watch.openFedlex" : "watch.openParliament")}
        </SourceLink>
      </div>
    </li>
  );
}
