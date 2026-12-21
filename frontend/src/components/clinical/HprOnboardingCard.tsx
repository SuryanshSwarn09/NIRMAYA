"use client";

import React, { useState, useEffect } from "react";
import {
  ShieldCheck,
  CheckCircle2,
  AlertCircle,
  RefreshCw,
  Stethoscope,
  Building2,
  Award,
  AtSign,
  ChevronDown,
  ExternalLink,
  Check
} from "lucide-react";
import { Card, CardTitle, CardDescription, Badge, Button } from "@/components/ui";

export interface HprOnboardingCardProps {
  doctorId?: string;
  doctorName?: string;
  initialHprId?: string | null;
  initialCouncilName?: string;
  initialRegistrationNumber?: string;
  initialSpecialty?: string;
  className?: string;
  onOnboarded?: (hprId: string) => void;
}

const MEDICAL_COUNCILS = [
  "Delhi Medical Council (DMC)",
  "Maharashtra Medical Council (MMC)",
  "Karnataka Medical Council (KMC)",
  "Tamil Nadu Medical Council (TNMC)",
  "Uttar Pradesh Medical Council (UPMC)",
  "Medical Council of India (MCI) / NMC",
];

const SPECIALTY_OPTIONS = [
  { value: "General Medicine", label: "General Medicine" },
  { value: "Cardiology", label: "Cardiology" },
  { value: "Dermatology", label: "Dermatology" },
  { value: "Pediatrics", label: "Pediatrics" },
  { value: "Orthopedics", label: "Orthopedics" },
  { value: "Neurology", label: "Neurology" },
];

