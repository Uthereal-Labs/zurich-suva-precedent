// The cover page: a full-screen hero on the Suva surface of the top strip. A soft light ripples across its glass
// tiles. "Enter" raises the bottom edge of the cover to the line under the band, then the cover fades into the band
// and the timeline builds in one wave. It shows once per session; the brand in the rail opens it again.
// Every figure on it comes from the API.

import { ArrowRight } from "lucide-react";
import { motion, useAnimate, useReducedMotion } from "motion/react";
import { useState } from "react";
import { useNavigate } from "react-router";
import apertusLogo from "../../assets/apertus.svg";
import { useData } from "../../lib/data";
import { useI18n } from "../../lib/i18n";
import { EASE } from "../ui/Motion";
import { Brand } from "./Brand";
import { markCoverSeen } from "./coverSeen";
import { LanguageSwitch } from "./LanguageSwitch";
import { LiveClock } from "./LiveClock";

const PULL = 1.05;
/** Ease in and out: the cover starts slowly, pulls up, then settles on the band. */
const PULL_EASE = [0.7, 0, 0.2, 1] as const;
const FADE = 0.4;

/** `onLanded` builds the timeline under the cover as it fades; `onEntered` removes the cover. */
export function Cover({ onLanded, onEntered }: { onLanded: () => void; onEntered: () => void }) {
  const { t, n } = useI18n();
  const { rows, counts } = useData();
  const navigate = useNavigate();
  const reduce = useReducedMotion();
  const [leaving, setLeaving] = useState(false);
  const [scope, animate] = useAnimate<HTMLDivElement>();

  const enter = async () => {
    markCoverSeen();
    void navigate("/");
    // The cover lands on the whole band: the brand cell and the top strip.
    const band = document.querySelector("[data-band]")?.getBoundingClientRect();
    const element = scope.current;
    if (!band || reduce || !element) {
      onLanded();
      onEntered();
      return;
    }
    setLeaving(true);
    // A clip, not a new size: the surface does not stretch and the browser does not lay out the page on each frame.
    const below = element.getBoundingClientRect().height - band.bottom;
    await animate(element, { clipPath: ["inset(0px 0px 0px 0px)", `inset(0px 0px ${below}px 0px)`] }, { duration: PULL, ease: PULL_EASE });
    // The band is the same surface: the cover fades into it while the timeline builds under it.
    onLanded();
    await animate(element, { opacity: [1, 0] }, { duration: FADE, ease: "easeOut" });
    onEntered();
  };

  const tiles = [
    { value: n(rows.length), label: t("cover.tileRulings") },
    { value: n(counts[4] + counts[3]), label: t("filter.relevant"), mark: "bg-orange" },
    { value: n(counts[2]), label: t("filter.look"), mark: "hatch outline outline-1 -outline-offset-1 outline-on-ink" },
    { value: n(counts[1]), label: t("grade.1") },
    { value: "DE · FR", label: t("cover.tileLanguages") },
  ];

  return (
    <div ref={scope} data-cover className="hero cover-ripple fixed left-0 top-0 z-[70] h-dvh w-screen overflow-hidden will-change-[clip-path]">
      <motion.div
        className="flex h-dvh w-screen flex-col px-[6vw] pb-10 pt-7"
        animate={leaving ? { opacity: 0, y: -40 } : { opacity: 1, y: 0 }}
        transition={{ duration: 0.5, ease: EASE }}
      >
        <header className="flex items-center gap-3">
          <Brand tone="dark" size="lg" />
          <span className="ml-auto">
            <LiveClock />
          </span>
          <span className="mx-5 h-4 w-px bg-on-ink/30" aria-hidden />
          {/* The official logo in its white form: on topaz their dark ink would not show. */}
          <span className="flex items-center gap-3 text-[12.5px] text-on-ink/80">
            {t("brand.model")}
            <a href="https://apertus-ai.org/" target="_blank" rel="noreferrer" aria-label={`Apertus. ${t("brand.apertusLink")}`} className="rounded px-1 py-1.5 transition-opacity duration-150 hover:opacity-80">
              <img src={apertusLogo} alt="Apertus" className="h-[12px] w-auto brightness-0 invert" />
            </a>
          </span>
          <span className="ml-6">
            <LanguageSwitch />
          </span>
        </header>

        <div className="mt-auto max-w-[920px]">
          <h1 className="text-[clamp(44px,6.4vw,92px)] font-semibold leading-[1.02] tracking-[-0.04em] text-on-ink">
            {t("cover.title1")}
            <br />
            {t("cover.title2")}
          </h1>
          <p className="mt-6 max-w-[62ch] text-[17px] leading-[1.55] text-on-ink/85">{t("cover.lead")}</p>
          <button
            type="button"
            ref={(element) => element?.focus({ preventScroll: true })}
            onClick={() => void enter()}
            className="mt-8 inline-flex h-11 items-center gap-2 rounded-full bg-on-ink px-6 text-[15px] font-semibold text-topaz-ink shadow-float transition-transform duration-150 ease-[var(--ease-out-soft)] hover:scale-[1.02] active:scale-[0.97]"
          >
            {t("cover.enter")}
            <ArrowRight size={17} strokeWidth={2} />
          </button>
        </div>

        <ul className="mt-14 grid w-[min(760px,100%)] grid-cols-5 gap-2 self-end">
          {tiles.map((tile) => (
            <li key={tile.label} className="glass flex aspect-[1.25] flex-col justify-end p-3.5">
              {tile.mark && <i className={`mb-auto inline-block size-[10px] ${tile.mark}`} />}
              <b className="num text-[24px] font-semibold leading-tight text-on-ink">{tile.value}</b>
              <span className="text-[12.5px] text-on-ink/80">{tile.label}</span>
            </li>
          ))}
        </ul>
      </motion.div>
    </div>
  );
}
