// Rules of AGENTS.md ("Code") that the linter cannot express. Each test reads the source files as text.

import { describe, expect, it } from "vitest";

const sources = import.meta.glob<string>(["./**/*.{ts,tsx}", "!./**/*.test.ts", "!./api/schema.ts"], {
  query: "?raw",
  import: "default",
  eager: true,
});

// Tailwind's own palette ("bg-white", "text-gray-500"): the app uses only the semantic tokens of app.css.
const PALETTE_CLASS =
  /\b(?:text|bg|border|fill|stroke|ring|outline|from|via|to|divide|decoration|accent|caret|shadow)-(?:(?:slate|gray|zinc|neutral|stone|red|orange|amber|yellow|lime|green|emerald|teal|cyan|sky|blue|indigo|violet|purple|fuchsia|pink|rose)-\d{2,3}|black|white)\b/;

// The spec of the API (make openapi): the field names of each schema.
const spec = Object.values(import.meta.glob<{ components: { schemas: Record<string, { properties?: object }> } }>("../openapi.json", { eager: true, import: "default" }))[0];
const SCHEMA_FIELDS = Object.values(spec.components.schemas).map((schema) => new Set(Object.keys(schema.properties ?? {})));
const SHAPE = /(?:interface\s+\w+(?:\s+extends[^{]+)?|type\s+\w+\s*=)\s*\{([^{}]*)\}/g;
const FIELD = /^\s*(?:readonly\s+)?(\w+)\??\s*:/gm;

/** Hand-written shapes that copy an API schema: two or more fields, one in snake_case, all of them in one schema. */
function copiedShapes(text: string): string[] {
  return [...text.matchAll(SHAPE)]
    .map((match) => [...match[1].matchAll(FIELD)].map((field) => field[1]))
    .filter((fields) => fields.length >= 2 && fields.some((name) => name.includes("_")))
    .filter((fields) => SCHEMA_FIELDS.some((schema) => fields.every((name) => schema.has(name))))
    .map((fields) => fields.join(", "));
}

describe("AGENTS.md code rules", () => {
  it("takes API types from src/api, never copies them", () => {
    const offenders = Object.entries(sources)
      .filter(([path]) => !path.startsWith("./api/"))
      .flatMap(([path, text]) => copiedShapes(text).map((fields) => `${path}: ${fields}`));
    expect(offenders).toEqual([]);
  });

  it("uses the theme tokens, not Tailwind's palette", () => {
    const offenders = Object.entries(sources)
      .filter(([, text]) => PALETTE_CLASS.test(text))
      .map(([path]) => path);
    expect(offenders).toEqual([]);
  });

  it("uses the colour tokens of app.css, not raw colours", () => {
    const offenders = Object.entries(sources)
      .filter(([, text]) => /#[0-9a-fA-F]{3}(?:[0-9a-fA-F]{3})?\b/.test(text))
      .map(([path]) => path);
    expect(offenders).toEqual([]);
  });
});
