// The list tools in the header line of the Briefing: the filter with its counts, "copy the list" and the search.

import { Copy, Search } from "lucide-react";
import type { Filter } from "../../lib/briefing";
import { useI18n } from "../../lib/i18n";
import { IconButton } from "../ui/IconButton";
import { Segmented } from "../ui/Segmented";

const FILTERS: Filter[] = ["relevant", "look", "angle", "all"];

interface ToolbarProps {
  filter: Filter;
  setFilter: (filter: Filter) => void;
  count: (filter: Filter) => number;
  onCopy: () => void;
  searching: boolean;
  onSearch: () => void;
}

export function Toolbar({ filter, setFilter, count, onCopy, searching, onSearch }: ToolbarProps) {
  const { t, n } = useI18n();
  return (
    <>
      <Segmented
        group="briefing-filter"
        value={filter}
        onChange={setFilter}
        options={FILTERS.map((id) => ({
          id,
          label: t(`filter.${id}`),
          count: n(count(id)),
        }))}
      />
      <IconButton label={t("pane.copyList")} onClick={onCopy}>
        <Copy size={15} strokeWidth={1.6} />
      </IconButton>
      <IconButton
        label={t("search")}
        tip={t("tip.search")}
        active={searching}
        aria-keyshortcuts="/"
        aria-expanded={searching}
        aria-controls="briefing-search"
        onClick={onSearch}
      >
        <Search size={16} strokeWidth={1.6} />
      </IconButton>
    </>
  );
}
