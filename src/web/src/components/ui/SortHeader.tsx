// The label of a table column that sorts the rows. Every sortable label shows its arrows in topaz; the active one
// sits on a soft topaz pill with the arrow of its direction.

import { ChevronDown, ChevronUp, ChevronsUpDown } from "lucide-react";

interface SortHeaderProps {
  label: string;
  /** The direction when the rows sort by this column. */
  sort?: "ascending" | "descending";
  onClick: () => void;
}

export function SortHeader({ label, sort, onClick }: SortHeaderProps) {
  return (
    <button
      type="button"
      className={`th -mx-2 rounded-full px-2 py-1 transition-colors duration-[120ms] ${sort ? "bg-topaz-soft text-topaz-ink" : "hover:bg-surface hover:text-topaz-ink"}`}
      aria-pressed={Boolean(sort)}
      data-sort={sort}
      onClick={onClick}
    >
      {label}
      {sort === "descending" ? (
        <ChevronDown size={14} strokeWidth={2.4} aria-hidden />
      ) : sort === "ascending" ? (
        <ChevronUp size={14} strokeWidth={2.4} aria-hidden />
      ) : (
        <ChevronsUpDown size={13} strokeWidth={2} className="text-topaz" aria-hidden />
      )}
    </button>
  );
}
