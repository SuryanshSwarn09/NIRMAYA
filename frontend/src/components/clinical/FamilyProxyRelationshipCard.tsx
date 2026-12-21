"use client";

import React, { useState } from "react";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import {
  AlertCircle,
  ArrowRight,
  CheckCircle2,
  Clock,
  FileText,
  Lock,
  Plus,
  ShieldCheck,
  UserCheck,
  Users,
} from "lucide-react";

export interface DependentRelationshipUI {
  relationshipId: string;
  dependentName: string;
  relationshipType: "CHILD_MINOR" | "PARENT_SENIOR" | "LEGAL_WARD" | "SPOUSE_PROXY";
  relationshipLabel: string;
  dependentAge: number;
  dependentAbha: string;
  dependentPatientId: string;
  verificationTier: string;
  verificationDocHash: string;
  accessScope: "FULL_MANAGEMENT" | "APPOINTMENTS_ONLY" | "RECORDS_VIEW_ONLY";
  status: "ACTIVE" | "REVOKED";
  authorizedAt: string;
  zeroContaminationIsolated: boolean;
  clinicalSummary: {
    lastEncounter: string;
    pendingAppointments: number;
    activeMedications: number;
    immunizationStatus: string;
  };
}

export interface AuditLogUI {
  logId: string;
  timestamp: string;
  action: string;
  resource: string;
  actor: string;
  ip: string;
  authorized: boolean;
}

const INITIAL_DEPENDENTS: DependentRelationshipUI[] = [];

const INITIAL_AUDIT_LOGS: Record<string, AuditLogUI[]> = {};

