import { afterEach, beforeEach, expect, it, vi } from "vitest";
import {
  authorizedBlob,
  authorizedFetch,
  clearStoredTokens,
  getStoredTokens,
  registerSessionExpiredHandler,
  saveTokens,
} from "../services/api";

function deferred<T>() {
  let resolve!: (value: T) => void;
  const promise = new Promise<T>((done) => {
    resolve = done;
  });
  return { promise, resolve };
}
const expired = () =>
  new Response(
    JSON.stringify({ detail: "Expired", error_code: "TOKEN_EXPIRED" }),
    { status: 401 },
  );
const refreshed = () =>
  new Response(
    JSON.stringify({
      access_token: "new-access",
      refresh_token: "new-refresh",
    }),
  );

beforeEach(() => {
  localStorage.clear();
  sessionStorage.clear();
  saveTokens("old-access", "old-refresh", true);
});
afterEach(() => vi.unstubAllGlobals());

it("shares one rotating refresh across concurrent JSON and binary requests", async () => {
  const refresh = deferred<Response>();
  const started = deferred<void>();
  const fetchMock = vi.fn((url: string, init: RequestInit) => {
    if (url.includes("/auth/refresh")) {
      started.resolve();
      return refresh.promise;
    }
    if (
      (init.headers as Record<string, string>).Authorization ===
      "Bearer old-access"
    )
      return Promise.resolve(expired());
    return Promise.resolve(
      url.includes("download")
        ? new Response("pdf", {
            headers: { "Content-Type": "application/pdf" },
          })
        : new Response(JSON.stringify({ ok: true })),
    );
  });
  vi.stubGlobal("fetch", fetchMock);
  const result = Promise.all([
    authorizedFetch("/reports"),
    authorizedFetch("/sources"),
    authorizedBlob("/download"),
  ]);
  await started.promise;
  refresh.resolve(refreshed());
  const values = await result;
  expect(values[0]).toEqual({ ok: true });
  expect(values[1]).toEqual({ ok: true });
  expect((values[2] as Blob).type).toBe("application/pdf");
  expect(
    fetchMock.mock.calls.filter(([url]) => url.includes("/auth/refresh")),
  ).toHaveLength(1);
  expect(getStoredTokens()).toEqual({
    accessToken: "new-access",
    refreshToken: "new-refresh",
  });
});

it("retries a late expired response using the token another request already refreshed", async () => {
  const late = deferred<Response>();
  const fetchMock = vi.fn((url: string, init: RequestInit) => {
    if (url.includes("/auth/refresh")) return Promise.resolve(refreshed());
    if (
      (init.headers as Record<string, string>).Authorization ===
      "Bearer old-access"
    )
      return url === "/late" ? late.promise : Promise.resolve(expired());
    return Promise.resolve(new Response(JSON.stringify({ ok: true })));
  });
  vi.stubGlobal("fetch", fetchMock);
  const first = authorizedFetch("/first");
  const second = authorizedFetch("/late");
  await first;
  late.resolve(expired());
  expect(await second).toEqual({ ok: true });
  expect(
    fetchMock.mock.calls.filter(([url]) => url.includes("/auth/refresh")),
  ).toHaveLength(1);
});

it("does not restore or replay an old session after another user signs in", async () => {
  const refresh = deferred<Response>();
  const started = deferred<void>();
  const notify = vi.fn();
  const unregister = registerSessionExpiredHandler(notify);
  const fetchMock = vi.fn((url: string) => {
    if (url.includes("/auth/refresh")) {
      started.resolve();
      return refresh.promise;
    }
    return Promise.resolve(expired());
  });
  vi.stubGlobal("fetch", fetchMock);
  const request = authorizedFetch("/old-patient-report");
  const rejected = expect(request).rejects.toMatchObject({
    errorCode: "SESSION_CHANGED",
  });
  await started.promise;
  clearStoredTokens();
  saveTokens("other-access", "other-refresh", false);
  refresh.resolve(refreshed());
  try {
    await rejected;
    expect(getStoredTokens().accessToken).toBe("other-access");
    expect(fetchMock).toHaveBeenCalledTimes(2);
    expect(notify).not.toHaveBeenCalled();
  } finally {
    unregister();
  }
});

it("does not deliver a previous patient's response to a new session", async () => {
  const response = deferred<Response>();
  vi.stubGlobal("fetch", vi.fn().mockReturnValue(response.promise));
  const request = authorizedFetch("/old-patient-report");
  const rejected = expect(request).rejects.toMatchObject({
    errorCode: "SESSION_CHANGED",
  });
  saveTokens("other-access", "other-refresh", false);
  response.resolve(new Response(JSON.stringify({ private: "old patient" })));
  await rejected;
  expect(getStoredTokens().accessToken).toBe("other-access");
});
