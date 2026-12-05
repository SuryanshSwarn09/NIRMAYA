# Codebase Technical Audit Report: src/app/layout.tsx

**Target File**: `frontend/src/app/layout.tsx`  
**Subsystem**: Frontend App Router / Root Server Layout & Document Metadata  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`frontend/src/app/layout.tsx` (43 LOC) defines the Next.js App Router root Server Component (`RootLayout`) exporting `metadata` (title, description, keywords, icon URLs) and wrapping page routes inside `<AppShell>{children}</AppShell>`. While clean and lightweight, `RootLayout` never imports or attaches the `--font-noto-sans` / `--font-noto-devanagari` / `JetBrains Mono` CSS variables referenced by `globals.css` (`var(--ux4g-font-family-base)`), causing all typography to fall back to OS defaults unless fonts happen to be installed locally. Additionally, `<html lang="en" data-theme="light">` remains statically locked to English despite NIRMAYA's bilingual Hindi/English accessibility switcher, and `metadata` omits `metadataBase`.

### Architectural Topology & Flow
```text
  [ Next.js App Router Root ]
           │
           ├── export const metadata: Metadata (title, description, keywords, icons)
           └── RootLayout({ children })
                  └── <html lang="en" data-theme="light">
                         └── <body>
                                └── <AppShell>{children}</AppShell>
```

### Imports and Exports
- **External Imports**: `next` (`type Metadata`).
- **Internal Imports**: `@/components/layout` (`AppShell`), `./globals.css`.
- **Exposed Exports**: `metadata`, `export default function RootLayout`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Metadata Export (lines 5–26)**:
   - Configures document title (`NIRMAYA | Unified Health Interoperability Network`), ABDM/FHIR R4 description, SEO keywords, and `/favicon.ico`, `/icon.png`, `/apple-touch-icon.png` icon links.
2. **Root HTML & Body Shell (lines 29–43)**:
   - Renders `<html>` (`lang="en"`, `data-theme="light"`) and `<body>` styled with `font-sans antialiased bg-[#fafafa] text-[#171717]` wrapping `<AppShell>{children}</AppShell>`.

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Typography Contract Synchronization Between Root Layout & Global CSS
- **Requirement**: CSS custom properties referenced in `globals.css` (`--font-noto-sans`, `--font-noto-devanagari`) must be populated on `<html>` (e.g., via `next/font/google`) so bilingual Devanagari and Latin clinical typography render consistently across environments.
- **Implementation State**: `layout.tsx` imports no `next/font/google` loaders and attaches no font CSS variable classes to `<html>` or `<body>`.

### 2. Invariant: Dynamic Document Language & Metadata Canonical Base
- **Requirement**: Metadata should specify `metadataBase` for canonical OpenGraph/icon resolution, and bilingual toggles must synchronize `document.documentElement.lang` when switching between English (`en`) and Hindi (`hi`).
- **Implementation State**: `metadata` omits `metadataBase`, and `<html lang="en">` defaults statically without documentation noting runtime synchronization in `AccessibilityContext`.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `FE-APP-LAYOUT-F01` | **S2** | `[COMP]` | `layout.tsx:1-4,35` | Never configures `next/font/google` (`Noto_Sans`, `Noto_Sans_Devanagari`, `JetBrains_Mono`), leaving `globals.css` `--ux4g-font-family-base` references to `var(--font-noto-sans)` / `var(--font-noto-devanagari)` permanently undefined. |
| `FE-APP-LAYOUT-F02` | **S3** | `[QUAL]` | `layout.tsx:5-26,35` | `metadata` omits `metadataBase` (triggering Next.js metadata warning during production builds) and omits `openGraph` configuration. |
| `FE-APP-LAYOUT-F03` | **S4** | `[DOC]` | `layout.tsx:29-43` | Clean Server Component separation delegating interactive context providers and navigation chrome to `<AppShell>`; relies on client accessibility provider to update `document.documentElement.lang` when bilingual Hindi is toggled. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Wire `next/font/google` (`Noto_Sans`, `Noto_Sans_Devanagari`) Variables onto `<html>` (`FE-APP-LAYOUT-F01`, `FE-APP-LAYOUT-F02`)
```diff
--- a/frontend/src/app/layout.tsx
+++ b/frontend/src/app/layout.tsx
@@ -1,8 +1,22 @@
 import type { Metadata } from "next";
+import { Noto_Sans, Noto_Sans_Devanagari } from "next/font/google";
 import { AppShell } from "@/components/layout";
 import "./globals.css";
 
+const notoSans = Noto_Sans({
+  subsets: ["latin"],
+  weight: ["400", "500", "600", "700"],
+  variable: "--font-noto-sans",
+});
+
+const notoDevanagari = Noto_Sans_Devanagari({
+  subsets: ["devanagari"],
+  weight: ["400", "500", "600", "700"],
+  variable: "--font-noto-devanagari",
+});
+
 export const metadata: Metadata = {
+  metadataBase: new URL(process.env.NEXT_PUBLIC_APP_URL || "https://nirmaya.health"),
   title: "NIRMAYA | Unified Health Interoperability Network",
   description:
     "Networked Interoperable Records Medical Assets & Your Archives. A standardized longitudinal health vault and clinical EMR compliant with HL7 FHIR R4 and ABDM.",
@@ -32,7 +46,11 @@ export default function RootLayout({
   children: React.ReactNode;
 }>) {
   return (
-    <html lang="en" data-theme="light" className="scroll-smooth bg-[#fafafa] text-[#171717]">
+    <html
+      lang="en"
+      data-theme="light"
+      className={`${notoSans.variable} ${notoDevanagari.variable} scroll-smooth bg-[#fafafa] text-[#171717]`}
+    >
       <body
         className="font-sans antialiased bg-[#fafafa] text-[#171717] selection:bg-blue-100 selection:text-[#0b4d8c]"
       >
```
