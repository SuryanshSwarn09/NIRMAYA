# Phase 6 Layer Summary: Configuration, Tests & Infrastructure (`06_config_tests_infra`)

> **Phase Scope**: Root & Compose Configs, Reverse Proxy (`Caddyfile*`), Container Builds (`Dockerfile*`, `.dockerignore`), GitBook Manifests, NPM/TS/PostCSS Configs, Backend Test Suite (`backend/tests/`), & Automation Scripts (`scripts/`)  
> **Coverage**: **131 / 131 Auditable Config, Test & Script Files Audited (100% of `06_config_tests_infra`)** across 9 Execution Batches (`B6-01` – `B6-09`) (`1` excluded zero-byte git stub: `backend/alembic/versions/.gitkeep`; `132` total manifest rows `658–789`)  
> **Live Pytest Telemetry (`B6-02`–`B6-07`)**: **`1,046 passed / 3 failed`** across **`1,049` pytest cases (`98` test modules)**  
> **Severity Aggregate (`B6-01`–`B6-09`)**: **S0 = 0** | **S1 = 12** | **S2 = 128** | **S3 = 131** | **S4 = 131** | **Total = 402 Findings**

---

## 1. Executive Synthesis

Phase 6 completed an exhaustive file-by-file technical audit and live verification sweep across every infrastructure template, Docker/Compose topology, Caddy reverse proxy policy, lockfile/build configuration, backend pytest suite (`98` modules), and developer automation CLI under `e:\nirmaya-side` (`B6-01` through `B6-09`).

Cross-verification combining live `pytest` execution inside `backend/.venv`, JSON/SPDX license inspection of `frontend/package-lock.json` (`174` resolved packages), AST/PowerShell cmdlet inspection of automation launchers, live execution of `doctor.py` and `validate_ieee_latex.py`, and deployment config cross-checks surfaced **five systemic DevSecOps, test, and supply-chain fault lines**:

1. **Container Build-Time Baking, Hardcoded Secrets, & Reverse-Proxy URL Mismatches (`S1` across `B6-01` & `B6-08`)**:
   - `frontend/Dockerfile` (`L37`) invokes `npm run build` without accepting `ARG NEXT_PUBLIC_API_URL` or `ARG NEXT_PUBLIC_ENVIRONMENT`, baking fallback `"http://localhost:8000"` into client JS bundles regardless of Compose runtime `environment:` entries in `docker-compose.yml` or `docker-compose.edge.yml`.
   - `docker-compose.edge.yml` (`L77`) pairs `NEXT_PUBLIC_API_URL: http://localhost:8000/api/v1` with omitted `BACKEND_API_URL` while `frontend/next.config.ts` (`L62`) blindly appends `/api/v1/:path*` — generating `/api/v1/api/v1/` double prefixes targeting container loopback, and `frontend/next.config.ts` (`L46`) + `Caddyfile` (`L41`) set `Permissions-Policy: camera=(), microphone=()` breaking WebRTC teleconsultations and QR scanning.
   - `docker-compose.yml` (`L40,60,88-89`), `docker-compose.edge.yml` (`L39`), and `backend/.env.example` ship hardcoded fallback secrets/passwords and `7`-day (`10080m`) JWT expiry; `.env.production.example` omits `DEBUG` (inheriting `DEBUG=True`) and uses ignored `ALGORITHM`/`CORS_ORIGINS` keys; and `Caddyfile` exposes `/docs*`/`/redoc*` in prod while missing `/v0.5/*` NHA ABDM webhook routing.
