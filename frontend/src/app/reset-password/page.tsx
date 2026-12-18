"use client";

import React, { Suspense, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Lock, CheckCircle2, AlertCircle } from "lucide-react";
import { Button, Card } from "@/components/ui";
import { BrandLogo } from "@/components/common/BrandLogo";

function ResetPasswordForm() {
  const params = useSearchParams();
  const [token, setToken] = useState(params.get("token") || "");
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [done, setDone] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    if (password.length < 8) {
      setError("Password must be at least 8 characters.");
      return;
    }
    if (password !== confirm) {
      setError("Passwords do not match.");
      return;
    }
    setSubmitting(true);
    try {
      const res = await fetch("/api/v1/auth/reset-password", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ token: token.trim(), new_password: password }),
      });
      const json = await res.json().catch(() => null);
      if (!res.ok) {
        setError(json?.message || "Invalid or expired reset link.");
        return;
      }
      setDone(true);
    } catch {
      setError("Network error. Please retry.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <Card variant="mockup" className="p-6 space-y-4">
      {done ? (
        <div className="space-y-3 text-center">
          <div className="p-3 rounded-[8px] bg-[#f0fdf4] border border-[#bbf7d0] text-xs text-[#166534] flex items-center gap-2 justify-center">
            <CheckCircle2 className="h-4 w-4 shrink-0" />
            <span>Password reset successfully.</span>
          </div>
          <Link href="/login">
            <Button variant="primary" className="w-full justify-center">Go to Sign In</Button>
          </Link>
        </div>
      ) : (
        <form onSubmit={handleSubmit} className="space-y-3">
          {error && (
            <div className="p-3 rounded-[8px] bg-[#fef2f2] border border-[#fecaca] text-xs text-[#991b1b] flex items-center gap-2">
              <AlertCircle className="h-4 w-4 shrink-0" />
              <span>{error}</span>
            </div>
          )}
          <div className="space-y-1">
            <label className="text-xs font-semibold text-[#111827]">Reset Token</label>
            <input required value={token} onChange={(e) => setToken(e.target.value)} className="w-full h-10 px-3 rounded-[8px] border border-[#d1d5db] text-xs font-mono" />
          </div>
          <div className="space-y-1">
            <label className="text-xs font-semibold text-[#111827] flex items-center gap-1">
              <Lock className="h-3.5 w-3.5 text-[#0b4d8c]" /> New Password (min 8 chars)
            </label>
            <input type="password" required minLength={8} value={password} onChange={(e) => setPassword(e.target.value)} className="w-full h-10 px-3 rounded-[8px] border border-[#d1d5db] text-sm" />
          </div>
          <div className="space-y-1">
            <label className="text-xs font-semibold text-[#111827]">Confirm New Password</label>
            <input type="password" required minLength={8} value={confirm} onChange={(e) => setConfirm(e.target.value)} className="w-full h-10 px-3 rounded-[8px] border border-[#d1d5db] text-sm" />
          </div>
          <Button type="submit" variant="primary" isLoading={submitting} className="w-full justify-center">
            Update Password
          </Button>
        </form>
      )}
    </Card>
  );
}

export default function ResetPasswordPage() {
  return (
    <div className="min-h-[70vh] flex items-center justify-center px-4 py-12">
      <div className="w-full max-w-md space-y-5">
        <div className="text-center space-y-2">
          <div className="flex justify-center"><BrandLogo size="md" showSubtitle={false} /></div>
          <h1 className="text-xl font-bold text-[#111827]">Set a new password</h1>
        </div>
        <Suspense fallback={<div className="text-center text-xs text-[#6b7280]">Loading...</div>}>
          <ResetPasswordForm />
        </Suspense>
      </div>
    </div>
  );
}
