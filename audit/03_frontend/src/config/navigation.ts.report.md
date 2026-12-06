# Codebase Technical Audit Report: src/config/navigation.ts

**Target File**: `frontend/src/config/navigation.ts`  
**Subsystem**: Frontend Route Registry & Footer Navigation Configuration  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`frontend/src/config/navigation.ts` (85 LOC) defines `MAIN_NAV_ITEMS` (primary navbar role portals) and `FOOTER_SECTIONS` (4 footer columns linking standards, governance, and project portals). One **S2 production-environment & role-coverage defect** exists:
1. **Cleartext Loopback `http://localhost:8000/docs` in Production Footer & Missing `/admin` Role Entry (`L11`, `L15-44`, `L80`)**: `FOOTER_SECTIONS` includes `{ label: "FastAPI Swagger Docs", href: "http://localhost:8000/docs" }` (`L80`) statically in client bundles rendered on live deployments (`vercel.app`), sending production visitors over insecure HTTP to their own loopback interface (and hardcodes external project GitBook/Vercel links at `L77-81`). Additionally, `NavItem.role` (`L11`) omits `"admin"`, leaving the `/admin` governance portal absent from `MAIN_NAV_ITEMS`.

Minor **S3** debt includes omitting a TypeScript interface for `FOOTER_SECTIONS` (`L46`) and defining unused `"Layers"` and `"Activity"` icon discriminators in `NavItem.iconName` (`L12`).

### Architectural Topology & Flow
```text
  Navbar / MobileNav / Footer ──▶ config/navigation.ts (`L5-85`)
                                    ├── MAIN_NAV_ITEMS (`L15-44`): /patient, /doctor, /lab, /fhir (missing /admin)
                                    └── FOOTER_SECTIONS (`L46-84`): contains hardcoded http://localhost:8000/docs (`L80`)
```

### Imports and Exports
- **Exposed Exports**: `NavItem`, `MAIN_NAV_ITEMS`, `FOOTER_SECTIONS`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Header Route Definitions (lines 5–44)**:
   - Exports `NavItem` and `MAIN_NAV_ITEMS` mapping role routes (`/patient`, `/doctor`, `/lab`, `/fhir`) with Lucide icon tags.
2. **Footer Link Registry (lines 46–85)**:
   - Organizes 4 footer columns (`Healthcare Pillars`, `Standards & Compliance`, `Governance & Legal`, `Academic Project`), embedding external NHA/LOINC/SNOMED URLs alongside local dev Swagger link (`L80`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Environment-Safe External & API Documentation Links
- **Requirement**: Derive API documentation URLs from `process.env.NEXT_PUBLIC_API_URL` (`${API_BASE}/docs`) or gate `"http://localhost:8000/docs"` behind `process.env.NODE_ENV !== "production"` (`L80`) so production deployments never ship visitor-loopback HTTP links; add `"admin"` to `NavItem.role` (`L11`) if needed by admin navigation.
- **Implementation State**: `L80` unconditionally embeds `"http://localhost:8000/docs"` inside the client bundle.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `FE-CFG-NAV-F01` | **S2** | `[CONF]` | `navigation.ts:11,15-44,80` | Embeds cleartext loopback `http://localhost:8000/docs` (`L80`) into production footer links, and `NavItem.role` (`L11`) omits `"admin"`. |
| `FE-CFG-NAV-F02` | **S3** | `[QUAL]` | `navigation.ts:12,46-84` | `FOOTER_SECTIONS` lacks an explicit `FooterSection` TypeScript interface, and `NavItem.iconName` defines unused `"Layers"` and `"Activity"` literals. |
| `FE-CFG-NAV-F03` | **S4** | `[DOC]` | `navigation.ts:1-85` | Clean single-source-of-truth navigation registry decoupled cleanly from header and footer presentation components. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Derive API Docs Link From Public Config & Type Footer Sections (`FE-CFG-NAV-F01`, `FE-CFG-NAV-F02`)
```diff
--- a/frontend/src/config/navigation.ts
+++ b/frontend/src/config/navigation.ts
@@ -8,11 +8,17 @@ export interface NavItem {
   badge?: string;
   badgeVariant?: "default" | "verified" | "pending" | "critical" | "fhir" | "abdm";
   description: string;
-  role: "public" | "patient" | "doctor" | "lab";
-  iconName: "ShieldCheck" | "Stethoscope" | "FlaskConical" | "Database" | "Layers" | "Activity";
+  role: "public" | "patient" | "doctor" | "lab" | "admin";
+  iconName: "ShieldCheck" | "Stethoscope" | "FlaskConical" | "Database";
 }
+
+export interface FooterSection {
+  title: string;
+  links: Array<{ label: string; href: string }>;
+}
+
+const API_DOCS_URL = process.env.NEXT_PUBLIC_API_URL ? `${process.env.NEXT_PUBLIC_API_URL.replace(/\/$/, "")}/docs` : "/fhir";
@@ -43,7 +49,7 @@ export const MAIN_NAV_ITEMS: NavItem[] = [
   },
 ];
 
-export const FOOTER_SECTIONS = [
+export const FOOTER_SECTIONS: FooterSection[] = [
@@ -77,7 +83,7 @@ export const FOOTER_SECTIONS = [
       { label: "Live Deployment (Vercel)", href: "https://nirmaya-tau.vercel.app/" },
       { label: "System Architecture", href: "https://github.com/SuryanshSwarn09/NIRMAYA" },
-      { label: "FastAPI Swagger Docs", href: "http://localhost:8000/docs" },
+      { label: "FastAPI Swagger Docs", href: API_DOCS_URL },
       { label: "Daily Development Log", href: "https://github.com/SuryanshSwarn09/NIRMAYA/blob/main/docs/CHANGELOG.md" },
     ],
   },
```
