import { afterEach, expect, it, vi } from "vitest";
import {
  authorizedFetch,
  clearStoredTokens,
  fetchDemoAccounts,
  saveTokens,
} from "../services/api";
import { revokeProviderAccess } from "../services/patientAccess";

afterEach(() => {
  clearStoredTokens();
  vi.unstubAllGlobals();
  vi.unstubAllEnvs();
});

it("accepts the empty response from a successful access revocation", async () => {
  const fetchMock = vi
    .fn()
    .mockResolvedValue(new Response(null, { status: 204 }));
  vi.stubGlobal("fetch", fetchMock);
  saveTokens("synthetic-access-token", "synthetic-refresh-token", false);
  await expect(revokeProviderAccess(8)).resolves.toBeUndefined();
  expect(fetchMock).toHaveBeenCalledWith(
    "/api/v1/access/grants/8",
    expect.objectContaining({ method: "DELETE" }),
  );
});

it("does not request development demo accounts in a production build", async () => {
  vi.stubEnv("DEV", false);
  const fetchMock = vi.fn();
  vi.stubGlobal("fetch", fetchMock);
  expect(await fetchDemoAccounts()).toEqual([]);
  expect(fetchMock).not.toHaveBeenCalled();
});

it("bypasses earlier HTTP caches for private API requests", async () => {
  const fetchMock = vi.fn().mockResolvedValue(new Response(JSON.stringify({user_id: 1}), {status: 200}));
  vi.stubGlobal("fetch", fetchMock);
  saveTokens("synthetic-access-token", "synthetic-refresh-token", false);
  await authorizedFetch("/api/v1/medical-history/me", {cache: "force-cache"});
  expect(fetchMock).toHaveBeenCalledWith("/api/v1/medical-history/me", expect.objectContaining({cache: "no-store"}));
});
