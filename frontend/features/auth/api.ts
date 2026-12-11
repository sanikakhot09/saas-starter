import { apiRequest, setAccessToken, type User } from "@/lib/api/client";
import type { LoginForm, RegisterForm } from "./schemas";

type AuthResponse = { access_token: string; refresh_token: string; user: User };

export const authApi = {
  async login(payload: LoginForm) {
    const result = await apiRequest<AuthResponse>("/auth/login", {
      method: "POST",
      body: JSON.stringify(payload),
    });
    setAccessToken(result.access_token);
    return result.user;
  },
  async register(payload: RegisterForm) {
    return apiRequest<{ user: User; verification_required: boolean }>("/auth/register", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },
  async verifyEmail(token: string) {
    return apiRequest("/auth/verify-email", {
      method: "POST",
      body: JSON.stringify({ token }),
    });
  },
  async requestPasswordReset(email: string) {
    return apiRequest("/auth/forgot-password", {
      method: "POST",
      body: JSON.stringify({ email }),
    });
  },
  async refresh() {
    const result = await apiRequest<AuthResponse>("/auth/refresh", {
      method: "POST",
    });
    setAccessToken(result.access_token);
    return result.user;
  },
  async logout() {
    try {
      await apiRequest("/auth/logout", { method: "POST" });
    } finally {
      setAccessToken(null);
    }
  },
  async resetPassword(token: string, password: string, confirm_password: string) {
    return apiRequest("/auth/reset-password", {
      method: "POST",
      body: JSON.stringify({ token, password, confirm_password }),
    });
  },
};
