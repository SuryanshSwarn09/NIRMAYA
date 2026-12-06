# Codebase Technical Audit Report: src/context/AccessibilityContext.tsx

**Target File**: `frontend/src/context/AccessibilityContext.tsx`  
**Subsystem**: Frontend Context Providers / GIGW 3.0 A11y State, Theme Classes, i18n & Web Speech Synthesis  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`frontend/src/context/AccessibilityContext.tsx` (176 LOC) provides global accessibility preferences (`fontSize`, `highContrast`, `jargonHelper`, `personaRole`, `locale`), translates strings via `translate()`, mutates `<html>` classes/`lang`, persists settings to `localStorage`, and drives bilingual (`en-IN`/`hi-IN`) Web Speech API audio readouts. One **S2 storage-race & unvalidated DOM class injection defect** exists:
1. **Mount-Time `localStorage` Overwrite Race, Unvalidated `classList.add` & Uncleaned Speech Synthesis (`L41-89`, `L106-143`)**: On initial mount, both `useEffect` hooks run synchronously in order: `L41-59` queues state updates from saved `localStorage`, while **`L62-89` immediately persists initial default state (`normal`, `false`, `true`, `all`, `"en"`) back into `localStorage`** before the hydration re-render settles (`if (!isReady) return;` guard missing at `L63`)! Additionally, `L46` and `L49` pass raw parsed JSON values without allowlist checks, so a whitespace-containing `parsed.fontSize` triggers `DOMException` inside `root.classList.add('font-size-' + fontSize)` (`L68`), and `speakText` never cancels active utterances on provider unmount.

Minor **S3** debt includes unexported `AccessibilityContextType` (`L9`) and unmemoized context `value` (`L147-163`), triggering full tree re-renders whenever `isSpeaking` changes.

### Architectural Topology & Flow
```text
  AppShell ──▶ AccessibilityProvider (`L31-168`)
                  ├── Effect 1 (`L41-59`): reads localStorage -> queues setters + isReady=true
                  ├── Effect 2 (`L62-89`): writes root.classList & localStorage (no !isReady guard!)
                  └── speakText / stopSpeaking (`L106-143`): window.speechSynthesis en-IN / hi-IN
```

### Imports and Exports
- **External Imports**: `React`, `createContext`, `useContext`, `useState`, `useEffect`, `ReactNode`, `useCallback`.
- **Internal Imports**: `LocaleCode`, `translate` (`@/lib/i18n/dictionary`).
- **Exposed Exports**: `FontSizeOption`, `PersonaRole`, `export function AccessibilityProvider`, `export function useAccessibility` (`AccessibilityContextType` unexported).

---

## Layer B: Plain-Language Developer Walkthrough

1. **Preference Hydration & DOM Synchronization (lines 27–90)**:
   - Restores `fontSize`, `highContrast`, `jargonHelper`, `personaRole`, and `locale` from `nirmaya_a11y_settings` (`L41-59`), applies root CSS classes (`font-size-*`, `high-contrast`) and `<html lang>` (`L62-79`), and writes updates back to `localStorage` (`L81-88`).
2. **Translator & Bilingual TTS Engine (lines 91–176)**:
   - Wraps `@/lib/i18n/dictionary`'s `translate` (`L98-103`), exposes Web Speech API controls (`speakText`/`stopSpeaking` selecting `hi-IN` or `en-IN` voices at `L106-143`), and exports strict `useAccessibility()` guard (`L170-176`).

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Guarded Storage Sync (`if (!isReady)`), Allowlisted Tokens & Memoized Context
- **Requirement**: Skip writing DOM classes/`localStorage` (`L63`) until `!isReady` clears, validate restored `fontSize` against `["small", "normal", "large", "xl"]` and `personaRole` against `["all", "patient", "doctor", "lab"]` (`L46`, `L49`), cancel speech synthesis on unmount, and memoize context `value` (`useMemo`) + action callbacks (`useCallback`).
- **Implementation State**: `L62` lacks `!isReady`, `L46`/`L49` lack allowlists, and `L147` allocates a fresh object every render.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `FE-CTX-A11Y-F01` | **S2** | `[CORR]` | `AccessibilityContext.tsx:41-89,113-143` | Synchronization `useEffect` (`L62-89`) omits `if (!isReady) return`, overwriting persisted `localStorage` defaults on mount; `L46`/`L49` skip allowlist validation allowing invalid `fontSize` tokens to crash `classList.add` (`L68`); TTS lacks unmount `cancel()`. |
| `FE-CTX-A11Y-F02` | **S3** | `[QUAL]` | `AccessibilityContext.tsx:9,91-95,147-163` | Unexported `AccessibilityContextType` (`L9`) and unmemoized context value/setters re-render all consumers whenever `isSpeaking` toggles. |
| `FE-CTX-A11Y-F03` | **S4** | `[DOC]` | `AccessibilityContext.tsx:54,78,121-141` | Private-browsing safe `try/catch` storage wrappers, proper `<html lang>` attribute synchronization, and bilingual `en-IN`/`hi-IN` speech support. |