2. **Broken Automated CI / Launch Gates & Unconfirmed Destructive Reset (`S1` across `B6-03`, `B6-06`, `B6-09`)**:
   - Two test files fail live `pytest` runs from `backend/`: `backend/tests/test_container_runtime.py` (`2 FAILED` on unanchored `Path("backend/.dockerignore")` / `Path("backend/docker-entrypoint.sh")`) and `backend/tests/test_release_v1_1_0.py` (`test_version_config_is_1_1_0` fails asserting `'1.2.0' == '1.1.0'`).
   - `scripts/doctor.py` (`L163`) omits `b_ok` (`check_backend_env`) and config status from its pass condition (`exit 0` even with missing `.venv`/packages), while `scripts/run-dev.ps1` (`L37`) passes nonexistent `-Title` to `Start-Process` (confirmed `False`), crashing immediately on launch.
   - `scripts/seed-db.py` (`L30-55`) runs `--reset` data truncation with zero `--yes` confirmation and zero `ENVIRONMENT != "production"` check (even with arbitrary `--db-url`), and crashes `--help` outside `.venv` due to pre-`argparse` imports.
3. **Supply-Chain & Monorepo License Contradictions (`S2` in `package.json`, `frontend/package-lock.json`, `frontend/package.json`)**:
   - Root `package.json` (`L34`) declares `"license": "MIT"`, contradicting `Apache-2.0` declared in backend Docker/release services; `frontend/package.json` omits `"license"` altogether.
   - `frontend/package-lock.json` verifies `174/174` SHA-512 `integrity` hashes and `https://registry.npmjs.org/` origins, yet exposes `MISSING` SPDX license metadata on required `ux4g-web-components@3.0.2` (`L2385-2389`) and root `""`, **`LGPL-3.0-or-later`** across `14` optional `@img/sharp*` bindings, and **`MPL-2.0`** across `12` `lightningcss*` packages—contradicting zero-copyleft license claims.
4. **Pytest Isolation, Unauth Endpoint Locking, & Teardown Hygiene (`S2` across `B6-02`–`B6-07`)**:
   - Across `98` backend test files (`1,049` cases), recurrent patterns include unclosed per-module `TestClient(app)` instances bypassing `conftest.py` context teardown, single-worker/singleton state leaks across tests, unauthenticated `POST`/`GET` route assertions asserting `200` on admin/proxy/emergency/gateway endpoints, stale `pytest` assertions masking RBAC gaps, and `sys.path`/repo-root path coupling (`test_system_audit_licenses.py`, `test_ux4g_design_system_phase6.py`).
5. **Automation Edge Bugs & Version Drift (`S2` across `B6-08` & `B6-09`)**:
   - `scripts/validate_ieee_latex.py` passes live execution (`exit 0`, `26` BibTeX entries), yet omits the curly-brace balance check promised in `L9` and splits comments via naive `line.split("%")[0]` corrupting escaped `\%` tokens; `scripts/run-dev.sh` runs `doctor.py` before `.venv` activation and masks crashes with `exit 0` inside `EXIT` traps; `frontend/tsconfig.json` targets `ES2017` without `noUncheckedIndexedAccess`; and `package.json` + `frontend/package.json` remain at `"0.1.0"` alongside stale `v0.4.0` image tags vs `VERSION` `1.2.0`.

---

## 2. Batch & Subsystem Coverage Matrix

| Batch | Focus Area | Files Audited | S0 | S1 | S2 | S3 | S4 | Total |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`B6-01`** | Root & Backend Configs (`.dockerignore` – `requirements.txt`, excl. `.gitkeep`) | 13 | 0 | 3 | 12 | 13 | 13 | 41 |
| **`B6-02`** | Backend Test Suite Pt 1 (`__init__.py` – `test_administrative_hierarchy.py`, `163` tests) | 18 | 0 | 0 | 17 | 18 | 18 | 53 |
| **`B6-03`** | Backend Test Suite Pt 2 (`test_api_auth.py` – `test_db_session.py`, `187/189` pass) | 19 | 0 | 1 | 19 | 19 | 19 | 58 |
| **`B6-04`** | Backend Test Suite Pt 3 (`test_delegation_and_trbac.py` – `test_health.py`, `247` tests) | 16 | 0 | 0 | 15 | 16 | 16 | 47 |
| **`B6-05`** | Backend Test Suite Pt 4 (`test_ieee_manuscript_day91.py` – `test_models_user.py`, `144` tests) | 17 | 0 | 0 | 17 | 17 | 17 | 51 |
| **`B6-06`** | Backend Test Suite Pt 5 (`test_month_1_e2e.py` – `test_soap_notes.py`, `182/183` pass) | 17 | 0 | 1 | 17 | 17 | 17 | 52 |
| **`B6-07`** | Backend Test Suite Pt 6 (`test_system_audit_licenses.py` – `test_workflow_isolation.py`, `123` tests) | 11 | 0 | 0 | 11 | 11 | 11 | 33 |
| **`B6-08`** | Root & Frontend Config (`docker-compose.edge.yml` – `package.json`) | 13 | 0 | 4 | 13 | 13 | 13 | 43 |
| **`B6-09`** | Automation Scripts (`scripts/db-check.py` – `scripts/validate_ieee_latex.py`) | 7 | 0 | 3 | 7 | 7 | 7 | 24 |
| **PHASE 6 TOTAL (`06_config_tests_infra`)** | **`B6-01` – `B6-09` (+1 excluded `.gitkeep`)** | **131** | **0** | **12** | **128** | **131** | **131** | **402** |

