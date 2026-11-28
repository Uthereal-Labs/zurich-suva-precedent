// The recent changes and upcoming items of the law watch, grouped and filtered for the page.

import type { LawChange, UpcomingItem } from "../api/types";

export interface ArticleChanges {
  key: string;
  inForce: string;
  article: string;
  paragraphs: LawChange[];
}

/** The changes of each act in the order of `acts`, each act with its changed articles, the newest version first.
 * An act without changes is left out. */
export function changesByAct(changes: LawChange[], acts: string[]): { act: string; articles: ArticleChanges[] }[] {
  const groups = new Map<string, ArticleChanges>();
  for (const change of changes.toSorted((a, b) => b.in_force.localeCompare(a.in_force))) {
    const key = `${change.act}|${change.in_force}|${change.article}`;
    const group = groups.get(key) ?? { key, inForce: change.in_force, article: change.article, paragraphs: [] };
    group.paragraphs.push(change);
    groups.set(key, group);
  }
  return acts
    .map((act) => ({ act, articles: [...groups.values()].filter((group) => group.key.startsWith(`${act}|`)) }))
    .filter((group) => group.articles.length > 0);
}

/** The upcoming items that name `act`, or all of them when `act` is null. */
export function filterUpcoming(items: UpcomingItem[], act: string | null): UpcomingItem[] {
  return act ? items.filter((item) => item.acts.includes(act)) : items;
}
