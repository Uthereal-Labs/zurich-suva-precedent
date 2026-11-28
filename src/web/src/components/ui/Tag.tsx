// A small grey label on a row, such as "BGE-Kandidat". The tone "alert" marks a change of case law (Knowledge
// objects); the tone "bad" marks a case-law alert; the tone "check" marks a rejected ruling to open first.

import type { ComponentProps } from "react";

interface TagProps extends ComponentProps<"span"> {
  tone?: "default" | "alert" | "bad" | "check";
}

export function Tag({ tone = "default", className = "", ...props }: TagProps) {
  return <span className={`tag ${tone === "default" ? "" : `tag-${tone}`} ${className}`} {...props} />;
}
