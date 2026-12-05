# Codebase Technical Audit Report: src/components/clinical/PacsViewerModal.tsx

**Target File**: `frontend/src/components/clinical/PacsViewerModal.tsx`  
**Subsystem**: Frontend Clinical Components / DICOM PACS Medical Imaging Studio Modal  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`frontend/src/components/clinical/PacsViewerModal.tsx` (1061 LOC) implements a full-screen radiology and cardiology viewing studio (`PacsViewerModal`) with zoom, 90-degree rotation, CSS contrast windowing presets, digital caliper measurement, DICOM tag drawer, and radiologist report drawer. It exhibits two **S2 clinical-measurement & modal-accessibility bugs**:
1. **Zoom-Corrupted Caliper Measurement & Static Studies (`L282-293`, `L321-331`, `L560-564`, `L66-190`)**: `handleViewportClick` captures viewport CSS pixel coordinates on the outer container (`L521`) while image graphics scale via `transform: scale(zoomLevel)` (`L562`), and `calculateDistance` (`L321-331`) multiplies raw CSS distance by a fixed `0.28 mm/px` factor without dividing by `zoomLevel` or reading real DICOM `PixelSpacing` `(0028,0030)`—so zooming to `200%` doubles reported anatomical millimeter measurements across the same structure. Meanwhile `SAMPLE_STUDIES` (`L66-190`) embeds sample PII (`Arun Patel`, `Dr. Ananya Sharma`, `KMC-41982`) with zero live WADO-RS fetch despite rendering a `/dicom-web/studies/...` link (`L663`).
2. **Missing Dialog Semantics, Stale Keyboard Closure & Desynced Fullscreen (`L232-254`, `L295-302`, `L336`, `L390-514`, `L635`, `L704`)**: Root modal container (`L336`) omits `role="dialog"` / `aria-modal="true"`; keyboard effect (`L232-254`) omits `totalSlices`/`handlePrevSlice`/`handleNextSlice` from dependencies and captures `r`/`R`/`+`/`-` globally; `isFullscreen` (`L219`, `L295-302`) never listens to `fullscreenchange` when exited via `Esc`; 12 `<button>` controls omit `type="button"`. Additionally, `Sliders` (`L10`) and `Info` (`L20`) are unused, and `activeSeriesIndex`/`activeSliceIndex` aren't reset on `studyKey` change (`L223-230`).

### Architectural Topology & Flow
```text
  Doctor / Lab Portal ──▶ PacsViewerModal (Static `SAMPLE_STUDIES` L66-190 + SVG graphics)
                             │
                             ├── Outer viewport click (`L521`) -> CSS px WITHOUT `/ zoomLevel`!
                             │      └── `calculateDistance` (`L321-331`): zooms skew mm readings 2x-3x!
                             └── Modal shell (`L336`): missing role="dialog"/aria-modal + 12 missing type="button"
```

### Imports and Exports
- **External Imports**: `React`, `useState`, `useEffect`, `useRef`, `lucide-react` (unused: `Sliders` `L10`, `Info` `L20`).
- **Internal Imports**: `@/components/ui` (`Badge`, `Button`).
- **Exposed Export**: `WindowPreset`, `DicomSlice`, `DicomSeries`, `DicomStudy`, `SAMPLE_STUDIES`, `export const PacsViewerModal`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **DICOM Fixtures, Study Fallback & Interactive Viewport State (lines 66–334)**:
   - Declares 3 sample studies (`chest-xray`, `ecg-rhythm`, `head-ct`) and manages zoom/rotation/windowing/caliper state.
   - `handleViewportClick` (`L282-293`) records CSS pixel offsets on the non-scaled wrapper; `calculateDistance` (`L321-331`) scales directly by `0.28 mm/px` ignoring `zoomLevel`.
