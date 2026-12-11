# v0.5 Test Report

## Backend

- Unit and API tests: **27/27 PASS**.
- Python compilation: **PASS**.
- Existing minimization outputs and research-engine behavior: unchanged by the v0.5 code changes.
- Alphabet mismatch validation regression: **PASS** — the primary out-of-alphabet transition errors are reported without secondary unreachable, unused, cannot-reach-final, or incomplete-transition warnings caused by the stale labels.

## Frontend

- TypeScript/TSX syntax transpilation: **PASS** for all 6 frontend `.ts` / `.tsx` source files (TypeScript 5.8.3).
- Full TypeScript semantic check using installed project typings: **NOT RUN**; frontend dependencies are not present in the build environment.
- Production Vite build: **NOT RUN**; frontend dependencies are not present in the build environment.
- Live browser verification of graph fit and alphabet remapping: **PENDING**.

## Phase 1 worked example

- Exact presentation fixture included: q0–q4, alphabet {a,b}, initial q0, final q4, 12 transitions.
- Expected quotient: {q0,q1}, {q2}, {q3}, {q4}; 5 states → 4 states.
- A dedicated regression test checks the complete transition set and minimization result.
- The existing demo was replaced in place; no additional demo or page was added.

## Release status

v0.5 source candidate is packaged. Live browser checks are still required to confirm graph legibility and alphabet remapping on the user's Windows setup.
