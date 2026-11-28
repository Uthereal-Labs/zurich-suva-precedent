// The class names of a button. A link that looks like a button uses them too.

export type ButtonVariant = "default" | "primary";
export type ButtonSize = "md" | "sm";

export function buttonClass(variant: ButtonVariant = "default", size: ButtonSize = "md", className = ""): string {
  return ["btn", size === "sm" && "btn-sm", variant === "primary" && "btn-primary", className].filter(Boolean).join(" ");
}
