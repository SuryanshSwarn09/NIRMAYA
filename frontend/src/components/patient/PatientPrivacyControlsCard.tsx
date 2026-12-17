"use client";

import React, { useState, useCallback, useEffect } from "react";
import { Shield, Download, Trash2, RefreshCw, AlertCircle } from "lucide-react";
import { Card, CardTitle, CardDescription, Button } from "@/components/ui";
import { useAuth } from "@/context/AuthContext";
import { useAccessibility } from "@/context/AccessibilityContext";
import { formatIST } from "@/lib/date";

interface AccessLogItem {
  id: string;
  actor_name: string;
  actor_role: string;
  action: string;
  resource: string;
  created_at: string | null;
}

export function PatientPrivacyControlsCard() {
  const { logout } = useAuth();
  const { t } = useAccessibility();
  const [logs, setLogs] = useState<AccessLogItem[]>([]);
  const [loadingLogs, setLoadingLogs] = useState(false);
  const [exporting, setExporting] = useState(false);
  const [showDelete, setShowDelete] = useState(false);
  const [password, setPassword] = useState("");
  const [deleting, setDeleting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadLogs = useCallback(async () => {
    setLoadingLogs(true);
    setError(null);
    try {
      const res = await fetch("/api/v1/patients/me/access-log", { credentials: "include" });
      if (!res.ok) throw new Error("Failed to load access log");
      const json = await res.json();
      setLogs(Array.isArray(json?.data) ? json.data : []);
    } catch {
      setLogs([]);
    } finally {
      setLoadingLogs(false);
    }
  }, []);

  useEffect(() => {
    loadLogs();
  }, [loadLogs]);

  const handleExport = async () => {
    setExporting(true);
    setError(null);
    try {
      const res = await fetch("/api/v1/patients/me/export", { credentials: "include" });
      if (!res.ok) throw new Error("Export failed");
      const json = await res.json();
      const blob = new Blob([JSON.stringify(json.data ?? json, null, 2)], { type: "application/json" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `nirmaya-my-records-${new Date().toISOString().slice(0, 10)}.json`;
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not export records.");
    } finally {
      setExporting(false);
    }
  };

  const handleDelete = async (e: React.FormEvent) => {
    e.preventDefault();
    setDeleting(true);
    setError(null);
    try {
      const res = await fetch("/api/v1/patients/me", {
        method: "DELETE",
        credentials: "include",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ password }),
      });
      const json = await res.json().catch(() => null);
      if (!res.ok) {
        setError(json?.message || json?.detail || "Password verification failed.");
        return;
      }
      await logout();
      window.location.href = "/login";
    } catch {
      setError("Could not delete account. Please retry.");
    } finally {
      setDeleting(false);
    }
  };

  return (
    <Card variant="mockup" className="space-y-4">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 pb-3 border-b border-[#e5e7eb]">
        <div>
          <div className="flex items-center gap-2">
            <Shield className="h-4 w-4 text-[#0b4d8c]" />
            <CardTitle className="text-base">{t("privacy.controls_title", "Privacy & DPDP Data Controls")}</CardTitle>
          </div>
          <CardDescription className="mt-0.5">
            Review who accessed your records, download your data, or anonymize your account.
          </CardDescription>
        </div>
        <div className="flex items-center gap-2">
          <Button variant="outline" size="sm" onClick={loadLogs} disabled={loadingLogs}>
            <RefreshCw className={`h-3.5 w-3.5 mr-1 ${loadingLogs ? "animate-spin" : ""}`} />
            Refresh
          </Button>
          <Button variant="outline" size="sm" onClick={handleExport} disabled={exporting}>
            <Download className="h-3.5 w-3.5 mr-1" />
            {exporting ? "Exporting..." : "Export JSON"}
          </Button>
        </div>
      </div>

      {error && (
        <div className="p-2.5 rounded-[8px] bg-[#fef2f2] border border-[#fecaca] text-xs text-[#991b1b] flex items-center gap-2">
          <AlertCircle className="h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      <div className="space-y-2">
        <div className="text-xs font-semibold text-[#111827]">Who Viewed My Record</div>
        {logs.length === 0 ? (
          <p className="text-xs text-[#6b7280] py-2">
            No third-party access events recorded yet.
          </p>
        ) : (
          <div className="divide-y divide-[#e5e7eb] border border-[#e5e7eb] rounded-[8px] max-h-48 overflow-y-auto">
            {logs.map((row) => (
              <div key={row.id} className="px-3 py-2 text-xs flex items-center justify-between gap-2">
                <div>
                  <span className="font-semibold text-[#111827]">{row.actor_name}</span>{" "}
                  <span className="text-[#6b7280]">({row.actor_role})</span>
                  <div className="text-[11px] text-[#6b7280]">{row.action} • {row.resource}</div>
                </div>
                <span className="text-[11px] font-mono text-[#6b7280] shrink-0">
                  {formatIST(row.created_at)}
                </span>
              </div>
            ))}
          </div>
        )}
      </div>

      <div className="pt-3 border-t border-[#e5e7eb]">
        {!showDelete ? (
          <button
            type="button"
            onClick={() => setShowDelete(true)}
            className="text-xs font-semibold text-[#b91c1c] hover:underline flex items-center gap-1 cursor-pointer"
          >
            <Trash2 className="h-3.5 w-3.5" />
            Delete My Account
          </button>
        ) : (
          <form onSubmit={handleDelete} className="space-y-2 p-3 rounded-[8px] bg-[#fef2f2] border border-[#fecaca]">
            <p className="text-xs text-[#991b1b] font-medium">
              Enter your current password to permanently anonymize and deactivate this account.
            </p>
            <div className="flex flex-col sm:flex-row gap-2">
              <input
                type="password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="Confirm password"
                className="flex-1 px-3 py-1.5 text-xs bg-white border border-[#fca5a5] rounded-[6px]"
              />
              <Button type="submit" variant="outline" size="sm" disabled={deleting} className="border-[#b91c1c] text-[#b91c1c]">
                {deleting ? "Deleting..." : "Confirm Delete"}
              </Button>
              <Button type="button" variant="outline" size="sm" onClick={() => { setShowDelete(false); setPassword(""); }}>
                Cancel
              </Button>
            </div>
          </form>
        )}
      </div>
    </Card>
  );
}
