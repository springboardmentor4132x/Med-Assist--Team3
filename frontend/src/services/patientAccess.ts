import { authorizedFetch, authorizedVoid } from "./api";

export interface AccessStatus {
  role: string;
  provider_approved: boolean;
}

export interface AccessEntry {
  id: number;
  full_name: string;
  email?: string;
  role?: "doctor" | "clinic";
  provider_approved?: boolean;
  granted_at?: string;
}

export const ACCESS_PAGE_SIZE = 25;

export function fetchAccessStatus(): Promise<AccessStatus> {
  return authorizedFetch("/api/v1/access/status");
}

export function fetchAccessEntries(
  kind: "grants" | "providers" | "patients",
  offset = 0,
): Promise<AccessEntry[]> {
  return authorizedFetch(
    `/api/v1/access/${kind}?limit=${ACCESS_PAGE_SIZE}&offset=${offset}`,
  );
}

export function grantProviderAccess(email: string): Promise<AccessEntry> {
  return authorizedFetch("/api/v1/access/grants", {
    method: "PUT",
    body: JSON.stringify({ provider_email: email }),
  });
}

export function revokeProviderAccess(id: number): Promise<void> {
  return authorizedVoid(`/api/v1/access/grants/${id}`, { method: "DELETE" });
}

export function updateProviderApproval(
  id: number,
  approved: boolean,
): Promise<AccessEntry> {
  return authorizedFetch(`/api/v1/access/providers/${id}`, {
    method: "PUT",
    body: JSON.stringify({ approved }),
  });
}
