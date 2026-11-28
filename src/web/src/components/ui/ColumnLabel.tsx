// The label of a table column that does not sort.

import type { ReactNode } from "react";

export function ColumnLabel({ children, className = "" }: { children: ReactNode; className?: string }) {
  return <span className={`th ${className}`}>{children}</span>;
}
