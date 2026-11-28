// The typed client of the API. Paths, parameters and bodies come from the generated schema (make openapi).

import createClient from "openapi-fetch";
import type { components, paths } from "./schema";

/** The base path of the API calls: the app may run under a sub-path. */
export const API_BASE = import.meta.env.BASE_URL.replace(/\/$/, "");

export const client = createClient<paths>({ baseUrl: API_BASE });

/** An error of the API: `code` selects the interface text (i18n key `error.<code>`). */
export class ApiError extends Error {
  readonly code: components["schemas"]["ErrorOutput"]["code"] | "network";

  constructor(code: ApiError["code"], message: string) {
    super(message);
    this.code = code;
  }
}

/** The data of a response, or an ApiError. */
export function unwrap<T>(result: { data?: T; error?: unknown; response: Response }): T {
  if (result.data !== undefined) return result.data;
  const body = result.error as Partial<components["schemas"]["ErrorOutput"]> | undefined;
  throw new ApiError(body?.code ?? "network", body?.message ?? `HTTP ${result.response.status}`);
}
