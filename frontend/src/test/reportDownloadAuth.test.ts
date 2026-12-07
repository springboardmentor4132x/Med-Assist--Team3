import { afterEach, beforeEach, expect, it, vi } from "vitest";
import {
  authorizedBlob,
  getStoredTokens,
  registerSessionExpiredHandler,
  saveTokens,
} from "../services/api";

beforeEach(() => {
  localStorage.clear();
  sessionStorage.clear();
  vi.restoreAllMocks();
  saveTokens("old-access", "old-refresh", true);
});
afterEach(() => vi.unstubAllGlobals());

it("keeps a successfully refreshed session when the report export itself fails", async () => {
  const expired = vi.fn();
  const unregister = registerSessionExpiredHandler(expired);
  const fetchMock = vi
    .fn()
    .mockResolvedValueOnce(
      new Response(
        JSON.stringify({ detail: "Expired", error_code: "TOKEN_EXPIRED" }),
        { status: 401 },
      ),
    )
    .mockResolvedValueOnce(
      new Response(
        JSON.stringify({
          access_token: "new-access",
          refresh_token: "new-refresh",
        }),
        { status: 200 },
      ),
    )
    .mockResolvedValueOnce(
      new Response(
        JSON.stringify({
          detail: "Download HTML or JSON to preserve all text.",
        }),
        { status: 422 },
      ),
    );
  vi.stubGlobal("fetch", fetchMock);
  try {
    await expect(
      authorizedBlob("/api/v1/reports/example/download"),
    ).rejects.toThrow("Download HTML or JSON");
    expect(getStoredTokens().accessToken).toBe("new-access");
    expect(getStoredTokens().refreshToken).toBe("new-refresh");
    expect(expired).not.toHaveBeenCalled();
  } finally {
    unregister();
  }
});

it("refreshes an expired token and retries the authenticated binary response", async () => {
  const fetchMock = vi
    .fn()
    .mockResolvedValueOnce(
      new Response(
        JSON.stringify({ detail: "Expired", error_code: "TOKEN_EXPIRED" }),
        { status: 401 },
      ),
    )
    .mockResolvedValueOnce(
      new Response(
        JSON.stringify({
          access_token: "new-access",
          refresh_token: "new-refresh",
        }),
        { status: 200 },
      ),
    )
    .mockResolvedValueOnce(
      new Response("%PDF-test", {
        status: 200,
        headers: { "Content-Type": "application/pdf" },
      }),
    );
  vi.stubGlobal("fetch", fetchMock);
  const blob = await authorizedBlob("/api/v1/reports/example/download");
  const text = await new Promise<string>((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(String(reader.result));
    reader.onerror = () => reject(reader.error);
    reader.readAsText(blob);
  });
  expect(text).toBe("%PDF-test");
  expect(fetchMock).toHaveBeenCalledTimes(3);
  expect(fetchMock.mock.calls[0][1].headers.Authorization).toBe(
    "Bearer old-access",
  );
  expect(fetchMock.mock.calls[1][0]).toContain("/auth/refresh");
  expect(fetchMock.mock.calls[2][1].headers.Authorization).toBe(
    "Bearer new-access",
  );
  expect(getStoredTokens().refreshToken).toBe("new-refresh");
});

it("does not retry revoked downloads and clears the session", async () => {
  const expired = vi.fn();
  const unregister = registerSessionExpiredHandler(expired);
  const fetchMock = vi
    .fn()
    .mockResolvedValue(
      new Response(
        JSON.stringify({ detail: "Revoked", error_code: "TOKEN_REVOKED" }),
        { status: 401 },
      ),
    );
  vi.stubGlobal("fetch", fetchMock);
  try {
    await expect(
      authorizedBlob("/api/v1/reports/example/download"),
    ).rejects.toThrow("Revoked");
    expect(fetchMock).toHaveBeenCalledTimes(1);
    expect(getStoredTokens().accessToken).toBeNull();
    expect(expired).toHaveBeenCalledTimes(1);
  } finally {
    unregister();
  }
});

it("keeps a failed refresh visible and never retries a download anonymously", async () => {
  const expired = vi.fn();
  const unregister = registerSessionExpiredHandler(expired);
  const fetchMock = vi
    .fn()
    .mockResolvedValueOnce(
      new Response(
        JSON.stringify({ detail: "Expired", error_code: "TOKEN_EXPIRED" }),
        { status: 401 },
      ),
    )
    .mockResolvedValueOnce(
      new Response(JSON.stringify({ detail: "Refresh unavailable" }), {
        status: 503,
      }),
    );
  vi.stubGlobal("fetch", fetchMock);
  try {
    await expect(
      authorizedBlob("/api/v1/reports/example/download"),
    ).rejects.toThrow("Refresh unavailable");
    expect(fetchMock).toHaveBeenCalledTimes(2);
    expect(getStoredTokens().accessToken).toBeNull();
    expect(expired).toHaveBeenCalledTimes(1);
  } finally {
    unregister();
  }
});
