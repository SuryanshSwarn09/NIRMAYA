"use client";

import React, { useState, useEffect } from "react";
import { Server, Activity, ShieldCheck, RefreshCw, Zap, ArrowUpRight, CheckCircle2, Clock, Search, Link2, X, Award } from "lucide-react";
import { PatientDiscoverySimulatorModal } from "./PatientDiscoverySimulatorModal";
import { CareContextLinkageModal } from "./CareContextLinkageModal";

export interface AbdmM2AuditData {
  hip_id: string;
  facility_name: string;
  gateway_url: string;
  cm_id: string;
  compliance_status: string;
  certified_milestone: string;
  active_listeners_count: number;
  active_listeners: string[];
  total_webhooks_processed: number;
  total_discoveries_evaluated: number;
  ambiguity_protection_aborts: number;
  total_link_sessions: number;
  confirmed_link_sessions: number;
  failed_or_expired_sessions: number;
  avg_callback_latency_ms: number;
  timestamp_clock_drift_guard: string;
  audit_generated_at: string;
}

export interface WebhookEventItem {
  id: string;
  request_id: string;
  event_type: string;
  status: string;
  latency_ms: number;
  received_at: string;
  details?: Record<string, unknown>;
}

export interface HipBridgeStatus {
  status: string;
  hip_id: string;
  facility_name: string;
  gateway_url: string;
  cm_id: string;
  sandbox_mode: boolean;
  active_listeners: string[];
  total_events_processed: number;
  last_heartbeat_at: string;
}

export interface TestPingResult {
  success: boolean;
  request_id: string;
  http_status: number;
  message: string;
  callback_dispatched: boolean;
  callback_payload?: {
    requestId: string;
    auth?: {
      transactionId: string;
      mode: string;
      meta?: { hint?: string };
    };
    resp?: { requestId: string };
  };
}

interface HipBridgeConsoleCardProps {
  className?: string;
}

