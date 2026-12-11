# Architecture V1 — Key Decisions

## Product modules
1. NFA Builder
2. Demo Library
3. Word Simulator
4. Minimization Results
5. Algorithm Explorer

## Technical stack
- React + TypeScript + Vite
- @xyflow/react for graph editing and rendering
- FastAPI + Pydantic
- Independent Python algorithm engine
- IndexedDB for local save/load
- JSON import/export

## Mathematical model
NFA = (Q, Σ, I, δ, F)
- Multiple initial states are supported.
- Multiple final states are supported.
- Multiple targets for a state/symbol pair are supported.
- Epsilon transitions are excluded from v1.

## Partial transitions
The editor and simulator preserve partial transition functions.
The minimization preprocessing stage must create a separate complete working copy with a non-final sink state where needed. The original user model is never silently mutated. The completion transformation must be visible and reversible.

## Research fidelity
The minimization engine will implement Algorithms 3 and 4 from Section 5 of Bianchini et al. (2024), including V0/V1, shadow nodes, four colors, EQUIVLEFT, EQUIVRIGHT, DOUBTS, dependency graph H, and RELAX.

The engine must emit real trace events. The UI may not fabricate algorithm steps or minimization outputs.

## Current build status
v0.1 implements model, validation, completion, simulation, demos, random tests, API, and initial GUI.
Minimization and algorithm tracing are not yet implemented.


## v0.4 implementation additions
- Optional Section 6 state-signature prefilter (shortest lexicographically least accepted token sequence).
- Responsive graph rendering with aggregated parallel-edge labels and no MiniMap overlay.
- Filter-aware Algorithm Explorer navigation.
- Explicit equivalence-class member display.
- Expanded deterministic demo library including Empty-Language Trap, q0–q4 pattern NFA, and a DOUBTS/RELAX regression example.
