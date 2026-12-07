# Codebase Technical Audit Report: frontend/tsconfig.json

**Target File**: `frontend/tsconfig.json`  
**Subsystem**: Phase 6 Config, Tests & Infrastructure / Frontend TypeScript Compiler Configuration  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`frontend/tsconfig.json` (27 LOC) configures strict TypeScript compilation (`"strict": true`, `"noEmit": true`, `"moduleResolution": "bundler"`, `"jsx": "preserve"`, Next.js TS plugin, and `"@/*": ["./src/*"]` path mapping). Audit found **zero S0/S1 defects** and **one S2 defect (`L3,5,7,26`)**: targets outdated `"ES2017"` (`L3`), sets `"allowJs": true` (`L5`, permitting untyped JS modules in the codebase without checkJs), omits `"noUncheckedIndexedAccess"` for safe record/array lookups in clinical JSON payloads, and restricts `"exclude"` strictly to `["node_modules"]` (`L26`, omitting `.next`, `out`, and `coverage` build artifacts).

### Architectural Topology & Flow
```text
  frontend/tsconfig.json (L1-27)
   ├── compilerOptions: strict=true (L7), noEmit=true (L8), target=ES2017 (L3), allowJs=true (L5)
   ├── plugin + paths: next plugin (L16-20) + @/* -> ./src/* (L21-23)
   └── include/exclude: L25 next-env.d.ts/**/*.ts,.tsx,.next/types/**/*.ts | L26 exclude: ["node_modules"]
```

### Imports and Exports
- **Schema Consumer**: Invoked by `npm run typecheck` (`tsc --noEmit`), `next build` (strict type verification), and IDE language servers.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Compiler Target & Safety Flags (`L3-15`)**: Configures TypeScript to emit nothing (`noEmit: true` `L8`), enforce standard `"strict": true` (`L7`) checks, resolve packages via `"bundler"` resolution with `"esnext"` modules and `"incremental": true`, while targeting `"ES2017"` (`L3`) and allowing JavaScript files via `"allowJs": true` (`L5`).
2. **Next.js Integration & Path Alias (`L16-26`)**: Enables the Next.js TypeScript plugin (`L16-20`), maps `@/*` imports to `./src/*` (`L21-23`), includes `next-env.d.ts`, `**/*.ts`, `**/*.tsx`, and `.next/types/**/*.ts` (`L25`), and excludes only `["node_modules"]` (`L26`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Modern Runtime Target, Indexed-Access Safety, & Build-Artifact Exclusion
- **Requirement**: Next.js 15 / React 19 projects targeting modern evergreen browsers and Node 20 should compile against at least `"ES2022"`, harden dynamic dictionary indexing with `"noUncheckedIndexedAccess": true`, disallow silent untyped JS (`allowJs: false` or `checkJs: true`), and exclude `.next` / `out` / `coverage` from `tsc` file discovery.
- **Implementation State**:
  - `"target": "ES2017"` (`L3`) unnecessarily forces downlevel emission relative to React 19 / Node 20 baselines (`S3` overhead, part of `L3` config gap).
  - `"allowJs": true` (`L5`) without `"checkJs"` leaves any `.js` / `.mjs` utilities unverified, while missing `"noUncheckedIndexedAccess"` allows unchecked `undefined` dereferences on dynamic FHIR/ABHA maps (`S2`).
  - `"exclude": ["node_modules"]` (`L26`) omits `.next`, `out`, and `coverage` (despite `"include"` pulling `.next/types/**/*.ts` at `L25`).

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `CFG-TSC-01` | **S2** | `[CFG]` | `frontend/tsconfig.json:3,5,7,26` | Uses outdated `"target": "ES2017"` (`L3`), permits untyped JS via `"allowJs": true` (`L5`), omits `"noUncheckedIndexedAccess": true`, and excludes only `["node_modules"]` (`L26`, omitting `.next`/`out`/`coverage`). |
| `CFG-TSC-02` | **S3** | `[PERF]` | `frontend/tsconfig.json:3` | Downlevel `"ES2017"` compiler target emits unnecessary helper/compatibility transforms for modern ES2022+ browser & Node 20 targets. |
| `CFG-TSC-03` | **S4** | `[BUILD]` | `frontend/tsconfig.json:7-23` | Correctly enables `"strict": true` (`L7`), `"noEmit": true` (`L8`), `"moduleResolution": "bundler"`, `"jsx": "preserve"`, `"incremental": true`, Next TS plugin (`L16-20`), and `"@/*": ["./src/*"]` (`L21-23`). |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Upgrade Target to `ES2022`, Enable `noUncheckedIndexedAccess`, & Exclude Build Artifacts (`CFG-TSC-01`, `CFG-TSC-02`)
```diff
--- a/frontend/tsconfig.json
+++ b/frontend/tsconfig.json
@@ -1,11 +1,13 @@
 {
   "compilerOptions": {
-    "target": "ES2017",
+    "target": "ES2022",
     "lib": ["dom", "dom.iterable", "esnext"],
-    "allowJs": true,
+    "allowJs": false,
     "skipLibCheck": true,
     "strict": true,
+    "noUncheckedIndexedAccess": true,
     "noEmit": true,
```
```diff
--- a/frontend/tsconfig.json
+++ b/frontend/tsconfig.json
@@ -24,4 +26,4 @@
   "include": ["next-env.d.ts", "**/*.ts", "**/*.tsx", ".next/types/**/*.ts"],
-  "exclude": ["node_modules"]
+  "exclude": ["node_modules", ".next", "out", "coverage"]
 }
```
