// The article citations of federal acts in a legal text (DE, FR, IT), as links to the article on Fedlex. A citation
// of an act that is not in the list stays text: a wrong link is worse than no link.

export type LawLang = "de" | "fr" | "it";

/** A piece of the text at its position; `href` when it cites an article. */
export type LawPiece = { text: string; at: number; href?: string };

/** The ELI path on Fedlex of each act, under its abbreviations in German, French and Italian. */
const ELI: Record<string, string[]> = {
  "1982/1676_1676_1676": ["UVG", "LAA", "LAINF"],
  "1983/38_38_38": ["UVV", "OLAA", "OAINF"],
  "2002/510": ["ATSG", "LPGA"],
  "2002/569": ["ATSV", "OPGA"],
  "1959/827_857_845": ["IVG", "LAI"],
  "1961/29_29_29": ["IVV", "RAI", "OAI"],
  "2006/218": ["BGG", "LTF"],
  "1999/404": ["BV", "Cst.", "Cost."],
  "1983/1968_1968_1968": ["VUV", "OPA", "OPI"],
  "1993/3043_3043_3043": ["MVG", "LAM"],
  "1982/2184_2184_2184": ["AVIG", "LACI", "LADI"],
  "1983/1205_1205_1205": ["AVIV", "OACI", "OADI"],
  "1995/1328_1328_1328": ["KVG", "LAMal"],
  "1995/3867_3867_3867": ["KVV", "OAMal"],
  "1995/4964_4964_4964": ["KLV", "OPAS", "OPre"],
  "63/837_843_843": ["AHVG", "LAVS"],
  "63/1185_1183_1185": ["AHVV", "RAVS", "OAVS"],
  "1983/797_797_797": ["BVG", "LPP"],
  "2007/804": ["ELG", "LPC"],
  "1969/737_757_755": ["VwVG", "PA"],
  "24/233_245_233": ["ZGB", "CC"],
  "27/317_321_377": ["OR", "CO"],
  "24/719_735_717": ["VVG", "LCA"],
  "54/757_781_799": ["StGB", "CP"],
  "2010/267": ["StPO", "CPP"],
  "2010/262": ["ZPO", "CPC"],
  "11/529_488_529": ["SchKG", "LP", "LEF"],
};
const ACT_ELI = new Map(Object.entries(ELI).flatMap(([eli, names]) => names.map((name) => [name, eli] as const)));
const escape = (value: string) => value.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
const ACTS = [...ACT_ELI.keys()].toSorted((a, b) => b.length - a.length).map(escape).join("|");

// "6", "6a", "6 bis"; a paragraph, letter or sentence ("Abs. 1 lit. a", "al. 2 let. b", "cpv. 1"); a range ("ff.").
const LATIN = "(?:bis|ter|quater|quinquies|sexies|septies|octies|novies|decies)";
const NUMBER = `\\d+(?:\\s?${LATIN}|[a-z](?![a-zà-ÿ]))?`;
const CLAUSE_WORD = "(?:Abs\\.|al\\.|cpv\\.|Ziff\\.|ch\\.|n\\.|lit\\.|Bst\\.|let\\.|lett\\.|Satz|phr\\.|per\\.)";
const CLAUSE_VALUE = `(?:\\d+(?:\\s?${LATIN}|[a-z])?|[a-z](?![a-zà-ÿ]))`;
const CLAUSE_LIST = `${CLAUSE_VALUE}(?:(?:\\s*[–-]\\s*|\\s*,\\s*|\\s+(?:und|et|e|bis|à)\\s+)(?!${NUMBER}\\s+${CLAUSE_WORD})${CLAUSE_VALUE})*`;
const ITEM = `${NUMBER}(?:\\s*(?:(?:[–-]|bis|à)\\s*${NUMBER}|ff\\.|ss\\.?|segg\\.))?(?:\\s+${CLAUSE_WORD}\\s*${CLAUSE_LIST})*`;
const ART = "[Aa]rtt?\\.\\s*";
const SEPARATOR = "(?:\\s*,\\s*|\\s+(?:und|et|e|sowie)\\s+)";
const CITATION_RE = new RegExp(`(?<![A-Za-zÀ-ÿ])(${ART}${ITEM}(?:${SEPARATOR}(?:${ART})?${ITEM})*)\\s+(${ACTS})(?![A-Za-zÀ-ÿ0-9])`, "g");
const FIRST_RE = new RegExp(`${ART}${ITEM}`, "y");
const NEXT_RE = new RegExp(`(${SEPARATOR})((?:${ART})?${ITEM})`, "y");
const NUMBER_RE = new RegExp(`^(?:${ART})?(${NUMBER})`);
const ARTICLE_RE = /^(\d+)\s?([a-z]+)?$/;

function nextItem(body: string, at: number): RegExpExecArray | null {
  NEXT_RE.lastIndex = at;
  return NEXT_RE.exec(body);
}

const GERMAN = new Map(Object.values(ELI).flatMap((names) => names.map((name) => [name.toLowerCase(), names[0]] as const)));

/** The German abbreviation of an act under any of its abbreviations ("LAI" → "IVG"); the app keys acts by it. */
export function germanAct(name: string): string | undefined {
  return GERMAN.get(name.toLowerCase());
}

/** The Fedlex URL of an article ("6a" → #art_6_a), in the language of the text. */
export function articleUrl(act: string, article: string, lang: LawLang): string | undefined {
  const eli = ACT_ELI.get(act);
  const match = ARTICLE_RE.exec(article);
  if (!eli || !match) return undefined;
  return `https://www.fedlex.admin.ch/eli/cc/${eli}/${lang}#art_${match[1]}${match[2] ? `_${match[2]}` : ""}`;
}

/** The text in pieces: each cited article of a known act is a link; the separators and other text are not. */
export function lawPieces(text: string, lang: LawLang): LawPiece[] {
  const pieces: LawPiece[] = [];
  let at = 0;
  let written = 0;
  const push = (piece: string, href?: string) => {
    pieces.push({ text: piece, at: written, href });
    written += piece.length;
  };
  for (const match of text.matchAll(CITATION_RE)) {
    const [whole, body, act] = match;
    if (match.index > at) push(text.slice(at, match.index));
    // Split the citation into its articles: "Art. 6 Abs. 1 und 10 UVG" → "Art. 6 Abs. 1", " und ", "10 UVG".
    const items: [string, string][] = [];
    FIRST_RE.lastIndex = 0;
    const first = FIRST_RE.exec(body);
    let end = first ? first[0].length : 0;
    if (first) items.push(["", first[0]]);
    for (let next = first ? nextItem(body, end) : null; next; next = nextItem(body, end)) {
      items.push([next[1], next[2]]);
      end += next[0].length;
    }
    items.forEach(([separator, cited], index) => {
      if (separator) push(separator);
      const last = index === items.length - 1;
      // The rest of the citation and the act belong to the link of the last article.
      const label = last ? cited + body.slice(end) + whole.slice(body.length) : cited;
      const number = NUMBER_RE.exec(cited)?.[1].replace(/\s/g, "");
      push(label, number ? articleUrl(act, number, lang) : undefined);
    });
    at = match.index + whole.length;
  }
  if (at < text.length) push(text.slice(at));
  return pieces;
}
