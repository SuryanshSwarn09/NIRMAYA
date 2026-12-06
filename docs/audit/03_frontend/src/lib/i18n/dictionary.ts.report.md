# Codebase Technical Audit Report: src/lib/i18n/dictionary.ts

**Target File**: `frontend/src/lib/i18n/dictionary.ts`  
**Subsystem**: Frontend Core Libraries / Offline Bilingual English–Hindi (`hi`) Dictionary  
**Auditor**: Principal Software Engineer & Core Security Architect  
**Status**: COMPLETE (Read-Only Audit)  

---

## Layer A: Executive TL;DR & Architectural Roster

### Executive Summary
`frontend/src/lib/i18n/dictionary.ts` (252 LOC) provides an offline dictionary of `39` dot-notated translation keys across English (`en`), Hindi (`hi`), and Romanized phonetic strings (`phonetic_hi`) aligned with GIGW 3.0 & ABDM helplines (`104`, `14416`, `108`). No S0–S2 security or runtime defects exist.

Minor **S3** debt stems from accepting untyped `key: string` (`L247`) instead of constrained union keys (`keyof typeof I18N_DICTIONARY | string`) and never exposing `phonetic_hi` (`L13`) through a helper for assistive transliteration.

### Architectural Topology & Flow
```text
  AccessibilityContext & DPI Tiles ──▶ lib/i18n/dictionary.ts (`L16-251`)
                                         └── translate(key, locale, defaultText) -> hi || en || defaultText || key
```

### Imports and Exports
- **Exposed Exports**: `LocaleCode`, `TranslationItem`, `I18N_DICTIONARY`, `translate`.

---

## Layer B: Plain-Language Developer Walkthrough

1. **Dictionary Entries & Translator Lookup (lines 8–252)**:
   - Groups navigation, Citizen 3-Tile UI, Express OPD Console, Auth Gateway, and Emergency Helpline entries inside `I18N_DICTIONARY` (`L16-241`), and implements `translate` (`L247-251`) returning `item.hi || item.en` for Hindi or falling back to `defaultText || key`.

---

## Layer C: Technical Deep Dive & Invariant Analysis

### 1. Invariant: Safe Missing-Key Fallbacks & Key Autocomplete Typing
- **Requirement**: Export `export type I18nKey = keyof typeof I18N_DICTIONARY;` so static keys benefit from compiler checking while permitting fallback strings (`I18nKey | (string & {})`).
- **Implementation State**: `translate` accepts plain `string` (`L247`), and `phonetic_hi` metadata is populated without a runtime accessor.

---

## Layer D: Findings Summary Table

| Finding ID | Severity | Category | Target | Description |
| :--- | :--- | :--- | :--- | :--- |
| `FE-LIB-I18N-F01` | **S3** | `[QUAL]` | `dictionary.ts:10-14,247` | Untyped `key: string` signature prevents typo checking against dictionary keys, and populated `phonetic_hi` strings (`L13`) lack a runtime accessor. |
| `FE-LIB-I18N-F02` | **S4** | `[DOC]` | `dictionary.ts:16-251` | Complete offline Hindi/English localization covering GIGW controls, patient 3-tile workflows, Express OPD, and Indian national health helplines (`104`, `14416`, `108`). |

---

## Layer E: Unapplied Unified Diff Patches

None required (no S0–S2 findings).
