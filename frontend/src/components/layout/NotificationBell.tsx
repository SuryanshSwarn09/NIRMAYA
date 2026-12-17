"use client";

import React, { useEffect, useState, useCallback } from "react";
import { Bell, Check } from "lucide-react";
import { formatIST } from "@/lib/date";

interface NotificationRow {
  id: string;
  title: string;
  body: string;
  is_read: boolean;
  created_at: string;
}

export function NotificationBell() {
  const [open, setOpen] = useState(false);
  const [items, setItems] = useState<NotificationRow[]>([]);

  const load = useCallback(async () => {
    try {
      const res = await fetch("/api/v1/notifications", { credentials: "include" });
      if (!res.ok) return;
      const json = await res.json();
      setItems(Array.isArray(json?.data) ? json.data : []);
    } catch {
      // Ignore transient polling failures
    }
  }, []);

  useEffect(() => {
    load();
    const id = setInterval(load, 45000);
    return () => clearInterval(id);
  }, [load]);

  const markRead = async (id: string) => {
    await fetch(`/api/v1/notifications/${id}/read`, { method: "POST", credentials: "include" }).catch(() => null);
    setItems((prev) => prev.map((n) => (n.id === id ? { ...n, is_read: true } : n)));
  };

  const unread = items.filter((n) => !n.is_read).length;

  return (
    <div className="relative">
      <button
        type="button"
        onClick={() => {
          setOpen((v) => !v);
          if (!open) load();
        }}
        aria-label="Notifications"
        className="relative h-8 w-8 flex items-center justify-center rounded-full border border-[#d1d5db] text-[#4b5563] hover:text-[#0b4d8c] hover:bg-[#f0f4f8] cursor-pointer"
      >
        <Bell className="h-3.5 w-3.5" />
        {unread > 0 && (
          <span className="absolute -top-1 -right-1 min-w-[16px] h-4 px-1 rounded-full bg-[#b91c1c] text-white text-[10px] font-bold flex items-center justify-center">
            {unread > 9 ? "9+" : unread}
          </span>
        )}
      </button>

      {open && (
        <div className="absolute right-0 mt-2 w-72 rounded-[10px] border border-[#e5e7eb] bg-white shadow-lg z-50 overflow-hidden">
          <div className="px-3 py-2 border-b border-[#e5e7eb] text-xs font-bold text-[#111827] flex items-center justify-between">
            <span>Notifications</span>
            <span className="text-[11px] font-normal text-[#6b7280]">{unread} unread</span>
          </div>
          <div className="max-h-72 overflow-y-auto divide-y divide-[#f3f4f6]">
            {items.length === 0 ? (
              <p className="p-3 text-xs text-[#6b7280]">No notifications yet.</p>
            ) : (
              items.map((n) => (
                <div key={n.id} className={`p-3 text-xs space-y-1 ${n.is_read ? "bg-white" : "bg-[#eff6ff]"}`}>
                  <div className="flex items-start justify-between gap-2">
                    <span className="font-semibold text-[#111827]">{n.title}</span>
                    {!n.is_read && (
                      <button type="button" onClick={() => markRead(n.id)} title="Mark read" className="text-[#0b4d8c] cursor-pointer">
                        <Check className="h-3.5 w-3.5" />
                      </button>
                    )}
                  </div>
                  <p className="text-[#4b5563] text-[11px]">{n.body}</p>
                  <p className="text-[10px] font-mono text-[#6b7280]">{formatIST(n.created_at)}</p>
                </div>
              ))
            )}
          </div>
        </div>
      )}
    </div>
  );
}
