"use client";

import React, { useEffect, useState, useCallback } from "react";
import { Pill, Search, Lock, LogOut, RefreshCw, CheckCircle2, AlertTriangle } from "lucide-react";
import { Button, Badge, Card } from "@/components/ui";
import { PharmacyDispenseModal } from "@/components/clinical/PharmacyDispenseModal";
import { ChangePasswordModal } from "@/components/common/ChangePasswordModal";
import { useAuth } from "@/context/AuthContext";
import type { MedicationDispense, MedicationRequest } from "@/lib/api";

export default function PharmacyPortalPage() {
  const { user, logout } = useAuth();
  const [patientIdQuery, setPatientIdQuery] = useState("");
  const [prescriptions, setPrescriptions] = useState<MedicationRequest[]>([]);
  const [queueItems, setQueueItems] = useState<
    {
      id: string;
      patient_id: string;
      patient_name: string;
      doctor_name: string;
      medication_id: string;
      medication_name: string;
      dosage_text: string;
      dispense_quantity?: number;
      dispense_unit?: string;
      status: string;
      fulfillment_status: string;
    }[]
  >([]);
  const [dispensations, setDispensations] = useState<MedicationDispense[]>([]);
  const [selectedRx, setSelectedRx] = useState<MedicationRequest | null>(null);
  const [loadingList, setLoadingList] = useState(false);
  const [queueMsg, setQueueMsg] = useState<string | null>(null);
  const [searching, setSearching] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [pwModalOpen, setPwModalOpen] = useState(false);

  const loadDispensations = useCallback(async () => {
    setLoadingList(true);
    try {
      const [dispResp, queueResp] = await Promise.all([
        fetch("/api/v1/dispensations?limit=50", { credentials: "include" }),
        fetch("/api/v1/pharmacy/queue", { credentials: "include" }),
      ]);
      if (dispResp.ok) {
        const json = await dispResp.json();
        setDispensations(Array.isArray(json.data) ? json.data : []);
      }
      if (queueResp.ok) {
        const json = await queueResp.json();
        setQueueItems(Array.isArray(json.data) ? json.data : []);
      }
    } finally {
      setLoadingList(false);
    }
  }, []);

  const updateFulfillment = async (rxId: string, nextStatus: "pending" | "partial" | "dispensed") => {
    setQueueMsg(null);
    const resp = await fetch(`/api/v1/prescriptions/${rxId}/fulfillment`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      credentials: "include",
      body: JSON.stringify({ fulfillment_status: nextStatus }),
    });
    if (resp.ok) {
      setQueueMsg(`Marked Rx #${rxId.slice(0, 8)} as ${nextStatus}.`);
      loadDispensations();
    } else {
      setQueueMsg("Could not update fulfillment status.");
    }
  };

  useEffect(() => {
    loadDispensations();
  }, [loadDispensations]);

  const handleLookup = async (e: React.FormEvent) => {
    e.preventDefault();
    const id = patientIdQuery.trim();
    if (!id) return;
    setSearching(true);
    setError(null);
    setPrescriptions([]);
    try {
      const resp = await fetch(`/api/v1/patients/${encodeURIComponent(id)}/prescriptions?limit=50`, {
        credentials: "include",
      });
      if (!resp.ok) {
        const body = await resp.json().catch(() => ({}));
        setError(body.message || `No prescriptions found (${resp.status}).`);
        return;
      }
      const json = await resp.json();
      setPrescriptions(Array.isArray(json.data) ? json.data : []);
    } catch {
      setError("Network error while looking up prescriptions.");
    } finally {
      setSearching(false);
    }
  };

  return (
    <div className="max-w-6xl mx-auto px-4 py-8 space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4 border-b border-[#e5e7eb] pb-4">
        <div className="space-y-1">
          <div className="flex items-center gap-2">
            <Pill className="h-5 w-5 text-[#0b4d8c]" />
            <h1 className="text-xl font-bold text-[#0b4d8c]">Pharmacy Dispensation Desk</h1>
            <Badge variant={user?.isVerified ? "emerald" : "default"} size="sm">
              {user?.isVerified ? "Verified" : "Unverified"}
            </Badge>
          </div>
          <p className="text-xs text-[#6b7280]">
            {user?.fullName || "Pharmacy"} &bull; {user?.email}
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Button type="button" variant="outline" size="sm" onClick={() => setPwModalOpen(true)}>
            <Lock className="h-3.5 w-3.5 mr-1" />
            Change Password
          </Button>
          <Button
            type="button"
            variant="outline"
            size="sm"
            onClick={async () => {
              await logout();
              window.location.href = "/login";
            }}
          >
            <LogOut className="h-3.5 w-3.5 mr-1" />
            Sign Out
          </Button>
        </div>
      </div>

      <Card variant="elevated" className="p-5 space-y-3 border border-[#e5e7eb]">
        <div className="flex items-center justify-between">
          <h2 className="text-sm font-semibold text-[#111827]">Incoming Routed Rx Queue</h2>
          <Button type="button" variant="outline" size="sm" onClick={loadDispensations}>
            <RefreshCw className={`h-3.5 w-3.5 mr-1 ${loadingList ? "animate-spin" : ""}`} />
            Refresh
          </Button>
        </div>
        {queueMsg && <p className="text-xs text-[#0b4d8c]">{queueMsg}</p>}
        {queueItems.length === 0 ? (
          <p className="text-xs text-[#6b7280]">No prescriptions routed to your pharmacy yet.</p>
        ) : (
          <div className="space-y-2">
            {queueItems.map((q) => (
              <div key={q.id} className="flex flex-wrap items-center justify-between gap-3 rounded-[8px] border border-[#e5e7eb] p-3 text-xs">
                <div className="space-y-0.5">
                  <div className="flex items-center gap-2 flex-wrap">
                    <span className="font-semibold text-[#111827]">{q.medication_name}</span>
                    <Badge variant={q.fulfillment_status === "dispensed" ? "emerald" : "default"} size="sm">
                      {q.fulfillment_status.toUpperCase()}
                    </Badge>
                  </div>
                  <div className="text-[#4b5563]">
                    Patient: <strong>{q.patient_name}</strong> &bull; Dr. {q.doctor_name} &bull; {q.dosage_text}
                  </div>
                  <div className="text-[#6b7280] font-mono">
                    ID: {q.id.slice(0, 8)} &bull; Qty: {q.dispense_quantity || "-"} {q.dispense_unit || ""}
                  </div>
                </div>
                <div className="flex items-center gap-1.5 flex-wrap">
                  <Button type="button" variant="outline" size="sm" onClick={() => updateFulfillment(q.id, "partial")}>
                    Partial
                  </Button>
                  <Button type="button" variant="outline" size="sm" onClick={() => updateFulfillment(q.id, "dispensed")}>
                    Dispensed
                  </Button>
                  <Button
                    type="button"
                    variant="primary"
                    size="sm"
                    onClick={() =>
                      setSelectedRx({
                        id: q.id,
                        patient_id: q.patient_id,
                        medication_id: q.medication_id,
                        dosage_text: q.dosage_text,
                        dispense_quantity: q.dispense_quantity,
                        dispense_unit: q.dispense_unit,
                        status: q.status as MedicationRequest["status"],
                        medication: { name: q.medication_name } as MedicationRequest["medication"],
                      } as MedicationRequest)
                    }
                  >
                    Dispense
                  </Button>
                </div>
              </div>
            ))}
          </div>
        )}
      </Card>

      <Card variant="elevated" className="p-5 space-y-4 border border-[#e5e7eb]">
        <h2 className="text-sm font-semibold text-[#111827]">Look Up Patient Prescriptions</h2>
        <form onSubmit={handleLookup} className="flex flex-col sm:flex-row gap-2">
          <input
            value={patientIdQuery}
            onChange={(e) => setPatientIdQuery(e.target.value)}
            placeholder="Enter Patient Profile ID (UUID)"
            className="flex-1 h-10 px-3 rounded-[8px] border border-[#d1d5db] text-sm font-mono"
          />
          <Button type="submit" variant="primary" isLoading={searching}>
            <Search className="h-4 w-4 mr-1" />
            Search Rx
          </Button>
        </form>

        {error && (
          <div className="p-3 rounded-[8px] bg-[#fef2f2] border border-[#fecaca] text-xs text-[#991b1b] flex items-center gap-2">
            <AlertTriangle className="h-4 w-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        {prescriptions.length > 0 ? (
          <div className="space-y-2">
            {prescriptions.map((rx) => (
              <div key={rx.id} className="flex flex-wrap items-center justify-between gap-3 rounded-[8px] border border-[#e5e7eb] p-3 text-xs">
                <div className="space-y-0.5">
                  <div className="font-semibold text-[#111827]">{rx.medication?.name || rx.medication_id}</div>
                  <div className="text-[#4b5563]">{rx.dosage_text}</div>
                  <div className="text-[#6b7280] font-mono">ID: {rx.id} &bull; Status: {rx.status}</div>
                </div>
                <Button type="button" variant="primary" size="sm" onClick={() => setSelectedRx(rx)}>
                  Dispense
                </Button>
              </div>
            ))}
          </div>
        ) : (
          !error && <p className="text-xs text-[#6b7280]">No prescriptions loaded yet. Enter a real Patient ID to view active orders.</p>
        )}
      </Card>

      <Card variant="elevated" className="p-5 space-y-3 border border-[#e5e7eb]">
        <div className="flex items-center justify-between">
          <h2 className="text-sm font-semibold text-[#111827]">Recent Dispensations</h2>
          <Button type="button" variant="outline" size="sm" onClick={loadDispensations}>
            <RefreshCw className={`h-3.5 w-3.5 mr-1 ${loadingList ? "animate-spin" : ""}`} />
            Refresh
          </Button>
        </div>
        {dispensations.length === 0 ? (
          <p className="text-xs text-[#6b7280]">No medications dispensed yet.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-[#e5e7eb] text-[#4b5563]">
                <tr>
                  <th className="py-2 pr-3">Dispense #</th>
                  <th className="py-2 pr-3">Medication</th>
                  <th className="py-2 pr-3">Qty</th>
                  <th className="py-2 pr-3">Lot</th>
                  <th className="py-2">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#f3f4f6]">
                {dispensations.map((d) => (
                  <tr key={d.id}>
                    <td className="py-2 pr-3 font-mono">{d.dispense_number}</td>
                    <td className="py-2 pr-3">{d.medication_name || d.medication_id}</td>
                    <td className="py-2 pr-3">{d.quantity_dispensed} {d.dispense_unit}</td>
                    <td className="py-2 pr-3 font-mono">{d.lot_number || "-"}</td>
                    <td className="py-2">
                      <span className="inline-flex items-center gap-1 text-[#046a38] font-medium">
                        <CheckCircle2 className="h-3 w-3" />
                        {d.status}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      <PharmacyDispenseModal
        isOpen={!!selectedRx}
        onClose={() => setSelectedRx(null)}
        prescription={selectedRx}
        onDispenseSuccess={() => {
          setSelectedRx(null);
          loadDispensations();
        }}
      />

      <ChangePasswordModal isOpen={pwModalOpen} onClose={() => setPwModalOpen(false)} />
    </div>
  );
}
