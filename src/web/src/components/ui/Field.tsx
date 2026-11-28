// A text field.

import type { ComponentProps } from "react";

export function Field({ className = "", ...props }: ComponentProps<"input">) {
  return <input className={`field ${className}`} {...props} />;
}
