# v0.4 Test Report

Date: 2026-12-11

## Backend

- Unit and API tests: **26/26 PASS**.
- Python application and test compilation: **PASS**.
- Demo validation and expected input cases: **PASS**.
- DOUBTS/RELAX regression: **PASS** — the dedicated demo produces dependency additions, DOUBTS updates, RELAX dependency decrements, and RELAX propagation events.
- Signature prefilter: **PASS** — signature-enabled and signature-disabled minimization return identical WHITE relations across 1,032 exhaustive small NFAs and 80 seeded random NFAs.
- Independent greatest-bisimulation oracle: **PASS** for tested cases.
- Quotient structure and language-preservation checks: **PASS**.

## Frontend

- TypeScript/TSX transpilation: **PASS**.
- TypeScript semantic check with temporary ambient declarations: **PASS**.
- Full `npm install`: **NOT COMPLETED** — npm registry request timed out; required packages were not cached offline.
- Production Vite build: **NOT RUN** because dependencies were unavailable.
- Actual browser visual/interaction tests: **NOT RUN** in this build environment.

## Release status

This is a **v0.4 QA candidate**, not yet a final release. The source fixes are implemented and backend-verified. The graph, header, alphabet draft, and Explorer controls still need live browser verification on Windows (desktop and mobile/LAN).
