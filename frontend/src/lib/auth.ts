import { apiGet } from "@/lib/api";

export interface AuthUser {
  id: string;
  email: string;
  name: string;
  created_at: string;
}

export interface AuthResponse {
  user: AuthUser;
}

export interface SessionStatus {
  authenticated: boolean;
  user: AuthUser | null;
}

export const fetchSession = () => apiGet<SessionStatus>("/auth/session");