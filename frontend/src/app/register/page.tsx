"use client";

import React, { useState, useEffect } from "react";
import Link from "next/link";
import {
  User,
  Stethoscope,
  FlaskConical,
  Pill,
  Mail,
  Lock,
  Phone,
  Building2,
  ArrowRight,
  AlertCircle,
  RefreshCw,
} from "lucide-react";
import { Button, Card, Badge } from "@/components/ui";
import { BrandLogo } from "@/components/common/BrandLogo";
import {
  useAuth,
  getPortalRouteForRole,
  type RegisterPayload,
} from "@/context/AuthContext";

type RegRole = "patient" | "doctor" | "lab" | "pharmacy" | "hospital_admin";
type RegMode = "manual" | "abdm_sandbox";

interface StateRegion {
  lgd_code: string;
  name: string;
  districts: { name: string; lgd_code: string; path: string }[];
}

const SPECIALTIES = [
  "General Medicine",
  "Cardiology",
  "Dermatology",
  "Pediatrics",
  "Orthopedics",
  "Neurology",
  "Gynecology",
  "Oncology",
  "Ophthalmology",
  "Psychiatry",
  "Radiology",
  "Pathology",
  "ENT",
  "Other",
];

const ACCREDITATIONS = ["NABL", "CAP", "ISO 15189", "State Government Registered", "Other"];