2. **Toolbar, Viewport Canvas, Drawers & Vector Anatomy (lines 335–1061)**:
   - Renders toolbar buttons (`L390-514`) and drawer close icons (`L635`, `L704`) without `type="button"`, SVG anatomy components (`L778-1061`), and JSON metadata export (`L672-683`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Zoom-Normalized Spatial Calibration & Authentic DICOMweb Sourcing
- **Requirement**: Caliper distance (`L321-331`) must normalize screen deltas against active `zoomLevel` (`pixels / zoomLevel`) and derive physical pixel spacing from DICOM header `(0028,0030)` rather than an uncalibrated `0.28 mm/px` constant, and live deployments must fetch studies over WADO-RS (`L663`) instead of hardcoded sample PII (`L66-190`).
- **Implementation State**: `calculateDistance` (`L327-329`) ignores `zoomLevel`, distorting measurements proportionally to zoom factor.

### 2. Invariant: Dialog Accessibility, Fullscreen Event Sync & Complete Keyboard/Series State
- **Requirement**: Modal backdrop (`L336`) needs `role="dialog"` and `aria-modal="true"`; `studyKey` changes (`L223-230`) must also reset `activeSeriesIndex` and `activeSliceIndex`; `document.addEventListener("fullscreenchange", ...)` must keep `isFullscreen` accurate; all 12 non-submit `<button>` controls must specify `type="button"`; unused `Sliders` (`L10`) and `Info` (`L20`) must be pruned.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `FE-CLN-PACS-F01` | **S2** | `[DATA]` | `PacsViewerModal.tsx:66-190,282-293,321-331,562,663` | Digital caliper (`L282-293`, `L321-331`) measures raw outer CSS pixels with a hardcoded `0.28 mm/px` constant without dividing by `zoomLevel` (`L562`), causing zoom operations to corrupt anatomical millimeter measurements; embeds static `SAMPLE_STUDIES` PII with no live WADO-RS retrieval (`L663`). |
| `FE-CLN-PACS-F02` | **S2** | `[A11Y]` | `PacsViewerModal.tsx:223-254,295-302,336,390-514,635,704` | Modal shell (`L336`) omits `role="dialog"` / `aria-modal="true"`; `useEffect` (`L232-254`) uses incomplete dependency array for slice stepping; `isFullscreen` (`L295-302`) desyncs when exited via browser `Esc`; 12 `<button>` controls omit `type="button"`. |
| `FE-CLN-PACS-F03` | **S3** | `[QUAL]` | `PacsViewerModal.tsx:10,20,223-230,672-683` | Retains unused `Sliders` (`L10`) and `Info` (`L20`) icon imports, omits `setActiveSeriesIndex(0)`/`setActiveSliceIndex(0)` when `studyKey` changes (`L223-230`), and clicks unattached `<a>` for JSON metadata download (`L676-682`). |
| `FE-CLN-PACS-F04` | **S4** | `[DOC]` | `PacsViewerModal.tsx:760-1061` | High-craft calibrated vector diagnostic visualizations (`ChestXRayGraphic`, `EcgRhythmGraphic`, `HeadCtGraphic`, `EchoDopplerGraphic`) with DICOM 3.0 tag browser. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Normalize Caliper Distance by `zoomLevel`, Reset Series/Slice on Study Change & Add Dialog ARIA (`FE-CLN-PACS-F01`, `FE-CLN-PACS-F02`, `FE-CLN-PACS-F03`)
```diff
--- a/frontend/src/components/clinical/PacsViewerModal.tsx
+++ b/frontend/src/components/clinical/PacsViewerModal.tsx
@@ -7,12 +7,10 @@ import {
   X,
   ZoomIn,
   ZoomOut,
   RotateCw,
-  Sliders,
   Maximize2,
   ...
   Ruler,
-  Info,
   CheckCircle2,
   FileText,
   Scan,
@@ -222,12 +220,22 @@ export const PacsViewerModal: React.FC<PacsViewerModalProps> = ({
   useEffect(() => {
     // Reset view controls on study or series change
+    setActiveSeriesIndex(0);
+    setActiveSliceIndex(0);
     setZoomLevel(1);
     setRotation(0);
     setWindowPreset("default");
     setIsCaliperActive(false);
     setCaliperPoints([]);
-  }, [studyKey, activeSeriesIndex]);
+  }, [studyKey]);
+
+  useEffect(() => {
+    const onFsChange = () => setIsFullscreen(Boolean(document.fullscreenElement));
+    document.addEventListener("fullscreenchange", onFsChange);
+    return () => document.removeEventListener("fullscreenchange", onFsChange);
+  }, []);
@@ -323,11 +331,12 @@ export const PacsViewerModal: React.FC<PacsViewerModalProps> = ({
     const dx = p2.x - p1.x;
     const dy = p2.y - p1.y;
     const pixels = Math.sqrt(dx * dx + dy * dy);
+    const imagePixels = pixels / Math.max(0.5, zoomLevel);
     // Estimated DICOM pixel pitch approximation (0.28 mm / px)
-    const mm = (pixels * 0.28).toFixed(1);
-    return { pixels: Math.round(pixels), mm };
+    const mm = (imagePixels * 0.28).toFixed(1);
+    return { pixels: Math.round(imagePixels), mm };
   };
@@ -335,6 +344,8 @@ export const PacsViewerModal: React.FC<PacsViewerModalProps> = ({
   return (
-    <div className="fixed inset-0 z-50 flex items-center justify-center p-2 sm:p-4 bg-black/80 backdrop-blur-md animate-in fade-in duration-200">
+    <div role="dialog" aria-modal="true" aria-label="NIRMAYA PACS Viewer" className="fixed inset-0 z-50 flex items-center justify-center p-2 sm:p-4 bg-black/80 backdrop-blur-md animate-in fade-in duration-200">
```
