"use client";

import React, { useEffect, useState, useCallback } from "react";
import { ShieldCheck, RefreshCw, Ban, CheckCircle2, KeyRound } from "lucide-react";
import { Badge, Button, Card } from "@/components/ui";

interface AdminUserRow {
  id: string;
  email: string;
  full_name: string;
  role: string;
  is_active: boolean;
  is_verified: boolean;
  created_at: string;
}

export function AdminUsersTableCard() {
  const [users, setUsers] = useState<AdminUserRow[]>([]);
  const [loading, setLoading] = useState(false);
  const [msg, setMsg] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setMsg(null);
    try {
      const resp = await fetch("/api/v1/admin/users?limit=100", { credentials: "include" });
      if (resp.ok) {
        const json = await resp.json();
        setUsers(json.data?.items || []);
      } else {
        setMsg(`Unable to load users (${resp.status}).`);
      }
    } catch {
      setMsg("Network error loading user directory.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  const toggleVerify = async (u: AdminUserRow) => {
    await fetch(`/api/v1/admin/users/${u.id}/verify`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      credentials: "include",
      body: JSON.stringify({ is_verified: !u.is_verified }),
    });
    load();
  };

  const toggleStatus = async (u: AdminUserRow) => {
    await fetch(`/api/v1/admin/users/${u.id}/status`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      credentials: "include",
      body: JSON.stringify({ is_active: !u.is_active }),
    });
    load();
  };

  const resetPassword = async (u: AdminUserRow) => {
    const newPassword = window.prompt(`New temporary password for ${u.email} (min 8 chars):`);
    if (!newPassword || newPassword.length < 8) return;
    const resp = await fetch(`/api/v1/admin/users/${u.id}/reset-password`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      credentials: "include",
      body: JSON.stringify({ new_password: newPassword }),
    });
    setMsg(resp.ok ? `Password reset for ${u.email}.` : "Password reset failed.");
  };

  return (
    <Card variant="elevated" className="p-5 space-y-4 border border-[#e5e7eb]">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <ShieldCheck className="h-4 w-4 text-[#0b4d8c]" />
          <h2 className="text-sm font-semibold text-[#111827]">Registered Users &amp; Verification</h2>
        </div>
        <Button type="button" variant="outline" size="sm" onClick={load}>
          <RefreshCw className={`h-3.5 w-3.5 mr-1 ${loading ? "animate-spin" : ""}`} />
          Refresh
        </Button>
      </div>
      {msg && <p className="text-xs text-[#0b4d8c]">{msg}</p>}
      <p className="text-[11px] text-[#6b7280]">
        Scoped by role: Hospital Admins verify staff only after their hospital is verified by District or Super Admin.
      </p>
      {users.length === 0 ? (
        <p className="text-xs text-[#6b7280]">No registered users found.</p>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-[#e5e7eb] text-[#4b5563]">
              <tr>
                <th className="py-2 pr-3">Name</th>
                <th className="py-2 pr-3">Email</th>
                <th className="py-2 pr-3">Role</th>
                <th className="py-2 pr-3">Status</th>
                <th className="py-2">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#f3f4f6]">
              {users.map((u) => (
                <tr key={u.id}>
                  <td className="py-2 pr-3 font-medium">{u.full_name}</td>
                  <td className="py-2 pr-3 font-mono">{u.email}</td>
                  <td className="py-2 pr-3 uppercase">{u.role}</td>
                  <td className="py-2 pr-3 space-x-1">
                    <Badge variant={u.is_verified ? "emerald" : "default"} size="sm">
                      {u.is_verified ? "Verified" : "Unverified"}
                    </Badge>
                    {!u.is_active && <Badge variant="default" size="sm">Suspended</Badge>}
                  </td>
                  <td className="py-2 flex flex-wrap gap-1.5">
                    <Button type="button" variant="outline" size="sm" onClick={() => toggleVerify(u)}>
                      <CheckCircle2 className="h-3 w-3 mr-1" />
                      {u.is_verified ? "Revoke" : "Verify"}
                    </Button>
                    <Button type="button" variant="outline" size="sm" onClick={() => toggleStatus(u)}>
                      <Ban className="h-3 w-3 mr-1" />
                      {u.is_active ? "Suspend" : "Activate"}
                    </Button>
                    <Button type="button" variant="outline" size="sm" onClick={() => resetPassword(u)}>
                      <KeyRound className="h-3 w-3 mr-1" />
                      Reset PW
                    </Button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </Card>
  );
}
