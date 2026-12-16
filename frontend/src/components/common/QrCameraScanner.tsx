"use client";

import React, { useEffect, useId, useRef, useState } from "react";
import { Html5Qrcode } from "html5-qrcode";
import { Camera, Keyboard, X, AlertCircle } from "lucide-react";
import { Button } from "@/components/ui";

interface QrCameraScannerProps {
  isOpen: boolean;
  title: string;
  onClose: () => void;
  onScan: (result: { qr_payload?: string; short_code?: string }) => Promise<void>;
}

export function QrCameraScanner({ isOpen, title, onClose, onScan }: QrCameraScannerProps) {
  const [mode, setMode] = useState<"camera" | "code">("camera");
  const [shortCode, setShortCode] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const scannerRef = useRef<Html5Qrcode | null>(null);
  const regionId = useId().replace(/:/g, "");

  useEffect(() => {
    if (!isOpen || mode !== "camera") return;
    let active = true;
    const qr = new Html5Qrcode(`qr-${regionId}`);
    scannerRef.current = qr;
    setError(null);

    qr.start(
      { facingMode: "environment" },
      { fps: 10, qrbox: { width: 220, height: 220 } },
      async (decoded) => {
        if (!active) return;
        active = false;
        try {
          await qr.stop();
        } catch {
          /* ignore stop race */
        }
        setBusy(true);
        try {
          await onScan({ qr_payload: decoded });
          onClose();
        } catch (err) {
          setError(err instanceof Error ? err.message : "Scan rejected.");
          setBusy(false);
        }
      },
      () => undefined
    ).catch(() => {
      if (active) setError("Camera unavailable or permission denied. Use the 6-digit code tab.");
    });

    return () => {
      active = false;
      if (scannerRef.current?.isScanning) {
        scannerRef.current.stop().catch(() => undefined);
      }
      scannerRef.current = null;
    };
  }, [isOpen, mode, regionId, onScan, onClose]);

  if (!isOpen) return null;

  const submitCode = async (e: React.FormEvent) => {
    e.preventDefault();
    const cleaned = shortCode.replace(/\D/g, "").slice(0, 6);
    if (cleaned.length !== 6) {
      setError("Enter the 6-digit code shown beneath the QR.");
      return;
    }
    setBusy(true);
    setError(null);
    try {
      await onScan({ short_code: cleaned });
      setShortCode("");
      onClose();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Code rejected.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 p-4">
      <div className="w-full max-w-sm rounded-[12px] border border-[#e5e7eb] bg-white p-5 space-y-4 shadow-xl">
        <div className="flex items-center justify-between">
          <h3 className="text-sm font-semibold text-[#0b4d8c]">{title}</h3>
          <button type="button" onClick={onClose} aria-label="Close" className="text-[#6b7280] cursor-pointer">
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="grid grid-cols-2 gap-1 p-1 bg-[#f0f6ff] rounded-[8px] border border-[#0b4d8c]/20 text-xs">
          <button
            type="button"
            onClick={() => { setMode("camera"); setError(null); }}
            className={`py-1.5 rounded-[6px] flex items-center justify-center gap-1 cursor-pointer ${mode === "camera" ? "bg-[#0b4d8c] text-white font-semibold" : "text-[#4b5563]"}`}
          >
            <Camera className="h-3.5 w-3.5" />
            Camera Scan
          </button>
          <button
            type="button"
            onClick={() => { setMode("code"); setError(null); }}
            className={`py-1.5 rounded-[6px] flex items-center justify-center gap-1 cursor-pointer ${mode === "code" ? "bg-[#0b4d8c] text-white font-semibold" : "text-[#4b5563]"}`}
          >
            <Keyboard className="h-3.5 w-3.5" />
            6-Digit Code
          </button>
        </div>

        {error && (
          <div className="flex items-center gap-2 rounded-[8px] border border-[#fecaca] bg-[#fef2f2] p-2.5 text-xs text-[#991b1b]">
            <AlertCircle className="h-4 w-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        {mode === "camera" ? (
          <div id={`qr-${regionId}`} className="w-full min-h-[240px] rounded-[8px] overflow-hidden border border-[#e5e7eb] bg-[#111827]" />
        ) : (
          <form onSubmit={submitCode} className="space-y-3">
            <input
              type="text"
              inputMode="numeric"
              maxLength={6}
              value={shortCode}
              onChange={(e) => setShortCode(e.target.value.replace(/\D/g, ""))}
              placeholder="000000"
              className="w-full h-11 text-center font-mono text-lg tracking-[0.4em] rounded-[8px] border border-[#d1d5db]"
            />
            <Button type="submit" variant="primary" isLoading={busy} className="w-full justify-center">
              Verify Code
            </Button>
          </form>
        )}
      </div>
    </div>
  );
}
