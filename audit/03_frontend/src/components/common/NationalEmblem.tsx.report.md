# Codebase Technical Audit Report: src/components/common/NationalEmblem.tsx

**Target File**: `frontend/src/components/common/NationalEmblem.tsx`  
**Subsystem**: Frontend Common Components / State Emblem of India SVG Component  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`frontend/src/components/common/NationalEmblem.tsx` (64 LOC) renders a stylized monochrome inline `<svg>` representation of the State Emblem of India (`Ashok Stambh`) and `सत्यमेव जयते` inscription across `sm`, `md`, and `lg` presets. It is clean, deterministic, and SSR-safe with zero security or runtime risks (`S0=0, S1=0, S2=0`). Only minor S3 accessibility/detail polish applies: `<svg>` specifies `aria-label="State Emblem of India (Ashok Stambh)"` (`L19`) without `role="img"` (which ensures consistent announcement across assistive technologies), and the Ashoka Chakra renders 8 spokes (`L36-40`) while commenting `24 Spoke Radiants`.

### Architectural Topology & Flow
```text
  Public Headers / Auth / Charters ──▶ NationalEmblem (`L8-64`)
                                          └── Inline <svg viewBox="0 0 120 180" fill="currentColor" />
```

### Imports and Exports
- **External Imports**: `React`.
- **Exposed Export**: `export function NationalEmblem(...)`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Size Scaling & Vector Paths (lines 8–64)**:
   - Maps `size` (`sm`/`md`/`lg`) to height utility classes (`L9-13`) and draws the Four Lions Capital silhouette, abacus, Chakra, horse/bull silhouettes, lotus base, and Devanagari motto using `currentColor`.

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Accessible SVG Image Role
- **Requirement**: Inline informational `<svg>` graphics carrying `aria-label` (`L19`) must include `role="img"` so screen readers treat the compound path group as a single labeled graphic.
- **Implementation State**: `aria-label` is declared at `L19` without `role="img"`.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `FE-COM-EMBL-F01` | **S3** | `[A11Y]` | `NationalEmblem.tsx:16-22,36` | Declares `aria-label` on `<svg>` (`L19`) without `role="img"`, and renders 8 representative spokes (`L37-40`) for the 24-spoke Chakra referenced at `L36`. |
| `FE-COM-EMBL-F02` | **S4** | `[DOC]` | `NationalEmblem.tsx:1-64` | Clean, zero-dependency, `currentColor`-inheriting vector asset with explicit `sizeMap` scaling. |

---

## Layer E: Unapplied Unified Diff Patches

*No S0–S2 defects identified; component clean apart from adding `role="img"` to `<svg>`.*
