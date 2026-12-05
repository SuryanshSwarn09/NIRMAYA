# Codebase Technical Audit Report: src/app/page.tsx

**Target File**: `frontend/src/app/page.tsx`  
**Subsystem**: Frontend App Router / Public Landing Page & Three-Pillar Product Showcase  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`frontend/src/app/page.tsx` (519 LOC) renders NIRMAYA's public marketing and interoperability showcase (`Home`), featuring a 7/5 hero booking card, a `NavPillGroup` interactive switcher across Patient Vault / Provider EMR / Diagnostic Gateway mockups with collapsible FHIR R4 JSON previews, three enterprise feature cards, and a pre-footer CTA. Declaring `"use client"` at the top forces the entire landing page—including static hero copy, trust badges, enterprise guarantee grid, and CTA sections—into the client JavaScript bundle, degrading initial SSR/hydration efficiency. Furthermore, `selectedDate`/`selectedSlot` hero picker selections are discarded when clicking `Book Clinical Consultation`, `Arun Patel` demographic age (`42y`) conflicts with `doctor/page.tsx` (`36`), and button elements omit `type="button"` / `aria-pressed`.

### Architectural Topology & Flow
```text
  [ / ] ─▶ "use client" Home()
             ├── Hero Section (Booking Mockup: selectedDate, selectedSlot ──▶ Link("/patient"))
             ├── 3-Pillar Interactive Switcher (NavPillGroup: patient | doctor | lab)
             │      ├── Patient Locker Mockup
             │      ├── Provider EMR Prescription + Toggleable FHIR JSON (new Date().toISOString())
             │      └── Diagnostic Gateway + Toggleable DiagnosticReport JSON
             ├── Enterprise Guarantees Grid (Consent, FHIR R4, Tamper-Evident)
             └── Pre-Footer CTA (/register, /doctor)
```

### Imports and Exports
- **External Imports**: `React`, `useState`, `next/link`, 15 icons from `lucide-react`.
- **Internal Imports**: `@/components/ui` (`Badge`, `Button`, `Card`, `CardTitle`, `CardDescription`, `NavPillGroup`), `@/components/common/NationalEmblem`.
- **Exposed Export**: `export default function Home()`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Interactive Mockup State & Hero Booking Card (lines 24–189)**:
   - Tracks `selectedPillar`, `selectedSlot`, `selectedDate`, `showDoctorFhir`, and `showLabFhir`; lets visitors toggle preview date/slot buttons inside a mock Dr. Ananya Sharma booking widget before linking directly to `/patient`.
2. **Three-Pillar Product Switcher & Marketing Sections (lines 191–519)**:
   - Uses `NavPillGroup` to showcase sample Patient Vault cards, Doctor e-Prescription + collapsible `MedicationRequest` JSON, and Diagnostic Gateway + collapsible `DiagnosticReport` JSON, followed by 3 feature cards and `/register` + `/doctor` CTAs.

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Server-First Landing Rendering (`"use client"` Boundary Pushdown)
- **Requirement**: Public landing pages in Next.js App Router should keep static hero, feature cards, and layout prose in Server Components, isolating `"use client"` strictly to small interactive widgets (`HeroBookingPreview`, `ThreePillarSwitcher`) to minimize client JS bundle and improve LCP/TTI.
- **Implementation State**: Line 1 marks the entire 519-line `page.tsx` as `"use client"`; toggling `showDoctorFhir` evaluates `new Date().toISOString()` on the client (line 341).

### 2. Invariant: Interactive Accessibility & Mock Persona Consistency
- **Requirement**: Interactive toggle buttons in date/slot pickers require `type="button"` and `aria-pressed` semantics, and shared synthetic personas (`Arun Patel`) should stay consistent across demo surfaces (`36y` in `doctor/page.tsx:64` vs `42y` in `page.tsx:301` vs `1984-06-12` in `fhir/page.tsx:172`).
- **Implementation State**: Lines 133–171 omit `type="button"` and `aria-pressed`, and line 178 discards `selectedDate`/`selectedSlot` instead of forwarding query params to `/patient`.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `FE-APP-HOME-F01` | **S2** | `[PERF]` | `page.tsx:1,178,341` | Marks all 519 lines of the public landing page as `"use client"` instead of isolating the 2 small interactive preview widgets, bloating client JS payload; hero booking confirmation `<Link href="/patient">` also discards selected date/slot state. |
| `FE-APP-HOME-F02` | **S3** | `[QUAL]` | `page.tsx:133-171,300-301` | Hero date/slot and FHIR toggle buttons omit `type="button"` and `aria-pressed`; mock persona `Arun Patel` age (`42y`) conflicts with `doctor/page.tsx` (`36`). |
| `FE-APP-HOME-F03` | **S4** | `[DOC]` | `page.tsx:31-519` | Clean UX4G palette adherence (`#0b4d8c`, `#f47920`, `#046a38`) with inline hardcoded commercial sample strings (`Apollo Diagnostics Central`, `91-8472-1092-4821`). |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Forward Selected Booking Date/Slot & Add Explicit Button/ARIA Semantics (`FE-APP-HOME-F01`, `FE-APP-HOME-F02`)
```diff
--- a/frontend/src/app/page.tsx
+++ b/frontend/src/app/page.tsx
@@ -132,7 +132,9 @@ export default function Home() {
                     <div className="grid grid-cols-3 gap-2">
                       {["Wed 24", "Thu 25", "Fri 26"].map((date) => (
                         <button
+                          type="button"
                           key={date}
+                          aria-pressed={selectedDate === date}
                           onClick={() => setSelectedDate(date)}
                           className={`py-2 text-xs font-medium rounded-[8px] border transition-all text-center cursor-pointer ${
                             selectedDate === date
@@ -154,7 +156,9 @@ export default function Home() {
                       {["09:30 AM", "10:15 AM", "02:00 PM", "04:30 PM"].map(
                         (slot) => (
                           <button
+                            type="button"
                             key={slot}
+                            aria-pressed={selectedSlot === slot}
                             onClick={() => setSelectedSlot(slot)}
                             className={`py-2 px-3 text-xs font-medium rounded-[8px] border transition-all text-left flex items-center justify-between cursor-pointer ${
                               selectedSlot === slot
@@ -175,7 +179,10 @@ export default function Home() {
 
                 {/* Confirm Action Button */}
                 <div className="pt-3 border-t border-[#e5e7eb]">
-                  <Link href="/patient" className="block w-full">
+                  <Link
+                    href={`/patient?date=${encodeURIComponent(selectedDate)}&slot=${encodeURIComponent(selectedSlot)}`}
+                    className="block w-full"
+                  >
                     <Button variant="primary" size="md" className="w-full justify-center shadow-xs">
                       Book Clinical Consultation
                     </Button>
```
