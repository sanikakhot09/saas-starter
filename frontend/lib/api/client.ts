export type ApiEnvelope<T> = {
  success: boolean;
  message: string;
  data: T;
};

export type User = {
  id: string;
  username: string;
  full_name: string;
  email: string;
  role: "SUPER_ADMIN" | "ADMIN" | "MEMBER";
  avatar_url: string | null;
  is_active?: boolean;
  is_verified?: boolean;
  created_at?: string;
};

export class ApiError extends Error {
  constructor(
    message: string,
    readonly status: number,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

const apiBase =
  process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api/v1";
const authTabStorageKey = "saas_auth_tab_id";
let accessToken: string | null = null;
let refreshRequest: Promise<string | null> | null = null;

function getAuthTabId(): string | null {
  if (typeof window === "undefined") return null;
  let tabId = window.sessionStorage.getItem(authTabStorageKey);
  if (!tabId) {
    tabId = window.crypto.randomUUID();
    window.sessionStorage.setItem(authTabStorageKey, tabId);
  }
  return tabId;
}

export function setAccessToken(token: string | null) {
  accessToken = token;
}

async function refreshAccessToken(): Promise<string | null> {
  if (!refreshRequest) {
    const tabId = getAuthTabId();
    const refreshPath = tabId ? `/auth/refresh/${tabId}` : "/auth/refresh";
    refreshRequest = fetch(`${apiBase}${refreshPath}`, {
      method: "POST",
      credentials: "include",
    })
      .then(async (response) => {
        if (!response.ok) return null;
        const result =
          (await response.json()) as ApiEnvelope<{ access_token: string }>;
        setAccessToken(result.data.access_token);
        return result.data.access_token;
      })
      .finally(() => {
        refreshRequest = null;
      });
  }
  return refreshRequest;
}

export async function apiRequest<T>(
  path: string,
  init: RequestInit = {},
): Promise<T> {
  const headers = new Headers(init.headers);
  const tabId = getAuthTabId();
  if (tabId) headers.set("X-Auth-Tab-Id", tabId);
  if (init.body && !(init.body instanceof FormData)) {
    headers.set("Content-Type", "application/json");
  }
  if (accessToken) headers.set("Authorization", `Bearer ${accessToken}`);
  const requestPath = path === "/auth/refresh" && tabId
    ? `${path}/${tabId}`
    : path;

  const request = () =>
    fetch(`${apiBase}${requestPath}`, {
      ...init,
      headers,
      credentials: "include",
    });

  let response = await request();
  if (response.status === 401 && !requestPath.startsWith("/auth/refresh/") && !requestPath.endsWith("/auth/refresh")) {
    const refreshed = await refreshAccessToken();
    if (refreshed) {
      headers.set("Authorization", `Bearer ${refreshed}`);
      response = await request();
    }
  }
  if (!response.ok) {
    let message = `Request failed (${response.status})`;
    try {
      const body = (await response.json()) as {
        detail?: string;
        message?: string;
      };
      message = body.detail ?? body.message ?? message;
    } catch (error) {
      if (!(error instanceof SyntaxError)) throw error;
    }
    throw new ApiError(message, response.status);
  }
  const result = (await response.json()) as ApiEnvelope<T>;
  return result.data;
}
