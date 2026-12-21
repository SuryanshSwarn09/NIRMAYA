# Phase 18 — India-Ready Clinical Core

## Overview & Goal
Adapted the electronic prescribing workflow for Indian OPDs at **₹0 cost** and **zero database migration**: replaced US-only brand names with Indian brands, added one-click starter repeat Rx templates, added a crisp browser-native bilingual **English + हिन्दी `1-0-1` print-to-PDF sheet**, and removed hardcoded fake SHA-256 signature fallbacks.

## Real Commit(s)
- `6899c70` (2026-12-20) — `feat(phase-18): add Indian formulary, repeat Rx templates, and bilingual print Rx` (`4 files changed, 485 insertions(+), 25 deletions(-)`)

## Key Deliverables & Files Changed
- **`frontend/src/components/clinical/PrescriptionAuthoringPad.tsx`:**
  - Replaced US brands (`Lipitor`, `Glucophage`, `Amoxil`, `Protonix`, `Ventolin`, `Norvasc`, `Zithromax`, `Micardis`, `Synthroid`) with Indian equivalents (`Atorva / Storvas`, `Glycomet`, `Mox / Novamox`, `Pan-40 / Pantocid`, `Asthalin`, `Stamlo / Amlong`, `Azithral`, `Telma`, `Thyronorm`), keeping `Dolo-650 / Calpol`.
  - Added 7 essential Indian OPD presets (`Augmentin 625 / Moxikind-CV`, `Pantocid-D / Pan-D`, `Omez 20`, `Ecosprin 75`, `Montair-LC`, `Allegra 120`, `Shelcal 500`) — **17 total presets**.
  - Added 6 `REPEAT_RX_TEMPLATES` starter protocols (Viral Fever, GERD, HTN, T2DM, URI, Allergic Rhinitis).
  - Removed two hardcoded fake SHA-256 signature fallbacks (`Unsigned draft` / `is_signed: false` on failure).
- **`frontend/src/components/clinical/MedicationCatalogBrowser.tsx`:** Replaced remaining US brand names (`Zestril`, `ProAir HFA`, `Synthroid`, `Zithromax`, etc.) and updated search placeholder.
- **`frontend/src/lib/bilingualRxPrint.ts`:** Pure `@media print` A4 HTML generator with native Devanagari rendering (`सुबह / दोपहर / रात`, meal timings), **IST (`Asia/Kolkata`)** timestamp, HTML escaping, and pilot disclaimer.
- **Tests:** `backend/tests/test_phase18_india_rx.py`

## Database Migration
- None.

## Security / Privacy / DPDP Impact
- Eliminated false cryptographic-signature representation (unsigned drafts never display fabricated hashes).
- Escaped all rendered fields inside the bilingual print sheet to prevent XSS.
- Preserved backend `medication.py` seed names so existing `test_medications.py` assertions stayed green.

## Verification & Live Status
- `3/3` Phase 18 tests passed; `10/10` `test_medications.py` passed; `tsc --noEmit` `0` errors; `next build` `18/18` static pages.
- **Status:** Complete, pushed, and deployed live.

[← Phase 17](phase-17.md) · [Live Pilot Hub](README.md) · [Next: Phase 18.1 →](phase-18-1.md)
