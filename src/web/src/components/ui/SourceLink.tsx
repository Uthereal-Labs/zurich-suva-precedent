// A link to a source outside the app (Fedlex, parlament.ch): topaz text with an icon; it opens in a new tab.

import { ExternalLink } from "lucide-react";
import type { ReactNode } from "react";

export function SourceLink({ href, className = "", children }: { href: string; className?: string; children: ReactNode }) {
  return (
    <a href={href} target="_blank" rel="noreferrer" className={`inline-flex items-center gap-1 text-topaz-ink hover:underline ${className}`}>
      {children}
      <ExternalLink size={13} strokeWidth={1.6} />
    </a>
  );
}
