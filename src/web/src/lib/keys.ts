// The keys of Ask Precedent: the label of its shortcut on this device, and the key that sends a question.

/** "⌘K" on Apple devices, "Ctrl K" elsewhere, with a no-break space so that the label never wraps. The shortcut itself accepts both keys. */
export function shortcutLabel(platform: string): string {
  return /mac|iphone|ipad/i.test(platform) ? "⌘K" : "Ctrl\u00a0K";
}

const nav: Navigator & { userAgentData?: { platform: string } } = navigator;
/** The shortcut label of this device, detected once. */
export const SHORTCUT = shortcutLabel(nav.userAgentData?.platform ?? nav.platform);

/** Enter sends the question. Shift+Enter adds a line; Enter during an IME composition confirms the text. */
export function sendsQuestion(event: Pick<KeyboardEvent, "key" | "shiftKey" | "isComposing">): boolean {
  return event.key === "Enter" && !event.shiftKey && !event.isComposing;
}
