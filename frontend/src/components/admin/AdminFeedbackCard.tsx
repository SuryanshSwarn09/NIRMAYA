"use client";

import React, { useCallback, useEffect, useState } from "react";
import { Bug, RefreshCw } from "lucide-react";
import { Card, CardTitle, CardDescription, Button, Badge } from "@/components/ui";
import { formatIST } from "@/lib/date";

interface FeedbackRow {
  id: string;
  user_id: string | null;
  category: string;
  message: string;
  page_path: string | null;
  status: string;
  created_at: string;
}

export function AdminFeedbackCard() {
  const [rows, setRows] = useState<FeedbackRow[]>([]);
  const [loading, setLoading] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const res = await fetch("/api/v1/admin/feedback", { credentials: "include" });
      if (!res.ok) return;
      const json = await res.json();
      setRows(Array.isArray(json?.data) ? json.data : []);
    } catch {
      setRows([]);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  return (
    <Card variant="mockup" className="p-5 space-y-3">
      <div className="flex items-center justify-between gap-2 pb-2 border-b border-[#e5e7eb]">
        <div>
          <div className="flex items-center gap-2">
            <Bug className="h-4 w-4 text-[#0b4d8c]" />
            <CardTitle className="text-base">Tester Feedback &amp; Bug Reports</CardTitle>
          </div>
          <CardDescription className="mt-0.5">Read-only submissions from pilot users.</CardDescription>
        </div>
        <Button variant="outline" size="sm" onClick={load} disabled={loading}>
          <RefreshCw className={`h-3.5 w-3.5 mr-1 ${loading ? "animate-spin" : ""}`} />
          Refresh
        </Button>
      </div>

      {rows.length === 0 ? (
        <p className="text-xs text-[#6b7280] py-2">No feedback reports submitted yet.</p>
      ) : (
        <div className="divide-y divide-[#e5e7eb] border border-[#e5e7eb] rounded-[8px] max-h-72 overflow-y-auto">
          {rows.map((r) => (
            <div key={r.id} className="p-3 text-xs space-y-1">
              <div className="flex items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <Badge variant="default" size="sm">{r.category}</Badge>
                  <span className="font-mono text-[11px] text-[#6b7280]">{r.page_path || "/"}</span>
                </div>
                <span className="font-mono text-[11px] text-[#6b7280]">{formatIST(r.created_at)}</span>
              </div>
              <p className="text-[#111827] whitespace-pre-wrap">{r.message}</p>
            </div>
          ))}
        </div>
      )}
    </Card>
  );
}