export function FamilyProxyRelationshipCard() {
  const [dependents, setDependents] = useState<DependentRelationshipUI[]>(INITIAL_DEPENDENTS);
  const [selectedRelationshipId, setSelectedRelationshipId] = useState<string>("");
  const [viewContext, setViewContext] = useState<string | null>(null);
  const [isAddingDependent, setIsAddingDependent] = useState<boolean>(false);
  const [formName, setFormName] = useState<string>("");
  const [formType, setFormType] = useState<"CHILD_MINOR" | "PARENT_SENIOR" | "LEGAL_WARD">("CHILD_MINOR");
  const [formDob, setFormDob] = useState<string>("");
  const [formConsent, setFormConsent] = useState<boolean>(false);
  const [formTier, setFormTier] = useState<string>("DIGILOCKER_BIRTH_CERTIFICATE");
  const [actionSuccessMessage, setActionSuccessMessage] = useState<string | null>(null);

  const selected = dependents.find((d) => d.relationshipId === selectedRelationshipId) || dependents[0] || null;
  const auditLogs = selected ? INITIAL_AUDIT_LOGS[selected.relationshipId] || [] : [];

  const handleRevoke = (relId: string) => {
    setActionSuccessMessage(
      `Backend persistence is not enabled for Family Proxy records in pilot mode (no changes saved for ${relId}).`
    );
    setTimeout(() => setActionSuccessMessage(null), 5000);
  };

  const handleSwitchContext = (dep: DependentRelationshipUI) => {
    setViewContext(dep.dependentName);
    setActionSuccessMessage(`Preview context switched to ${dep.dependentName}.`);
    setTimeout(() => setActionSuccessMessage(null), 4000);
  };

  const handleCreateDependent = (e: React.FormEvent) => {
    e.preventDefault();
    if (!formName.trim()) return;
    setActionSuccessMessage(
      "Family Proxy registration requires PostgreSQL backend persistence and DigiLocker/e-KYC integration (not enabled in pilot mode). No record was created."
    );
    setIsAddingDependent(false);
    setFormName("");
    setFormDob("");
    setFormConsent(false);
    setTimeout(() => setActionSuccessMessage(null), 6000);
  };

  return (
    <Card className="border border-[#e5e7eb] bg-[#ffffff] shadow-sm rounded-lg overflow-hidden">
      {/* Top Header */}
      <div className="border-b border-[#e5e7eb] p-5 sm:p-6 bg-[#ffffff]">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="min-w-0 flex-1">
            <div className="flex flex-wrap items-center gap-2 mb-1">
              <span className="text-xs font-semibold tracking-wider text-[#6b7280] uppercase">
                DPDP Act 2023 Sec 9 Design
              </span>
              <Badge variant="pending" size="sm">Not Persisted (Pilot)</Badge>
              <Badge variant="neutral" size="sm">Isolation Design Preview</Badge>
            </div>
            <h2 className="text-lg sm:text-xl font-semibold text-[#111111] tracking-tight">
              Dependent &amp; Family Health Proxy Manager
            </h2>
            <p className="text-xs sm:text-sm text-[#4b5563] mt-0.5">
              Authenticated Guardian (Preview). Separate record isolation for minor children and senior parents — backend persistence pending.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2 shrink-0">
            {viewContext && (
              <Badge variant="emerald" className="px-2.5 py-1 text-xs">
                Active Context: {viewContext}
              </Badge>
            )}
            <Button
              variant="outline"
              size="sm"
              onClick={() => setIsAddingDependent(!isAddingDependent)}
              className="text-xs font-medium text-[#111111] border-[#e5e7eb] hover:bg-[#f9fafb] whitespace-nowrap shrink-0"
            >
              <Plus className="w-3.5 h-3.5 mr-1" />
              Add Dependent Proxy
            </Button>
          </div>
        </div>

        {actionSuccessMessage && (
          <div className="mt-4 p-3 bg-[#fff4e5] border border-[#fed7aa] rounded text-xs text-[#b45309] flex items-center gap-2">
            <AlertCircle className="w-4 h-4 flex-shrink-0" />
            <span>{actionSuccessMessage}</span>
          </div>
        )}
      </div>

      {/* Add Dependent Form Modal / Panel */}
      {isAddingDependent && (
        <div className="border-b border-[#e5e7eb] bg-[#f9fafb] p-6">
          <div className="max-w-2xl">
            <h3 className="text-sm font-semibold text-[#111111] mb-1">
              Register New Dependent Health Proxy
            </h3>
            <p className="text-xs text-[#4b5563] mb-4">
              Under DPDP Act Section 9, parental/guardian consent and cryptographic document verification are required.
            </p>

            <form onSubmit={handleCreateDependent} className="space-y-4">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-medium text-[#374151] mb-1">
                    Dependent Legal Full Name
                  </label>
                  <input
                    type="text"
                    required
                    value={formName}
                    onChange={(e) => setFormName(e.target.value)}
                    placeholder="Enter dependent legal full name"
                    className="w-full text-xs px-3 py-2 border border-[#d1d5db] rounded bg-[#ffffff] text-[#111111] focus:outline-none focus:border-[#111111]"
                  />
                </div>

                <div>
                  <label className="block text-xs font-medium text-[#374151] mb-1">
                    Relationship Category
                  </label>
                  <select
                    value={formType}
                    onChange={(e) => setFormType(e.target.value as any)}
                    className="w-full text-xs px-3 py-2 border border-[#d1d5db] rounded bg-[#ffffff] text-[#111111] focus:outline-none focus:border-[#111111]"
                  >
                    <option value="CHILD_MINOR">Child Minor (&lt; 18 years)</option>
                    <option value="PARENT_SENIOR">Parent Senior (&gt; 60 years)</option>
                    <option value="LEGAL_WARD">Legal Ward (Judicial Guardianship)</option>
                  </select>
                </div>

                <div>
                  <label className="block text-xs font-medium text-[#374151] mb-1">
                    Date of Birth
                  </label>
                  <input
                    type="date"
                    required
                    value={formDob}
                    onChange={(e) => setFormDob(e.target.value)}
                    className="w-full text-xs px-3 py-2 border border-[#d1d5db] rounded bg-[#ffffff] text-[#111111] focus:outline-none focus:border-[#111111]"
                  />
                </div>

                <div>
                  <label className="block text-xs font-medium text-[#374151] mb-1">
                    Verification Authority
                  </label>
                  <select
                    value={formTier}
                    onChange={(e) => setFormTier(e.target.value)}
                    className="w-full text-xs px-3 py-2 border border-[#d1d5db] rounded bg-[#ffffff] text-[#111111] focus:outline-none focus:border-[#111111]"
                  >
                    <option value="DIGILOCKER_BIRTH_CERTIFICATE">DigiLocker Verified Birth Certificate</option>
                    <option value="AADHAAR_DEMOGRAPHIC_EKYC">Aadhaar Demographic e-KYC</option>
                    <option value="COURT_LEGAL_GUARDIANSHIP_ORDER">Court Legal Guardianship Order</option>
                  </select>
                </div>
              </div>

              <div className="flex items-start gap-2 pt-1">
                <input
                  type="checkbox"
                  id="consentCheckbox"
                  required
                  checked={formConsent}
                  onChange={(e) => setFormConsent(e.target.checked)}
                  className="mt-0.5 rounded border-[#d1d5db] text-[#111111] focus:ring-[#111111]"
                />
                <label htmlFor="consentCheckbox" className="text-xs text-[#4b5563]">
                  I formally attest that I am the legal parent or authorized guardian of this dependent, adhering to DPDP Act 2023 Section 9 and the National Health Authority guidelines.
                </label>
              </div>

              <div className="flex items-center gap-2 pt-2">
                <Button
                  type="submit"
                  size="sm"
                  className="bg-[#111111] text-[#ffffff] hover:bg-[#262626] text-xs"
                >
                  Confirm & Link Dependent
                </Button>
                <Button
                  type="button"
                  variant="outline"
                  size="sm"
                  onClick={() => setIsAddingDependent(false)}
                  className="text-xs text-[#4b5563] border-[#e5e7eb]"
                >
                  Cancel
                </Button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Dependent Switcher Tabs */}
      <div className="border-b border-[#e5e7eb] px-6 py-3 bg-[#f9fafb] flex items-center gap-2 overflow-x-auto">
        <span className="text-xs font-medium text-[#6b7280] mr-2 flex items-center gap-1">
          <Users className="w-3.5 h-3.5" />
          Dependents:
        </span>
        {dependents.map((dep) => {
          const isActive = dep.relationshipId === selectedRelationshipId;
          return (
            <button
              key={dep.relationshipId}
              onClick={() => setSelectedRelationshipId(dep.relationshipId)}
              className={`px-3 py-1.5 rounded text-xs font-medium transition-colors flex items-center gap-2 border ${
                isActive
                  ? "bg-[#ffffff] text-[#111111] border-[#d1d5db] shadow-xs"
                  : "bg-transparent text-[#6b7280] border-transparent hover:text-[#111111] hover:bg-[#ffffff]/50"
              }`}
            >
              <span>{dep.dependentName}</span>
              <span className="text-[10px] text-[#9ca3af]">({dep.dependentAge}y)</span>
              {dep.status === "ACTIVE" ? (
                <span className="w-1.5 h-1.5 rounded-full bg-[#10b981]" />
              ) : (
                <span className="w-1.5 h-1.5 rounded-full bg-[#ef4444]" />
              )}
            </button>
          );
        })}
      </div>

      {/* Selected Dependent Content */}
      {!selected ? (
        <div className="p-8 text-center text-xs text-[#6b7280] space-y-1">
          <Users className="w-8 h-8 text-[#9ca3af] mx-auto mb-2" />
          <p className="font-semibold text-[#111827]">No Dependent Proxies Linked</p>
          <p>
            Sample fictional dependents have been removed. Persistent Family Proxy storage is not yet enabled in pilot mode.
          </p>
        </div>
      ) : (
      <div className="p-5 sm:p-6 space-y-6">
        {/* Meta Bar */}
        <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4 p-4 rounded-lg border border-[#e5e7eb] bg-[#f9fafb]">
          <div className="min-w-0">
            <span className="text-[11px] font-medium text-[#6b7280] uppercase tracking-wide block">
              Dependent ABHA &amp; ID
            </span>
            <div className="font-mono text-xs font-semibold text-[#111111] mt-0.5 break-all">
              {selected.dependentAbha}
            </div>
            <div className="text-[11px] text-[#6b7280] font-mono mt-0.5 break-all">
              {selected.dependentPatientId}
            </div>
          </div>

          <div className="min-w-0">
            <span className="text-[11px] font-medium text-[#6b7280] uppercase tracking-wide block">
              Relationship &amp; Scope
            </span>
            <div className="text-xs font-medium text-[#111111] mt-0.5">
              {selected.relationshipLabel}
            </div>
            <div className="text-[11px] text-[#6b7280] mt-0.5">
              Scope: {selected.accessScope}
            </div>
          </div>

          <div className="min-w-0">
            <span className="text-[11px] font-medium text-[#6b7280] uppercase tracking-wide block">
              Verification Authority
            </span>
            <div className="text-xs font-medium text-[#111111] mt-0.5 flex items-center gap-1 break-words">
              <ShieldCheck className="w-3.5 h-3.5 text-[#059669] shrink-0" />
              <span>{selected.verificationTier.replace(/_/g, " ")}</span>
            </div>
            <div className="text-[10px] font-mono text-[#6b7280] truncate mt-0.5" title={selected.verificationDocHash}>
              Hash: {selected.verificationDocHash.slice(0, 16)}...
            </div>
          </div>

          <div className="flex flex-col justify-center items-start xl:items-end gap-2">
            <div className="flex flex-wrap items-center gap-2">
              <Button
                size="sm"
                variant="outline"
                onClick={() => handleSwitchContext(selected)}
                className="text-xs font-medium text-[#111111] border-[#d1d5db] hover:bg-[#ffffff] whitespace-nowrap"
              >
                <UserCheck className="w-3.5 h-3.5 mr-1" />
                Switch Context
              </Button>
              {selected.status === "ACTIVE" ? (
                <Button
                  size="sm"
                  variant="outline"
                  onClick={() => handleRevoke(selected.relationshipId)}
                  className="text-xs font-medium text-[#991b1b] border-[#fecaca] hover:bg-[#fef2f2] whitespace-nowrap"
                >
                  Revoke Proxy
                </Button>
              ) : (
                <Badge variant="critical">REVOKED</Badge>
              )}
            </div>
          </div>
        </div>

        {/* 2-Column Grid: Invariant Checklist & Clinical Summary */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {/* Column 1: Zero-Contamination Architecture Invariants */}
          <div className="border border-[#e5e7eb] rounded-lg p-5 bg-[#ffffff]">
            <h3 className="text-xs font-semibold text-[#111111] uppercase tracking-wide mb-3 flex items-center gap-2">
              <Lock className="w-3.5 h-3.5 text-[#111111]" />
              Zero-Contamination Architecture Guard
            </h3>
            <ul className="space-y-3 text-xs text-[#374151]">
              <li className="flex items-start gap-2">
                <CheckCircle2 className="w-4 h-4 text-[#059669] flex-shrink-0 mt-0.5" />
                <div>
                  <span className="font-medium text-[#111111]">Independent Patient Vault:</span> Dependent records are isolated in distinct database rows. No pediatric or geriatric data resides in guardian profile.
                </div>
              </li>
              <li className="flex items-start gap-2">
                <CheckCircle2 className="w-4 h-4 text-[#059669] flex-shrink-0 mt-0.5" />
                <div>
                  <span className="font-medium text-[#111111]">DPDP Act Section 9 Compliance:</span> Verifiable parental consent record permanently anchored to relationship registration.
                </div>
              </li>
              <li className="flex items-start gap-2">
                <CheckCircle2 className="w-4 h-4 text-[#059669] flex-shrink-0 mt-0.5" />
                <div>
                  <span className="font-medium text-[#111111]">Age-of-Majority Enforcement:</span> Minor child privileges automatically lock and prompt adult re-authorization upon reaching 18 years of age.
                </div>
              </li>
              <li className="flex items-start gap-2">
                <CheckCircle2 className="w-4 h-4 text-[#059669] flex-shrink-0 mt-0.5" />
                <div>
                  <span className="font-medium text-[#111111]">Cryptographic Document Provenance:</span> DigiLocker / Aadhaar verification artifacts anchored with SHA-256 hashes.
                </div>
              </li>
            </ul>
          </div>

          {/* Column 2: Clinical Care Summary */}
          <div className="border border-[#e5e7eb] rounded-lg p-5 bg-[#ffffff]">
            <h3 className="text-xs font-semibold text-[#111111] uppercase tracking-wide mb-3 flex items-center gap-2">
              <FileText className="w-3.5 h-3.5 text-[#111111]" />
              Dependent Clinical Care Status
            </h3>
            <div className="space-y-3 text-xs">
              <div className="flex justify-between py-1 border-b border-[#f3f4f6]">
                <span className="text-[#6b7280]">Latest Clinical Encounter:</span>
                <span className="font-medium text-[#111111]">{selected.clinicalSummary.lastEncounter}</span>
              </div>
              <div className="flex justify-between py-1 border-b border-[#f3f4f6]">
                <span className="text-[#6b7280]">Pending OPD Appointments:</span>
                <span className="font-medium text-[#111111]">{selected.clinicalSummary.pendingAppointments} scheduled</span>
              </div>
              <div className="flex justify-between py-1 border-b border-[#f3f4f6]">
                <span className="text-[#6b7280]">Active Regimens / Meds:</span>
                <span className="font-medium text-[#111111]">{selected.clinicalSummary.activeMedications} active</span>
              </div>
              <div className="flex justify-between py-1">
                <span className="text-[#6b7280]">Immunization / Care Plan:</span>
                <span className="font-medium text-[#059669]">{selected.clinicalSummary.immunizationStatus}</span>
              </div>
            </div>
          </div>
        </div>

        {/* Immutable Forensic Audit Trail */}
        <div className="border border-[#e5e7eb] rounded-lg p-5 bg-[#ffffff]">
          <div className="flex items-center justify-between mb-3">
            <h3 className="text-xs font-semibold text-[#111111] uppercase tracking-wide flex items-center gap-2">
              <Clock className="w-3.5 h-3.5 text-[#111111]" />
              Immutable Forensic Proxy Audit Trail
            </h3>
            <span className="text-[11px] text-[#6b7280]">
              Showing {auditLogs.length} verified operations
            </span>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full min-w-[640px] text-left text-xs border-collapse">
              <thead>
                <tr className="border-b border-[#e5e7eb] bg-[#f9fafb] text-[#6b7280]">
                  <th className="py-2 px-3 font-medium whitespace-nowrap">Timestamp</th>
                  <th className="py-2 px-3 font-medium whitespace-nowrap">Action Performed</th>
                  <th className="py-2 px-3 font-medium whitespace-nowrap">Resource Accessed</th>
                  <th className="py-2 px-3 font-medium whitespace-nowrap">Actor</th>
                  <th className="py-2 px-3 font-medium whitespace-nowrap">Network Origin</th>
                  <th className="py-2 px-3 font-medium whitespace-nowrap">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#f3f4f6]">
                {auditLogs.map((log) => (
                  <tr key={log.logId} className="hover:bg-[#f9fafb]">
                    <td className="py-2.5 px-3 font-mono text-[11px] text-[#4b5563] whitespace-nowrap">{log.timestamp}</td>
                    <td className="py-2.5 px-3 font-semibold text-[#111111] whitespace-nowrap">{log.action}</td>
                    <td className="py-2.5 px-3 font-mono text-[11px] text-[#6b7280] whitespace-nowrap">{log.resource}</td>
                    <td className="py-2.5 px-3 text-[#374151] whitespace-nowrap">{log.actor}</td>
                    <td className="py-2.5 px-3 font-mono text-[11px] text-[#6b7280] whitespace-nowrap">{log.ip}</td>
                    <td className="py-2.5 px-3 whitespace-nowrap">
                      {log.authorized ? (
                        <Badge variant="emerald" size="sm">AUTHORIZED</Badge>
                      ) : (
                        <Badge variant="critical" size="sm">DENIED</Badge>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
      )}
    </Card>
  );
}

