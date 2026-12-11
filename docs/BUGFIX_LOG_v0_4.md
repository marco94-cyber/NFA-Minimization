# v0.4 Bug-Fix Log

Base: latest accessible LAN-enabled v0.3 project archive. Changes below are source-level fixes; browser confirmation is still required.

| Reported item | v0.4 change | Verification |
|---|---|---|
| P0.1 Graph nodes clipped / labels overlap / MiniMap obscures canvas | Removed MiniMap overlay; fixed responsive graph canvas; fixed node width and wrapping; aggregated parallel transitions into one edge label; improved controls and fit-view limits. | TSX transpilation; manual browser check still required. |
| P0.2 Alphabet `a, b` becomes `ab` while typing | Alphabet now edits in a separate draft field and commits only on Enter/blur. | Source check; test manually with `a, b` and `0, 1`. |
| P1.3 M1 members not visible | Equivalence class cards now render each member as a visible chip. | Source check. |
| P1.4 Empty-Language Trap demo intermittent/missing | Added deterministic complete demo with expected rejecting inputs and all signatures `∞`. | Demo validation and expected-word tests. |
| P1.5 Explorer filter resets to All | Selecting an event no longer changes the selected phase filter. | Source check; browser interaction still required. |
| P1.6 Next button hangs | Previous/Next/Play/seek now navigate the filtered event sequence and disable at boundaries. | TSX transpilation; browser interaction still required. |
| P2.7 WHITE unreadable | Explicit white background, dark text, border, and separate dot styling. | CSS inspection; visual browser check required. |
| P2.8 DOUBTS always 0/0 | DOUBTS initialization now records `None → 0`; added a cycle demo that produces real dependencies, nonzero counters, and RELAX propagation. | Dedicated backend test checks all four event types are nonzero. |
| P2.9 Builder header clipped | Added top padding, responsive wrapping, and scroll-to-top on page changes. | CSS/source inspection; browser check required. |
| 10. State signatures missing | Implemented Section 6 shortest-lexicographic-accepted-word signatures, `∞` for empty right-language, optional BLACK prefilter, results table, and trace event. | 1,032 exhaustive small-NFA comparisons plus 80 random comparisons against unfiltered engine. |
| 11. q0–q4 demo missing | Added an illustrative complete five-state NFA q0–q4 recognizing strings containing `01`. | Demo expected strings and minimization tests. It is not claimed to be the exact original slide/paper diagram. |
| 12. httpx missing | Added `httpx>=0.27,<1.0` to backend requirements for FastAPI TestClient. | API tests run successfully in current environment. |
| 13. README test count stale | Replaced stale 18/19 values with current 25/25 and clarified frontend build status. | README and test report cross-checked. |

## Remaining limitation

The current environment could not complete `npm install` because the npm registry timed out and the offline cache lacked package metadata. Therefore a real Vite build and browser rendering were not verified here. Do not treat the graph/header fixes as visually accepted until v0.4 is run in the user's Windows browser.
