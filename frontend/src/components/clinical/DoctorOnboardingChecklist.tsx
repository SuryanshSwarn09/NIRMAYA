"use client";

import React from "react";
import { QrCode, CalendarPlus, Share2 } from "lucide-react";
import { Card } from "@/components/ui";

export function DoctorOnboardingChecklist() {
  const steps = [
    { icon: QrCode, title: "1. Room & Desk QR", desc: "Print or rotate your OPD Desk QR so patients can check in." },
    { icon: CalendarPlus, title: "2. Create Slots", desc: "Add consultation hours in your schedule for booking." },
    { icon: Share2, title: "3. Share Link", desc: "Share your clinic URL or 6-digit desk code with patients." },
  ];

  return (
    <Card variant="mockup" className="p-4 border-[#bfdbfe] bg-[#f8fbff]">
      <div className="text-xs font-bold text-[#0b4d8c] mb-2.5">Quick Start Checklist</div>
      <div className="grid sm:grid-cols-3 gap-3">
        {steps.map(({ icon: Icon, title, desc }) => (
          <div key={title} className="rounded-[8px] border border-[#dbeafe] bg-white p-3 space-y-1">
            <div className="flex items-center gap-1.5 text-xs font-semibold text-[#111827]">
              <Icon className="h-3.5 w-3.5 text-[#0b4d8c]" />
              <span>{title}</span>
            </div>
            <p className="text-[11px] text-[#6b7280] leading-snug">{desc}</p>
          </div>
        ))}
      </div>
    </Card>
  );
}
