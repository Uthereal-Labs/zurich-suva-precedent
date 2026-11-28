// The interface text for an error: the text of its API code, or the general text.

import { ApiError } from "../api/client";
import type { TextKey } from "./i18n";

export function errorKey(error: unknown): TextKey {
  return error instanceof ApiError ? `error.${error.code}` : "error.title";
}
