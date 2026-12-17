"use client";

import React, { useState } from "react";
import Link from "next/link";
import {
  User,
  Stethoscope,
  FlaskConical,
  Pill,
  Mail,
  Lock,
  ArrowRight,
  AlertTriangle,
  ShieldCheck,
  Fingerprint,
  FileCheck2,
  Smartphone,
} from "lucide-react";
import { Button, Badge } from "@/components/ui";
import { useAuth, getPortalRouteForRole } from "@/context/AuthContext";
import { useAccessibility } from "@/context/AccessibilityContext";

export type LoginRoleTab = "patient" | "doctor" | "lab" | "pharmacy";
type AuthChannelTab = "password" | "aadhaar_otp" | "digilocker" | "mobile_otp";

export function UniversalNationalGatewayCard({
  initialRole = "patient",
  onSuccess,
}: {
  initialRole?: LoginRoleTab;
  onSuccess?: () => void;
}) {
  const { login } = useAuth();
  const { t } = useAccessibility();
  const [activeRole, setActiveRole] = useState<LoginRoleTab>(initialRole);
  const [channel, setChannel] = useState<AuthChannelTab>("password");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [rememberMe, setRememberMe] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    if (!email.trim() || !password) {
      setError("Please enter both your email address and password.");
      return;
    }
    setSubmitting(true);
    const res = await login(email.trim(), password, rememberMe);
    setSubmitting(false);
    if (!res.ok || !res.user) {
      setError(res.error || "Invalid email or password.");
      return;
    }
    if (onSuccess) onSuccess();
    window.location.href = getPortalRouteForRole(res.user.role);
  };

  const roles: { id: LoginRoleTab; label: string; icon: React.ComponentType<{ className?: string }> }[] = [
    { id: "patient", label: "Patient", icon: User },
    { id: "doctor", label: "Doctor", icon: Stethoscope },
    { id: "lab", label: "Lab", icon: FlaskConical },
    { id: "pharmacy", label: "Pharmacy", icon: Pill },
  ];

  return (
    <div className="w-full max-w-xl mx-auto rounded-[10px] border border-[#d1d5db] bg-white overflow-hidden shadow-sm">
      <div className="h-1.5 w-full flex">
        <div className="h-full w-1/3 bg-[#f47920]" />
        <div className="h-full w-1/3 bg-white" />
        <div className="h-full w-1/3 bg-[#046a38]" />
      </div>

      <div className="p-4 border-b border-[#e5e7eb] space-y-2">
        <div className="text-[11px] font-semibold text-[#0b4d8c] uppercase tracking-wider">
          Select Healthcare Portal
        </div>
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-1.5 p-1 bg-[#f0f6ff] rounded-[8px] border border-[#0b4d8c]/20 text-xs">
          {roles.map(({ id, label, icon: Icon }) => (
            <button
              key={id}
              type="button"
              onClick={() => {
                setActiveRole(id);
                setError(null);
              }}
              className={`py-2 px-2 rounded-[6px] flex items-center justify-center gap-1.5 cursor-pointer transition-all ${
                activeRole === id
                  ? "bg-[#0b4d8c] text-white font-semibold"
                  : "text-[#4b5563] hover:text-[#0b4d8c] hover:bg-white"
              }`}
            >
              <Icon className="h-3.5 w-3.5" />
              <span>{label}</span>
            </button>
          ))}
        </div>
      </div>

      <div className="p-5 sm:p-6 space-y-4">
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-1 p-1 bg-[#f9fafb] rounded-[8px] border border-[#e5e7eb] text-[11px]">
          <button
            type="button"
            onClick={() => { setChannel("password"); setError(null); }}
            className={`py-1.5 px-2 rounded-[6px] flex items-center justify-center gap-1 cursor-pointer ${
              channel === "password" ? "bg-[#0b4d8c] text-white font-semibold" : "text-[#4b5563]"
            }`}
          >
            <Lock className="h-3 w-3" />
            <span>Password</span>
          </button>
          <button
            type="button"
            onClick={() => setChannel("aadhaar_otp")}
            className={`py-1.5 px-2 rounded-[6px] flex items-center justify-center gap-1 cursor-pointer ${
              channel === "aadhaar_otp" ? "bg-white border border-[#d1d5db] font-semibold text-[#111827]" : "text-[#6b7280]"
            }`}
          >
            <Fingerprint className="h-3 w-3" />
            <span>Aadhaar OTP</span>
          </button>
          <button
            type="button"
            onClick={() => setChannel("digilocker")}
            className={`py-1.5 px-2 rounded-[6px] flex items-center justify-center gap-1 cursor-pointer ${
              channel === "digilocker" ? "bg-white border border-[#d1d5db] font-semibold text-[#111827]" : "text-[#6b7280]"
            }`}
          >
            <FileCheck2 className="h-3 w-3" />
            <span>DigiLocker</span>
          </button>
          <button
            type="button"
            onClick={() => setChannel("mobile_otp")}
            className={`py-1.5 px-2 rounded-[6px] flex items-center justify-center gap-1 cursor-pointer ${
              channel === "mobile_otp" ? "bg-white border border-[#d1d5db] font-semibold text-[#111827]" : "text-[#6b7280]"
            }`}
          >
            <Smartphone className="h-3 w-3" />
            <span>Mobile OTP</span>
          </button>
        </div>

        {channel === "password" ? (
          <form onSubmit={handleSubmit} className="space-y-3.5">
            <div className="flex items-center justify-between">
              <div>
                <h2 className="text-sm font-semibold text-[#0b4d8c]">
                  {activeRole.charAt(0).toUpperCase() + activeRole.slice(1)} Sign In
                </h2>
                <p className="text-xs text-[#6b7280]">Sign in with your registered email and password</p>
              </div>
              <Badge variant="emerald" size="sm">Live Auth</Badge>
            </div>

            {error && (
              <div className="p-3 rounded-[8px] bg-[#fef2f2] border border-[#fecaca] text-xs text-[#991b1b] flex items-center gap-2">
                <AlertTriangle className="h-4 w-4 shrink-0" />
                <span>{error}</span>
              </div>
            )}

            <div className="space-y-1">
              <label htmlFor="login-email" className="text-xs font-semibold text-[#111827] flex items-center gap-1.5">
                <Mail className="h-3.5 w-3.5 text-[#0b4d8c]" />
                {t("auth.email_label", "Email Address")}
              </label>
              <input
                id="login-email"
                type="email"
                required
                autoComplete="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@example.com"
                className="w-full h-10 px-3.5 rounded-[8px] border border-[#d1d5db] text-sm focus:outline-none focus:border-[#0b4d8c]"
              />
            </div>

            <div className="space-y-1">
              <div className="flex items-center justify-between">
                <label htmlFor="login-password" className="text-xs font-semibold text-[#111827] flex items-center gap-1.5">
                  <Lock className="h-3.5 w-3.5 text-[#0b4d8c]" />
                  {t("auth.password_label", "Password")}
                </label>
                <Link href="/forgot-password" className="text-[11px] font-semibold text-[#0b4d8c] hover:underline">
                  {t("auth.forgot_password", "Forgot password?")}
                </Link>
              </div>
              <input
                id="login-password"
                type="password"
                required
                autoComplete="current-password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="Enter your password"
                className="w-full h-10 px-3.5 rounded-[8px] border border-[#d1d5db] text-sm focus:outline-none focus:border-[#0b4d8c]"
              />
            </div>

            <label className="flex items-center gap-2 text-xs text-[#374151] cursor-pointer">
              <input
                type="checkbox"
                checked={rememberMe}
                onChange={(e) => setRememberMe(e.target.checked)}
                className="h-4 w-4 rounded border-[#d1d5db] text-[#0b4d8c]"
              />
              <span>{t("auth.remember_device", "Remember this device for 30 days")}</span>
            </label>

            <Button type="submit" variant="primary" isLoading={submitting} className="w-full justify-center">
              <span>{t("auth.sign_in", "Sign In")}</span>
              <ArrowRight className="h-4 w-4 ml-1" />
            </Button>

            <p className="text-center text-xs text-[#6b7280] pt-1">
              New to NIRMAYA?{" "}
              <Link href="/register" className="font-semibold text-[#0b4d8c] hover:underline">
                {t("auth.create_account", "Create an account")}
              </Link>
            </p>
          </form>
        ) : (
          <div className="rounded-[8px] border border-[#fde68a] bg-[#fffbeb] p-4 space-y-2.5 text-xs text-[#92400e]">
            <div className="flex items-center justify-between">
              <span className="font-semibold flex items-center gap-1.5">
                <ShieldCheck className="h-4 w-4" />
                {channel === "aadhaar_otp"
                  ? "Aadhaar OTP (ABDM M1)"
                  : channel === "digilocker"
                  ? "DigiLocker e-KYC"
                  : "Mobile OTP Fallback"}
              </span>
              <Badge variant="default" size="sm">Sandbox / Coming Soon</Badge>
            </div>
            <p className="leading-relaxed">
              Live NHA/UIDAI/SMS gateway credentials are not connected in this pilot environment. To protect real patient data, please use <strong>Email &amp; Password</strong> sign-in.
            </p>
            <Button type="button" variant="outline" size="sm" onClick={() => setChannel("password")}>
              Switch to Email &amp; Password
            </Button>
          </div>
        )}
      </div>
    </div>
  );
}
