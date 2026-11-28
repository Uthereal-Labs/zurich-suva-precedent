// The 11 px square of a grade: orange for 4, an orange edge for 3 (both accepted), the hatch for 2 (worth a look),
// grey for 1.

import type { ComponentProps } from "react";

interface StatusSquareProps extends ComponentProps<"span"> {
  grade: 1 | 2 | 3 | 4;
  /** Where the edge of the hatch is drawn: inside the 11 px or around them. */
  edge?: "inside" | "outside";
  /** "hero": on the hero band or on an ink fill the edge of the hatch is white and the grey is a light white. */
  tone?: "light" | "hero";
}

export function StatusSquare({ grade, edge = "inside", tone = "light", className = "", ...props }: StatusSquareProps) {
  const hero = tone === "hero";
  const inside = edge === "inside" ? "-outline-offset-1" : "";
  const look =
    grade === 4
      ? "bg-orange"
      : grade === 3
        ? `outline outline-2 outline-orange -outline-offset-2`
        : grade === 2
          ? `hatch outline outline-1 ${hero ? "outline-on-ink" : "outline-topaz"} ${inside}`
          : hero
            ? "bg-on-ink/45"
            : "bg-vol";
  return <span aria-hidden className={`inline-block size-[11px] shrink-0 ${look} ${className}`} {...props} />;
}
