"use client";

import React, { useCallback, useEffect, useState } from "react";
import { QrCode, Scan, CheckCircle2, XCircle, AlertCircle } from "lucide-react";
import { Badge, Button, Card } from "@/components/ui";
import { QrCameraScanner } from "@/components/common/QrCameraScanner";
import { DpiQrCheckInModal } from "./DpiQrCheckInModal";
import type { OpdSessionItem } from "@/components/clinical/DoctorDeskQrCard";

export function PatientOpdCheckInCard({ patientName, abhaNumber }: { patientName: string; abhaNumber?: string }) {
  const [sessions, setSessions] = useState<OpdSessionItem[]>([]);
  const [showQr, setShowQr] = useState(false);
  const [scanOpen, setScanOpen] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      const resp = await fetch("/api/v1/opd/sessions/active", { credentials: "include" });
      if (resp.ok) {
        const json = await resp.json();
        setSessions(Array.isArray(json.data) ? json.data : []);
      }
    } catch {
      /* ignore transient poll failure */
    }
  }, []);

  useEffect(() => {
    load();
    const t = setInterval(load, 5000);
    return () => clearInterval(t);
  }, [load]);

  const handleScanDoctor = async (payload: { qr_payload?: string; short_code?: string }) => {
    const resp = await fetch("/api/v1/opd/qr/scan-doctor", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      credentials: "include",
      body: JSON.stringify(payload),
    });
    const json = await resp.json();
    if (!resp.ok) throw new Error(json.message || json.detail || "Invalid or revoked doctor QR.");
    await load();
  };

  const act = async (id: string, action: "confirm" | "deny" | "end") => {
    setError(null);
    const resp = await fetch(`/api/v1/opd/sessions/${id}/${action}`, {
      method: "POST",
      credentials: "include",
    });
    if (!resp.ok) {
      const json = await resp.json().catch(() => ({}));
      setError(json.message || `Action '${action}' failed.`);
    }
    await load();
  };

  return (
    <Card variant="elevated" className="p-5 space-y-4 border border-[#d1d5db]">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2 text-sm font-semibold text-[#0b4d8c]">
          <QrCode className="h-4 w-4" />
          <span>OPD Check-In &amp; Active Doctor Handshake</span>
        </div>
        <div className="flex gap-2">
          <Button type="button" variant="outline" size="sm" onClick={() => setShowQr(true)}>
            <QrCode className="h-3.5 w-3.5 mr-1" />My 2-Min QR
          </Button>
          <Button type="button" variant="primary" size="sm" onClick={() => setScanOpen(true)}>
            <Scan className="h-3.5 w-3.5 mr-1" />Scan Doctor QR
          </Button>
        </div>
      </div>

      {error && (
        <div className="flex items-center gap-2 p-2.5 rounded-[8px] border border-[#fecaca] bg-[#fef2f2] text-xs text-[#991b1b]">
          <AlertCircle className="h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {sessions.length === 0 ? (
        <p className="text-xs text-[#6b7280]">
          Not checked into any OPD yet. Scan your doctor&apos;s room QR or show your 2-minute QR code.
        </p>
      ) : (
        <div className="space-y-2.5">
          {sessions.map((s) => (
            <div
              key={s.id}
              className={`rounded-[8px] border p-3 flex flex-wrap items-center justify-between gap-3 text-xs ${
                s.status === "in_consultation"
                  ? "border-[#a7f3d0] bg-[#ecfdf5] text-[#065f46]"
                  : s.status === "awaiting_confirmation"
                  ? "border-[#fde68a] bg-[#fffbeb] text-[#92400e]"
                  : "border-[#e5e7eb] bg-white text-[#111827]"
              }`}
            >
              <div className="space-y-0.5">
                <div className="font-semibold flex items-center gap-1.5">
                  <span>
                    {s.status === "in_consultation"
                      ? `Currently Seen By ${s.doctor_name}`
                      : s.status === "awaiting_confirmation"
                      ? `Confirm Visit with ${s.doctor_name}?`
                      : `Waiting in Queue — Token #${s.queue_token_no ?? "-"} (${s.doctor_name})`}
                  </span>
                  <Badge variant={s.doctor_verified ? "emerald" : "default"} size="sm">
                    {s.doctor_verified ? "Verified" : "Unverified"}
                  </Badge>
                </div>
                <div>{s.doctor_specialty || "OPD"} &bull; {s.room_label}</div>
              </div>
              <div className="flex gap-1.5">
                {s.status === "awaiting_confirmation" && s.requested_by_role === "doctor" && (
                  <>
                    <Button type="button" variant="primary" size="sm" onClick={() => act(s.id, "confirm")}>
                      <CheckCircle2 className="h-3 w-3 mr-1" />Confirm
                    </Button>
                    <Button type="button" variant="outline" size="sm" onClick={() => act(s.id, "deny")}>
                      <XCircle className="h-3 w-3 mr-1" />Not Me
                    </Button>
                  </>
                )}
                {s.status === "in_consultation" && (
                  <Button type="button" variant="outline" size="sm" onClick={() => act(s.id, "end")}>End Visit</Button>
                )}
              </div>
            </div>
          ))}
        </div>
      )}

      <DpiQrCheckInModal
        isOpen={showQr}
        onClose={() => setShowQr(false)}
        patientName={patientName}
        abhaNumber={abhaNumber}
      />

      <QrCameraScanner
        isOpen={scanOpen}
        title="Scan Doctor's OPD Room QR"
        onClose={() => setScanOpen(false)}
        onScan={handleScanDoctor}
      />
    </Card>
  );
}
