// The text of one entry of a ruling's history, in the current interface language.

import type { DecisionEvent } from "../api/types";
import type { TextKey } from "./i18n";

export function historyKey(event: DecisionEvent): TextKey {
  switch (event.kind) {
    case "grade":
      return event.grade ? `log.grade${event.grade}` : "log.reset";
    case "edit":
      return event.language === "fr" ? "log.editFr" : "log.editDe";
    case "approve":
      return "log.approved";
    case "unapprove":
      return "log.unapproved";
    case "request_summary":
      return "log.queued";
    case "action":
      return `log.${event.action ?? "export"}`;
    case "reset":
      return "log.reset";
  }
}
