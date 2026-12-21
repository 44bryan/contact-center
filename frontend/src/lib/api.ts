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
    throw new Error("Cannot reach the server. Check that the backend is running.");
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
      typeof d === "string" ? d : Array.isArray(d) ? d.map((x: any) => `${(x.loc || []).slice(1).join(".")}: ${x.msg}`).join("; ") : `Request failed (${res.status})`;
    throw new Error(message);
  }
  return data as T;
}

/** Authenticated file download (reports). */
export async function download(path: string, filename: string): Promise<void> {
  const res = await fetch(`/api/v1${path}`, { headers: token ? { Authorization: `Bearer ${token}` } : {} });
  if (!res.ok) {
    const data = await res.json().catch(() => null);
    throw new Error(typeof data?.detail === "string" ? data.detail : `Download failed (${res.status})`);
  }
  const url = URL.createObjectURL(await res.blob());
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}

export function fmtDate(iso?: string | null): string {
  if (!iso) return "—";
  const d = new Date(iso.endsWith("Z") || iso.includes("+") ? iso : iso);
  return d.toLocaleString(undefined, { day: "2-digit", month: "short", hour: "2-digit", minute: "2-digit" });
}

// Server timestamps are naive UTC; slot times are hospital local time and must be shown as-is.
export function fmtUtc(iso?: string | null): string {
  return iso ? fmtDate(iso + "Z") : "—";
}

export function fmtXaf(n?: number | null): string {
  return n == null ? "—" : `${n.toLocaleString("fr-FR")} FCFA`;
}
