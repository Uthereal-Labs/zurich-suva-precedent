// The Monday morning screen in tabs. The first tab lists the rulings of the period, sorted by relevance; each ruling
// that the lawyer opens gets a tab of its own with the full reading pane. "v=list" in the URL shows the list; "u" is
// the open (or, in the list, the marked) ruling.

import { AnimatePresence, motion } from "motion/react";
import { useEffect, useRef, useState } from "react";
import { useSearchParams } from "react-router";
import { useUndoEvent } from "../api/decisions";
import { BriefingList } from "../components/briefing/BriefingList";
import { RulingTabs } from "../components/briefing/RulingTabs";
import { SearchField } from "../components/briefing/SearchField";
import { Toolbar } from "../components/briefing/Toolbar";
import { RulingPane } from "../components/ruling/RulingPane";
import { useToast } from "../components/shell/toastContext";
import { useEase } from "../components/ui/Motion";
import { matches, ownsKeys, sortRows, type Filter, type Sort } from "../lib/briefing";
import { useData } from "../lib/data";
import { errorKey } from "../lib/errors";
import { useI18n } from "../lib/i18n";
import { closeTab, openTab } from "../lib/tabs";

/** The query of the Briefing with a ruling open in its tab, or marked in the list. */
function withCase(caseNo: string, inList = false) {
  return (prev: URLSearchParams) => {
    const search = new URLSearchParams(prev);
    search.set("u", caseNo);
    if (inList) search.set("v", "list");
    else search.delete("v");
    return search;
  };
}

/** The query of the Briefing with the list tab shown. */
function withList(prev: URLSearchParams) {
  const search = new URLSearchParams(prev);
  search.set("v", "list");
  return search;
}

