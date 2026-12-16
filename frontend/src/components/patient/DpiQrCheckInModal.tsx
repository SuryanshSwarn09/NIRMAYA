"use client";

import React, { useEffect, useState, useCallback } from "react";
import { X, ShieldCheck, Clock, RefreshCw, AlertCircle } from "lucide-react";
import { Button } from "@/components/ui";
import { generateQrSvgString } from "@/lib/qr";

interface DpiQrCheckInModalProps {
  isOpen: boolean;
  onClose: () => void;
  patientName: string;
  abhaNumber?: string;
  abhaAddress?: string;
  patientId?: string;
}

export function DpiQrCheckInModal({
  isOpen,
  onClose,
  patientName,
  abhaNumber,
  abhaAddress,
}: DpiQrCheckInModalProps) {
  const [svg, setSvg] = useState("");
  const [shortCode, setShortCode] = useState("");
  const [secondsLeft, setSecondsLeft] = useState(0);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const mint = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const resp = await fetch("/api/v1/opd/qr/patient/mint", {
        method: "POST",
        credentials: "include",
      });
      const json = await resp.json();
      if (!resp.ok) {
        setError(json.message || "Unable to generate check-in QR.");
        return;
      }
      const markup = await generateQrSvgString(json.data.qr_payload, { width: 220, margin: 1 });
      setSvg(markup);
      setShortCode(json.data.short_code);
      setSecondsLeft(json.data.ttl_seconds || 120);
    } catch {
      setError("Network error while minting check-in QR.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (!isOpen) return;
    mint();
  }, [isOpen, mint]);

  useEffect(() => {
    if (!isOpen || secondsLeft <= 0) return;
    const t = setInterval(() => setSecondsLeft((s) => (s > 0 ? s - 1 : 0)), 1000);
    return () => clearInterval(t);
  }, [isOpen, secondsLeft]);

  if (!isOpen) return null;

  const mins = Math.floor(secondsLeft / 60);
  const secs = secondsLeft % 60;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/75">
      <div className="relative w-full max-w-sm rounded-[14px] bg-white border border-[#e5e7eb] shadow-xl p-6 space-y-4">
        <button
          type="button"
          onClick={onClose}
          aria-label="Close"
          className="absolute top-4 right-4 p-1.5 rounded-full hover:bg-[#f3f4f6] text-[#6b7280] cursor-pointer"
        >
          <X className="h-5 w-5" />
        </button>

        <div className="text-center space-y-1">
          <div className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full bg-[#ecfdf5] border border-[#a7f3d0] text-xs font-semibold text-[#065f46]">
            <ShieldCheck className="h-3.5 w-3.5" />
            <span>Single-Use OPD Check-In QR</span>
          </div>
          <h3 className="text-lg font-bold text-[#111827]">Show to Your Doctor</h3>
          <p className="text-xs text-[#6b7280]">Expires in 2 minutes and burns on scan to prevent reuse.</p>
        </div>

        {error && (
          <div className="flex items-center gap-2 p-2.5 rounded-[8px] border border-[#fecaca] bg-[#fef2f2] text-xs text-[#991b1b]">
            <AlertCircle className="h-4 w-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        <div className="p-4 rounded-[12px] border-2 border-[#111827] bg-white text-center space-y-3">
          {svg && secondsLeft > 0 ? (
            <div className="mx-auto w-[220px] h-[220px] flex items-center justify-center" dangerouslySetInnerHTML={{ __html: svg }} />
          ) : (
            <div className="mx-auto w-[220px] h-[220px] flex items-center justify-center bg-[#f9fafb] text-xs text-[#6b7280] rounded">
              {loading ? "Generating QR..." : "QR Expired — Tap Refresh"}
            </div>
          )}

          {shortCode && secondsLeft > 0 && (
            <div className="space-y-0.5">
              <div className="text-[11px] text-[#6b7280]">Manual Handshake Code</div>
              <div className="font-mono text-xl font-bold tracking-[0.25em] text-[#0b4d8c]">{shortCode}</div>
            </div>
          )}

          <div className="text-xs text-[#374151]">
            <div className="font-semibold">{patientName}</div>
            {abhaNumber && <div className="font-mono text-[#6b7280]">{abhaNumber}</div>}
            {abhaAddress && <div className="text-[#6b7280]">{abhaAddress}</div>}
          </div>
        </div>

        <div className="flex items-center justify-between text-xs text-[#6b7280]">
          <span className="inline-flex items-center gap-1 font-mono">
            <Clock className="h-3.5 w-3.5" />
            {mins}:{secs < 10 ? "0" : ""}{secs}
          </span>
          <Button type="button" variant="outline" size="sm" isLoading={loading} onClick={mint}>
            <RefreshCw className="h-3.5 w-3.5 mr-1" />
            Refresh QR
          </Button>
        </div>
      </div>
    </div>
  );
}
