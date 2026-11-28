import { describe, expect, it } from "vitest";
import type { LawChange, UpcomingItem } from "../api/types";
import { changesByAct, filterUpcoming } from "./lawWatch";

function change(fields: Partial<LawChange>): LawChange {
  return {
    act: "UVG",
    article: "6",
    paragraph: "1",
    kind: "changed",
    in_force: "2026-01-01",
    de_before: "alt",
    de_after: "neu",
    fr_before: "ancien",
    fr_after: "nouveau",
    url_de: "https://www.fedlex.admin.ch/de",
    url_fr: "https://www.fedlex.admin.ch/fr",
    ...fields,
  };
}

function upcoming(fields: Partial<UpcomingItem>): UpcomingItem {
  return {
    id: "item-1",
    kind: "motion",
    number: "25.1000",
    acts: ["UVG"],
    articles: [],
    date: "2026-03-01",
    status_de: "Eingereicht",
    status_fr: "Déposé",
    title_de: "Titel",
    title_fr: "Titre",
    url_de: "https://www.parlament.ch/de",
    url_fr: "https://www.parlament.ch/fr",
    ...fields,
  };
}

describe("changesByAct", () => {
  it("groups the paragraphs by act, version and article, the newest version first", () => {
    const changes = [
      change({ in_force: "2025-01-01" }),
      change({ paragraph: "2" }),
      change({ act: "IVG", article: "3" }),
      change({ article: "6a", kind: "added" }),
    ];
    const groups = changesByAct(changes, ["UVG", "UVV", "IVG"]);
    expect(groups.map((g) => g.act)).toEqual(["UVG", "IVG"]);
    expect(groups[0].articles.map((a) => [a.inForce, a.article, a.paragraphs.map((p) => p.paragraph)])).toEqual([
      ["2026-01-01", "6", ["2"]],
      ["2026-01-01", "6a", ["1"]],
      ["2025-01-01", "6", ["1"]],
    ]);
  });
});

describe("filterUpcoming", () => {
  it("returns all items when act is null and filters by act otherwise", () => {
    const items = [
      upcoming({ id: "a", acts: ["UVG"] }),
      upcoming({ id: "b", acts: ["IVG", "ATSG"] }),
      upcoming({ id: "c", acts: ["UVG", "UVV"] }),
    ];
    expect(filterUpcoming(items, null).map((i) => i.id)).toEqual(["a", "b", "c"]);
    expect(filterUpcoming(items, "UVG").map((i) => i.id)).toEqual(["a", "c"]);
    expect(filterUpcoming(items, "IVV")).toEqual([]);
  });
});
