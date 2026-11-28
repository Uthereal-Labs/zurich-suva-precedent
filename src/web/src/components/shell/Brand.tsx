// The product lockup: the Suva wordmark, a hairline, the Precedent mark (two chevrons that point up) and the
// product name "Precedent". On the hero the mark is white and light cyan, so it needs no frame.
// One component for the rail and the cover page, so both read the same.

import mark from "../../assets/precedent-mark.svg";
import markLight from "../../assets/precedent-mark-light.svg";

export const PRODUCT = "Precedent";

interface BrandProps {
  tone?: "light" | "dark";
  /** "stack": the mark centred above the words, for the narrow rail. */
  size?: "md" | "lg" | "stack";
}

export function Brand({ tone = "light", size = "md" }: BrandProps) {
  const dark = tone === "dark";
  const word = dark ? "text-on-ink" : "text-orange";
  const name = dark ? "text-on-ink" : "text-ink";
  const rule = dark ? "bg-on-ink/35" : "bg-line";
  const src = dark ? markLight : mark;
  if (size === "stack") {
    return (
      <span className="flex flex-col items-center gap-2.5">
        <img src={src} alt="" aria-hidden className="h-[40px] w-auto" />
        <span className="inline-flex items-center gap-2.5">
          <b className={`text-[24px] font-bold leading-none tracking-[-0.045em] ${word}`}>suva</b>
          <span className={`h-5 w-px ${rule}`} aria-hidden />
          {/* The name is smaller than the wordmark: moved down so both words stand on one baseline. */}
          <span className={`translate-y-[1.5px] text-[20px] font-semibold leading-none tracking-[-0.02em] ${name}`}>{PRODUCT}</span>
        </span>
      </span>
    );
  }
  const large = size === "lg";
  return (
    <span className={`inline-flex items-center ${large ? "gap-3.5" : "gap-2.5"}`}>
      <b className={`font-bold leading-none tracking-[-0.045em] ${large ? "text-[30px]" : "text-[24px]"} ${word}`}>suva</b>
      <span className={`w-px ${large ? "h-7" : "h-5"} ${rule}`} aria-hidden />
      <span className={`inline-flex items-center ${large ? "gap-2.5" : "gap-1.5"}`}>
        <img src={src} alt="" aria-hidden className={large ? "h-[24px] w-auto" : "h-[20px] w-auto"} />
        <span
          className={`font-semibold leading-none tracking-[-0.02em] ${large ? "translate-y-[3px] text-[22px]" : "translate-y-[2px] text-[17px]"} ${name}`}
        >
          {PRODUCT}
        </span>
      </span>
    </span>
  );
}
