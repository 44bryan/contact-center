// Thin API client. The token lives in sessionStorage (cleared when the tab closes) with an in-memory fallback.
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

export class ApiError extends Error {
  constructor(message: string, public status = 0) { super(message); }
}

/** A protected file (a patient's photo, a voice note) fetched with the sign-in and returned as a blob. */
export async function apiBlob(path: string, signal?: AbortSignal): Promise<Blob> {
  const res = await fetch(`/api/v1${path}`, { headers: token ? { Authorization: `Bearer ${token}` } : {}, cache: "no-store", signal });
  if (!res.ok) throw new ApiError(res.status === 404 ? "The file is no longer available." : "The file could not be opened.", res.status);
  return res.blob();
}

type Options = { method?: string; body?: unknown; form?: FormData; signal?: AbortSignal };

export async function api<T = any>(path: string, opts: Options = {}): Promise<T> {
  const headers: Record<string, string> = {};
  if (token) headers.Authorization = `Bearer ${token}`;
  let body: BodyInit | undefined;
  if (opts.form) body = opts.form;
  else if (opts.body !== undefined) {
    headers["Content-Type"] = "application/json";
    body = JSON.stringify(opts.body);
  }
  let res: Response;
  try {
    res = await fetch(`/api/v1${path}`, { method: opts.method ?? (body ? "POST" : "GET"), headers, body, signal: opts.signal, cache: "no-store" });
  } catch (error) {
    if (opts.signal?.aborted) throw error;
    throw new ApiError(navigator.onLine ? "The server did not answer. Try again in a moment." : "You are offline. Nothing was saved.");
  }
  if (res.status === 401 && token && headers.Authorization === `Bearer ${token}` && path !== "/auth/login") {
    try { sessionStorage.setItem("micei_expired","1"); } catch { /* blocked storage */ }
    setToken(null);
    window.dispatchEvent(new Event("micei-logout"));
  }
  const data = await res.json().catch(() => null);
  if (!res.ok) {
    const d = data?.detail;
    const message =
      typeof d === "string" ? d : Array.isArray(d) ? d.map((x: any) => `${(x.loc || []).slice(1).join(".")}: ${x.msg}`).join("; ") : res.status < 500 ? `Request failed (${res.status})`
        : (opts.method ?? (body ? "POST" : "GET")) === "GET" ? "The server had a problem. Try again in a moment."
        : "The server had a problem. Check the list before you try again, because your change may have been saved.";
    throw new ApiError(message, res.status);
  }
  return data as T;
}

/** Authenticated file download (reports). */
export async function download(path: string, filename: string): Promise<void> {
  const res = await fetch(`/api/v1${path}`, { headers: token ? { Authorization: `Bearer ${token}` } : {} });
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
