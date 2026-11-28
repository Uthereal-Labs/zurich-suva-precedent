import { describe, expect, it } from "vitest";
import { articleUrl, lawPieces, type LawLang } from "./lawLinks";

const links = (text: string, lang: LawLang = "de") =>
  lawPieces(text, lang)
    .filter((piece) => piece.href)
    .map((piece) => [piece.text, piece.href?.split("/cc/")[1]]);

describe("lawPieces", () => {
  it("links each article of a citation and keeps the text whole", () => {
    const text = "gemäss Art. 6 Abs. 1 UVG in Verbindung mit Art. 4 ATSG sowie Art. 95 und 96 BGG erhoben";
    expect(lawPieces(text, "de").map((piece) => piece.text).join("")).toBe(text);
    expect(links(text)).toEqual([
      ["Art. 6 Abs. 1 UVG", "1982/1676_1676_1676/de#art_6"],
      ["Art. 4 ATSG", "2002/510/de#art_4"],
      ["Art. 95", "2006/218/de#art_95"],
      ["96 BGG", "2006/218/de#art_96"],
    ]);
  });

  it("reads French and Italian citations and links in the language of the text", () => {
    expect(links("l'art. 32 al. 1 let. a OLAA et les art. 95 et 96 LTF", "fr")).toEqual([
      ["art. 32 al. 1 let. a OLAA", "1983/38_38_38/fr#art_32"],
      ["art. 95", "2006/218/fr#art_95"],
      ["96 LTF", "2006/218/fr#art_96"],
    ]);
    expect(links("art. 18 cpv. 1 LAINF; art. 8 e 16 LPGA", "it")).toEqual([
      ["art. 18 cpv. 1 LAINF", "1982/1676_1676_1676/it#art_18"],
      ["art. 8", "2002/510/it#art_8"],
      ["16 LPGA", "2002/510/it#art_16"],
    ]);
  });

  it("links an article with a letter or a Latin number to its anchor", () => {
    expect(links("Art. 26bis Abs. 1 IVV und Art. 7a ATSG")).toEqual([
      ["Art. 26bis Abs. 1 IVV", "1961/29_29_29/de#art_26_bis"],
      ["Art. 7a ATSG", "2002/510/de#art_7_a"],
    ]);
  });

  it("does not link an unknown act, a former article or an article without an act", () => {
    expect(links("Art. 1 SVG, aArt. 26bis Abs. 1 IVV und Art. 106 Abs. 1")).toEqual([]);
  });
});

describe("articleUrl", () => {
  it("knows the act under each of its abbreviations", () => {
    expect(articleUrl("Cst.", "29", "fr")).toBe("https://www.fedlex.admin.ch/eli/cc/1999/404/fr#art_29");
    expect(articleUrl("XYZ", "1", "de")).toBeUndefined();
  });
});