---

## 3. Prioritized Remediation Roadmap (`06_config_tests_infra`)

Every `S1`/`S2` finding above carries a ready-to-apply `difflib` unified patch inside its respective `*.report.md` file under `audit/06_config_tests_infra/`:

1. **Priority P1 — Remediate Container Build Args, Proxy Routing, & Edge Secrets (`S1`)**:
   - Pass `ARG NEXT_PUBLIC_API_URL` and `ARG NEXT_PUBLIC_ENVIRONMENT` through `frontend/Dockerfile`, normalize `/api/v1` suffix stripping and allow `camera=(self), microphone=(self)` in `frontend/next.config.ts` and `Caddyfile`, add `BACKEND_API_URL=http://backend:8000` in both Compose files, route `/v0.5/*` while disabling prod `/docs*` in `Caddyfile`, fix `DEBUG=False`/`JWT_ALGORITHM`/`BACKEND_CORS_ORIGINS` in `.env.production.example`, and require env secrets (`:?required`) instead of hardcoded Compose fallbacks.
2. **Priority P1 — Repair Failing Pytest Gates & Broken Dev/Seeder CLIs (`S1`)**:
   - Anchor `Path(__file__).resolve().parents[2]` in `test_container_runtime.py` and parameterize `test_release_v1_1_0.py` (`test_version_config_is_1_1_0`) cleanly against dynamic/archived release policy.
   - Include `b_ok` and `c_ok` in `scripts/doctor.py` pass gating, remove unsupported `-Title` from `scripts/run-dev.ps1` `Start-Process`, add `ENVIRONMENT != "production"` + `--yes` safety guards & lazy imports to `scripts/seed-db.py`, and fix `.venv`-first ordering + exit-code preservation in `scripts/run-dev.sh`.
3. **Priority P2 — Reconcile SPDX License Compliance, Toolchain Pins, & LaTeX Escaping (`S2`)**:
   - Harmonize root `package.json` (`Apache-2.0`), add `"license"` to `frontend/package.json`, document `ux4g-web-components` / `MPL-2.0` (`lightningcss`) / optional `LGPL-3.0-or-later` (`@img/sharp*`) in SBOM notices, bump `VERSION` metadata (`1.2.0`) & `v0.4.0` Compose tags, upgrade `tsconfig.json` (`ES2022` + `noUncheckedIndexedAccess`), and patch `validate_ieee_latex.py` escaped `\%` handling + curly-brace validation.

---

## 4. Final Audit Closure Status

- **Phase 6 (`06_config_tests_infra`) Status**: **100% COMPLETE** (**131 / 131** auditable files + `1` excluded `.gitkeep` + `_layer_summary.md`).
- **Global Repository Audit Status**: **100% COMPLETE** (**768 / 768** auditable source/doc/config/test files DONE + `20` binary files cataloged only + `1` zero-byte git stub excluded = **789 / 789 manifest entries accounted for**; **11** overview & layer synthesis reports published).