---

## Layer E: Unapplied Unified Diff Patches

### Patch 1: Guard `isReady`, Allowlist Restored Enums, Unmount-Cancel TTS & Memoize Provider (`FE-CTX-A11Y-F01`, `FE-CTX-A11Y-F02`)
```diff
--- a/frontend/src/context/AccessibilityContext.tsx
+++ b/frontend/src/context/AccessibilityContext.tsx
@@ -1,13 +1,16 @@
 "use client";
 
-import React, { createContext, useContext, useState, useEffect, ReactNode, useCallback } from "react";
+import React, { createContext, useContext, useState, useEffect, ReactNode, useCallback, useMemo } from "react";
 import { LocaleCode, translate } from "@/lib/i18n/dictionary";
 
 export type FontSizeOption = "small" | "normal" | "large" | "xl";
 export type PersonaRole = "all" | "patient" | "doctor" | "lab";
 
-interface AccessibilityContextType {
+const VALID_FONT_SIZES = new Set<FontSizeOption>(["small", "normal", "large", "xl"]);
+const VALID_ROLES = new Set<PersonaRole>(["all", "patient", "doctor", "lab"]);
+
+export interface AccessibilityContextType {
@@ -43,10 +46,10 @@ export function AccessibilityProvider({ children }: { children: ReactNode }) {
       const saved = localStorage.getItem(STORAGE_KEY);
       if (saved) {
         const parsed = JSON.parse(saved);
-        if (parsed.fontSize) setFontSizeState(parsed.fontSize);
+        if (VALID_FONT_SIZES.has(parsed.fontSize)) setFontSizeState(parsed.fontSize);
         if (typeof parsed.highContrast === "boolean") setHighContrastState(parsed.highContrast);
         if (typeof parsed.jargonHelper === "boolean") setJargonHelperState(parsed.jargonHelper);
-        if (parsed.personaRole) setPersonaRoleState(parsed.personaRole);
+        if (VALID_ROLES.has(parsed.personaRole)) setPersonaRoleState(parsed.personaRole);
         if (parsed.locale && (parsed.locale === "en" || parsed.locale === "hi")) {
           setLocaleState(parsed.locale);
         }
@@ -60,7 +63,7 @@ export function AccessibilityProvider({ children }: { children: ReactNode }) {
   // Synchronize HTML classes and language with active accessibility state
   useEffect(() => {
-    if (typeof document === "undefined") return;
+    if (!isReady || typeof document === "undefined") return;
     const root = document.documentElement;
@@ -86,13 +89,19 @@ export function AccessibilityProvider({ children }: { children: ReactNode }) {
     } catch {
       // Ignore persistence errors
     }
-  }, [fontSize, highContrast, jargonHelper, personaRole, locale]);
+  }, [isReady, fontSize, highContrast, jargonHelper, personaRole, locale]);
 
-  const setFontSize = (size: FontSizeOption) => setFontSizeState(size);
-  const toggleHighContrast = () => setHighContrastState((prev) => !prev);
-  const toggleJargonHelper = () => setJargonHelperState((prev) => !prev);
-  const setPersonaRole = (role: PersonaRole) => setPersonaRoleState(role);
-  const setLocale = (newLocale: LocaleCode) => setLocaleState(newLocale);
+  const setFontSize = useCallback((size: FontSizeOption) => setFontSizeState(size), []);
+  const toggleHighContrast = useCallback(() => setHighContrastState((prev) => !prev), []);
+  const toggleJargonHelper = useCallback(() => setJargonHelperState((prev) => !prev), []);
+  const setPersonaRole = useCallback((role: PersonaRole) => setPersonaRoleState(role), []);
+  const setLocale = useCallback((newLocale: LocaleCode) => setLocaleState(newLocale), []);
+
+  useEffect(() => {
+    return () => {
+      if (typeof window !== "undefined" && "speechSynthesis" in window) window.speechSynthesis.cancel();
+    };
+  }, []);
@@ -143,21 +152,15 @@ export function AccessibilityProvider({ children }: { children: ReactNode }) {
   return (
-    <AccessibilityContext.Provider
-      value={{
-        fontSize,
-        setFontSize,
-        highContrast,
-        toggleHighContrast,
-        jargonHelper,
-        toggleJargonHelper,
-        personaRole,
-        setPersonaRole,
-        locale,
-        setLocale,
-        t,
-        speakText,
-        stopSpeaking,
-        isSpeaking,
-        isReady,
-      }}
-    >
+    <AccessibilityContext.Provider
+      value={useMemo(() => ({
+        fontSize, setFontSize, highContrast, toggleHighContrast,
+        jargonHelper, toggleJargonHelper, personaRole, setPersonaRole,
+        locale, setLocale, t, speakText, stopSpeaking, isSpeaking, isReady,
+      }), [fontSize, setFontSize, highContrast, toggleHighContrast, jargonHelper, toggleJargonHelper, personaRole, setPersonaRole, locale, setLocale, t, speakText, stopSpeaking, isSpeaking, isReady])}
+    >
```
