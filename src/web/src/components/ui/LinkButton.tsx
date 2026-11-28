// A button that reads as a link: topaz text, underlined on hover. For a secondary action in running text.

import type { ComponentProps } from "react";

export function LinkButton({ className = "", ...props }: ComponentProps<"button">) {
  return <button className={`${className} font-medium text-topaz-ink hover:underline`} {...props} />;
}
