"use client";

import React, { createContext, useContext, useState, useEffect, useCallback } from "react";

export type UserRole =
  | "patient"
  | "doctor"
  | "lab"
  | "pharmacy"
  | "hospital_admin"
  | "district_admin"
  | "admin";

export interface AuthUser {
  id: string;
  email: string;
  role: UserRole;
  fullName: string;
  phoneNumber?: string | null;
  abhaId?: string | null;
  hprId?: string | null;
  jurisdictionPath?: string | null;
  isActive: boolean;
  isVerified: boolean;
}

export interface RegisterPayload {
  role: Exclude<UserRole, "admin" | "district_admin">;
  email: string;
  password: string;
  full_name: string;
  phone_number?: string;
  remember_me?: boolean;
  dpdp_consent_accepted?: boolean;
  dpdp_consent_version?: string;
  clinic_name?: string;
  practice_mode?: "private_opd" | "join_hospital";
  join_code?: string;
  facility_type?: "hospital" | "nursing_home";
  state_lgd_code?: string;
  district_name?: string;
  date_of_birth?: string;
  gender?: string;
  abha_address?: string;
  registration_number?: string;
  medical_council?: string;
  specialty?: string;
  qualifications?: string;
  hospital_affiliation?: string;
  hpr_id?: string;
  facility_name?: string;
  license_number?: string;
  accreditation?: string;
  hfr_id?: string;
  pharmacy_name?: string;
  drug_license_number?: string;
  address_line?: string;
  city?: string;
  state?: string;
  pincode?: string;
}

export interface AuthResult {
  ok: boolean;
  error?: string;
  user?: AuthUser;
}

export interface AuthContextType {
  user: AuthUser | null;
  role: UserRole | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  login: (email: string, password: string, rememberMe?: boolean) => Promise<AuthResult>;
  register: (payload: RegisterPayload) => Promise<AuthResult>;
  logout: () => Promise<void>;
  refreshUser: () => Promise<AuthUser | null>;
  changePassword: (currentPassword: string, newPassword: string) => Promise<AuthResult>;
}

export function getPortalRouteForRole(role?: UserRole | null): string {
  switch (role) {
    case "doctor":
      return "/doctor";
    case "lab":
      return "/lab";
    case "pharmacy":
      return "/pharmacy";
    case "hospital_admin":
    case "district_admin":
    case "admin":
      return "/admin";
    default:
      return "/patient";
  }
}

function mapApiUser(raw: Record<string, unknown>): AuthUser {
  return {
    id: String(raw.id || ""),
    email: String(raw.email || ""),
    role: (String(raw.role || "patient").toLowerCase() as UserRole),
    fullName: String(raw.full_name || raw.email || ""),
    phoneNumber: (raw.phone_number as string | null) ?? null,
    jurisdictionPath: (raw.jurisdiction_path as string | null) ?? null,
    isActive: Boolean(raw.is_active ?? true),
    isVerified: Boolean(raw.is_verified ?? false),
  };
}

async function parseAuthError(resp: Response): Promise<string> {
  try {
    const json = await resp.json();
    return json.message || json.detail || `Request failed (${resp.status})`;
  } catch {
    return `Unable to reach authentication service (${resp.status})`;
  }
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<AuthUser | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  const refreshUser = useCallback(async (): Promise<AuthUser | null> => {
    try {
      const resp = await fetch("/api/v1/auth/me", { credentials: "include" });
      if (!resp.ok) {
        setUser(null);
        return null;
      }
      const json = await resp.json();
      const mapped = json?.data ? mapApiUser(json.data) : null;
      setUser(mapped);
      return mapped;
    } catch {
      setUser(null);
      return null;
    }
  }, []);

  useEffect(() => {
    refreshUser().finally(() => setIsLoading(false));
  }, [refreshUser]);

  const login = async (email: string, password: string, rememberMe = false): Promise<AuthResult> => {
    try {
      const resp = await fetch("/api/v1/auth/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify({ email, password, remember_me: rememberMe }),
      });
      if (!resp.ok) {
        return { ok: false, error: await parseAuthError(resp) };
      }
      const json = await resp.json();
      const mapped = mapApiUser(json.data.user);
      setUser(mapped);
      return { ok: true, user: mapped };
    } catch {
      return { ok: false, error: "Network error while signing in. Verify backend is running." };
    }
  };

  const register = async (payload: RegisterPayload): Promise<AuthResult> => {
    try {
      const resp = await fetch("/api/v1/auth/register", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify(payload),
      });
      if (!resp.ok) {
        return { ok: false, error: await parseAuthError(resp) };
      }
      const json = await resp.json();
      const mapped = mapApiUser(json.data.user);
      setUser(mapped);
      return { ok: true, user: mapped };
    } catch {
      return { ok: false, error: "Network error while creating account. Verify backend is running." };
    }
  };

  const changePassword = async (currentPassword: string, newPassword: string): Promise<AuthResult> => {
    try {
      const resp = await fetch("/api/v1/auth/change-password", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify({ current_password: currentPassword, new_password: newPassword }),
      });
      if (!resp.ok) {
        return { ok: false, error: await parseAuthError(resp) };
      }
      return { ok: true };
    } catch {
      return { ok: false, error: "Network error while updating password." };
    }
  };

  const logout = async () => {
    try {
      await fetch("/api/v1/auth/logout", { method: "POST", credentials: "include" });
    } finally {
      setUser(null);
    }
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        role: user ? user.role : null,
        isAuthenticated: !!user,
        isLoading,
        login,
        register,
        logout,
        refreshUser,
        changePassword,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth must be used within an AuthProvider");
  }
  return context;
}
