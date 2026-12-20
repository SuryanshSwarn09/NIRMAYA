"use client";

import React, { useCallback, useEffect, useState } from "react";
import { Building2, RefreshCw } from "lucide-react";
import { Badge, Button, Card } from "@/components/ui";

interface MyClinic {
  id: string;
  name: string;
  facility_type: string;
  district_name?: string | null;
  state?: string | null;
  is_verified: boolean;
  counts?: { doctors: number; labs: number; pharmacies: number };
}

export function DoctorMyClinicCard() {
  const [clinic, setClinic] = useState<MyClinic | null>(null);
  const [isOwner, setIsOwner] = useState(false);
  const [loading, setLoading] = useState(false);
  const [msg, setMsg] = useState<string | null>(null);

  const [facilityType, setFacilityType] = useState<"hospital" | "nursing_home">("hospital");
  const [clinicName, setClinicName] = useState("");
  const [adminName, setAdminName] = useState("");
  const [adminEmail, setAdminEmail] = useState("");
  const [adminPassword, setAdminPassword] = useState("");

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const res = await fetch("/api/v1/facilities/my", { credentials: "include" });
      if (res.ok) {
        const data = (await res.json()).data;
        setClinic(data?.facility || null);
        setIsOwner(Boolean(data?.is_owner));
        if (data?.facility?.name) setClinicName(data.facility.name);
      }
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  const handleUpgrade = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg(null);
    const res = await fetch("/api/v1/facilities/my/upgrade", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      credentials: "include",
      body: JSON.stringify({
        facility_type: facilityType,
        clinic_name: clinicName.trim(),
        admin_full_name: adminName.trim(),
        admin_email: adminEmail.trim(),
        admin_password: adminPassword,
      }),
    });
    const json = await res.json().catch(() => ({}));
    if (res.ok) {
      setMsg(`Upgraded to ${facilityType.replace("_", " ")}. Dedicated Hospital Admin created: ${adminEmail}.`);
      setAdminName(""); setAdminEmail(""); setAdminPassword("");
      load();
    } else {
      setMsg(json.message || "Upgrade failed.");
    }
  };

  const inputCls = "h-9 px-2.5 rounded-[8px] border border-[#d1d5db] bg-white text-xs text-[#111827] w-full";

  return (
    <Card variant="elevated" className="p-5 space-y-4 border border-[#e5e7eb]">
      <div className="flex items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <Building2 className="h-4 w-4 text-[#0b4d8c]" />
          <h2 className="text-sm font-semibold text-[#111827]">My Clinic / Practice</h2>
        </div>
        <Button type="button" variant="outline" size="sm" onClick={load}>
          <RefreshCw className={`h-3.5 w-3.5 mr-1 ${loading ? "animate-spin" : ""}`} />
          Refresh
        </Button>
      </div>
      {msg && <p className="text-xs text-[#0b4d8c]">{msg}</p>}
      {!clinic ? (
        <p className="text-xs text-[#6b7280]">No clinic linked to your doctor profile yet.</p>
      ) : (
        <div className="space-y-4 text-xs">
          <div className="flex flex-wrap items-center gap-2">
            <span className="text-sm font-bold text-[#111827]">{clinic.name}</span>
            <Badge variant="default" size="sm">{clinic.facility_type.replace("_", " ")}</Badge>
            <Badge variant={clinic.is_verified ? "emerald" : "default"} size="sm">
              {clinic.is_verified ? "Verified" : "Pending District/Super Admin Approval"}
            </Badge>
          </div>
          <p className="text-[#4b5563]">
            {clinic.district_name || "—"}, {clinic.state || "—"} • Doctors: <strong>{clinic.counts?.doctors ?? 0}</strong> • Labs:{" "}
            <strong>{clinic.counts?.labs ?? 0}</strong> • Pharmacies: <strong>{clinic.counts?.pharmacies ?? 0}</strong>
          </p>

          {isOwner && clinic.facility_type === "private_opd" && (
            <form onSubmit={handleUpgrade} className="pt-4 border-t border-[#e5e7eb] space-y-3">
              <p className="font-semibold text-[#111827]">Upgrade to Hospital / Add More Doctors</p>
              <p className="text-[11px] text-[#6b7280]">
                A Solo Private OPD allows 1 doctor (you are its admin). To add more doctors, upgrade to a Hospital or Nursing Home and assign a dedicated Hospital Admin login.
              </p>
              <div className="grid sm:grid-cols-2 gap-2">
                <select value={facilityType} onChange={(e) => setFacilityType(e.target.value as "hospital" | "nursing_home")} className={inputCls}>
                  <option value="hospital">Hospital</option>
                  <option value="nursing_home">Nursing Home</option>
                </select>
                <input required value={clinicName} onChange={(e) => setClinicName(e.target.value)} className={inputCls} placeholder="Hospital / Nursing Home name" />
                <input required value={adminName} onChange={(e) => setAdminName(e.target.value)} className={inputCls} placeholder="Dedicated Admin Full Name" />
                <input required type="email" value={adminEmail} onChange={(e) => setAdminEmail(e.target.value)} className={inputCls} placeholder="Dedicated Admin Email" />
                <input required type="password" minLength={8} value={adminPassword} onChange={(e) => setAdminPassword(e.target.value)} className={`${inputCls} sm:col-span-2`} placeholder="Temporary Admin Password (min 8 chars)" />
              </div>
              <Button type="submit" variant="primary" size="sm">Upgrade Facility &amp; Create Hospital Admin</Button>
            </form>
          )}
        </div>
      )}
    </Card>
  );
}
