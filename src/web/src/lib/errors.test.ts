import { describe, expect, it } from "vitest";
import { ApiError } from "../api/client";
import { errorKey } from "./errors";

describe("errorKey", () => {
  it("gives the text of the API code", () => {
    expect(errorKey(new ApiError("ruling_not_found", "No ruling."))).toBe("error.ruling_not_found");
    expect(errorKey(new ApiError("network", "HTTP 502"))).toBe("error.network");
  });

  it("gives the general text for other errors", () => {
    expect(errorKey(new TypeError("x"))).toBe("error.title");
  });
});
