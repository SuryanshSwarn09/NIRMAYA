import type { Metadata } from "next";
import { AppShell } from "@/components/layout";
import { FeedbackButton } from "@/components/common/FeedbackButton";
import "./globals.css";

export const metadata: Metadata = {
  title: "NIRMAYA | Unified Health Interoperability Network",
  description:
    "Networked Interoperable Records Medical Assets & Your Archives. A standardized longitudinal health vault and clinical EMR compliant with HL7 FHIR R4 and ABDM.",
  keywords: [
    "NIRMAYA",
    "HL7 FHIR",
    "ABHA",
    "ABDM",
    "EMR",
    "Health Vault",
    "Interoperability",
    "Medical Records",
  ],
  icons: {
    icon: [
      { url: "/favicon.ico" },
      { url: "/icon.png", type: "image/png" },
    ],
    apple: "/apple-touch-icon.png",
  },
};


export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" data-theme="light" className="scroll-smooth bg-[#fafafa] text-[#171717]">
      <body
        className="font-sans antialiased bg-[#fafafa] text-[#171717] selection:bg-blue-100 selection:text-[#0b4d8c]"
      >
        <div
          role="status"
          className="bg-[#fff7ed] border-b border-[#fed7aa] text-[#9a3412] text-[11px] font-medium text-center px-3 py-1"
        >
          Pilot Testing Environment — Not for medical emergencies. Call 108 / 112 for urgent care.
        </div>
        <AppShell>{children}</AppShell>
        <FeedbackButton />
      </body>
    </html>
  );
}
