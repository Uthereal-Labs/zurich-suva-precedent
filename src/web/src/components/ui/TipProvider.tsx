// The shared timing of all tips: a tip opens after 400 ms, and its neighbours then open at once.

import { Tooltip } from "@base-ui/react/tooltip";
import type { ReactNode } from "react";

export function TipProvider({ children }: { children: ReactNode }) {
  return (
    <Tooltip.Provider delay={400} timeout={400}>
      {children}
    </Tooltip.Provider>
  );
}
