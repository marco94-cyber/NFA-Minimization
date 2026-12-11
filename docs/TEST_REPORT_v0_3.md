# v0.3 Stage 3 Test Report

Date: 2026-12-11

## Backend
- Python compilation: PASS
- Unit/API tests: 19/19 PASS
- Minimization API: verified quotient returned for research demo
- Trace limit behavior: PASS
- Random test generation endpoint: reproducible with fixed seed
- Existing domain, algorithm, and randomized oracle tests: PASS

## Frontend source checks
- TypeScript/TSX transpilation: PASS
- TypeScript project check using temporary ambient declarations for unavailable third-party packages: PASS
- Full dependency installation: NOT VERIFIED; npm registry requests timed out in the build environment.
- Production Vite build: NOT RUN because npm dependencies could not be installed.
- Browser interaction: NOT RUN in this environment.

## Functional integration delivered in source
- Run minimization from the NFA Builder.
- Show original and minimized automata side by side.
- Display equivalence classes and state mapping.
- Display associated-graph and engine statistics.
- Explore the real event trace with play/pause, previous/next, seek, and phase filtering.
- Highlight states referenced by the current algorithm event.
- Test the same word against both original and minimized automata.
- Generate reproducible random strings and compare both automata's acceptance results.

## Remaining final QA
1. Install dependencies on a network-enabled machine: `npm install`.
2. Run production build: `npm run build`.
3. Start backend and frontend on Windows 10/11.
4. Test all demo workflows in an actual browser.
5. Test mobile/responsive layouts and keyboard accessibility.
6. Validate the Research Paper demo only after exact transition data is checked against the paper.
7. Package the final release and confirm clean-machine setup.

No claim of final release readiness is made before these checks pass.
