// Thin API client. The short-lived (15 minute) access token lives in sessionStorage with an in-memory fallback. The long-lived
// refresh token is an httpOnly cookie that scripts cannot read; a 401 triggers one silent refresh, then a retry, then sign-in.
let token: string | null = null;
try {
  token = sessionStorage.getItem("micei_token");
} catch {
  token = null;
}

export function getToken(): string | null {
  return token;
}

export function setToken(value: string | null): void {
  token = value;
  try {
    if (value) sessionStorage.setItem("micei_token", value);
    else sessionStorage.removeItem("micei_token");
  } catch {
    /* storage unavailable: keep the token in memory only */
  }
}

let renewing: Promise<boolean> | null = null;

/** Exchange the refresh cookie for a new access token. One request at a time, shared by everything that is waiting. */
export function renewSession(): Promise<boolean> {
  renewing ??= (async () => {
    try {
      const res = await fetch("/api/v1/auth/refresh", { method: "POST", cache: "no-store", credentials: "same-origin" });
      if (!res.ok) return false;
      const data = await res.json().catch(() => null);
      if (!data?.access_token) return false;
      setToken(data.access_token);
      return true;
    } catch {
      return false;
    } finally {
      window.setTimeout(() => { renewing = null; }, 0);
    }
  })();
  return renewing;
}

function endSession(): void {
  try { sessionStorage.setItem("micei_expired", "1"); } catch { /* blocked storage */ }
  setToken(null);
  window.dispatchEvent(new Event("micei-logout"));
}

/** fetch with the sign-in attached. On 401 it renews the session once and repeats the request; if that fails the person signs in again. */
async function authed(url: string, init: RequestInit, path: string): Promise<Response> {
  const sent = token;
  const withToken = () => ({ ...init, headers: { ...(init.headers as Record<string, string> | undefined), ...(token ? { Authorization: `Bearer ${token}` } : {}) } });
  let res = await fetch(url, withToken());
  if (res.status === 401 && sent && path !== "/auth/login" && path !== "/auth/refresh") {
    if (token !== sent || await renewSession()) res = await fetch(url, withToken());  // another request may already have renewed it
    if (res.status === 401 && token) endSession();
  }
  return res;
}

export class ApiError extends Error {
  constructor(message: string, public status = 0, public code = "") { super(message); }
}

/** A protected file (a patient's photo, a voice note) fetched with the sign-in and returned as a blob. */
export async function apiBlob(path: string, signal?: AbortSignal): Promise<Blob> {
  const res = await authed(`/api/v1${path}`, { cache: "no-store", signal }, path);
  if (!res.ok) throw new ApiError(res.status === 404 ? "The file is no longer available." : "The file could not be opened.", res.status);
  return res.blob();
}

type Options = { method?: string; body?: unknown; form?: FormData; signal?: AbortSignal };

export async function api<T = any>(path: string, opts: Options = {}): Promise<T> {
  const headers: Record<string, string> = {};
  let body: BodyInit | undefined;
  if (opts.form) body = opts.form;
  else if (opts.body !== undefined) {
    headers["Content-Type"] = "application/json";
    body = JSON.stringify(opts.body);
  }
  let res: Response;
  try {
    res = await authed(`/api/v1${path}`, { method: opts.method ?? (body ? "POST" : "GET"), headers, body, signal: opts.signal, cache: "no-store" }, path);
  } catch (error) {
    if (opts.signal?.aborted) throw error;
    throw new ApiError(navigator.onLine ? "The server did not answer. Try again in a moment." : "You are offline. Nothing was saved.");
  }
  const data = await res.json().catch(() => null);
  if (!res.ok) {
    const d = data?.detail;
    const coded = d && typeof d === "object" && !Array.isArray(d) && typeof d.message === "string";
    const message =
      coded ? d.message : typeof d === "string" ? d : Array.isArray(d) ? d.map((x: any) => `${(x.loc || []).slice(1).join(".")}: ${x.msg}`).join("; ") : res.status < 500 ? `Request failed (${res.status})`
        : (opts.method ?? (body ? "POST" : "GET")) === "GET" ? "The server had a problem. Try again in a moment."
        : "The server had a problem. Check the list before you try again, because your change may have been saved.";
    throw new ApiError(message, res.status, coded ? String(d.code ?? "") : "");
  }
  return data as T;
}

/** Authenticated file download (reports). */
export async function download(path: string, filename: string): Promise<void> {
  const res = await authed(`/api/v1${path}`, {}, path);
  if (!res.ok) {
    const data = await res.json().catch(() => null);
    throw new ApiError(typeof data?.detail === "string" ? data.detail : `Download failed (${res.status})`, res.status);
  }
  const url = URL.createObjectURL(await res.blob());
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
