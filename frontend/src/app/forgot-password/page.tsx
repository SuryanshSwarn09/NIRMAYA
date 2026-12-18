"use client";

import React, { useState } from "react";
import Link from "next/link";
import { Mail, ArrowLeft, CheckCircle2, AlertCircle } from "lucide-react";
import { Button, Card } from "@/components/ui";
import { BrandLogo } from "@/components/common/BrandLogo";

export default function ForgotPasswordPage() {
  const [email, setEmail] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    setError(null);
    setMessage(null);
    try {
      const res = await fetch("/api/v1/auth/forgot-password", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email: email.trim() }),
      });
      const json = await res.json().catch(() => null);
      if (!res.ok) {
        setError(json?.message || "Could not request password reset.");
        return;
      }
      setMessage(
        json?.message ||
          "If an active account matches that email, a password reset link has been sent."
      );
    } catch {
      setError("Network error. Please retry.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-[70vh] flex items-center justify-center px-4 py-12">
      <div className="w-full max-w-md space-y-5">
        <div className="text-center space-y-2">
          <div className="flex justify-center"><BrandLogo size="md" showSubtitle={false} /></div>
          <h1 className="text-xl font-bold text-[#111827]">Reset your password</h1>
          <p className="text-xs text-[#6b7280]">We will email a single-use link valid for 30 minutes.</p>
        </div>

        <Card variant="mockup" className="p-6 space-y-4">
          {message && (
            <div className="p-3 rounded-[8px] bg-[#f0fdf4] border border-[#bbf7d0] text-xs text-[#166534] flex items-center gap-2">
              <CheckCircle2 className="h-4 w-4 shrink-0" />
              <span>{message}</span>
            </div>
          )}
          {error && (
            <div className="p-3 rounded-[8px] bg-[#fef2f2] border border-[#fecaca] text-xs text-[#991b1b] flex items-center gap-2">
              <AlertCircle className="h-4 w-4 shrink-0" />
              <span>{error}</span>
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-3">
            <div className="space-y-1">
              <label htmlFor="fp-email" className="text-xs font-semibold text-[#111827] flex items-center gap-1">
                <Mail className="h-3.5 w-3.5 text-[#0b4d8c]" />
                Email Address
              </label>
              <input
                id="fp-email"
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@example.com"
                className="w-full h-10 px-3.5 rounded-[8px] border border-[#d1d5db] text-sm"
              />
            </div>
            <Button type="submit" variant="primary" isLoading={submitting} className="w-full justify-center">
              Send Reset Link
            </Button>
          </form>

          <Link href="/login" className="flex items-center justify-center gap-1 text-xs font-semibold text-[#0b4d8c] hover:underline">
            <ArrowLeft className="h-3.5 w-3.5" /> Back to Sign In
          </Link>
        </Card>
      </div>
    </div>
  );
}
