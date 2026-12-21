"use client";

import React, { useState, useEffect, useCallback } from "react";
import Link from "next/link";
import Image from "next/image";
import { Button, Badge, Card, CardTitle, CardDescription } from "@/components/ui";
import { useAuth } from "@/context/AuthContext";
import { DoctorDeskQrCard, OpdSessionItem } from "@/components/clinical/DoctorDeskQrCard";
import { DoctorOnboardingChecklist } from "@/components/clinical/DoctorOnboardingChecklist";
import { DoctorMyClinicCard } from "@/components/clinical/DoctorMyClinicCard";
import { 
  Stethoscope, 
  Calendar, 
  Clock, 
  FileText, 
  CheckCircle2, 
  User, 
  Activity, 
  Video, 
  FlaskConical, 
  ShieldCheck, 
  Pill,
  Heart,
  AlertTriangle,
  Play,
  ArrowRight,
  Sparkles,
  ExternalLink,
  Bell,
  ShieldAlert,
  Unlock
} from "lucide-react";
import { DoctorSlotManager } from "@/components/appointments";
import { 
  ProblemListPanel, 
  VitalsTelemetryPanel, 
  SoapNoteEditor, 
  DiagnosticOrderTracker,
  MedicationCatalogBrowser,
  PrescriptionAuthoringPad,
  ClinicianConsultationQueue,
  QueueAppointment,
  PatientDemographicBanner,
  PatientDemographics,
  ClinicalQuickActionRail,
  ClinicalTabType,
  AbdmGatewayStatusCard,
  HprOnboardingCard,
  HipBridgeConsoleCard,
  ClinicalAlertToastSystem,
  BreakTheGlassModal,
  FamilyProxyRelationshipCard,
  ChildAbhaBindingCard,
  GuardianConsentDelegationCard,
  MultiGuardianConflictResolutionCard,
  ExpressOpdConsole,
} from "@/components/clinical";
import { useClinicalNotificationsWebSocket } from "@/hooks/useClinicalNotificationsWebSocket";
import { TelemedicineReadinessModal } from "@/components/patient";
import { SoapNote } from "@/lib/api";

interface DoctorProfileData {
  hpr_id?: string | null;
  registration_number?: string | null;
  medical_council?: string | null;
  specialty?: string | null;
  hospital_affiliation?: string | null;
}

interface ClinicSummary {
  id: string;
  name: string;
  is_verified?: boolean;
}

const EMPTY_PATIENT: PatientDemographics = {
  id: "",
  name: "No patient selected",
  abhaNumber: "",
  abhaAddress: "",
  primaryConditions: [],
  allergies: [],
  activeMedicationsCount: 0,
  recentEncountersCount: 0,
};

