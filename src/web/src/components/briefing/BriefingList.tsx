// The virtualised list of the Briefing with its sortable header. It keeps the open ruling in view.

import { useEffect, useEffectEvent, useRef } from "react";
import { Link } from "react-router";
import type { Sort } from "../../lib/briefing";
import type { Row } from "../../lib/data";
import { useI18n } from "../../lib/i18n";
import { useVirtualList } from "../../lib/virtualList";
import { ColumnLabel } from "../ui/ColumnLabel";
import { SortHeader } from "../ui/SortHeader";
import { GradeScale } from "./GradeScale";
import { ListRow, ROW_COLUMNS } from "./ListRow";

interface BriefingListProps {
  list: Row[];
  selectedCase: string | null;
  sort: { by: Sort; down: boolean };
  setSort: (sort: { by: Sort; down: boolean }) => void;
  /** Changes with a new filter, search or period: the list is new and starts at the top. */
  listKey: string;
  /** The query string with a ruling open. */
  searchFor: (caseNo: string) => string;
  /** The number of the other rulings of the period, below a filtered list. */
  others?: number;
}

export function BriefingList({ list, selectedCase, sort, setSort, listKey, searchFor, others }: BriefingListProps) {
  const { t, n } = useI18n();
  const scroller = useRef<HTMLDivElement>(null);
  const index = list.findIndex((row) => row.case === selectedCase);
  const visible = index >= 0;
  const { items, totalSize, virtualizer: virtual } = useVirtualList({
    count: list.length,
    getScrollElement: () => scroller.current,
    estimateSize: () => 132,
    getItemKey: (at) => list[at].case,
    // Rows have fractional heights; a rounded measure lets the last row stick out past the list.
    measureElement: (element) => element.getBoundingClientRect().height,
    overscan: 8,
  });

  // A new filter, search or period is a new list: measure again and start at the top.
  const shownList = useRef(listKey);
  useEffect(() => {
    if (shownList.current === listKey) return;
    shownList.current = listKey;
    virtual.measure();
    scroller.current?.scrollTo({ top: 0 });
  }, [listKey, virtual]);

  // A new sort keeps the open ruling in view.
  const reveal = useEffectEvent(() => {
    if (index >= 0) virtual.scrollToIndex(index, { align: "auto" });
  });
  const shownSort = useRef(sort);
  useEffect(() => {
    if (shownSort.current === sort) return;
    shownSort.current = sort;
    virtual.measure();
    reveal();
  }, [sort, virtual]);

  // Keep the selected row in view: on first load, after a keyboard move and after approve-and-advance.
  useEffect(() => {
    if (!selectedCase || !visible) return;
    const frame = requestAnimationFrame(reveal);
    return () => cancelAnimationFrame(frame);
  }, [selectedCase, visible]);

  const header = (by: Sort, label: string) => (
    <SortHeader
      label={label}
      sort={sort.by === by ? (sort.down ? "descending" : "ascending") : undefined}
      onClick={() => setSort({ by, down: sort.by === by ? !sort.down : by !== "case" })}
    />
  );

  return (
    <>
      <div className={`grid h-[34px] flex-none ${ROW_COLUMNS} items-center gap-x-5 border-b border-line bg-panel px-7`}>
        <div className="flex items-center gap-1.5">
          {header("grade", t("col.grade"))}
          <GradeScale />
        </div>
        <div className="flex items-center gap-3">
          {header("case", t("col.case"))}
          {header("decided", t("col.decided"))}
        </div>
        <ColumnLabel>{t("col.decides")}</ColumnLabel>
        <ColumnLabel>{t("col.touches")}</ColumnLabel>
        <span />
      </div>
      <div ref={scroller} className="min-h-0 flex-1 overflow-auto">
        {list.length === 0 ? (
          <p className="px-7 py-8 text-muted">{t("empty.none")}</p>
        ) : (
          <div style={{ height: totalSize, position: "relative" }}>
            {/* One shifted wrapper with the visible rows in normal flow: rows cannot overlap while a height is stale. */}
            <div style={{ position: "absolute", top: 0, left: 0, width: "100%", transform: `translateY(${items[0]?.start ?? 0}px)` }}>
              {items.map((item) => {
                const row = list.at(item.index);
                // For one render after a new list, before the layout effect reads it, an item can point past the end.
                if (!row) return null;
                return (
                  <div key={item.key} data-index={item.index} ref={virtual.measureElement}>
                    <ListRow row={row} selected={row.case === selectedCase} search={searchFor(row.case)} />
                  </div>
                );
              })}
            </div>
          </div>
        )}
        {others !== undefined && list.length > 0 && (
          <div className="flex items-center justify-between bg-panel px-7 py-3.5 text-[13px] text-muted">
            <span className="num">
              {t("list.others", { n: n(others) })}
            </span>
            <Link to="?f=all" className="font-medium text-topaz-ink hover:underline">
              {t("filter.all")}
            </Link>
          </div>
        )}
      </div>
    </>
  );
}
