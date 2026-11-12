import { apiGet } from "@/lib/api";

export interface AuthUser {
  id: string;
  email: string;
  name: string;
  created_at: string;
  role: "user" | "admin";
  share_analyses_with_admin: boolean;
}

export interface AuthResponse {
  user: AuthUser;
}

export interface LoginRequest {
  email: string;
  password: string;
}

export interface SignupRequest extends LoginRequest {
  name: string;
  invite_code: string;
}

export interface SessionStatus {
  authenticated: boolean;
  user: AuthUser | null;
}

export const fetchSession = () => apiGet<SessionStatus>("/auth/session");