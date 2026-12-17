"use client";

import React, { useState } from "react";
import { Bug, X, CheckCircle2, AlertCircle } from "lucide-react";
import { Button } from "@/components/ui";

export function FeedbackButton() {
  const [open, setOpen] = useState(false);
  const [category, setCategory] = useState<"bug" | "ui" | "feature" | "other">("bug");
  const [message, setMessage] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [done, setDone] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    setError(null);
    try {
      const res = await fetch("/api/v1/feedback", {
        method: "POST",
        credentials: "include",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          category,
          message: message.trim(),
          page_path: typeof window !== "undefined" ? window.location.pathname : "",
        }),
      });
      const json = await res.json().catch(() => null);
      if (!res.ok) {
        setError(json?.message || "Please enter at least 5 characters.");
        return;
      }
      setDone(true);
      setMessage("");
      setTimeout(() => {
        setDone(false);
        setOpen(false);
      }, 1500);
    } catch {
      setError("Network error. Please retry.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <>
      <button
        type="button"
        onClick={() => setOpen(true)}
        className="fixed bottom-4 right-4 z-40 inline-flex items-center gap-1.5 rounded-full bg-[#0b4d8c] text-white text-xs font-semibold px-3.5 py-2 shadow-md hover:bg-[#083c6f] cursor-pointer"
        aria-label="Report bug or send feedback"
      >
        <Bug className="h-3.5 w-3.5" />
        <span>Feedback / Bug</span>
      </button>

      {open && (
        <div className="fixed inset-0 z-50 bg-black/40 flex items-end sm:items-center justify-center p-4">
          <div className="w-full max-w-md rounded-[12px] bg-white border border-[#e5e7eb] shadow-xl p-5 space-y-3">
            <div className="flex items-center justify-between">
              <h2 className="text-sm font-bold text-[#111827] flex items-center gap-1.5">
                <Bug className="h-4 w-4 text-[#0b4d8c]" />
                Send Pilot Feedback / Bug Report
              </h2>
              <button type="button" onClick={() => setOpen(false)} aria-label="Close" className="text-[#6b7280] hover:text-[#111827] cursor-pointer">
                <X className="h-4 w-4" />
              </button>
            </div>

            {done ? (
              <div className="p-3 rounded-[8px] bg-[#f0fdf4] border border-[#bbf7d0] text-xs text-[#166534] flex items-center gap-2">
                <CheckCircle2 className="h-4 w-4 shrink-0" />
                <span>Thank you — report saved for the pilot team.</span>
              </div>
            ) : (
              <form onSubmit={submit} className="space-y-3">
                {error && (
                  <div className="p-2.5 rounded-[8px] bg-[#fef2f2] border border-[#fecaca] text-xs text-[#991b1b] flex items-center gap-2">
                    <AlertCircle className="h-4 w-4 shrink-0" />
                    <span>{error}</span>
                  </div>
                )}
                <select
                  value={category}
                  onChange={(e) => setCategory(e.target.value as "bug" | "ui" | "feature" | "other")}
                  className="w-full h-9 px-3 rounded-[8px] border border-[#d1d5db] text-xs bg-white"
                >
                  <option value="bug">Bug / Error</option>
                  <option value="ui">UI / Mobile Issue</option>
                  <option value="feature">Feature Suggestion</option>
                  <option value="other">Other</option>
                </select>
                <textarea
                  required
                  minLength={5}
                  maxLength={2000}
                  rows={4}
                  value={message}
                  onChange={(e) => setMessage(e.target.value)}
                  placeholder="Describe what happened or what would help..."
                  className="w-full p-3 rounded-[8px] border border-[#d1d5db] text-xs"
                />
                <div className="flex justify-end gap-2">
                  <Button type="button" variant="outline" size="sm" onClick={() => setOpen(false)}>
                    Cancel
                  </Button>
                  <Button type="submit" variant="primary" size="sm" isLoading={submitting}>
                    Submit
                  </Button>
                </div>
              </form>
            )}
          </div>
        </div>
      )}
    </>
  );
}
