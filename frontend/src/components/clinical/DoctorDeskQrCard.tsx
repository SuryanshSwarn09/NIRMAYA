"use client";

import React, { useCallback, useEffect, useState } from "react";
import { QrCode, Scan, RefreshCw, Printer, ShieldOff, PhoneCall, CheckCircle2, XCircle, AlertCircle } from "lucide-react";
import { Badge, Button, Card } from "@/components/ui";
import { QrCameraScanner } from "@/components/common/QrCameraScanner";
import { generateQrSvgString } from "@/lib/qr";

export interface OpdSessionItem {
  id: string;
  patient_id: string;
  patient_name: string;
  patient_abha?: string | null;
  doctor_id: string;
  doctor_name: string;
  doctor_specialty?: string | null;
  doctor_verified: boolean;
  queue_token_no?: number | null;
  room_label: string;
  requested_by_role: string;
  status: string;
  expires_at?: string | null;
}

export function DoctorDeskQrCard({
  onActiveChange,
  onSessionsChange,
}: {
  onActiveChange?: (session: OpdSessionItem | null) => void;
  onSessionsChange?: (sessions: OpdSessionItem[]) => void;
}) {
  const [roomLabel, setRoomLabel] = useState("OPD Room 1");
  const [deskCode, setDeskCode] = useState<string | null>(null);
  const [deskSvg, setDeskSvg] = useState("");
  const [sessions, setSessions] = useState<OpdSessionItem[]>([]);
  const [scanOpen, setScanOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadState = useCallback(async () => {
    try {
      const [qrRes, sesRes] = await Promise.all([
        fetch("/api/v1/opd/qr/doctor/current", { credentials: "include" }),
        fetch("/api/v1/opd/sessions/active", { credentials: "include" }),
      ]);
      if (qrRes.ok) {
        const j = await qrRes.json();
        if (j.data) {
          setDeskCode(j.data.short_code);
          setRoomLabel(j.data.room_label || "OPD Room 1");
        }
      }
      if (sesRes.ok) {
        const j = await sesRes.json();
        const list: OpdSessionItem[] = Array.isArray(j.data) ? j.data : [];
        setSessions(list);
        if (onSessionsChange) {
          onSessionsChange(list);
        }
        if (onActiveChange) {
          onActiveChange(list.find((s) => s.status === "in_consultation") || null);
        }
      }
    } catch {
      /* ignore transient poll failure */
    }
  }, [onActiveChange, onSessionsChange]);

  useEffect(() => {
    loadState();
    const t = setInterval(loadState, 5000);
    return () => clearInterval(t);
  }, [loadState]);

  const rotateQr = async () => {
    setBusy(true);
    setError(null);
    try {
      const resp = await fetch("/api/v1/opd/qr/doctor/rotate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify({ room_label: roomLabel }),
      });
      const json = await resp.json();
      if (!resp.ok) {
        setError(json.message || "Failed to generate Desk QR.");
        return;
      }
      setDeskCode(json.data.short_code);
      setDeskSvg(await generateQrSvgString(json.data.qr_payload, { width: 180, margin: 1 }));
    } finally {
      setBusy(false);
    }
  };

  const revokeQr = async () => {
    setBusy(true);
    try {
      await fetch("/api/v1/opd/qr/doctor/revoke", { method: "DELETE", credentials: "include" });
      setDeskCode(null);
      setDeskSvg("");
    } finally {
      setBusy(false);
    }
  };

  const handleScanPatient = async (payload: { qr_payload?: string; short_code?: string }) => {
    const resp = await fetch("/api/v1/opd/qr/scan-patient", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      credentials: "include",
      body: JSON.stringify({ ...payload, room_label: roomLabel }),
    });
    const json = await resp.json();
    if (!resp.ok) throw new Error(json.message || json.detail || "Invalid patient QR.");
    await loadState();
  };

  const act = async (id: string, action: "call" | "confirm" | "deny" | "end") => {
    const resp = await fetch(`/api/v1/opd/sessions/${id}/${action}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      credentials: "include",
      body: action === "call" ? JSON.stringify({ room_label: roomLabel }) : undefined,
    });
    if (!resp.ok) {
      const json = await resp.json().catch(() => ({}));
      setError(json.message || `Action '${action}' failed.`);
    }
    await loadState();
  };

  const activeConsult = sessions.find((s) => s.status === "in_consultation");

  return (
    <Card variant="elevated" className="p-5 space-y-4 border border-[#d1d5db]">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2 text-sm font-semibold text-[#0b4d8c]">
          <QrCode className="h-4 w-4" />
          <span>OPD QR Check-In &amp; Mutual Handshake</span>
        </div>
        <Button type="button" variant="primary" size="sm" onClick={() => setScanOpen(true)}>
          <Scan className="h-3.5 w-3.5 mr-1" />
          Scan Patient QR
        </Button>
      </div>

      {error && (
        <div className="flex items-center gap-2 p-2.5 rounded-[8px] border border-[#fecaca] bg-[#fef2f2] text-xs text-[#991b1b]">
          <AlertCircle className="h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {activeConsult && (
        <div className="rounded-[8px] border border-[#a7f3d0] bg-[#ecfdf5] p-3 flex flex-wrap items-center justify-between gap-2 text-xs text-[#065f46]">
          <div className="flex items-center gap-2 font-semibold">
            <CheckCircle2 className="h-4 w-4" />
            <span>Currently Seeing: {activeConsult.patient_name} ({activeConsult.room_label})</span>
          </div>
          <Button type="button" variant="outline" size="sm" onClick={() => act(activeConsult.id, "end")}>
            End Consultation
          </Button>
        </div>
      )}

      <div className="grid sm:grid-cols-2 gap-4 items-start">
        <div className="rounded-[8px] border border-[#e5e7eb] p-3 space-y-3 text-xs">
          <div className="flex flex-col sm:flex-row sm:items-center gap-2">
            <input
              value={roomLabel}
              onChange={(e) => setRoomLabel(e.target.value)}
              className="w-full sm:flex-1 h-9 sm:h-8 px-2.5 rounded border border-[#d1d5db] text-xs"
              placeholder="OPD Room 1"
            />
            <Button type="button" variant="outline" size="sm" isLoading={busy} onClick={rotateQr} className="w-full sm:w-auto justify-center">
              <RefreshCw className="h-3 w-3 mr-1" />
              {deskCode ? "Rotate" : "Generate"}
            </Button>
          </div>
          {deskSvg ? (
            <div className="flex flex-col items-center gap-2 py-2">
              <div className="max-w-[180px] overflow-hidden" dangerouslySetInnerHTML={{ __html: deskSvg }} />
              <div className="font-mono text-lg font-bold tracking-[0.2em] text-[#0b4d8c]">{deskCode}</div>
              <div className="flex flex-wrap justify-center gap-2">
                <Button type="button" variant="outline" size="sm" onClick={() => window.print()}>
                  <Printer className="h-3 w-3 mr-1" />Print
                </Button>
                <Button type="button" variant="outline" size="sm" onClick={revokeQr}>
                  <ShieldOff className="h-3 w-3 mr-1" />Revoke
                </Button>
              </div>
            </div>
          ) : (
            <div className="text-[#6b7280] space-y-1">
              {deskCode ? (
                <p>Active Desk Code: <strong className="font-mono text-[#0b4d8c]">{deskCode}</strong>. Click Rotate to display a fresh printable QR.</p>
              ) : (
                <p>No active Desk QR yet. Click Generate to issue a shift QR code.</p>
              )}
              {deskCode && (
                <Button type="button" variant="outline" size="sm" onClick={revokeQr}>
                  <ShieldOff className="h-3 w-3 mr-1" />Revoke Active QR
                </Button>
              )}
            </div>
          )}
        </div>

        <div className="space-y-2 text-xs">
          <div className="font-semibold text-[#111827]">Live Queue &amp; Handshakes ({sessions.length})</div>
          {sessions.length === 0 ? (
            <p className="text-[#6b7280]">No patients checked in yet.</p>
          ) : (
            sessions.map((s) => (
              <div key={s.id} className="rounded-[8px] border border-[#e5e7eb] p-2.5 flex flex-wrap items-center justify-between gap-2">
                <div>
                  <div className="font-semibold text-[#111827]">
                    #{s.queue_token_no ?? "-"} {s.patient_name}
                  </div>
                  <Badge variant={s.status === "in_consultation" ? "emerald" : "default"} size="sm">
                    {s.status.replace("_", " ")}
                  </Badge>
                </div>
                <div className="flex gap-1">
                  {s.status === "checked_in" && (
                    <Button type="button" variant="primary" size="sm" onClick={() => act(s.id, "call")}>
                      <PhoneCall className="h-3 w-3 mr-1" />Call
                    </Button>
                  )}
                  {s.status === "awaiting_confirmation" && s.requested_by_role === "patient" && (
                    <>
                      <Button type="button" variant="primary" size="sm" onClick={() => act(s.id, "confirm")}>
                        <CheckCircle2 className="h-3 w-3 mr-1" />Confirm
                      </Button>
                      <Button type="button" variant="outline" size="sm" onClick={() => act(s.id, "deny")}>
                        <XCircle className="h-3 w-3" />
                      </Button>
                    </>
                  )}
                  {s.status === "in_consultation" && (
                    <Button type="button" variant="outline" size="sm" onClick={() => act(s.id, "end")}>End</Button>
                  )}
                </div>
              </div>
            ))
          )}
        </div>
      </div>

      <QrCameraScanner
        isOpen={scanOpen}
        title="Scan Patient 2-Minute QR"
        onClose={() => setScanOpen(false)}
        onScan={handleScanPatient}
      />
    </Card>
  );
}