export default function DoctorEMRPage() {
  const { user } = useAuth();
  const doctorId = user?.id || "";
  const doctorName = user?.fullName || "Clinician";

  const [doctorProfile, setDoctorProfile] = useState<DoctorProfileData | null>(null);
  const [clinic, setClinic] = useState<ClinicSummary | null>(null);
  const [liveSessions, setLiveSessions] = useState<QueueAppointment[]>([]);

  const [workspaceMode, setWorkspaceMode] = useState<"express_opd" | "specialist_vault" | "my_clinic">("express_opd");
  const [activeTab, setActiveTab] = useState<ClinicalTabType>("queue");
  const [selectedAppointment, setSelectedAppointment] = useState<QueueAppointment | null>(null);
  const [isTelemedicineModalOpen, setIsTelemedicineModalOpen] = useState(false);
  const [signedNotes, setSignedNotes] = useState<Record<string, SoapNote>>({});
  const [noteAttestationSuccess, setNoteAttestationSuccess] = useState<string | null>(null);
  const [prescriptionSuccess, setPrescriptionSuccess] = useState<string | null>(null);
  const [isAlertsDrawerOpen, setIsAlertsDrawerOpen] = useState(false);
  const [isBtgModalOpen, setIsBtgModalOpen] = useState(false);

  useEffect(() => {
    let active = true;
    const loadMetadata = async () => {
      try {
        const [docRes, facRes] = await Promise.all([
          fetch("/api/v1/doctors/me", { credentials: "include" }),
          fetch("/api/v1/facilities/my", { credentials: "include" }),
        ]);
        if (!active) return;
        if (docRes.ok) {
          const docJson = await docRes.json();
          if (docJson?.data) setDoctorProfile(docJson.data);
        }
        if (facRes.ok) {
          const facJson = await facRes.json();
          if (facJson?.data?.facility) setClinic(facJson.data.facility);
        }
      } catch {
        // Leave unset on transient network failure; UI renders honest empty states.
      }
    };
    if (doctorId) loadMetadata();
    return () => {
      active = false;
    };
  }, [doctorId]);

  const handleSessionsChange = useCallback((sessions: OpdSessionItem[]) => {
    const mapped: QueueAppointment[] = sessions.map((s) => ({
      id: s.id,
      patientId: s.patient_id,
      patientName: s.patient_name,
      patientAbha: s.patient_abha || "",
      scheduledTime: s.room_label || "Walk-in",
      scheduledDate: "Today",
      appointmentType: "routine_checkup",
      status:
        s.status === "in_consultation"
          ? "in_progress"
          : s.status === "completed"
          ? "completed"
          : "confirmed",
      reason: s.queue_token_no ? `OPD QR Check-In • Token #${s.queue_token_no}` : "OPD QR Check-In",
    }));
    setLiveSessions(mapped);
  }, []);

  const {
    alerts,
    unreadCount,
    latestPanicAlert,
    acknowledgeAlert,
    dismissPanicAlert,
  } = useClinicalNotificationsWebSocket({
    doctorId,
  });

  // Clinician Keyboard Ergonomics: Alt+1..Alt+6 (and fast number keys outside form inputs)
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      const target = e.target as HTMLElement | null;
      const isInput = target && (
        target.tagName === "INPUT" ||
        target.tagName === "TEXTAREA" ||
        target.isContentEditable ||
        target.tagName === "SELECT"
      );

      const tabMap: Record<string, ClinicalTabType> = {
        "1": "queue",
        "2": "soap",
        "3": "prescriptions",
        "4": "diagnostics",
        "5": "problems",
        "6": "vitals",
        "7": "sandbox_preview",
      };

      if (e.altKey && tabMap[e.key]) {
        e.preventDefault();
        setActiveTab(tabMap[e.key]);
      } else if (!e.altKey && !e.ctrlKey && !e.metaKey && !isInput && tabMap[e.key]) {
        // Fast tab switch for active clinician when browsing panels
        setActiveTab(tabMap[e.key]);
      }
    };

    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, []);

  // Active patient profile derived from the selected queue appointment
  const activePatient: PatientDemographics = selectedAppointment
    ? {
        id: selectedAppointment.patientId,
        name: selectedAppointment.patientName,
        abhaNumber: selectedAppointment.patientAbha || "",
        abhaAddress: "",
        phone: selectedAppointment.patientPhone,
        primaryConditions: [],
        allergies: [],
        latestVitals: selectedAppointment.vitalsSummary,
        activeMedicationsCount: 0,
        recentEncountersCount: 0,
      }
    : EMPTY_PATIENT;

  const isTelemed = selectedAppointment?.appointmentType === "teleconsultation";

  const handleSelectAppointment = (appt: QueueAppointment) => {
    setSelectedAppointment(appt);
  };

  const handleStartConsultation = (appt: QueueAppointment) => {
    setSelectedAppointment(appt);
  };

  const handleLaunchTelemedicine = (appt?: QueueAppointment) => {
    if (appt) {
      setSelectedAppointment(appt);
    }
    setIsTelemedicineModalOpen(true);
  };

  const handleNoteSigned = (note: SoapNote) => {
    setSignedNotes((prev) => ({
      ...prev,
      [activePatient.id]: note,
    }));
    setNoteAttestationSuccess(
      `Encounter SOAP documentation for ${activePatient.name} has been cryptographically signed and sealed under IMC standards.`
    );
    setTimeout(() => setNoteAttestationSuccess(null), 6000);
  };

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-6 bg-white min-h-screen">
      
      {/* 1. Top Clinician Practice Header (Cal.com & Sovereign Standard) */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-5 border-b border-[#e5e7eb]">
        <div className="flex items-center gap-3.5">
          <div className="flex items-center justify-center p-2 rounded-xl border border-[#e5e7eb] bg-white shadow-2xs">
            <Image src="/logo.png" alt="NIRMAYA" width={32} height={32} className="rounded-full" />
          </div>
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <h1 className="text-xl sm:text-2xl font-bold tracking-tight text-[#111827]">
                {doctorName}
              </h1>
              {user?.isVerified ? (
                <Badge variant="verified" size="sm">Verified</Badge>
              ) : (
                <Badge variant="pending" size="sm">Unverified Pilot Account</Badge>
              )}
              {doctorProfile?.hpr_id && (
                <Badge variant="abdm" size="sm">HPR Linked</Badge>
              )}
              {doctorProfile?.registration_number && (
                <Badge variant="neutral" size="sm">Reg: {doctorProfile.registration_number}</Badge>
              )}
            </div>
            <p className="text-xs text-[#6b7280]">
              {doctorProfile?.hpr_id ? (
                <>
                  Independent Clinician Portal (Pilot) • HPR:{" "}
                  <span className="font-mono text-[#111827]">{doctorProfile.hpr_id}</span>
                </>
              ) : (
                clinic?.name
                  ? `Independent Clinician Portal (Pilot) • ${clinic.name}`
                  : "Independent Clinician Portal (Pilot)"
              )}
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2 self-start sm:self-auto">
          <Badge variant="emerald" size="sm">Clinical Session Active</Badge>
          <button
            type="button"
            onClick={() => setIsAlertsDrawerOpen(true)}
            className="relative p-2 rounded-md border border-[#E5E7EB] hover:bg-gray-50 text-gray-700 transition-colors"
            title="Clinical Alerts & Lab Panic Values"
            aria-label="Open clinical alerts"
          >
            <Bell className="w-4 h-4" />
            {unreadCount > 0 && (
              <span className="absolute -top-1 -right-1 flex h-4 min-w-[16px] px-1 items-center justify-center rounded-full bg-red-600 text-[10px] font-bold text-white shadow-xs">
                {unreadCount}
              </span>
            )}
          </button>
          <Link href="/patient">
            <Button variant="secondary" size="sm">
              Switch to Patient View
            </Button>
          </Link>
        </div>
      </div>

      {/* Dual-Mode OPD QR Check-In & Mutual Consultation Handshake */}
      <DoctorOnboardingChecklist />
      <DoctorDeskQrCard onSessionsChange={handleSessionsChange} />

      {/* Dual Workspace Mode Switcher: Express 45s OPD Console vs Specialist EMR Vault */}
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between rounded-xl border border-gray-200 bg-gray-50/70 p-3">
        <div>
          <div className="flex items-center gap-2">
            <span className="flex h-2 w-2 rounded-full bg-emerald-500" />
            <h2 className="text-sm font-bold text-gray-900">
              {workspaceMode === "express_opd"
                ? "Express 45-Second Doctor Consultation Console (High-Velocity OPD)"
                : "Specialist Comprehensive EMR Vault"}
            </h2>
          </div>
          <p className="text-xs text-gray-500 mt-0.5">
            {workspaceMode === "express_opd"
              ? "Designed for high-throughput OPD queues (60-100 pts/morning) with 1-click complaint chips, plain Rx bundles, and sub-50ms HPR sign."
              : "Full longitudinal clinical specialist workspace: SOAP documentation, PACS radiology, vital telemetry, and problem lists."}
          </p>
        </div>

        <div className="flex items-center rounded-lg border border-[#d1d5db] bg-white p-1 text-xs shadow-2xs">
          <button
            type="button"
            onClick={() => setWorkspaceMode("express_opd")}
            className={`px-3 py-1.5 text-xs font-semibold rounded-md transition-all cursor-pointer ${
              workspaceMode === "express_opd"
                ? "bg-[#0b4d8c] text-white shadow-xs"
                : "text-[#4b5563] hover:text-[#0b4d8c] hover:bg-[#f0f6ff]"
            }`}
          >
            Express 45s OPD Mode
          </button>
          <button
            type="button"
            onClick={() => setWorkspaceMode("specialist_vault")}
            className={`px-3 py-1.5 text-xs font-semibold rounded-md transition-all cursor-pointer ${
              workspaceMode === "specialist_vault"
                ? "bg-[#0b4d8c] text-white shadow-xs"
                : "text-[#4b5563] hover:text-[#0b4d8c] hover:bg-[#f0f6ff]"
            }`}
          >
            Specialist EMR Vault
          </button>
          <button
            type="button"
            onClick={() => setWorkspaceMode("my_clinic")}
            className={`px-3 py-1.5 text-xs font-semibold rounded-md transition-all cursor-pointer ${
              workspaceMode === "my_clinic"
                ? "bg-[#0b4d8c] text-white shadow-xs"
                : "text-[#4b5563] hover:text-[#0b4d8c] hover:bg-[#f0f6ff]"
            }`}
          >
            My Clinic
          </button>
        </div>
      </div>

      {workspaceMode === "my_clinic" ? (
        <DoctorMyClinicCard />
      ) : workspaceMode === "express_opd" ? (
        <ExpressOpdConsole
          doctorId={doctorId}
          doctorName={doctorName}
          doctorHpr={doctorProfile?.hpr_id || ""}
          facilityId={clinic?.id || ""}
          onSwitchToSpecialistVault={() => setWorkspaceMode("specialist_vault")}
        />
      ) : (
        <>
      {/* 2. Active Patient Demographic & Clinical Banner */}
      <PatientDemographicBanner
        patient={activePatient}
        encounterReason={selectedAppointment?.reason}
        isConsultationActive={selectedAppointment?.status === "in_progress"}
        onViewFullRecord={() => setActiveTab("problems")}
        onLaunchTelemedicine={isTelemed ? () => handleLaunchTelemedicine() : undefined}
      />

      {/* Break-The-Glass Emergency Action Banner (Cal.com Alert Standard) */}
      <div className="rounded-[8px] border border-red-200 bg-red-50 p-3 flex flex-col sm:flex-row sm:items-center justify-between gap-3 shadow-2xs">
        <div className="flex items-center gap-2">
          <ShieldAlert className="w-4 h-4 text-red-600 shrink-0" />
          <span className="text-xs text-red-900 font-medium">
            Emergency Trauma Protocol: Patient unconscious or incapacitated? Access Zero-Knowledge Emergency Vault.
          </span>
        </div>
        <button
          type="button"
          onClick={() => setIsBtgModalOpen(true)}
          className="shrink-0 self-start sm:self-auto flex items-center gap-1.5 px-3 py-1.5 rounded-md bg-red-600 hover:bg-red-700 text-white text-xs font-semibold shadow-xs cursor-pointer transition-colors"
        >
          <Unlock className="w-3.5 h-3.5" />
          Break-The-Glass (BTG) Override
        </button>
      </div>

      {/* 3. Clinical Quick Action Rail (Cal.com Tabs) */}
      <ClinicalQuickActionRail
        activeTab={activeTab}
        onChangeTab={(tab) => setActiveTab(tab)}
        onLaunchTelemedicine={() => handleLaunchTelemedicine()}
        isTelemedicineEncounter={isTelemed}
      />

      {/* 4. Main Tab Content Views */}
      {activeTab === "slots" ? (
        <div className="animate-fade-in">
          <DoctorSlotManager
            doctorId={doctorId}
            doctorName={doctorName}
          />
        </div>
      ) : activeTab === "soap" ? (
        <div className="animate-fade-in max-w-5xl mx-auto space-y-4">
          {noteAttestationSuccess && (
            <div className="p-3 bg-emerald-50 border border-emerald-200 rounded-xl text-xs text-emerald-800 flex items-center justify-between animate-in fade-in">
              <div className="flex items-center gap-2 font-medium">
                <CheckCircle2 className="h-4 w-4 text-emerald-600" />
                <span>{noteAttestationSuccess}</span>
              </div>
              <button
                type="button"
                onClick={() => setActiveTab("prescriptions")}
                className="underline font-semibold hover:text-emerald-950 flex items-center gap-1 cursor-pointer"
              >
                <span>Proceed to e-Prescriptions</span>
                <ArrowRight className="h-3 w-3" />
              </button>
            </div>
          )}
          <SoapNoteEditor
            key={activePatient.id}
            patientId={activePatient.id}
            patientName={activePatient.name}
            doctorId={doctorId}
            doctorName={doctorName}
            doctorSpecialty={doctorProfile?.specialty || ""}
            doctorRegNumber={doctorProfile?.registration_number || ""}
            encounterId={selectedAppointment?.id}
            initialNote={signedNotes[activePatient.id]}
            prefilledVitals={activePatient.latestVitals}
            prefilledConditions={activePatient.primaryConditions}
            onNoteSigned={handleNoteSigned}
          />
        </div>
      ) : activeTab === "diagnostics" ? (
        <div className="animate-fade-in max-w-5xl mx-auto">
          <DiagnosticOrderTracker
            key={activePatient.id}
            patientId={activePatient.id}
            patientName={activePatient.name}
            doctorId={doctorId}
            isDoctorView={true}
          />
        </div>
      ) : activeTab === "problems" ? (
        <div className="animate-fade-in max-w-5xl mx-auto">
          <ProblemListPanel
            patientId={activePatient.id}
            patientName={activePatient.name}
            isDoctorView={true}
          />
        </div>
      ) : activeTab === "vitals" ? (
        <div className="animate-fade-in max-w-5xl mx-auto">
          <VitalsTelemetryPanel
            patientId={activePatient.id}
            patientName={activePatient.name}
            isDoctorView={true}
          />
        </div>
      ) : activeTab === "medications" ? (
        <div className="animate-fade-in max-w-5xl mx-auto">
          <MedicationCatalogBrowser />
        </div>
      ) : activeTab === "prescriptions" ? (
        <div className="animate-fade-in max-w-5xl mx-auto space-y-4">
          {prescriptionSuccess && (
            <div className="p-3 bg-emerald-50 border border-emerald-200 rounded-xl text-xs text-emerald-800 flex items-center justify-between animate-in fade-in shadow-xs">
              <div className="flex items-center gap-2 font-medium">
                <CheckCircle2 className="h-4 w-4 text-emerald-600 shrink-0" />
                <span>{prescriptionSuccess}</span>
              </div>
              <button
                type="button"
                onClick={() => setActiveTab("diagnostics")}
                className="underline font-semibold hover:text-emerald-950 flex items-center gap-1 cursor-pointer shrink-0"
              >
                <span>Order Lab Panels</span>
                <ArrowRight className="h-3 w-3" />
              </button>
            </div>
          )}
          <PrescriptionAuthoringPad
            key={activePatient.id}
            patientId={activePatient.id}
            patientName={activePatient.name}
            doctorId={doctorId}
            doctorName={doctorName}
            doctorSpecialty={doctorProfile?.specialty || ""}
            doctorRegNumber={doctorProfile?.registration_number || ""}
            encounterId={selectedAppointment?.id}
            onPrescriptionSigned={() => {
              setPrescriptionSuccess(
                `Prescription successfully signed and sealed with SHA-256 for ${activePatient.name}. Transmitted to patient vault.`
              );
              setTimeout(() => setPrescriptionSuccess(null), 6000);
            }}
          />
        </div>
      ) : activeTab === "sandbox_preview" ? (
        <div className="animate-fade-in space-y-5">
          <div className="rounded-[8px] border border-amber-300 bg-amber-50 p-4 text-xs text-amber-950 space-y-1">
            <div className="flex flex-wrap items-center gap-2 font-semibold">
              <AlertTriangle className="h-4 w-4 text-amber-700 shrink-0" />
              <span>ABDM &amp; Family Proxy — Sandbox Preview (Not Live / Not Persisted)</span>
            </div>
            <p className="text-amber-900 leading-relaxed">
              Live ABDM Gateway exchange is disabled in pilot mode (<code className="font-mono">ABDM_LIVE_ENABLED=false</code>), and the DPDP Section 9 Family Proxy modules below are UI previews without PostgreSQL persistence. Do <strong>not</strong> enter real patient Aadhaar numbers or PHI.
            </p>
          </div>

          <HprOnboardingCard
            doctorId={doctorId}
            doctorName={user?.fullName || "Clinician"}
            initialHprId={doctorProfile?.hpr_id || ""}
            initialCouncilName={doctorProfile?.medical_council || ""}
            initialRegistrationNumber={doctorProfile?.registration_number || ""}
            initialSpecialty={doctorProfile?.specialty || ""}
          />
          <AbdmGatewayStatusCard />
          <HipBridgeConsoleCard />
          <FamilyProxyRelationshipCard />
          <ChildAbhaBindingCard />
          <GuardianConsentDelegationCard />
          <MultiGuardianConflictResolutionCard />
        </div>
      ) : (
        /* ========================================================================
           ACTIVE CONSULTATION QUEUE & EMR INTERFACE
           ======================================================================== */
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 animate-fade-in items-start">
          
          {/* Left Column (5 Cols): Real-time Clinician Consultation Queue */}
          <div className="lg:col-span-5 space-y-4">
            <div className="rounded-[8px] border border-[#d1d5db] bg-white p-4 sm:p-5 space-y-4 shadow-xs">
              <div className="flex items-center justify-between pb-3 border-b border-[#E5E7EB]">
                <div className="flex items-center gap-2">
                  <Calendar className="h-4 w-4 text-[#111827]" />
                  <CardTitle className="text-base">Consultation Queue</CardTitle>
                </div>
                <Badge variant="default" size="sm">
                  {liveSessions.length} {liveSessions.length === 1 ? "Encounter" : "Encounters"}
                </Badge>
              </div>

              <ClinicianConsultationQueue
                doctorId={doctorId}
                facilityId={clinic?.id || ""}
                facilityLabel={clinic?.name || ""}
                liveSessions={liveSessions}
                selectedAppointmentId={selectedAppointment?.id}
                onSelectAppointment={handleSelectAppointment}
                onStartConsultation={handleStartConsultation}
                onLaunchTelemedicine={handleLaunchTelemedicine}
                onCompleteConsultation={(id) => {
                  if (selectedAppointment?.id === id) {
                    setSelectedAppointment((prev) => (prev ? { ...prev, status: "completed" } : null));
                  }
                }}
              />

              {/* Bottom Quick Action to Manage Slots */}
              <div className="pt-3 border-t border-[#E5E7EB]">
                <button
                  type="button"
                  onClick={() => setActiveTab("slots")}
                  className="w-full py-2 px-3 rounded-lg border border-[#E5E7EB] bg-[#F9FAFB] text-xs font-semibold text-[#111827] hover:bg-[#E5E7EB] transition-all flex items-center justify-center gap-1.5 cursor-pointer"
                >
                  <Sparkles className="h-3.5 w-3.5 text-[#059669]" />
                  Manage Daily Practice Availability Slots
                </button>
              </div>
            </div>
          </div>

          {/* Right Column (7 Cols): Active Encounter Cockpit & Quick Documentation Actions */}
          <div className="lg:col-span-7 space-y-5">
            {/* 1. Active Encounter Header Card */}
            <Card variant="mockup" className="p-5 space-y-4">
              <div className="flex items-start justify-between pb-3 border-b border-[#E5E7EB] gap-3 flex-wrap">
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <CardTitle className="text-lg">
                      Encounter: {selectedAppointment?.patientName || activePatient.name}
                    </CardTitle>
                    {selectedAppointment?.status === "in_progress" ? (
                      <span className="inline-flex items-center gap-1.5 text-xs font-semibold text-[#059669] bg-[#ECFDF5] px-2.5 py-0.5 rounded-md border border-[#A7F3D0]">
                        <span className="h-2 w-2 rounded-full bg-[#059669] animate-pulse" />
                        In Progress
                      </span>
                    ) : selectedAppointment?.status === "completed" ? (
                      <span className="inline-flex items-center gap-1 text-xs font-semibold text-[#6B7280] bg-[#F3F4F6] px-2 py-0.5 rounded-md">
                        <CheckCircle2 className="h-3 w-3 text-[#059669]" />
                        Completed
                      </span>
                    ) : selectedAppointment ? (
                      <span className="inline-flex items-center gap-1 text-xs font-semibold text-[#D97706] bg-[#FEF3C7] px-2 py-0.5 rounded-md">
                        Waiting in Queue
                      </span>
                    ) : (
                      <span className="inline-flex items-center gap-1 text-xs font-semibold text-[#6B7280] bg-[#F3F4F6] px-2 py-0.5 rounded-md">
                        Idle
                      </span>
                    )}
                  </div>
                  <CardDescription className="mt-0.5">
                    {selectedAppointment
                      ? `${selectedAppointment.scheduledDate} • ${selectedAppointment.scheduledTime} • ${isTelemed ? "Teleconsultation (WebRTC Video)" : "In-Clinic Visit"}`
                      : "No active encounter"}
                  </CardDescription>
                </div>

                {isTelemed && (
                  <button
                    type="button"
                    onClick={() => handleLaunchTelemedicine()}
                    className="py-1.5 px-3 rounded-lg border border-[#2563EB] bg-[#2563EB] text-white text-xs font-semibold hover:bg-[#1D4ED8] transition-all flex items-center gap-1.5 cursor-pointer shadow-xs shrink-0"
                  >
                    <Video className="h-3.5 w-3.5" />
                    <span>Join Video</span>
                  </button>
                )}
              </div>

              {/* Chief Reason Box */}
              <div className="p-3.5 rounded-lg bg-[#F9FAFB] border border-[#E5E7EB] text-xs space-y-1">
                <span className="font-semibold text-[#111827] block">
                  Chief Complaint / Encounter Reason:
                </span>
                <p className="text-[#4B5563]">
                  {selectedAppointment?.reason || "No patient selected. Choose an encounter from the queue or confirm a QR check-in."}
                </p>
              </div>

              {/* One-Click Clinical Workflow Launchers */}
              <div className="space-y-2 pt-1">
                <h4 className="text-xs font-bold text-[#111827] uppercase tracking-wider">
                  Clinical Encounter Actions
                </h4>

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                  <button
                    type="button"
                    onClick={() => setActiveTab("soap")}
                    className="p-3 rounded-lg border border-[#E5E7EB] bg-white hover:border-[#111827] hover:bg-[#F9FAFB] transition-all text-left flex items-start gap-3 cursor-pointer group"
                  >
                    <div className="p-2 rounded-md bg-[#F3F4F6] text-[#111827] group-hover:bg-[#111111] group-hover:text-white transition-all">
                      <FileText className="h-4 w-4" />
                    </div>
                    <div>
                      <div className="text-xs font-bold text-[#111827] flex items-center gap-1">
                        SOAP Encounter Pad
                        <ArrowRight className="h-3 w-3 text-[#9CA3AF] group-hover:translate-x-0.5 transition-all" />
                      </div>
                      <div className="text-[11px] text-[#6B7280]">
                        Record S-O-A-P narrative & sign FHIR Composition
                      </div>
                    </div>
                  </button>

                  <button
                    type="button"
                    onClick={() => setActiveTab("prescriptions")}
                    className="p-3 rounded-lg border border-[#E5E7EB] bg-white hover:border-[#111827] hover:bg-[#F9FAFB] transition-all text-left flex items-start gap-3 cursor-pointer group"
                  >
                    <div className="p-2 rounded-md bg-[#ECFDF5] text-[#059669] group-hover:bg-[#059669] group-hover:text-white transition-all">
                      <Pill className="h-4 w-4" />
                    </div>
                    <div>
                      <div className="text-xs font-bold text-[#111827] flex items-center gap-1">
                        Author e-Prescription
                        <ArrowRight className="h-3 w-3 text-[#9CA3AF] group-hover:translate-x-0.5 transition-all" />
                      </div>
                      <div className="text-[11px] text-[#6B7280]">
                        RxNorm formulary search with instant DDI checks
                      </div>
                    </div>
                  </button>

                  <button
                    type="button"
                    onClick={() => setActiveTab("diagnostics")}
                    className="p-3 rounded-lg border border-[#E5E7EB] bg-white hover:border-[#111827] hover:bg-[#F9FAFB] transition-all text-left flex items-start gap-3 cursor-pointer group"
                  >
                    <div className="p-2 rounded-md bg-[#EFF6FF] text-[#2563EB] group-hover:bg-[#2563EB] group-hover:text-white transition-all">
                      <FlaskConical className="h-4 w-4" />
                    </div>
                    <div>
                      <div className="text-xs font-bold text-[#111827] flex items-center gap-1">
                        Order Lab Panels
                        <ArrowRight className="h-3 w-3 text-[#9CA3AF] group-hover:translate-x-0.5 transition-all" />
                      </div>
                      <div className="text-[11px] text-[#6B7280]">
                        LOINC requisitions for Lipid, CBC, Glucose
                      </div>
                    </div>
                  </button>

                  <button
                    type="button"
                    onClick={() => setActiveTab("problems")}
                    className="p-3 rounded-lg border border-[#E5E7EB] bg-white hover:border-[#111827] hover:bg-[#F9FAFB] transition-all text-left flex items-start gap-3 cursor-pointer group"
                  >
                    <div className="p-2 rounded-md bg-[#FEF3C7] text-[#D97706] group-hover:bg-[#D97706] group-hover:text-white transition-all">
                      <Heart className="h-4 w-4" />
                    </div>
                    <div>
                      <div className="text-xs font-bold text-[#111827] flex items-center gap-1">
                        Longitudinal Problem List
                        <ArrowRight className="h-3 w-3 text-[#9CA3AF] group-hover:translate-x-0.5 transition-all" />
                      </div>
                      <div className="text-[11px] text-[#6B7280]">
                        Manage SNOMED-CT / ICD-10 conditions
                      </div>
                    </div>
                  </button>
                </div>
              </div>

              {/* Vitals & Telemetry Overview */}
              <div className="pt-2 border-t border-[#E5E7EB]">
                <div className="flex items-center justify-between mb-2">
                  <span className="text-xs font-bold text-[#111827] uppercase tracking-wider">
                    Recent Vitals & Telemetry
                  </span>
                  <button
                    type="button"
                    onClick={() => setActiveTab("vitals")}
                    className="text-xs text-[#2563EB] font-semibold hover:underline flex items-center gap-1 cursor-pointer"
                  >
                    <span>Full Observational Graph</span>
                    <ArrowRight className="h-3 w-3" />
                  </button>
                </div>

                <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 text-xs">
                  <div className="p-2.5 rounded-lg bg-[#F9FAFB] border border-[#E5E7EB]">
                    <span className="text-[10px] text-[#6B7280] block">Blood Pressure</span>
                    <span className="font-bold text-[#111827]">
                      {activePatient.latestVitals?.bp || "—"}
                    </span>
                    <span className="text-[9px] uppercase font-medium text-[#6B7280] block">
                      {activePatient.latestVitals?.bp ? "Recorded" : "No vitals recorded"}
                    </span>
                  </div>

                  <div className="p-2.5 rounded-lg bg-[#F9FAFB] border border-[#E5E7EB]">
                    <span className="text-[10px] text-[#6B7280] block">Heart Rate</span>
                    <span className="font-bold text-[#111827]">
                      {activePatient.latestVitals?.hr || "—"}
                    </span>
                    <span className="text-[9px] uppercase font-medium text-[#6B7280] block">
                      {activePatient.latestVitals?.hr ? "Recorded" : "No vitals recorded"}
                    </span>
                  </div>

                  <div className="p-2.5 rounded-lg bg-[#F9FAFB] border border-[#E5E7EB]">
                    <span className="text-[10px] text-[#6B7280] block">Oxygen (SpO2)</span>
                    <span className="font-bold text-[#111827]">
                      {activePatient.latestVitals?.spo2 || "—"}
                    </span>
                    <span className="text-[9px] uppercase font-medium text-[#6B7280] block">
                      {activePatient.latestVitals?.spo2 ? "Recorded" : "No vitals recorded"}
                    </span>
                  </div>

                  <div className="p-2.5 rounded-lg bg-[#F9FAFB] border border-[#E5E7EB]">
                    <span className="text-[10px] text-[#6B7280] block">Body Mass Index</span>
                    <span className="font-bold text-[#111827]">
                      {activePatient.latestVitals?.bmi || "—"}
                    </span>
                    <span className="text-[9px] uppercase font-medium text-[#6B7280] block">
                      {activePatient.latestVitals?.bmi ? "Recorded" : "No vitals recorded"}
                    </span>
                  </div>
                </div>
              </div>
            </Card>

            {/* 2. Pilot Clinical Session Notice */}
            <div className="p-4 rounded-xl border border-[#e5e7eb] bg-[#f9fafb] text-xs flex flex-wrap items-center justify-between gap-3">
              <div className="flex items-center gap-2.5 min-w-0">
                <ShieldCheck className="h-5 w-5 text-[#4b5563] shrink-0" />
                <div>
                  <div className="font-bold text-[#111827]">
                    Pilot Clinical Session • ABDM Integration Pending
                  </div>
                  <div className="text-[11px] text-[#6b7280]">
                    Encounters and prescriptions are stored in the pilot PostgreSQL database. External ABDM CareContext linkage is currently disabled.
                  </div>
                </div>
              </div>
              <Badge variant="default" size="sm">Pilot Mode</Badge>
            </div>

          </div>

        </div>
      )}

        </>
      )}

      {/* 5. Telemedicine Consultation Readiness & WebRTC Diagnostics Modal */}
      <TelemedicineReadinessModal
        isOpen={isTelemedicineModalOpen}
        onClose={() => setIsTelemedicineModalOpen(false)}
        doctorName={doctorName}
        doctorSpecialty={doctorProfile?.specialty || ""}
        appointmentTime={
          selectedAppointment
            ? `${selectedAppointment.scheduledDate}, ${selectedAppointment.scheduledTime}`
            : "Unscheduled"
        }
        roomToken={`nirmaya-webrtc-${selectedAppointment?.id || "pending"}`}
        onJoinRoom={() => {
          setIsTelemedicineModalOpen(false);
          setActiveTab("soap");
        }}
      />

      {/* 6. Clinical Alerts, Lab Panic-Value Toast Banner & Drawer */}
      <ClinicalAlertToastSystem
        latestPanicAlert={latestPanicAlert}
        alerts={alerts}
        unreadCount={unreadCount}
        isOpenDrawer={isAlertsDrawerOpen}
        onCloseDrawer={() => setIsAlertsDrawerOpen(false)}
        onAcknowledge={acknowledgeAlert}
        onDismissPanic={dismissPanicAlert}
      />

      {/* 7. Break-The-Glass (BTG) Emergency Access Modal */}
      <BreakTheGlassModal
        isOpen={isBtgModalOpen}
        onClose={() => setIsBtgModalOpen(false)}
        patientName={activePatient.name}
        patientAbha={activePatient.abhaNumber || ""}
        doctorId={doctorId}
        doctorHpr={doctorProfile?.hpr_id || ""}
        doctorName={doctorName}
        facilityId={clinic?.id || ""}
      />

    </div>
  );
}
