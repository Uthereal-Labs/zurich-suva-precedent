// The search of the Briefing: case number, subject or area. Escape closes it.

import { X } from "lucide-react";
import type { RefObject } from "react";
import { useI18n } from "../../lib/i18n";
import { Field } from "../ui/Field";
import { Tip } from "../ui/Tip";

interface SearchFieldProps {
  field: RefObject<HTMLInputElement | null>;
  query: string;
  setQuery: (query: string) => void;
  onClose: () => void;
}

export function SearchField({ field, query, setQuery, onClose }: SearchFieldProps) {
  const { t } = useI18n();
  return (
    <div className="relative px-5 pb-3">
      <Field
        id="briefing-search"
        ref={field}
        type="search"
        className="h-[30px] rounded-[15px] pr-8 text-[13px] [&::-webkit-search-cancel-button]:hidden"
        value={query}
        placeholder={t("search")}
        aria-label={t("search")}
        onChange={(event) => setQuery(event.target.value)}
        onKeyDown={(event) => event.key === "Escape" && onClose()}
      />
      <Tip text={t("pane.cancel")}>
        <button className="absolute right-7 top-1.5 text-muted hover:text-ink" aria-label={t("pane.cancel")} onClick={onClose}>
          <X size={16} strokeWidth={1.6} />
        </button>
      </Tip>
    </div>
  );
}
