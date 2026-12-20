"use client";

import React, { useCallback, useEffect, useState } from "react";
import { Building2, CheckCircle2, Copy, RefreshCw, ShieldCheck, UserPlus } from "lucide-react";
import { Badge, Button, Card } from "@/components/ui";
import { useAuth } from "@/context/AuthContext";

interface FacilityItem {
  id: string;
  name: string;
  facility_type: string;
  city?: string | null;
  district_name?: string | null;
  state?: string | null;
  jurisdiction_path?: string | null;
  join_code?: string | null;
  is_verified: boolean;
  counts?: { doctors: number; labs: number; pharmacies: number };
}

interface StateOption {
  lgd_code: string;
  name: string;
  districts: { name: string; lgd_code: string; path: string }[];
}

export function FacilityManagementCard() {
  const { user } = useAuth();
  const isHospitalAdmin = user?.role === "hospital_admin";
  const isSuperAdmin = user?.role === "admin";

  const [myFacility, setMyFacility] = useState<FacilityItem | null>(null);
  const [facilities, setFacilities] = useState<FacilityItem[]>([]);
  const [states, setStates] = useState<StateOption[]>([]);
  const [loading, setLoading] = useState(false);
  const [msg, setMsg] = useState<string | null>(null);

  const [daName, setDaName] = useState("");
  const [daEmail, setDaEmail] = useState("");
  const [daPassword, setDaPassword] = useState("");
  const [daState, setDaState] = useState("");
  const [daDistrict, setDaDistrict] = useState("");

  const load = useCallback(async () => {
    if (!user) return;
    setLoading(true);
    setMsg(null);
    try {
      if (isHospitalAdmin) {
        const res = await fetch("/api/v1/facilities/my", { credentials: "include" });
        if (res.ok) setMyFacility((await res.json()).data?.facility || null);
      } else {
        const res = await fetch("/api/v1/facilities", { credentials: "include" });
        if (res.ok) setFacilities((await res.json()).data?.items || []);
      }
      if (isSuperAdmin) {
        const reg = await fetch("/api/v1/facilities/regions");
        if (reg.ok) setStates((await reg.json()).data?.states || []);
      }
    } catch {
      setMsg("Network error loading facility data.");
    } finally {
      setLoading(false);
    }
  }, [user, isHospitalAdmin, isSuperAdmin]);

  useEffect(() => { load(); }, [load]);

  const rotateCode = async () => {
    const res = await fetch("/api/v1/facilities/my/rotate-code", {
      method: "POST",
      credentials: "include",
    });
    if (res.ok) {
      const code = (await res.json()).data?.join_code;
      setMyFacility((prev) => (prev ? { ...prev, join_code: code } : prev));
      setMsg(`Join code rotated to ${code}.`);
    }
  };

  const toggleFacilityVerify = async (f: FacilityItem) => {
    const res = await fetch(`/api/v1/facilities/${f.id}/verify`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      credentials: "include",
      body: JSON.stringify({ is_verified: !f.is_verified }),
    });
    if (res.ok) load();
    else setMsg("Failed to update facility verification.");
  };

  const appointDistrictAdmin = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg(null);
    const res = await fetch("/api/v1/admin/district-admins", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      credentials: "include",
      body: JSON.stringify({
        full_name: daName.trim(),
        email: daEmail.trim(),
        password: daPassword,
        state_lgd_code: daState,
        district_name: daDistrict.trim(),
      }),
    });
    const json = await res.json().catch(() => ({}));
    if (res.ok) {
      setMsg(`District Admin appointed for ${daDistrict} (${json.data?.jurisdiction_path}).`);
      setDaName(""); setDaEmail(""); setDaPassword(""); setDaDistrict("");
    } else {
      setMsg(json.message || "Could not appoint District Admin.");
    }
  };

  const selectedState = states.find((s) => s.lgd_code === daState);
  const inputCls = "h-9 px-2.5 rounded-[8px] border border-[#d1d5db] bg-white text-xs text-[#111827] w-full";

  if (isHospitalAdmin) {
    return (
      <Card variant="elevated" className="p-5 space-y-4 border border-[#e5e7eb]">
        <div className="flex items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <Building2 className="h-4 w-4 text-[#0b4d8c]" />
            <h2 className="text-sm font-semibold text-[#111827]">My Hospital / Facility</h2>
          </div>
          <Button type="button" variant="outline" size="sm" onClick={load}>
            <RefreshCw className={`h-3.5 w-3.5 mr-1 ${loading ? "animate-spin" : ""}`} />
            Refresh
          </Button>
        </div>
        {msg && <p className="text-xs text-[#0b4d8c]">{msg}</p>}
        {!myFacility ? (
          <p className="text-xs text-[#6b7280]">No facility linked to this account.</p>
        ) : (
          <div className="space-y-3 text-xs">
            <div className="flex flex-wrap items-center gap-2">
              <span className="text-sm font-bold text-[#111827]">{myFacility.name}</span>
              <Badge variant="default" size="sm">{myFacility.facility_type.replace("_", " ")}</Badge>
              <Badge variant={myFacility.is_verified ? "emerald" : "default"} size="sm">
                {myFacility.is_verified ? "Verified" : "Pending District/Super Admin Approval"}
              </Badge>
            </div>
            <p className="text-[#4b5563]">
              {myFacility.district_name || myFacility.city || "—"}, {myFacility.state || "—"} • Doctors:{" "}
              <strong>{myFacility.counts?.doctors ?? 0}</strong> • Labs:{" "}
              <strong>{myFacility.counts?.labs ?? 0}</strong> • Pharmacies:{" "}
              <strong>{myFacility.counts?.pharmacies ?? 0}</strong>
            </p>
            <div className="flex flex-wrap items-center gap-2 p-3 rounded-[8px] bg-[#f8fafc] border border-[#e5e7eb]">
              <span className="text-[#4b5563]">Staff Join Code:</span>
              <code className="font-mono font-bold text-[#0b4d8c]">{myFacility.join_code || "—"}</code>
              {myFacility.join_code && (
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  onClick={() => navigator.clipboard?.writeText(myFacility.join_code || "")}
                >
                  <Copy className="h-3 w-3 mr-1" /> Copy
                </Button>
              )}
              <Button type="button" variant="outline" size="sm" onClick={rotateCode}>
                <RefreshCw className="h-3 w-3 mr-1" /> Rotate
              </Button>
            </div>
            <p className="text-[11px] text-[#6b7280]">
              Privacy boundary: Hospital Admins manage staff &amp; facility status only (zero access to patient clinical records).
            </p>
          </div>
        )}
      </Card>
    );
  }

  return (
    <Card variant="elevated" className="p-5 space-y-5 border border-[#e5e7eb]">
      <div className="flex items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <ShieldCheck className="h-4 w-4 text-[#0b4d8c]" />
          <h2 className="text-sm font-semibold text-[#111827]">
            {isSuperAdmin ? "Facilities & District Verification" : "District Facilities Queue"}
          </h2>
        </div>
        <Button type="button" variant="outline" size="sm" onClick={load}>
          <RefreshCw className={`h-3.5 w-3.5 mr-1 ${loading ? "animate-spin" : ""}`} />
          Refresh
        </Button>
      </div>
      {msg && <p className="text-xs text-[#0b4d8c]">{msg}</p>}
      {facilities.length === 0 ? (
        <p className="text-xs text-[#6b7280]">No facilities registered in this scope yet.</p>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-[#e5e7eb] text-[#4b5563]">
              <tr>
                <th className="py-2 pr-3">Facility</th>
                <th className="py-2 pr-3">Type</th>
                <th className="py-2 pr-3">District / State</th>
                <th className="py-2 pr-3">Staff (D/L/P)</th>
                <th className="py-2 pr-3">Status</th>
                <th className="py-2">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#f3f4f6]">
              {facilities.map((f) => (
                <tr key={f.id}>
                  <td className="py-2 pr-3 font-medium">{f.name}</td>
                  <td className="py-2 pr-3 capitalize">{f.facility_type.replace("_", " ")}</td>
                  <td className="py-2 pr-3">{f.district_name || f.city || "—"}, {f.state || "—"}</td>
                  <td className="py-2 pr-3 font-mono">
                    {f.counts ? `${f.counts.doctors}/${f.counts.labs}/${f.counts.pharmacies}` : "0/0/0"}
                  </td>
                  <td className="py-2 pr-3">
                    <Badge variant={f.is_verified ? "emerald" : "default"} size="sm">
                      {f.is_verified ? "Verified" : "Pending"}
                    </Badge>
                  </td>
                  <td className="py-2">
                    <Button type="button" variant="outline" size="sm" onClick={() => toggleFacilityVerify(f)}>
                      <CheckCircle2 className="h-3 w-3 mr-1" />
                      {f.is_verified ? "Revoke" : "Verify"}
                    </Button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {isSuperAdmin && (
        <form onSubmit={appointDistrictAdmin} className="pt-4 border-t border-[#e5e7eb] space-y-3">
          <div className="flex items-center gap-1.5 text-xs font-semibold text-[#111827]">
            <UserPlus className="h-3.5 w-3.5 text-[#0b4d8c]" />
            <span>Appoint District Admin</span>
          </div>
          <div className="grid sm:grid-cols-5 gap-2">
            <input required value={daName} onChange={(e) => setDaName(e.target.value)} className={inputCls} placeholder="Full name" />
            <input required type="email" value={daEmail} onChange={(e) => setDaEmail(e.target.value)} className={inputCls} placeholder="Email" />
            <input required type="password" minLength={8} value={daPassword} onChange={(e) => setDaPassword(e.target.value)} className={inputCls} placeholder="Password (8+)" />
            <select required value={daState} onChange={(e) => setDaState(e.target.value)} className={inputCls}>
              <option value="">State / UT</option>
              {states.map((s) => (
                <option key={s.lgd_code} value={s.lgd_code}>{s.name}</option>
              ))}
            </select>
            <input
              required
              list="da-district-options"
              value={daDistrict}
              onChange={(e) => setDaDistrict(e.target.value)}
              className={inputCls}
              placeholder="District name"
            />
            <datalist id="da-district-options">
              {(selectedState?.districts || []).map((d) => (
                <option key={d.path} value={d.name} />
              ))}
            </datalist>
          </div>
          <Button type="submit" variant="primary" size="sm">Appoint District Admin</Button>
        </form>
      )}
    </Card>
  );
}
