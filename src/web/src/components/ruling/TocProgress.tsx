// The table of contents of the original ruling: a click scrolls to the entry; the entry at the reading position is
// marked, and a bar on the left shows how far the reader is. Mount it again for another ruling.

import { useReducedMotion } from "motion/react";
import { useEffect, useRef, useState, type RefObject } from "react";
import type { TocEntry } from "../../lib/toc";

interface TocProgressProps {
  entries: TocEntry[];
  /** The scroll container of the pane. */
  scroller: RefObject<HTMLDivElement | null>;
  label: string;
}

const INDENT: Record<TocEntry["level"], string> = { 0: "pl-3 font-medium", 1: "pl-5", 2: "pl-7" };

export function TocProgress({ entries, scroller, label }: TocProgressProps) {
  const reduced = useReducedMotion();
  const [active, setActive] = useState("");
  const [progress, setProgress] = useState(0);
  const nav = useRef<HTMLElement>(null);

  useEffect(() => {
    const root = scroller.current;
    if (!root) return;
    const onScroll = () => {
      const max = root.scrollHeight - root.clientHeight;
      setProgress(max > 0 ? Math.min(1, root.scrollTop / max) : 0);
      // The table of contents ends at the bottom of the visible pane, so its own scroll reaches each entry.
      if (nav.current) nav.current.style.maxHeight = `${root.getBoundingClientRect().bottom - nav.current.getBoundingClientRect().top - 16}px`;
    };
    onScroll();
    root.addEventListener("scroll", onScroll, { passive: true });
    window.addEventListener("resize", onScroll);
    // The topmost paragraph in the upper part of the pane names the current entry.
    const paragraphs = Array.from(root.querySelectorAll<HTMLElement>("[data-toc-id]"));
    const visible = new Set<Element>();
    const observer = new IntersectionObserver(
      (changes) => {
        for (const change of changes) {
          if (change.isIntersecting) visible.add(change.target);
          else visible.delete(change.target);
        }
        const top = paragraphs.find((element) => visible.has(element))?.dataset.tocId;
        if (top) setActive(top);
      },
      { root, rootMargin: "-8% 0px -78% 0px" },
    );
    for (const element of paragraphs) observer.observe(element);
    return () => {
      root.removeEventListener("scroll", onScroll);
      window.removeEventListener("resize", onScroll);
      observer.disconnect();
    };
  }, [scroller]);

  const current = entries.some((entry) => entry.id === active) ? active : entries[0]?.id;
  // The marked entry stays visible in a long table of contents.
  useEffect(() => {
    const box = nav.current;
    const marked = box?.querySelector<HTMLElement>(`[data-entry="${current}"]`);
    if (!box || !marked) return;
    if (marked.offsetTop < box.scrollTop || marked.offsetTop + marked.offsetHeight > box.scrollTop + box.clientHeight)
      box.scrollTop = marked.offsetTop - box.clientHeight / 2;
  }, [current]);
  const jump = (entry: TocEntry) => {
    setActive(entry.id);
    document.getElementById(entry.target)?.scrollIntoView({ behavior: reduced ? "auto" : "smooth", block: "start" });
  };

  return (
    <nav ref={nav} aria-label={label} data-print="hide" className="sticky top-0 hidden self-start overflow-y-auto pr-2 lg:block">
      <div className="relative">
        <div aria-hidden className="absolute inset-y-0 left-0 w-[2px] rounded-full bg-line">
          <div
            className={`h-full w-full origin-top rounded-full bg-topaz ${reduced ? "" : "transition-transform duration-150 ease-[var(--ease-out-soft)]"}`}
            style={{ transform: `scaleY(${progress})` }}
          />
        </div>
        <ul className="space-y-0.5">
          {entries.map((entry) => (
            <li key={entry.id}>
              <button
                type="button"
                data-entry={entry.id}
                aria-current={entry.id === current ? "location" : undefined}
                onClick={() => jump(entry)}
                className={`block w-full truncate py-1 text-left text-[12.5px] leading-snug transition-colors duration-[120ms] ${INDENT[entry.level]} ${
                  entry.id === current ? "font-medium text-topaz-ink" : "text-muted hover:text-ink"
                }`}
              >
                {entry.label}
              </button>
            </li>
          ))}
        </ul>
      </div>
    </nav>
  );
}