export function HipBridgeConsoleCard({ className = "" }: HipBridgeConsoleCardProps) {
  const [bridgeStatus, setBridgeStatus] = useState<HipBridgeStatus | null>(null);
  const [events, setEvents] = useState<WebhookEventItem[]>([]);
  const [loading, setLoading] = useState(false);
  const [pingLoading, setPingLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [lastPingResult, setLastPingResult] = useState<TestPingResult | null>(null);
  const [isDiscoveryModalOpen, setIsDiscoveryModalOpen] = useState(false);
  const [isLinkageModalOpen, setIsLinkageModalOpen] = useState(false);
  const [isAuditModalOpen, setIsAuditModalOpen] = useState(false);
  const [auditData, setAuditData] = useState<AbdmM2AuditData | null>(null);
  const [auditLoading, setAuditLoading] = useState(false);

  const fetchAuditData = async () => {
    try {
      setAuditLoading(true);
      const res = await fetch("/api/v1/abdm/m2/bridge/audit");
      if (res.ok) {
        const body = await res.json();
        if (body.data) setAuditData(body.data);
      } else {
        setAuditData(null);
      }
    } catch {
      setAuditData(null);
    } finally {
      setAuditLoading(false);
    }
  };

  const fetchBridgeData = async () => {
    try {
      setLoading(true);
      setErrorMsg(null);
      const [resStatus, resEvents] = await Promise.all([
        fetch("/api/v1/abdm/m2/bridge/status"),
        fetch("/api/v1/abdm/m2/bridge/events?limit=8"),
      ]);

      if (resStatus.ok) {
        const body = await resStatus.json();
        setBridgeStatus(body.data || null);
      } else {
        setBridgeStatus(null);
        setErrorMsg(
          resStatus.status === 503
            ? "ABDM M2 HIP Bridge is disabled in pilot mode (ABDM_LIVE_ENABLED=false)."
            : `Unable to load HIP Bridge status (HTTP ${resStatus.status}).`
        );
      }
      if (resEvents.ok) {
        const body = await resEvents.json();
        setEvents(Array.isArray(body.data) ? body.data : []);
      } else {
        setEvents([]);
      }
    } catch {
      setBridgeStatus(null);
      setEvents([]);
      setErrorMsg("Unable to reach ABDM M2 HIP Bridge endpoint.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchBridgeData();
  }, []);

  const handleTestPing = async () => {
    try {
      setPingLoading(true);
      setErrorMsg(null);
      setLastPingResult(null);
      const res = await fetch("/api/v1/abdm/m2/bridge/test-ping", {
        method: "POST",
      });
      if (res.ok) {
        const body = await res.json();
        if (body.data) {
          setLastPingResult(body.data);
          fetchBridgeData();
          return;
        }
      }
      setErrorMsg(
        res.status === 503
          ? "Test ping unavailable: ABDM M2 bridge is disabled in pilot mode (ABDM_LIVE_ENABLED=false)."
          : `Gateway ping failed (HTTP ${res.status}).`
      );
    } catch {
      setErrorMsg("Network error while executing gateway test ping.");
    } finally {
      setPingLoading(false);
    }
  };

  return (
    <div className={`bg-[#ffffff] border border-[#e5e7eb] rounded-[8px] p-5 shadow-xs font-sans text-[#111827] ${className}`}>
      {/* Header */}
      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-3 pb-4 border-b border-[#e5e7eb]">
        <div className="flex items-center gap-2.5 min-w-0">
          <div className="w-8 h-8 rounded-[6px] bg-[#f9fafb] border border-[#e5e7eb] flex items-center justify-center text-[#111827] shrink-0">
            <Server className="w-4 h-4" />
          </div>
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-2">
              <h3 className="text-sm font-semibold tracking-tight text-[#111827]">
                ABDM Milestone 2: HIP Bridge &amp; Webhook Ingest
              </h3>
              <span className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-[6px] text-xs font-medium border ${
                bridgeStatus
                  ? "bg-[#ecfdf5] text-[#065f46] border-[#a7f3d0]"
                  : "bg-[#f3f4f6] text-[#4b5563] border-[#d1d5db]"
              }`}>
                <span className={`w-1.5 h-1.5 rounded-full ${bridgeStatus ? "bg-[#10b981]" : "bg-[#9ca3af]"}`}></span>
                {bridgeStatus ? "Online (Sandbox)" : "Offline (Pilot)"}
              </span>
              <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-[6px] text-xs font-medium bg-[#fff4e5] text-[#b45309] border border-[#fed7aa]">
                <ShieldCheck className="w-3.5 h-3.5 text-[#b45309]" />
                Sandbox Preview
              </span>
            </div>
            <p className="text-xs text-[#6b7280] mt-0.5 truncate">
              {bridgeStatus
                ? <>Facility ID: <span className="font-mono text-[#374151]">{bridgeStatus.hip_id}</span> &bull; {bridgeStatus.facility_name}</>
                : "No live ABDM HIP facility bound in pilot mode"}
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            onClick={fetchBridgeData}
            disabled={loading}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium text-[#374151] bg-[#ffffff] border border-[#e5e7eb] rounded-[8px] hover:bg-[#f9fafb] transition-colors disabled:opacity-50 shrink-0 whitespace-nowrap"
            title="Refresh bridge telemetry"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? "animate-spin text-[#111827]" : ""}`} />
            Refresh
          </button>
          <button
            onClick={() => {
              fetchAuditData();
              setIsAuditModalOpen(true);
            }}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium text-[#374151] bg-[#ffffff] border border-[#e5e7eb] rounded-[8px] hover:bg-[#f9fafb] transition-colors shrink-0 whitespace-nowrap"
          >
            <Award className="w-3.5 h-3.5 text-[#4b5563]" />
            M2 Audit Report
          </button>
          <button
            onClick={() => setIsDiscoveryModalOpen(true)}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium text-[#374151] bg-[#ffffff] border border-[#e5e7eb] rounded-[8px] hover:bg-[#f9fafb] transition-colors shrink-0 whitespace-nowrap"
          >
            <Search className="w-3.5 h-3.5 text-[#4b5563]" />
            Simulate Discovery
          </button>
          <button
            onClick={() => setIsLinkageModalOpen(true)}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium text-[#374151] bg-[#ffffff] border border-[#e5e7eb] rounded-[8px] hover:bg-[#f9fafb] transition-colors shrink-0 whitespace-nowrap"
          >
            <Link2 className="w-3.5 h-3.5 text-[#4b5563]" />
            Link Care Contexts
          </button>
          <button
            onClick={handleTestPing}
            disabled={pingLoading}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium text-[#ffffff] bg-[#111827] rounded-[8px] hover:bg-[#1f2937] transition-colors disabled:opacity-50 shrink-0 whitespace-nowrap"
          >
            <Zap className={`w-3.5 h-3.5 ${pingLoading ? "animate-spin" : ""}`} />
            {pingLoading ? "Simulating..." : "Simulate Gateway Ping"}
          </button>
        </div>
      </div>

      {errorMsg && (
        <div className="mt-4 p-3 rounded-[6px] bg-[#fff4e5] border border-[#fed7aa] text-xs text-[#b45309]">
          {errorMsg}
        </div>
      )}

      {/* Bridge Telemetry Metrics Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 py-4 border-b border-[#e5e7eb] text-xs">
        <div className="p-3 rounded-[6px] bg-[#f9fafb] border border-[#e5e7eb] min-w-0">
          <span className="text-[#6b7280] block text-[11px] font-medium uppercase tracking-wider">Gateway Sandbox</span>
          <span className="font-semibold text-[#111827] mt-0.5 block">Target CM: {bridgeStatus?.cm_id || "—"}</span>
          <span className="text-[11px] text-[#4b5563] truncate block">{bridgeStatus?.gateway_url || "Not connected"}</span>
        </div>

        <div className="p-3 rounded-[6px] bg-[#f9fafb] border border-[#e5e7eb] min-w-0">
          <span className="text-[#6b7280] block text-[11px] font-medium uppercase tracking-wider">Inbound Listener</span>
          <span className="font-semibold text-[#111827] mt-0.5 block break-all">POST /v0.5/users/auth/init</span>
          <span className={`text-[11px] flex items-center gap-1 mt-0.5 ${bridgeStatus ? "text-[#059669]" : "text-[#6b7280]"}`}>
            <CheckCircle2 className={`w-3 h-3 ${bridgeStatus ? "text-[#10b981]" : "text-[#9ca3af]"}`} />
            {bridgeStatus ? "202 Accepted Ingest Active" : "Disabled (Pilot)"}
          </span>
        </div>

        <div className="p-3 rounded-[6px] bg-[#f9fafb] border border-[#e5e7eb] min-w-0">
          <span className="text-[#6b7280] block text-[11px] font-medium uppercase tracking-wider">Replay Defense</span>
          <span className="font-semibold text-[#111827] mt-0.5 block">&plusmn;300s Timestamp Drift</span>
          <span className="text-[11px] text-[#4b5563] block">ISO 8601 &bull; UUID Enforced</span>
        </div>

        <div className="p-3 rounded-[6px] bg-[#f9fafb] border border-[#e5e7eb] min-w-0">
          <span className="text-[#6b7280] block text-[11px] font-medium uppercase tracking-wider">Processed Webhooks</span>
          <span className="font-semibold text-[#111827] mt-0.5 block">{bridgeStatus?.total_events_processed ?? events.length} events</span>
          <span className="text-[11px] text-[#4b5563] flex items-center gap-1">
            <Clock className="w-3 h-3" />
            Background Dispatcher
          </span>
        </div>
      </div>

      {/* Simulation Result Banner */}
      {lastPingResult && (
        <div className="my-4 p-3.5 bg-[#f0fdf4] border border-[#bbf7d0] rounded-[6px] text-xs">
          <div className="flex items-start justify-between gap-2">
            <div className="flex items-center gap-2">
              <CheckCircle2 className="w-4 h-4 text-[#16a34a] shrink-0" />
              <div>
                <p className="font-medium text-[#166534]">
                  Simulated Gateway Ping Successful &bull; HTTP {lastPingResult.http_status} Accepted
                </p>
                <p className="text-[11px] text-[#15803d] mt-0.5">
                  Inbound Request ID: <span className="font-mono">{lastPingResult.request_id}</span>
                </p>
              </div>
            </div>
            <span className="px-2 py-0.5 rounded-[4px] text-[10px] font-mono bg-[#dcfce7] text-[#166534] border border-[#86efac]">
              CALLBACK CORRELATED
            </span>
          </div>

          {lastPingResult.callback_payload && (
            <div className="mt-2.5 p-2 bg-[#ffffff] border border-[#bbf7d0] rounded-[4px] font-mono text-[11px] text-[#374151] space-y-1">
              <div className="flex items-center justify-between">
                <span>resp.requestId:</span>
                <span className="text-[#166534] font-semibold">{lastPingResult.callback_payload.resp?.requestId}</span>
              </div>
              <div className="flex items-center justify-between">
                <span>transactionId:</span>
                <span className="text-[#6b7280] truncate max-w-[200px]">{lastPingResult.callback_payload.auth?.transactionId}</span>
              </div>
              <div className="flex items-center justify-between">
                <span>authMode:</span>
                <span className="text-[#111827] font-semibold">{lastPingResult.callback_payload.auth?.mode}</span>
              </div>
            </div>
          )}
        </div>
      )}

      {/* Inbound Webhook Audit Log Table */}
      <div className="mt-4">
        <div className="flex items-center justify-between mb-2">
          <h4 className="text-xs font-semibold uppercase tracking-wider text-[#6b7280]">
            Inbound Webhook Audit Log & Latency Telemetry
          </h4>
          <span className="text-[11px] text-[#9ca3af]">Showing last {events.length || 0} events</span>
        </div>

        {events.length === 0 ? (
          <div className="p-6 text-center border border-dashed border-[#e5e7eb] rounded-[6px] text-xs text-[#6b7280]">
            No incoming webhook events logged in this session yet. Click{" "}
            <span className="font-semibold text-[#111827]">[Simulate Gateway Ping]</span> above to execute a simulated ingest.
          </div>
        ) : (
          <div className="overflow-x-auto border border-[#e5e7eb] rounded-[6px]">
            <table className="w-full text-left text-xs">
              <thead className="bg-[#f9fafb] text-[#6b7280] font-medium border-b border-[#e5e7eb]">
                <tr>
                  <th className="py-2.5 px-3">Event Type</th>
                  <th className="py-2.5 px-3">Request ID</th>
                  <th className="py-2.5 px-3">Status</th>
                  <th className="py-2.5 px-3">Latency</th>
                  <th className="py-2.5 px-3">Received At</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#f3f4f6]">
                {events.map((ev) => (
                  <tr key={ev.id} className="hover:bg-[#f9fafb] transition-colors">
                    <td className="py-2.5 px-3 font-medium text-[#111827] flex items-center gap-1.5">
                      <Activity className="w-3 h-3 text-[#4b5563]" />
                      {ev.event_type}
                    </td>
                    <td className="py-2.5 px-3 font-mono text-[11px] text-[#4b5563]">
                      {ev.request_id.length > 18 ? `${ev.request_id.substring(0, 18)}...` : ev.request_id}
                    </td>
                    <td className="py-2.5 px-3">
                      {ev.status === "CALLBACK_SENT" ? (
                        <span className="inline-flex items-center gap-1 px-1.5 py-0.5 rounded-[4px] text-[10px] font-medium bg-[#ecfdf5] text-[#065f46] border border-[#a7f3d0]">
                          <CheckCircle2 className="w-2.5 h-2.5 text-[#10b981]" />
                          Callback Sent
                        </span>
                      ) : ev.status === "ACCEPTED" ? (
                        <span className="inline-flex items-center gap-1 px-1.5 py-0.5 rounded-[4px] text-[10px] font-medium bg-[#eff6ff] text-[#1e40af] border border-[#bfdbfe]">
                          202 Accepted
                        </span>
                      ) : (
                        <span className="inline-flex items-center gap-1 px-1.5 py-0.5 rounded-[4px] text-[10px] font-medium bg-[#fef2f2] text-[#991b1b] border border-[#fecaca]">
                          Failed
                        </span>
                      )}
                    </td>
                    <td className="py-2.5 px-3 font-mono text-[11px] text-[#6b7280]">
                      {ev.latency_ms > 0 ? `${ev.latency_ms.toFixed(1)}ms` : "<1ms"}
                    </td>
                    <td className="py-2.5 px-3 text-[#6b7280] text-[11px]">
                      {new Date(ev.received_at).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" })}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <PatientDiscoverySimulatorModal
        isOpen={isDiscoveryModalOpen}
        onClose={() => setIsDiscoveryModalOpen(false)}
      />

      <CareContextLinkageModal
        isOpen={isLinkageModalOpen}
        onClose={() => setIsLinkageModalOpen(false)}
      />

      {/* ABDM Milestone 2 Integration Audit Modal */}
      {isAuditModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-[#111827]/40 backdrop-blur-xs p-4">
          <div className="bg-[#ffffff] border border-[#e5e7eb] rounded-[8px] shadow-lg max-w-2xl w-full max-h-[85vh] flex flex-col font-sans text-[#111827]">
            {/* Modal Header */}
            <div className="flex items-center justify-between p-4 border-b border-[#e5e7eb]">
              <div className="flex items-center gap-2">
                <div className="w-7 h-7 rounded-[6px] bg-[#f0fdf4] border border-[#bbf7d0] flex items-center justify-center text-[#166534]">
                  <Award className="w-4 h-4 text-[#16a34a]" />
                </div>
                <div>
                  <h3 className="text-sm font-semibold text-[#111827]">
                    ABDM Milestone 2 Integration & Interoperability Audit
                  </h3>
                  <p className="text-xs text-[#6b7280]">
                    Certified Health Information Provider (HIP) Node Telemetry
                  </p>
                </div>
              </div>
              <button
                onClick={() => setIsAuditModalOpen(false)}
                className="w-7 h-7 rounded-[6px] text-[#6b7280] hover:text-[#111827] hover:bg-[#f3f4f6] flex items-center justify-center transition-colors"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            {/* Modal Body */}
            <div className="p-4 overflow-y-auto space-y-4 text-xs">
              {/* Compliance Status Banner */}
              <div className="p-3 bg-[#fff4e5] border border-[#fed7aa] rounded-[6px] flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <CheckCircle2 className="w-4 h-4 text-[#b45309]" />
                  <div>
                    <span className="font-semibold text-[#92400e]">
                      Status: {auditData?.compliance_status || "SANDBOX_PREVIEW"}
                    </span>
                    <p className="text-[11px] text-[#b45309]">
                      {auditData?.certified_milestone || "ABDM M2 bridge is disabled in pilot mode (ABDM_LIVE_ENABLED=false)"}
                    </p>
                  </div>
                </div>
                <span className="px-2 py-0.5 rounded-[4px] text-[10px] font-mono bg-[#fef3c7] text-[#92400e] border border-[#fcd34d]">
                  SANDBOX PREVIEW
                </span>
              </div>

              {/* Core Audit Metrics Grid */}
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5">
                <div className="p-2.5 bg-[#f9fafb] border border-[#e5e7eb] rounded-[6px]">
                  <span className="text-[#6b7280] block text-[10px] uppercase font-medium">HIP Facility ID</span>
                  <span className="font-mono font-semibold text-[#111827] text-xs mt-0.5 block">
                    {auditData?.hip_id || "—"}
                  </span>
                </div>

                <div className="p-2.5 bg-[#f9fafb] border border-[#e5e7eb] rounded-[6px]">
                  <span className="text-[#6b7280] block text-[10px] uppercase font-medium">Gateway CM</span>
                  <span className="font-semibold text-[#111827] text-xs mt-0.5 block">
                    {auditData?.cm_id || "—"}
                  </span>
                </div>

                <div className="p-2.5 bg-[#f9fafb] border border-[#e5e7eb] rounded-[6px]">
                  <span className="text-[#6b7280] block text-[10px] uppercase font-medium">Replay Defense</span>
                  <span className="font-semibold text-[#111827] text-xs mt-0.5 block">&plusmn;300s Drift Guard</span>
                </div>

                <div className="p-2.5 bg-[#f9fafb] border border-[#e5e7eb] rounded-[6px]">
                  <span className="text-[#6b7280] block text-[10px] uppercase font-medium">Avg Latency</span>
                  <span className="font-mono font-semibold text-[#111827] text-xs mt-0.5 block">
                    {auditData?.avg_callback_latency_ms != null ? `${auditData.avg_callback_latency_ms}ms` : "—"}
                  </span>
                </div>

                <div className="p-2.5 bg-[#f9fafb] border border-[#e5e7eb] rounded-[6px]">
                  <span className="text-[#6b7280] block text-[10px] uppercase font-medium">Total Webhooks</span>
                  <span className="font-semibold text-[#111827] text-xs mt-0.5 block">
                    {auditData?.total_webhooks_processed ?? bridgeStatus?.total_events_processed ?? 0} events
                  </span>
                </div>

                <div className="p-2.5 bg-[#f9fafb] border border-[#e5e7eb] rounded-[6px]">
                  <span className="text-[#6b7280] block text-[10px] uppercase font-medium">Discoveries</span>
                  <span className="font-semibold text-[#111827] text-xs mt-0.5 block">
                    {auditData?.total_discoveries_evaluated ?? 0} queries
                  </span>
                </div>

                <div className="p-2.5 bg-[#f9fafb] border border-[#e5e7eb] rounded-[6px]">
                  <span className="text-[#6b7280] block text-[10px] uppercase font-medium">Link Sessions</span>
                  <span className="font-semibold text-[#111827] text-xs mt-0.5 block">
                    {auditData?.total_link_sessions ?? 0} initiated
                  </span>
                </div>

                <div className="p-2.5 bg-[#f9fafb] border border-[#e5e7eb] rounded-[6px]">
                  <span className="text-[#6b7280] block text-[10px] uppercase font-medium">Active Listeners</span>
                  <span className="font-semibold text-[#111827] text-xs mt-0.5 block">
                    {auditData?.active_listeners_count ?? 0} routes
                  </span>
                </div>
              </div>

              {/* Active Gateway Webhook Listeners */}
              <div className="border border-[#e5e7eb] rounded-[6px] overflow-hidden">
                <div className="px-3 py-2 bg-[#f9fafb] border-b border-[#e5e7eb] flex flex-wrap items-center justify-between gap-2">
                  <span className="font-medium text-[#374151] text-xs">
                    Registered Gateway Webhook Routes ({auditData?.active_listeners?.length ?? 0})
                  </span>
                  <span className="text-[10px] text-[#6b7280] font-medium">
                    {auditData?.active_listeners?.length ? "Sandbox Active" : "Not Loaded"}
                  </span>
                </div>
                <div className="p-2.5 bg-[#ffffff] font-mono text-[11px] text-[#4b5563] space-y-1 max-h-40 overflow-y-auto">
                  {auditData?.active_listeners?.length ? (
                    auditData.active_listeners.map((route, i) => (
                      <div key={i} className="flex items-center justify-between py-0.5 border-b border-[#f3f4f6] last:border-0">
                        <span>{route}</span>
                        <span className="text-[10px] text-[#166534] bg-[#f0fdf4] px-1.5 py-0.5 rounded font-sans">
                          202 ACCEPTED
                        </span>
                      </div>
                    ))
                  ) : (
                    <div className="text-center text-[#6b7280] py-3 font-sans">
                      {auditLoading ? "Loading audit telemetry..." : "No live ABDM audit telemetry available in pilot mode."}
                    </div>
                  )}
                </div>
              </div>
            </div>

            {/* Modal Footer */}
            <div className="flex items-center justify-between p-3.5 border-t border-[#e5e7eb] bg-[#f9fafb]">
              <span className="text-[11px] text-[#6b7280]">
                Audit Timestamp: {new Date().toLocaleDateString()} {new Date().toLocaleTimeString()}
              </span>
              <button
                onClick={() => setIsAuditModalOpen(false)}
                className="px-3.5 py-1.5 text-xs font-medium text-[#ffffff] bg-[#111827] rounded-[8px] hover:bg-[#1f2937] transition-colors"
              >
                Close Audit Report
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