export default function RegisterPage() {
  const { isAuthenticated, user, isLoading, register } = useAuth();
  const [role, setRole] = useState<RegRole>("patient");
  const [mode, setMode] = useState<RegMode>("manual");
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [phone, setPhone] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [rememberMe, setRememberMe] = useState(true);
  const [dpdpConsent, setDpdpConsent] = useState(false);
  const [clinicName, setClinicName] = useState("");
  const [practiceMode, setPracticeMode] = useState<"private_opd" | "join_hospital">("private_opd");
  const [facilityType, setFacilityType] = useState<"hospital" | "nursing_home">("hospital");
  const [joinCode, setJoinCode] = useState("");
  const [lookupResult, setLookupResult] = useState<{ name: string; facility_type: string; district_name?: string; state?: string; is_verified: boolean } | null>(null);
  const [regions, setRegions] = useState<StateRegion[]>([]);
  const [stateLgdCode, setStateLgdCode] = useState("");
  const [districtName, setDistrictName] = useState("");

  // Patient optional
  const [dob, setDob] = useState("");
  const [gender, setGender] = useState("");
  const [abhaAddress, setAbhaAddress] = useState("");

  // Doctor
  const [regNumber, setRegNumber] = useState("");
  const [medicalCouncil, setMedicalCouncil] = useState("");
  const [specialty, setSpecialty] = useState("General Medicine");
  const [qualifications, setQualifications] = useState("");
  const [hospitalAffiliation, setHospitalAffiliation] = useState("");

  // Lab
  const [facilityName, setFacilityName] = useState("");
  const [licenseNumber, setLicenseNumber] = useState("");
  const [accreditation, setAccreditation] = useState("NABL");
  const [hfrId, setHfrId] = useState("");

  // Pharmacy
  const [pharmacyName, setPharmacyName] = useState("");
  const [drugLicenseNumber, setDrugLicenseNumber] = useState("");
  const [addressLine, setAddressLine] = useState("");
  const [city, setCity] = useState("");
  const [stateName, setStateName] = useState("");
  const [pincode, setPincode] = useState("");

  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!isLoading && isAuthenticated && user) {
      window.location.href = getPortalRouteForRole(user.role);
    }
  }, [isAuthenticated, user, isLoading]);

  useEffect(() => {
    fetch("/api/v1/facilities/regions")
      .then((r) => (r.ok ? r.json() : null))
      .then((j) => setRegions(j?.data?.states || []))
      .catch(() => {});
  }, []);

  const lookupJoinCode = async () => {
    setLookupResult(null);
    setError(null);
    const code = joinCode.trim().toUpperCase();
    if (!code) return;
    const res = await fetch(`/api/v1/facilities/lookup?join_code=${encodeURIComponent(code)}`);
    if (!res.ok) {
      setError("No hospital or clinic found with that join code.");
      return;
    }
    setLookupResult((await res.json()).data || null);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    if (password.length < 8) {
      setError("Password must be at least 8 characters.");
      return;
    }
    if (password !== confirmPassword) {
      setError("Passwords do not match.");
      return;
    }
    if (!dpdpConsent) {
      setError("Please accept the DPDP privacy consent to create an account.");
      return;
    }
    const payload: RegisterPayload = {
      role,
      full_name: fullName.trim(),
      email: email.trim(),
      phone_number: phone.trim() || undefined,
      password,
      remember_me: rememberMe,
      dpdp_consent_accepted: dpdpConsent,
      dpdp_consent_version: "v1.0-2026-12",
      clinic_name: role !== "patient" ? clinicName.trim() || undefined : undefined,
      address_line: addressLine.trim() || undefined,
      city: city.trim() || undefined,
      state: stateName.trim() || undefined,
      pincode: pincode.trim() || undefined,
    };
    if (role === "patient") {
      payload.date_of_birth = dob || undefined;
      payload.gender = gender || undefined;
      payload.abha_address = abhaAddress.trim() || undefined;
    } else if (role === "doctor") {
      payload.registration_number = regNumber.trim();
      payload.medical_council = medicalCouncil.trim() || undefined;
      payload.specialty = specialty;
      payload.qualifications = qualifications.trim() || undefined;
      payload.hospital_affiliation = hospitalAffiliation.trim() || undefined;
      payload.practice_mode = practiceMode;
      if (practiceMode === "join_hospital") {
        payload.join_code = joinCode.trim().toUpperCase();
      } else {
        payload.state_lgd_code = stateLgdCode || undefined;
        payload.district_name = districtName.trim() || undefined;
      }
    } else if (role === "hospital_admin") {
      payload.facility_name = facilityName.trim();
      payload.facility_type = facilityType;
      payload.state_lgd_code = stateLgdCode;
      payload.district_name = districtName.trim();
    } else if (role === "lab") {
      payload.facility_name = facilityName.trim() || fullName.trim();
      payload.license_number = licenseNumber.trim();
      payload.accreditation = accreditation;
      payload.hfr_id = hfrId.trim() || undefined;
      payload.join_code = joinCode.trim().toUpperCase() || undefined;
    } else if (role === "pharmacy") {
      payload.pharmacy_name = pharmacyName.trim() || fullName.trim();
      payload.drug_license_number = drugLicenseNumber.trim();
      payload.hfr_id = hfrId.trim() || undefined;
      payload.join_code = joinCode.trim().toUpperCase() || undefined;
    }

    setSubmitting(true);
    const res = await register(payload);
    setSubmitting(false);
    if (!res.ok || !res.user) {
      setError(res.error || "Registration failed.");
      return;
    }
    window.location.href = getPortalRouteForRole(res.user.role);
  };

  if (isLoading || (isAuthenticated && user)) {
    return (
      <div className="min-h-[calc(100vh-8rem)] flex items-center justify-center bg-white">
        <RefreshCw className="h-6 w-6 animate-spin text-[#0b4d8c]" />
      </div>
    );
  }

  const inputCls =
    "w-full h-10 px-3 rounded-[8px] border border-[#d1d5db] bg-white text-sm text-[#111827] placeholder:text-[#9ca3af] focus:outline-none focus:border-[#0b4d8c]";

  const roleTabs: { id: RegRole; label: string; icon: React.ComponentType<{ className?: string }> }[] = [
    { id: "patient", label: "Patient", icon: User },
    { id: "doctor", label: "Doctor", icon: Stethoscope },
    { id: "hospital_admin", label: "Hospital", icon: Building2 },
    { id: "lab", label: "Lab", icon: FlaskConical },
    { id: "pharmacy", label: "Pharmacy", icon: Pill },
  ];

  const selectedRegion = regions.find((r) => r.lgd_code === stateLgdCode);

  return (
    <div className="min-h-[calc(100vh-8rem)] flex items-center justify-center px-4 py-12 bg-[#f8fafc]">
      <div className="w-full max-w-xl space-y-5">
        <div className="text-center space-y-2">
          <div className="flex justify-center">
            <BrandLogo size="lg" showSubtitle={false} />
          </div>
          <h1 className="text-2xl sm:text-3xl font-bold text-[#0b4d8c]">Register on NIRMAYA</h1>
          <p className="text-xs sm:text-sm text-[#4b5563]">
            Create a live account for instant pilot access (shown as Unverified until Admin approval).
          </p>
        </div>

        <div className="grid grid-cols-2 sm:grid-cols-5 gap-1.5 p-1 bg-[#f0f6ff] rounded-[8px] border border-[#0b4d8c]/20 text-xs">
          {roleTabs.map(({ id, label, icon: Icon }) => (
            <button
              key={id}
              type="button"
              onClick={() => { setRole(id); setMode("manual"); setError(null); }}
              className={`py-2 px-2 rounded-[6px] flex items-center justify-center gap-1.5 cursor-pointer ${
                role === id ? "bg-[#0b4d8c] text-white font-semibold" : "text-[#4b5563] hover:bg-white"
              }`}
            >
              <Icon className="h-3.5 w-3.5" />
              <span>{label}</span>
            </button>
          ))}
        </div>

        <Card variant="elevated" className="p-6 space-y-4 border border-[#e5e7eb] shadow-sm">
          {role === "patient" && (
            <div className="grid grid-cols-2 gap-1 p-1 bg-[#f9fafb] rounded-[8px] border border-[#e5e7eb] text-xs">
              <button
                type="button"
                onClick={() => setMode("manual")}
                className={`py-1.5 rounded-[6px] cursor-pointer ${mode === "manual" ? "bg-[#0b4d8c] text-white font-semibold" : "text-[#4b5563]"}`}
              >
                Email &amp; Password
              </button>
              <button
                type="button"
                onClick={() => setMode("abdm_sandbox")}
                className={`py-1.5 rounded-[6px] cursor-pointer ${mode === "abdm_sandbox" ? "bg-white border border-[#d1d5db] font-semibold" : "text-[#6b7280]"}`}
              >
                ABDM / DigiLocker (Sandbox)
              </button>
            </div>
          )}

          {mode === "abdm_sandbox" && role === "patient" ? (
            <div className="rounded-[8px] border border-[#fde68a] bg-[#fffbeb] p-4 space-y-2 text-xs text-[#92400e]">
              <div className="flex items-center justify-between">
                <span className="font-semibold">ABDM / DigiLocker Registration</span>
                <Badge variant="default" size="sm">Sandbox / Coming Soon</Badge>
              </div>
              <p>
                Live UIDAI Aadhaar OTP and DigiLocker OAuth keys are not connected yet. Please register with <strong>Email &amp; Password</strong> so your records persist securely.
              </p>
              <Button type="button" variant="outline" size="sm" onClick={() => setMode("manual")}>
                Use Email &amp; Password
              </Button>
            </div>
          ) : (
            <form onSubmit={handleSubmit} className="space-y-3">
              {error && (
                <div className="p-3 rounded-[8px] bg-[#fef2f2] border border-[#fecaca] text-xs text-[#991b1b] flex items-center gap-2">
                  <AlertCircle className="h-4 w-4 shrink-0" />
                  <span>{error}</span>
                </div>
              )}

              <div className="grid sm:grid-cols-2 gap-3">
                <div className="space-y-1">
                  <label className="text-xs font-semibold text-[#111827] flex items-center gap-1">
                    <User className="h-3.5 w-3.5 text-[#0b4d8c]" />
                    {role === "pharmacy" ? "Pharmacist Name *" : role === "lab" ? "Contact Person *" : "Full Name *"}
                  </label>
                  <input required value={fullName} onChange={(e) => setFullName(e.target.value)} className={inputCls} placeholder="Legal name" />
                </div>
                <div className="space-y-1">
                  <label className="text-xs font-semibold text-[#111827] flex items-center gap-1">
                    <Phone className="h-3.5 w-3.5 text-[#0b4d8c]" />
                    Mobile Number
                  </label>
                  <input value={phone} onChange={(e) => setPhone(e.target.value)} className={inputCls} placeholder="+919876543210" />
                </div>
              </div>

              <div className="space-y-1">
                <label className="text-xs font-semibold text-[#111827] flex items-center gap-1">
                  <Mail className="h-3.5 w-3.5 text-[#0b4d8c]" />
                  Email Address *
                </label>
                <input type="email" required value={email} onChange={(e) => setEmail(e.target.value)} className={inputCls} placeholder="you@example.com" />
              </div>

              {role === "patient" && (
                <div className="grid sm:grid-cols-3 gap-3">
                  <div className="space-y-1">
                    <label className="text-xs font-semibold text-[#111827]">Date of Birth</label>
                    <input type="date" value={dob} onChange={(e) => setDob(e.target.value)} className={inputCls} />
                  </div>
                  <div className="space-y-1">
                    <label className="text-xs font-semibold text-[#111827]">Gender</label>
                    <select value={gender} onChange={(e) => setGender(e.target.value)} className={inputCls}>
                      <option value="">Optional</option>
                      <option value="male">Male</option>
                      <option value="female">Female</option>
                      <option value="other">Other</option>
                    </select>
                  </div>
                  <div className="space-y-1">
                    <label className="text-xs font-semibold text-[#111827]">ABHA Handle</label>
                    <input value={abhaAddress} onChange={(e) => setAbhaAddress(e.target.value)} className={inputCls} placeholder="name@abdm" />
                  </div>
                </div>
              )}

              {role === "doctor" && (
                <div className="space-y-3">
                  <div className="grid grid-cols-2 gap-1 p-1 bg-[#f9fafb] rounded-[8px] border border-[#e5e7eb] text-xs">
                    <button
                      type="button"
                      onClick={() => { setPracticeMode("private_opd"); setLookupResult(null); }}
                      className={`py-1.5 rounded-[6px] cursor-pointer ${practiceMode === "private_opd" ? "bg-[#0b4d8c] text-white font-semibold" : "text-[#4b5563]"}`}
                    >
                      Solo Private OPD
                    </button>
                    <button
                      type="button"
                      onClick={() => setPracticeMode("join_hospital")}
                      className={`py-1.5 rounded-[6px] cursor-pointer ${practiceMode === "join_hospital" ? "bg-[#0b4d8c] text-white font-semibold" : "text-[#4b5563]"}`}
                    >
                      Join a Hospital (Code)
                    </button>
                  </div>
                  <div className="grid sm:grid-cols-2 gap-3">
                    <div className="space-y-1">
                      <label className="text-xs font-semibold text-[#111827]">Council Registration No. *</label>
                      <input required value={regNumber} onChange={(e) => setRegNumber(e.target.value)} className={inputCls} placeholder="WBMC-12345" />
                    </div>
                    <div className="space-y-1">
                      <label className="text-xs font-semibold text-[#111827]">Medical Council</label>
                      <input value={medicalCouncil} onChange={(e) => setMedicalCouncil(e.target.value)} className={inputCls} placeholder="State Medical Council" />
                    </div>
                    <div className="space-y-1">
                      <label className="text-xs font-semibold text-[#111827]">Specialty</label>
                      <select value={specialty} onChange={(e) => setSpecialty(e.target.value)} className={inputCls}>
                        {SPECIALTIES.map((sp) => (
                          <option key={sp} value={sp}>{sp}</option>
                        ))}
                      </select>
                    </div>
                    <div className="space-y-1">
                      <label className="text-xs font-semibold text-[#111827]">Qualifications</label>
                      <input value={qualifications} onChange={(e) => setQualifications(e.target.value)} className={inputCls} placeholder="MBBS, MD" />
                    </div>
                  </div>
                  {practiceMode === "join_hospital" ? (
                    <div className="space-y-1.5">
                      <label className="text-xs font-semibold text-[#111827]">Hospital Join Code *</label>
                      <div className="flex gap-2">
                        <input required value={joinCode} onChange={(e) => setJoinCode(e.target.value)} className={`${inputCls} font-mono uppercase`} placeholder="NIR-XXXX-XX" />
                        <Button type="button" variant="outline" size="sm" onClick={lookupJoinCode}>Verify</Button>
                      </div>
                      {lookupResult && (
                        <p className="text-[11px] text-[#046a38]">
                          Found: <strong>{lookupResult.name}</strong> ({lookupResult.facility_type.replace("_", " ")}, {lookupResult.district_name || lookupResult.state || "—"}) — {lookupResult.is_verified ? "Verified" : "Pending District Approval"}
                        </p>
                      )}
                    </div>
                  ) : (
                    <div className="grid sm:grid-cols-2 gap-3">
                      <div className="space-y-1">
                        <label className="text-xs font-semibold text-[#111827]">State / UT *</label>
                        <select required value={stateLgdCode} onChange={(e) => setStateLgdCode(e.target.value)} className={inputCls}>
                          <option value="">Select State / UT</option>
                          {regions.map((r) => (
                            <option key={r.lgd_code} value={r.lgd_code}>{r.name}</option>
                          ))}
                        </select>
                      </div>
                      <div className="space-y-1">
                        <label className="text-xs font-semibold text-[#111827]">District *</label>
                        <input required list="reg-district-options" value={districtName} onChange={(e) => setDistrictName(e.target.value)} className={inputCls} placeholder="Enter district" />
                        <datalist id="reg-district-options">
                          {(selectedRegion?.districts || []).map((d) => (
                            <option key={d.path} value={d.name} />
                          ))}
                        </datalist>
                      </div>
                      <div className="sm:col-span-2 space-y-1">
                        <label className="text-xs font-semibold text-[#111827]">Private OPD / Clinic Name</label>
                        <input value={hospitalAffiliation} onChange={(e) => setHospitalAffiliation(e.target.value)} className={inputCls} placeholder="Auto-created with you as its admin (max 1 doctor)" />
                      </div>
                    </div>
                  )}
                </div>
              )}

              {role === "hospital_admin" && (
                <div className="grid sm:grid-cols-2 gap-3">
                  <div className="space-y-1">
                    <label className="text-xs font-semibold text-[#111827]">Hospital / Nursing Home Name *</label>
                    <input required value={facilityName} onChange={(e) => setFacilityName(e.target.value)} className={inputCls} placeholder="City Nursing Home" />
                  </div>
                  <div className="space-y-1">
                    <label className="text-xs font-semibold text-[#111827]">Facility Type *</label>
                    <select value={facilityType} onChange={(e) => setFacilityType(e.target.value as "hospital" | "nursing_home")} className={inputCls}>
                      <option value="hospital">Hospital</option>
                      <option value="nursing_home">Nursing Home</option>
                    </select>
                  </div>
                  <div className="space-y-1">
                    <label className="text-xs font-semibold text-[#111827]">State / UT *</label>
                    <select required value={stateLgdCode} onChange={(e) => setStateLgdCode(e.target.value)} className={inputCls}>
                      <option value="">Select State / UT</option>
                      {regions.map((r) => (
                        <option key={r.lgd_code} value={r.lgd_code}>{r.name}</option>
                      ))}
                    </select>
                  </div>
                  <div className="space-y-1">
                    <label className="text-xs font-semibold text-[#111827]">District *</label>
                    <input required list="reg-hosp-district-options" value={districtName} onChange={(e) => setDistrictName(e.target.value)} className={inputCls} placeholder="Enter district" />
                    <datalist id="reg-hosp-district-options">
                      {(selectedRegion?.districts || []).map((d) => (
                        <option key={d.path} value={d.name} />
                      ))}
                    </datalist>
                  </div>
                </div>
              )}

              {role === "lab" && (
                <div className="grid sm:grid-cols-2 gap-3">
                  <div className="space-y-1">
                    <label className="text-xs font-semibold text-[#111827] flex items-center gap-1">
                      <Building2 className="h-3.5 w-3.5 text-[#0b4d8c]" />
                      Facility Name *
                    </label>
                    <input required value={facilityName} onChange={(e) => setFacilityName(e.target.value)} className={inputCls} placeholder="Diagnostic center name" />
                  </div>
                  <div className="space-y-1">
                    <label className="text-xs font-semibold text-[#111827]">Facility License No. *</label>
                    <input required value={licenseNumber} onChange={(e) => setLicenseNumber(e.target.value)} className={inputCls} placeholder="LIC-LAB-001" />
                  </div>
                  <div className="space-y-1">
                    <label className="text-xs font-semibold text-[#111827]">Accreditation</label>
                    <select value={accreditation} onChange={(e) => setAccreditation(e.target.value)} className={inputCls}>
                      {ACCREDITATIONS.map((a) => (
                        <option key={a} value={a}>{a}</option>
                      ))}
                    </select>
                  </div>
                  <div className="space-y-1">
                    <label className="text-xs font-semibold text-[#111827]">HFR ID (Optional)</label>
                    <input value={hfrId} onChange={(e) => setHfrId(e.target.value)} className={inputCls} placeholder="IN-XX-0001" />
                  </div>
                </div>
              )}

              {role === "pharmacy" && (
                <div className="grid sm:grid-cols-2 gap-3">
                  <div className="space-y-1">
                    <label className="text-xs font-semibold text-[#111827] flex items-center gap-1">
                      <Building2 className="h-3.5 w-3.5 text-[#0b4d8c]" />
                      Pharmacy Name *
                    </label>
                    <input required value={pharmacyName} onChange={(e) => setPharmacyName(e.target.value)} className={inputCls} placeholder="Dispensary / Medical Store" />
                  </div>
                  <div className="space-y-1">
                    <label className="text-xs font-semibold text-[#111827]">Drug License No. *</label>
                    <input required value={drugLicenseNumber} onChange={(e) => setDrugLicenseNumber(e.target.value)} className={inputCls} placeholder="DL-20B-0001" />
                  </div>
                  <div className="space-y-1">
                    <label className="text-xs font-semibold text-[#111827]">HFR ID (Optional)</label>
                    <input value={hfrId} onChange={(e) => setHfrId(e.target.value)} className={inputCls} placeholder="IN-XX-PHARM-01" />
                  </div>
                  <div className="space-y-1">
                    <label className="text-xs font-semibold text-[#111827]">City</label>
                    <input value={city} onChange={(e) => setCity(e.target.value)} className={inputCls} placeholder="City" />
                  </div>
                </div>
              )}

              {(role === "lab" || role === "pharmacy") && (
                <div className="grid sm:grid-cols-3 gap-3">
                  <input value={addressLine} onChange={(e) => setAddressLine(e.target.value)} className={`${inputCls} sm:col-span-1`} placeholder="Street address" />
                  <input value={stateName} onChange={(e) => setStateName(e.target.value)} className={inputCls} placeholder="State" />
                  <input value={pincode} onChange={(e) => setPincode(e.target.value)} className={inputCls} placeholder="PIN code" />
                </div>
              )}

              {(role === "lab" || role === "pharmacy") && (
                <div className="space-y-1.5">
                  <label className="text-xs font-semibold text-[#111827]">Hospital Join Code (Optional)</label>
                  <div className="flex gap-2">
                    <input value={joinCode} onChange={(e) => setJoinCode(e.target.value)} className={`${inputCls} font-mono uppercase`} placeholder="NIR-XXXX-XX (leave blank if independent)" />
                    <Button type="button" variant="outline" size="sm" onClick={lookupJoinCode}>Verify</Button>
                  </div>
                  {lookupResult && (
                    <p className="text-[11px] text-[#046a38]">
                      Found: <strong>{lookupResult.name}</strong> ({lookupResult.facility_type.replace("_", " ")})
                    </p>
                  )}
                </div>
              )}

              {(role === "lab" || role === "pharmacy") && (
                <div className="space-y-1">
                  <label className="text-xs font-semibold text-[#111827]">Clinic / Facility Group Name (Optional)</label>
                  <input value={clinicName} onChange={(e) => setClinicName(e.target.value)} className={inputCls} placeholder="Groups labs and pharmacies in the same pilot clinic" />
                </div>
              )}

              <div className="grid sm:grid-cols-2 gap-3">
                <div className="space-y-1">
                  <label className="text-xs font-semibold text-[#111827] flex items-center gap-1">
                    <Lock className="h-3.5 w-3.5 text-[#0b4d8c]" />
                    Password * (min 8 chars)
                  </label>
                  <input type="password" required minLength={8} value={password} onChange={(e) => setPassword(e.target.value)} className={inputCls} placeholder="Create password" />
                </div>
                <div className="space-y-1">
                  <label className="text-xs font-semibold text-[#111827]">Confirm Password *</label>
                  <input type="password" required minLength={8} value={confirmPassword} onChange={(e) => setConfirmPassword(e.target.value)} className={inputCls} placeholder="Re-enter password" />
                </div>
              </div>

              <label className="flex items-start gap-2 text-xs text-[#374151] cursor-pointer pt-1">
                <input type="checkbox" required checked={dpdpConsent} onChange={(e) => setDpdpConsent(e.target.checked)} className="h-4 w-4 mt-0.5 rounded border-[#d1d5db] text-[#0b4d8c]" />
                <span>
                  I consent to processing my health and account data under the DPDP Act 2023 (Notice{" "}
                  <strong className="font-mono">v1.0-2026-12</strong>; zero clinical record access for Hospital/District Admins) as described in the{" "}
                  <Link href="/privacy" className="text-[#0b4d8c] underline">Privacy Policy</Link> and{" "}
                  <Link href="/terms" className="text-[#0b4d8c] underline">Terms</Link>. *
                </span>
              </label>

              <label className="flex items-center gap-2 text-xs text-[#374151] cursor-pointer">
                <input type="checkbox" checked={rememberMe} onChange={(e) => setRememberMe(e.target.checked)} className="h-4 w-4 rounded border-[#d1d5db] text-[#0b4d8c]" />
                <span>Keep me signed in for 30 days</span>
              </label>

              <Button type="submit" variant="primary" isLoading={submitting} className="w-full justify-center">
                <span>
                  Create {role === "hospital_admin" ? "Hospital Admin" : role.charAt(0).toUpperCase() + role.slice(1)} Account
                </span>
                <ArrowRight className="h-4 w-4 ml-1" />
              </Button>
            </form>
          )}
        </Card>

        <p className="text-center text-xs text-[#6b7280]">
          Already have an account?{" "}
          <Link href="/login" className="font-semibold text-[#0b4d8c] hover:underline">
            Sign In
          </Link>
        </p>
      </div>
    </div>
  );
}