export function HprOnboardingCard({
  doctorId,
  doctorName = "",
  initialHprId = "",
  initialCouncilName = "",
  initialRegistrationNumber = "",
  initialSpecialty = "",
  className = "",
  onOnboarded,
}: HprOnboardingCardProps) {
  const [isEditing, setIsEditing] = useState(false);
  const [hprId, setHprId] = useState<string | null>(initialHprId || null);
  const [councilName, setCouncilName] = useState(initialCouncilName || MEDICAL_COUNCILS[0]);
  const [registrationNumber, setRegistrationNumber] = useState(initialRegistrationNumber);
  const [specialty, setSpecialty] = useState(initialSpecialty || SPECIALTY_OPTIONS[0].value);
  const [username, setUsername] = useState(
    initialHprId ? initialHprId.replace(/@hpr\.abdm$/, "") : ""
  );
  const [loading, setLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);

  useEffect(() => {
    if (initialHprId) {
      setHprId(initialHprId);
      setUsername(initialHprId.replace(/@hpr\.abdm$/, ""));
    }
    if (initialCouncilName) setCouncilName(initialCouncilName);
    if (initialRegistrationNumber) setRegistrationNumber(initialRegistrationNumber);
    if (initialSpecialty) setSpecialty(initialSpecialty);
  }, [initialHprId, initialCouncilName, initialRegistrationNumber, initialSpecialty]);

  const handleOnboard = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!username.trim() || !registrationNumber.trim()) {
      setErrorMsg("Please provide an HPR username and council registration number");
      return;
    }

    setLoading(true);
    setErrorMsg(null);
    setSuccessMsg(null);

    const cleanUsername = username.trim().toLowerCase().replace(/@.*$/, "");
    const fullHprAddress = `${cleanUsername}@hpr.abdm`;

    try {
      const res = await fetch("/api/v1/abdm/m1/hpr/onboard", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          doctor_id: doctorId,
          hpr_id: fullHprAddress,
          council_name: councilName,
          registration_number: registrationNumber,
          specialty: specialty,
        }),
      });

      const data = await res.json().catch(() => null);
      if (!res.ok || !data?.success) {
        const msg =
          res.status === 503
            ? "ABDM HPR onboarding endpoint is disabled in pilot mode (ABDM_LIVE_ENABLED=false)."
            : data?.message || data?.detail || `Failed to onboard doctor to HPR (HTTP ${res.status})`;
        throw new Error(msg);
      }

      setHprId(data.data.hpr_id);
      setIsEditing(false);
      setSuccessMsg("Doctor credentials registered in ABDM HPR sandbox.");
      onOnboarded?.(data.data.hpr_id);
    } catch (err: unknown) {
      setErrorMsg(
        err instanceof Error
          ? err.message
          : "Unable to reach ABDM HPR onboarding service. No changes were saved."
      );
    } finally {
      setLoading(false);
    }
  };

  return (
    <Card variant="mockup" className={`p-4 sm:p-5 space-y-4 ${className}`}>
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-2 pb-3 border-b border-[#e5e7eb]">
        <div className="flex items-center gap-2 min-w-0">
          <Award className="h-4 w-4 text-[#111827] shrink-0" />
          <div className="min-w-0">
            <CardTitle className="text-base">Healthcare Professional Registry (HPR)</CardTitle>
            <CardDescription className="text-xs">
              ABDM Practitioner Handle Linkage (Sandbox Preview)
            </CardDescription>
          </div>
        </div>
        <div className="flex flex-wrap items-center gap-1.5">
          <Badge variant="pending" size="sm">Sandbox Preview</Badge>
          <Badge variant={hprId ? "default" : "neutral"} size="sm">
            {hprId ? "Handle Linked" : "Unregistered"}
          </Badge>
        </div>
      </div>

      {successMsg && (
        <div className="p-3 rounded-[6px] bg-[#f0fdf4] border border-[#bbf7d0] text-xs text-[#166534] flex items-center justify-between">
          <div className="flex items-center gap-1.5">
            <CheckCircle2 className="h-4 w-4 text-[#16a34a]" />
            <span>{successMsg}</span>
          </div>
          <button
            type="button"
            onClick={() => setSuccessMsg(null)}
            className="text-[11px] text-[#166534] hover:underline"
          >
            Dismiss
          </button>
        </div>
      )}

      {errorMsg && (
        <div className="p-3 rounded-[6px] bg-[#fef2f2] border border-[#fecaca] text-xs text-[#b91c1c] flex items-center gap-2">
          <AlertCircle className="h-4 w-4 shrink-0 text-[#ef4444]" />
          <span>{errorMsg}</span>
        </div>
      )}

      {/* Verified State View */}
      {hprId && !isEditing ? (
        <div className="space-y-3">
          <div className="p-3.5 rounded-[8px] border border-[#e5e7eb] bg-[#f9fafb] space-y-2.5">
            <div className="flex items-center justify-between">
              <div>
                <span className="text-[10px] uppercase font-mono tracking-wider text-[#6b7280]">
                  Official HPR Identifier
                </span>
                <div className="text-sm font-mono font-bold text-[#111827] flex items-center gap-1.5">
                  <AtSign className="h-3.5 w-3.5 text-[#059669]" />
                  <span>{hprId}</span>
                </div>
              </div>
              <span className="inline-flex items-center gap-1 text-[11px] font-semibold text-[#b45309] bg-[#fff4e5] px-2 py-0.5 rounded-[6px] border border-[#fed7aa]">
                <ShieldCheck className="h-3.5 w-3.5 text-[#b45309]" />
                Sandbox Linked
              </span>
            </div>

            <div className="grid grid-cols-2 gap-2 pt-2 border-t border-[#e5e7eb] text-xs">
              <div>
                <span className="text-[#6b7280]">Medical Council:</span>
                <p className="font-medium text-[#111827] truncate">{councilName}</p>
              </div>
              <div>
                <span className="text-[#6b7280]">Council Reg No:</span>
                <p className="font-mono font-semibold text-[#111827]">{registrationNumber}</p>
              </div>
            </div>
          </div>

          <div className="flex items-center justify-between text-xs pt-1">
            <span className="text-[11px] text-[#6b7280]">
              Authorized for digitally signing ABDM FHIR diagnostic and prescription bundles.
            </span>
            <Button
              type="button"
              variant="outline"
              size="sm"
              onClick={() => setIsEditing(true)}
              className="text-xs shrink-0"
            >
              Update Registration
            </Button>
          </div>
        </div>
      ) : (
        /* Onboarding / Edit Form */
        <form onSubmit={handleOnboard} className="space-y-3.5 text-xs">
          <div className="p-3 rounded-[8px] bg-[#f9fafb] border border-[#e5e7eb] space-y-1">
            <div className="font-medium text-[#111827]">{doctorName}</div>
            <p className="text-[#6b7280] text-[11px]">
              Bind your state medical council registration to your official ABDM @hpr.abdm handle.
            </p>
          </div>

          <div className="space-y-1">
            <label className="font-semibold text-[#111827]">Desired HPR Handle</label>
            <div className="relative flex items-center">
              <input
                type="text"
                value={username}
                onChange={(e) => setUsername(e.target.value.toLowerCase().replace(/[^a-z0-9._]/g, ""))}
                placeholder="doctor.name"
                className="w-full pr-24 pl-3 py-1.5 font-mono text-xs bg-white border border-[#e5e7eb] rounded-[6px] text-[#111827] focus:outline-none focus:ring-1 focus:ring-[#111827]"
              />
              <span className="absolute right-3 text-xs font-mono font-medium text-[#6b7280] pointer-events-none">
                @hpr.abdm
              </span>
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div className="space-y-1 min-w-0">
              <label className="font-semibold text-[#111827]">State Medical Council</label>
              <select
                value={councilName}
                onChange={(e) => setCouncilName(e.target.value)}
                className="w-full px-2.5 py-1.5 text-xs bg-white border border-[#e5e7eb] rounded-[6px] text-[#111827] focus:outline-none focus:ring-1 focus:ring-[#111827]"
              >
                {!MEDICAL_COUNCILS.includes(councilName) && councilName && (
                  <option value={councilName}>{councilName}</option>
                )}
                {MEDICAL_COUNCILS.map((c) => (
                  <option key={c} value={c}>
                    {c}
                  </option>
                ))}
              </select>
            </div>

            <div className="space-y-1 min-w-0">
              <label className="font-semibold text-[#111827]">Council Reg. Number</label>
              <input
                type="text"
                value={registrationNumber}
                onChange={(e) => setRegistrationNumber(e.target.value.toUpperCase())}
                placeholder="Enter council registration no."
                className="w-full px-2.5 py-1.5 font-mono text-xs bg-white border border-[#e5e7eb] rounded-[6px] text-[#111827] focus:outline-none focus:ring-1 focus:ring-[#111827]"
              />
            </div>
          </div>

          <div className="space-y-1">
            <label className="font-semibold text-[#111827]">Primary Clinical Specialty</label>
            <select
              value={specialty}
              onChange={(e) => setSpecialty(e.target.value)}
              className="w-full px-2.5 py-1.5 text-xs bg-white border border-[#e5e7eb] rounded-[6px] text-[#111827] focus:outline-none focus:ring-1 focus:ring-[#111827]"
            >
              {SPECIALTY_OPTIONS.map((s) => (
                <option key={s.value} value={s.value}>
                  {s.label}
                </option>
              ))}
            </select>
          </div>

          <div className="flex items-center justify-end gap-2 pt-2 border-t border-[#e5e7eb]">
            {hprId && (
              <Button
                type="button"
                variant="outline"
                size="sm"
                onClick={() => setIsEditing(false)}
                className="text-xs"
              >
                Cancel
              </Button>
            )}
            <Button
              type="submit"
              variant="primary"
              size="sm"
              disabled={loading}
              className="text-xs font-medium flex items-center gap-1.5"
            >
              {loading ? (
                <>
                  <RefreshCw className="h-3.5 w-3.5 animate-spin" />
                  <span>Registering...</span>
                </>
              ) : (
                <>
                  <Check className="h-3.5 w-3.5" />
                  <span>Complete HPR Onboarding</span>
                </>
              )}
            </Button>
          </div>
        </form>
      )}
    </Card>
  );
}
