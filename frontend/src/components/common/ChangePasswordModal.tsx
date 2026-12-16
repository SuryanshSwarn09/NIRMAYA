"use client";

import React, { useState } from "react";
import { X, Lock, CheckCircle2, AlertCircle } from "lucide-react";
import { Button } from "@/components/ui";
import { useAuth } from "@/context/AuthContext";

interface ChangePasswordModalProps {
  isOpen: boolean;
  onClose: () => void;
}

export function ChangePasswordModal({ isOpen, onClose }: ChangePasswordModalProps) {
  const { changePassword } = useAuth();
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [done, setDone] = useState(false);

  if (!isOpen) return null;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    if (newPassword.length < 8) {
      setError("New password must be at least 8 characters.");
      return;
    }
    if (newPassword !== confirmPassword) {
      setError("New passwords do not match.");
      return;
    }
    setSaving(true);
    const res = await changePassword(currentPassword, newPassword);
    setSaving(false);
    if (!res.ok) {
      setError(res.error || "Failed to update password.");
      return;
    }
    setDone(true);
    setCurrentPassword("");
    setNewPassword("");
    setConfirmPassword("");
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
      <div className="w-full max-w-md rounded-[10px] border border-[#e5e7eb] bg-white p-6 shadow-xl space-y-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2 text-sm font-semibold text-[#0b4d8c]">
            <Lock className="h-4 w-4" />
            <span>Change Password</span>
          </div>
          <button type="button" onClick={onClose} aria-label="Close" className="text-[#6b7280] hover:text-[#111827] cursor-pointer">
            <X className="h-4 w-4" />
          </button>
        </div>

        {done ? (
          <div className="space-y-3">
            <div className="flex items-center gap-2 rounded-[8px] border border-[#a7f3d0] bg-[#ecfdf5] p-3 text-xs text-[#065f46]">
              <CheckCircle2 className="h-4 w-4 shrink-0" />
              <span>Password updated successfully.</span>
            </div>
            <Button type="button" variant="primary" className="w-full justify-center" onClick={() => { setDone(false); onClose(); }}>
              Close
            </Button>
          </div>
        ) : (
          <form onSubmit={handleSubmit} className="space-y-3">
            {error && (
              <div className="flex items-center gap-2 rounded-[8px] border border-[#fecaca] bg-[#fef2f2] p-2.5 text-xs text-[#991b1b]">
                <AlertCircle className="h-4 w-4 shrink-0" />
                <span>{error}</span>
              </div>
            )}
            <input
              type="password"
              required
              placeholder="Current password"
              value={currentPassword}
              onChange={(e) => setCurrentPassword(e.target.value)}
              className="w-full h-10 px-3 rounded-[8px] border border-[#d1d5db] text-sm"
            />
            <input
              type="password"
              required
              minLength={8}
              placeholder="New password (min 8 chars)"
              value={newPassword}
              onChange={(e) => setNewPassword(e.target.value)}
              className="w-full h-10 px-3 rounded-[8px] border border-[#d1d5db] text-sm"
            />
            <input
              type="password"
              required
              minLength={8}
              placeholder="Confirm new password"
              value={confirmPassword}
              onChange={(e) => setConfirmPassword(e.target.value)}
              className="w-full h-10 px-3 rounded-[8px] border border-[#d1d5db] text-sm"
            />
            <Button type="submit" variant="primary" isLoading={saving} className="w-full justify-center">
              Update Password
            </Button>
          </form>
        )}
      </div>
    </div>
  );
}
