// A text field of several lines.

import type { ComponentProps } from "react";

export function TextArea({ className = "", ...props }: ComponentProps<"textarea">) {
  return <textarea className={`field ${className}`} {...props} />;
}
