// A consideration link. Hover or a click opens the cited considerations, with the passage that the citing sentence
// speaks about marked; "Show in the ruling" jumps to it in the original text.

import { useState } from "react";
import type { Preview } from "../../lib/citations";
import { Popover } from "../ui/Popover";
import { CitePopup } from "./CitePopup";

/** Opens a consideration in the original text (by paragraph id), and previews a citation. */
export interface Cite {
  onRef: (id: string) => void;
  preview?: (citation: string) => Preview | null;
}

interface RefLinkProps extends Cite {
  part: string;
  /** The sentence that cites, so the preview can mark the passage it speaks about. */
  context: string;
}

export function RefLink({ part, context, onRef, preview }: RefLinkProps) {
  const [open, setOpen] = useState(false);
  const shown = preview?.(part);
  if (!shown) return <>{part}</>;
  return (
    <Popover open={open} onOpenChange={setOpen} hover side="top" size="md" layout="bare" trigger={<button type="button" className="ref">{part}</button>}>
      <CitePopup
        paragraphs={shown.paragraphs}
        quote={shown.quote}
        context={context}
        onShow={(id) => {
          setOpen(false);
          onRef(id);
        }}
      />
    </Popover>
  );
}