export function Briefing() {
  const { t, n } = useI18n();
  const toast = useToast();
  const ease = useEase();
  const undo = useUndoEvent({ onError: (error) => toast(t(errorKey(error))) });
  const { rows, byCase, periodCounts, inRange, range } = useData();
  const [params, setParams] = useSearchParams();
  const filter = (params.get("f") as Filter | null) ?? "relevant";
  const selectedCase = params.get("u");
  // A case that is not in the data (an old link) shows the list, not an empty tab.
  const showList = params.get("v") === "list" || !selectedCase || !byCase.has(selectedCase);
  const [sort, setSort] = useState<{ by: Sort; down: boolean }>({ by: "grade", down: true });
  const [query, setQuery] = useState("");
  const [searching, setSearching] = useState(false);
  const searchInput = useRef<HTMLInputElement>(null);
  const needle = query.trim().toLowerCase();

  // The ruling tabs. A ruling that the URL opens (a row, the timeline) gets a tab; a move to the next ruling takes
  // the place of the tab that it leaves.
  const viewed = showList ? "" : (selectedCase ?? "");
  const [tabs, setTabs] = useState<string[]>(() => (viewed ? [viewed] : []));
  const [swapFrom, setSwapFrom] = useState<string | null>(null);
  const [shownView, setShownView] = useState(viewed);
  if (shownView !== viewed) {
    setShownView(viewed);
    if (viewed) setTabs(openTab(tabs, viewed, swapFrom));
    setSwapFrom(null);
  }

  // Rulings of the period that match the search, before the filter.
  const found = rows.filter((row) => inRange(row) && (!needle || `${row.case} ${row.subject} ${row.area}`.toLowerCase().includes(needle)));
  const list = sortRows(found, filter, sort);

  // Each filter button shows its total in the period, or its number of matches while a search is active.
  const filterCount = (which: Filter) =>
    needle || which === "angle"
      ? found.filter((row) => matches(row, which)).length
      : which === "all"
        ? periodCounts[4] + periodCounts[3] + periodCounts[2] + periodCounts[1]
        : which === "relevant"
          ? periodCounts[4] + periodCounts[3]
          : periodCounts[2];

  const searchFor = (caseNo: string) => `?${withCase(caseNo)(params)}`;
  const open = (caseNo: string) => setParams(withCase(caseNo), { replace: true });
  /** Open the next ruling in the place of the open tab. */
  const advanceTo = (caseNo: string) => {
    setSwapFrom(selectedCase);
    open(caseNo);
  };
  const showListTab = () => setParams(withList, { replace: true });
  const close = (caseNo: string) => {
    const after = closeTab(tabs, caseNo);
    setTabs(after.tabs);
    if (caseNo !== selectedCase || showList) return;
    if (after.next) open(after.next);
    else showListTab();
  };
  const setFilter = (next: Filter) => {
    const search = new URLSearchParams(params);
    search.set("f", next);
    search.delete("u");
    search.set("v", "list");
    setParams(search);
  };

  const index = list.findIndex((row) => row.case === selectedCase);

  // First load only: a ruling named in the URL that the URL's filter does not contain opens under "all".
  const firstLoad = useRef(true);
  useEffect(() => {
    if (!firstLoad.current) return;
    firstLoad.current = false;
    if (selectedCase && index < 0 && filter !== "all" && byCase.has(selectedCase)) {
      setParams(
        (prev) => {
          const search = new URLSearchParams(prev);
          search.set("f", "all");
          return search;
        },
        { replace: true },
      );
    }
  }, [selectedCase, index, filter, byCase, setParams]);

  // The search field takes the focus when it opens, also after "/" in a ruling tab shows the list.
  const focusSearch = useRef(false);
  const openSearch = () => {
    focusSearch.current = true;
    setSearching(true);
  };
  useEffect(() => {
    if (!searching || !showList || !focusSearch.current) return;
    focusSearch.current = false;
    searchInput.current?.focus();
  }, [searching, showList]);

  // In the list, the arrow keys and j/k mark a ruling and Enter opens it. In a ruling tab they move to the next
  // ruling in the same tab. "/" opens and focuses the search. Fields, dialogs and menus keep their own keys.
  useEffect(() => {
    const move = (delta: number) => {
      const next = list[Math.max(0, Math.min(list.length - 1, index + delta))];
      if (!next) return;
      if (showList) setParams(withCase(next.case, true), { replace: true });
      else {
        setSwapFrom(selectedCase);
        setParams(withCase(next.case), { replace: true });
      }
    };
    const onKey = (event: KeyboardEvent) => {
      if (event.metaKey || event.ctrlKey || event.altKey || event.defaultPrevented || ownsKeys(event.target)) return;
      // Shift is allowed only for "/": on a Swiss keyboard "/" is Shift+7.
      if (event.shiftKey && event.key !== "/") return;
      if (event.key === "ArrowDown" || event.key === "j") {
        event.preventDefault();
        move(1);
      } else if (event.key === "ArrowUp" || event.key === "k") {
        event.preventDefault();
        move(-1);
      } else if (event.key === "Enter" && showList && selectedCase && !(event.target instanceof HTMLButtonElement || event.target instanceof HTMLAnchorElement)) {
        event.preventDefault();
        setParams(withCase(selectedCase), { replace: true });
      } else if (event.key === "/") {
        event.preventDefault();
        // The search field is in the list tab: a ruling tab shows the list first.
        if (searching && showList) searchInput.current?.focus();
        else {
          focusSearch.current = true;
          setSearching(true);
          if (!showList) setParams(withList, { replace: true });
        }
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [list, index, setParams, searching, showList, selectedCase]);

  // Approve, let the confirmation play, then advance to the next ruling that is not approved, in the same tab.
  const advance = useRef(0);
  useEffect(() => () => window.clearTimeout(advance.current), []);
  const approved = (approval: Promise<number | undefined>) => {
    const current = selectedCase;
    if (!current) return;
    const at = list.findIndex((row) => row.case === current);
    const next = list.slice(at + 1).find((row) => !row.decision?.approved_at);
    window.clearTimeout(advance.current);
    let advanced = false;
    if (next) {
      advance.current = window.setTimeout(() => {
        advanced = true;
        advanceTo(next.case);
      }, 350);
    }
    toast(t("toast.approved"), {
      label: t("pane.undo"),
      run: () => {
        window.clearTimeout(advance.current);
        void approval.then((eventId) => eventId !== undefined && undo.mutate(eventId));
        // Undo returns the approved ruling into the tab that moved on to the next ruling.
        if (advanced && next) setSwapFrom(next.case);
        open(current);
      },
    });
  };

  const closeSearch = () => {
    setQuery("");
    setSearching(false);
  };
  const selected = selectedCase ? byCase.get(selectedCase) : undefined;

  return (
    <div className="flex h-full min-h-0 flex-col" data-print="flow">
      <RulingTabs tabs={tabs} onReorder={setTabs} active={selectedCase} showList={showList} onList={showListTab} onOpen={open} onClose={close}>
        <Toolbar
          filter={filter}
          setFilter={setFilter}
          count={filterCount}
          onCopy={() => {
            navigator.clipboard.writeText(list.map((row) => row.case).join(", ")).then(() => toast(t("toast.copied", { n: n(list.length) })));
          }}
          searching={searching}
          onSearch={() => (searching ? searchInput.current?.focus() : openSearch())}
        />
      </RulingTabs>
      {/* The list stays mounted under the open ruling: it keeps its scroll position, and the switch is a soft cross-fade. */}
      <div className="relative min-h-0 flex-1">
        <section
          className={`absolute inset-0 flex min-w-0 flex-col bg-surface transition-opacity duration-150 ease-[var(--ease-out-soft)] ${showList ? "opacity-100" : "pointer-events-none opacity-0"}`}
          role="tabpanel"
          aria-label={t("tabs.list")}
          aria-hidden={!showList}
          inert={!showList}
          data-print="hide"
        >
          {searching && <SearchField field={searchInput} query={query} setQuery={setQuery} onClose={closeSearch} />}
          <BriefingList
            list={list}
            selectedCase={selectedCase}
            sort={sort}
            setSort={setSort}
            listKey={`${filter}|${needle}|${range?.from ?? ""}|${range?.to ?? ""}`}
            searchFor={searchFor}
            others={filter === "all" ? undefined : filterCount("all") - filterCount(filter)}
          />
        </section>
        <AnimatePresence initial={false}>
          {!showList && selected && (
            <motion.div
              // One key for every ruling: a keyboard move or an approval changes the pane at once, and only the
              // switch from the list fades.
              key="ruling"
              role="tabpanel"
              aria-label={selected.case}
              className="absolute inset-0 bg-surface"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0, transition: ease(0.12) }}
              transition={ease(0.18)}
            >
              <RulingPane row={selected} onApproved={approved} />
            </motion.div>
          )}
        </AnimatePresence>
      </div>
    </div>
  );
}
