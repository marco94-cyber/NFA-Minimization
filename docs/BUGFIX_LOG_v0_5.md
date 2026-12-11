# v0.5 Focused Bug-Fix Log

Scope is limited to the reported defects. Existing pages, layout, and minimization engine behavior are retained.

| Reported item | v0.5 change | Verification |
|---|---|---|
| Graphs blank/tiny/clipped on first arrival | React Flow now waits for node measurements, then fits the complete graph; a ResizeObserver refits after the graph canvas gets its final dimensions. Invalid/duplicate saved coordinates use a predictable grid fallback. | TSX syntax transpilation; live browser check still required. |
| Alphabet edits do not update transitions | When alphabet size is unchanged, transitions are remapped by position (`old[i]` → `new[i]`). Duplicate/empty symbols are rejected. A different alphabet size triggers an immediate confirmation; common positions are remapped, and transitions with no remaining symbol are retained and reported by validation. | Source inspection; live browser check required. |
| Alphabet mismatch causes cascading warnings | Validation now calculates graph reachability and unused-state checks independently of transition labels. Incomplete-transition warnings are suppressed while out-of-alphabet transition errors are present, leaving the primary alphabet error visible. | Dedicated backend regression test. |
| Phase 1 q0–q4 worked example is wrong | Replaced the approximate demo in place with the exact presentation NFA: alphabet {a,b}, initial q0, final q4, 12 transitions. The expected quotient is {q0,q1}, {q2}, {q3}, {q4} (5→4). No additional demo was added. | Dedicated test asserts every transition, initial/final states, 5→4 result, exact equivalence classes, and successful verification. |
| Random tests remain from previous NFA | Random-test results are cleared on NFA edits, reset, demo/load/import, and whenever a new minimization starts. | Source inspection. |
| `httpx` / test count mismatch | `httpx` remains explicitly listed in backend requirements; README now explains the exact 19→26→27 test-method counts. | Backend test suite and README count cross-check. |

## Test-count explanation

- v0.3: 19 test methods (10 minimizer, 5 domain, 4 API).
- v0.4: 26 test methods (the v0.3 19 plus 6 minimizer tests and 1 API test).
- v0.5: 27 test methods (v0.4 26 plus one alphabet-validation regression test).

The seven v0.4 additions are listed in the README.


## Phase 1 worked-example source data

The demo now uses the exact Phase 1 presentation fixture. Its computed signatures are q0=b, q1=b, q2=b, q3=a, q4=ε. Exact transitions: q0-a→q2,q3; q0-b→q4; q1-a→q2,q3; q1-b→q4; q2-a→q2; q2-b→q4; q3-a→q4; q3-b→q3; q4-a→q4; q4-b→q4.
