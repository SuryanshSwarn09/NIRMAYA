"use client";

import React, { useState, useEffect } from "react";
import { ShieldCheck, RefreshCw, Globe, KeyRound, CheckCircle2, AlertCircle, Server } from "lucide-react";

export interface AbdmGatewayStatus {
  status: string;
  gateway_url: string;
  cm_id: string;
  sandbox_mode: boolean;
  is_authenticated: boolean;
  token_expiry_seconds: number | null;
  rsa_key_configured: boolean;
  last_verified_at?: string;
}

interface AbdmGatewayStatusCardProps {
  className?: string;
}

export function AbdmGatewayStatusCard({ className = "" }: AbdmGatewayStatusCardProps) {
  const [status, setStatus] = useState<AbdmGatewayStatus | null>(null);
  const [loading, setLoading] = useState(false);
  const [refreshSuccess, setRefreshSuccess] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const fetchStatus = async () => {
    try {
      setLoading(true);
      setErrorMsg(null);
      const res = await fetch("/api/v1/abdm/status");
      if (res.ok) {
        const body = await res.json();
        if (body.success && body.data) {
          setStatus(body.data);
          return;
        }
      }
      setStatus(null);
      setErrorMsg(
        res.status === 503
          ? "ABDM Gateway integration is disabled in pilot mode (ABDM_LIVE_ENABLED=false)."
          : `Unable to retrieve ABDM Gateway status (HTTP ${res.status}).`
      );
    } catch {
      setStatus(null);
      setErrorMsg("Unable to reach ABDM Gateway status endpoint.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchStatus();
  }, []);

  const handleRefresh = async () => {
    setLoading(true);
    setRefreshSuccess(false);
    setErrorMsg(null);
    try {
      const res = await fetch("/api/v1/abdm/sessions/refresh", {
        method: "POST",
      });
      if (res.ok) {
        const body = await res.json();
        if (body.success && body.data) {
          setStatus(body.data);
          setRefreshSuccess(true);
          setTimeout(() => setRefreshSuccess(false), 3000);
          return;
        }
      }
      setErrorMsg(
        res.status === 503
          ? "ABDM Gateway token refresh is disabled in pilot mode (ABDM_LIVE_ENABLED=false)."
          : `Token refresh failed (HTTP ${res.status}).`
      );
    } catch {
      setErrorMsg("Network error while refreshing ABDM Gateway token.");
    } finally {
      setLoading(false);
    }
  };

  const formatExpiry = (seconds: number | null) => {
    if (seconds === null) return "Expired / None";
    const mins = Math.floor(seconds / 60);
    const secs = seconds % 60;
    return `${mins}m ${secs}s`;
  };

  return (
    <div className={`bg-white border border-[#e5e7eb] rounded-[8px] p-5 shadow-xs ${className}`}>
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-3 pb-4 border-b border-[#f3f4f6]">
        <div className="flex items-center space-x-3 min-w-0">
          <div className="w-9 h-9 rounded-[6px] bg-[#f8fafc] border border-[#e2e8f0] flex items-center justify-center text-[#0f172a] shrink-0">
            <Server className="w-4 h-4" />
          </div>
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-2">
              <h3 className="text-sm font-semibold text-[#111827]">
                ABDM National Gateway Node
              </h3>
              <span className="inline-flex items-center px-2 py-0.5 rounded-[6px] text-xs font-medium bg-[#fff4e5] text-[#b45309] border border-[#fed7aa]">
                {status ? (status.sandbox_mode ? "Sandbox (sbx)" : "Production") : "Offline / Pilot"}
              </span>
            </div>
            <p className="text-xs text-[#6b7280]">
              External ABDM Interoperability Bridge (Sandbox Preview)
            </p>
          </div>
        </div>

        <button
          onClick={handleRefresh}
          disabled={loading}
          aria-label="Refresh gateway session token"
          className="inline-flex items-center space-x-1.5 px-3 py-1.5 text-xs font-medium text-[#111827] bg-[#f9fafb] hover:bg-[#f3f4f6] border border-[#d1d5db] rounded-[8px] transition-colors disabled:opacity-50 shrink-0 whitespace-nowrap"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? "animate-spin text-[#0284c7]" : ""}`} />
          <span>{loading ? "Refreshing..." : "Refresh Token"}</span>
        </button>
      </div>

      {errorMsg && (
        <div className="mt-3 p-2.5 rounded-[6px] bg-[#fff4e5] border border-[#fed7aa] flex items-center space-x-2 text-xs text-[#b45309]">
          <AlertCircle className="w-3.5 h-3.5 shrink-0" />
          <span>{errorMsg}</span>
        </div>
      )}

      {refreshSuccess && (
        <div className="mt-3 p-2.5 rounded-[6px] bg-[#f0fdf4] border border-[#bbf7d0] flex items-center space-x-2 text-xs text-[#166534]">
          <CheckCircle2 className="w-3.5 h-3.5 shrink-0" />
          <span>ABDM Gateway session token refreshed.</span>
        </div>
      )}

      {/* Grid of indicators */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 mt-4">
        {/* Gateway Connectivity */}
        <div className="p-3 rounded-[6px] bg-[#f9fafb] border border-[#f3f4f6] min-w-0">
          <div className="flex items-center justify-between">
            <span className="text-xs text-[#6b7280]">Gateway Connection</span>
            <Globe className="w-3.5 h-3.5 text-[#6b7280]" />
          </div>
          <div className="mt-2 flex items-center space-x-1.5">
            <span className={`w-2 h-2 rounded-full ${status ? "bg-[#10b981]" : "bg-[#9ca3af]"}`} />
            <span className="text-xs font-semibold text-[#111827] uppercase tracking-wide">
              {status?.status || "Offline"}
            </span>
          </div>
          <p className="text-[11px] text-[#9ca3af] mt-1 font-mono truncate">
            {status?.gateway_url || "Not connected"}
          </p>
        </div>

        {/* Session Token */}
        <div className="p-3 rounded-[6px] bg-[#f9fafb] border border-[#f3f4f6] min-w-0">
          <div className="flex items-center justify-between">
            <span className="text-xs text-[#6b7280]">Bearer Token (JWT)</span>
            <KeyRound className="w-3.5 h-3.5 text-[#6b7280]" />
          </div>
          <div className="mt-2 flex items-center space-x-1.5">
            {status?.is_authenticated ? (
              <span className="inline-flex items-center px-1.5 py-0.5 rounded-[6px] text-[11px] font-medium bg-[#ecfdf5] text-[#065f46]">
                Active
              </span>
            ) : (
              <span className="inline-flex items-center px-1.5 py-0.5 rounded-[6px] text-[11px] font-medium bg-[#fef2f2] text-[#991b1b]">
                Inactive
              </span>
            )}
          </div>
          <p className="text-[11px] text-[#6b7280] mt-1 font-mono">
            TTL: {formatExpiry(status?.token_expiry_seconds ?? null)}
          </p>
        </div>

        {/* Consent Manager */}
        <div className="p-3 rounded-[6px] bg-[#f9fafb] border border-[#f3f4f6] min-w-0">
          <div className="flex items-center justify-between">
            <span className="text-xs text-[#6b7280]">Consent Manager (CM)</span>
            <ShieldCheck className="w-3.5 h-3.5 text-[#6b7280]" />
          </div>
          <div className="mt-2">
            <span className="text-xs font-semibold font-mono text-[#111827]">
              {status?.cm_id || "—"}
            </span>
          </div>
          <p className="text-[11px] text-[#6b7280] mt-1">
            {status ? "Sandbox Gateway" : "Not configured"}
          </p>
        </div>

        {/* RSA-2048 Encryption */}
        <div className="p-3 rounded-[6px] bg-[#f9fafb] border border-[#f3f4f6] min-w-0">
          <div className="flex items-center justify-between">
            <span className="text-xs text-[#6b7280]">RSA-2048 Demographic</span>
            {status?.rsa_key_configured ? (
              <CheckCircle2 className="w-3.5 h-3.5 text-[#10b981]" />
            ) : (
              <AlertCircle className="w-3.5 h-3.5 text-[#9ca3af]" />
            )}
          </div>
          <div className="mt-2">
            <span className="inline-flex items-center px-1.5 py-0.5 rounded-[6px] text-[11px] font-medium bg-[#f3f4f6] text-[#374151]">
              {status?.rsa_key_configured ? "RSA-OAEP-256" : "Unconfigured"}
            </span>
          </div>
          <p className="text-[11px] text-[#6b7280] mt-1">
            Sandbox Target
          </p>
        </div>
      </div>
    </div>
  );
}
