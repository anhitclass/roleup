/** Django admin API (/api/admin/...) se baat. JWT tokens localStorage me rehte hain. */

const BASE = (import.meta.env.VITE_API_URL || "").replace(/\/+$/, "");
const TOKENS_KEY = "roleup.admin.tokens";

type Tokens = { access: string; refresh: string };
export type Query = Record<string, string | number | boolean | null | undefined>;

export class ApiError extends Error {
  status: number;
  data: unknown;

  constructor(status: number, message: string, data: unknown) {
    super(message);
    this.status = status;
    this.data = data;
  }
}

let tokens: Tokens | null = readTokens();
let refreshing: Promise<boolean> | null = null;
let onLogout: (() => void) | null = null;

function readTokens(): Tokens | null {
  try {
    const raw = localStorage.getItem(TOKENS_KEY);
    return raw ? (JSON.parse(raw) as Tokens) : null;
  } catch {
    return null;
  }
}

export function hasTokens(): boolean {
  return tokens !== null;
}

export function setTokens(next: Tokens | null): void {
  tokens = next;
  try {
    if (next) localStorage.setItem(TOKENS_KEY, JSON.stringify(next));
    else localStorage.removeItem(TOKENS_KEY);
  } catch {
    // Private mode me storage na mile toh session sirf is tab tak
  }
}

export function setLogoutHandler(handler: () => void): void {
  onLogout = handler;
}

/** DRF ke errors ({"detail": ..} ya {"field": ["msg"]}) ko ek padhne layak line me. */
export function errorText(data: unknown, fallback = "Something went wrong. Please try again."): string {
  if (!data) return fallback;
  if (typeof data === "string") return data;
  if (Array.isArray(data)) return data.map((item) => errorText(item, "")).filter(Boolean).join(" ") || fallback;
  if (typeof data === "object") {
    const record = data as Record<string, unknown>;
    if (typeof record.detail === "string") return record.detail;
    const parts = Object.entries(record).map(([key, value]) => {
      const text = errorText(value, "");
      return key === "non_field_errors" ? text : `${key}: ${text}`;
    });
    return parts.filter(Boolean).join(" ") || fallback;
  }
  return fallback;
}

export function buildQuery(query?: Query): string {
  if (!query) return "";
  const params = new URLSearchParams();
  for (const [key, value] of Object.entries(query)) {
    if (value === undefined || value === null || value === "") continue;
    params.set(key, String(value));
  }
  const text = params.toString();
  return text ? `?${text}` : "";
}

async function refreshAccess(): Promise<boolean> {
  if (!tokens?.refresh) return false;
  try {
    const response = await fetch(`${BASE}/api/auth/refresh/`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ refresh: tokens.refresh }),
    });
    if (!response.ok) return false;
    const data = (await response.json()) as Partial<Tokens>;
    if (!data.access) return false;
    setTokens({ access: data.access, refresh: data.refresh ?? tokens.refresh });
    return true;
  } catch {
    return false;
  }
}

type Options = { method?: "GET" | "POST" | "PUT" | "PATCH" | "DELETE"; body?: unknown; query?: Query; auth?: boolean };

export async function api<T>(path: string, { method = "GET", body, query, auth = true }: Options = {}): Promise<T> {
  const send = () =>
    fetch(`${BASE}/api${path}${buildQuery(query)}`, {
      method,
      headers: {
        Accept: "application/json",
        "Content-Type": "application/json",
        "X-App-Language": "en",
        ...(auth && tokens ? { Authorization: `Bearer ${tokens.access}` } : {}),
      },
      body: body === undefined ? undefined : JSON.stringify(body),
    });

  let response: Response;
  try {
    response = await send();
  } catch {
    throw new ApiError(0, "Couldn't reach the server. Check your internet connection or the backend.", null);
  }
  if (response.status === 401 && auth && tokens?.refresh) {
    refreshing ??= refreshAccess().finally(() => {
      refreshing = null;
    });
    if (await refreshing) {
      response = await send();
    } else {
      setTokens(null);
      onLogout?.();
      throw new ApiError(401, "Your session has expired. Please sign in again.", null);
    }
  }
  if (response.status === 204) return undefined as T;
  let data: unknown = null;
  try {
    data = await response.json();
  } catch {
    data = null;
  }
  if (!response.ok) {
    const fallback = response.status === 403 ? "You don't have permission to do this." : `Server error (${response.status}).`;
    throw new ApiError(response.status, errorText(data, fallback), data);
  }
  return data as T;
}

export const get = <T,>(path: string, query?: Query) => api<T>(path, { query });
export const post = <T,>(path: string, body?: unknown) => api<T>(path, { method: "POST", body: body ?? {} });
export const patch = <T,>(path: string, body: unknown) => api<T>(path, { method: "PATCH", body });
export const del = (path: string) => api<void>(path, { method: "DELETE" });

export function messageOf(error: unknown): string {
  return error instanceof ApiError ? error.message : "Something went wrong. Please try again.";
}
