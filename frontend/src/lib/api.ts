import type { LoginResponse, UserProfile } from "@/types/auth";

const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000/api/v1";

const ACCESS_TOKEN_KEY = "wholesalepro_access_token";
const REFRESH_TOKEN_KEY = "wholesalepro_refresh_token";
const USER_PROFILE_KEY = "wholesalepro_user_profile";

export function setAuthSession(data: LoginResponse): void {
  if (typeof window === "undefined") return;
  localStorage.setItem(ACCESS_TOKEN_KEY, data.access);
  localStorage.setItem(REFRESH_TOKEN_KEY, data.refresh);
  localStorage.setItem(USER_PROFILE_KEY, JSON.stringify(data.user));
}

export function clearAuthSession(): void {
  if (typeof window === "undefined") return;
  localStorage.removeItem(ACCESS_TOKEN_KEY);
  localStorage.removeItem(REFRESH_TOKEN_KEY);
  localStorage.removeItem(USER_PROFILE_KEY);
}

export function getAccessToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem(ACCESS_TOKEN_KEY);
}

export function getRefreshToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem(REFRESH_TOKEN_KEY);
}

export function getCachedUser(): UserProfile | null {
  if (typeof window === "undefined") return null;
  const raw = localStorage.getItem(USER_PROFILE_KEY);
  if (!raw) return null;
  try {
    return JSON.parse(raw) as UserProfile;
  } catch {
    return null;
  }
}

async function refreshAccessToken(): Promise<string | null> {
  const refresh = getRefreshToken();
  if (!refresh) return null;

  const res = await fetch(`${API_BASE_URL}/auth/refresh/`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ refresh }),
  });

  if (!res.ok) {
    clearAuthSession();
    return null;
  }

  const body = (await res.json()) as { access: string };
  if (typeof window !== "undefined") {
    localStorage.setItem(ACCESS_TOKEN_KEY, body.access);
  }
  return body.access;
}

export async function apiFetch<T>(
  endpoint: string,
  init: RequestInit = {},
  retryOnUnauthorized = true
): Promise<T> {
  const token = getAccessToken();
  const headers = new Headers(init.headers);
  if (!headers.has("Content-Type") && !(init.body instanceof FormData)) {
    headers.set("Content-Type", "application/json");
  }
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }

  const response = await fetch(`${API_BASE_URL}${endpoint}`, {
    ...init,
    headers,
  });

  if (response.status === 401 && retryOnUnauthorized) {
    const nextToken = await refreshAccessToken();
    if (nextToken) {
      return apiFetch<T>(endpoint, init, false);
    }
  }

  if (!response.ok) {
    let errorMessage = `Request failed (${response.status})`;
    try {
      const errBody = await response.json();
      errorMessage = errBody.detail || errBody.message || JSON.stringify(errBody);
    } catch {
      // Keep default status message
    }
    throw new Error(errorMessage);
  }

  return (await response.json()) as T;
}

export async function loginWithEmail(
  email: string,
  password: string
): Promise<LoginResponse> {
  const res = await fetch(`${API_BASE_URL}/auth/login/`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password }),
  });

  if (!res.ok) {
    let message = "Invalid email or password.";
    try {
      const err = await res.json();
      message = err.detail || message;
    } catch {
      // Ignore parse error
    }
    throw new Error(message);
  }

  const data = (await res.json()) as LoginResponse;
  setAuthSession(data);
  return data;
}
