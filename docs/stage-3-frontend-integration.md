# Stage 3 — Frontend Integration

## Integrated workflows
1. Run minimization from the NFA Builder.
2. Backend returns the original NFA, completed working copy, minimized quotient, equivalence classes, state mapping, statistics, verification, and real algorithm events.
3. Minimization Results displays original and quotient automata side by side.
4. State mapping and equivalence classes are displayed from the backend result.
5. Algorithm Explorer supports event playback, previous/next, range seeking, phase filtering, color changes, DOUBTS values, and event explanations.
6. Word Simulator can execute the same input against original and minimized NFAs and compare accept/reject outcomes.

## Data integrity
- The frontend does not compute minimization or fabricate trace events.
- All minimization outputs are returned by the Python engine.
- The UI refuses to show results unless the backend verification flag is true.
- Original and minimized word simulations are separate backend calls using identical token sequences.
- Trace truncation is surfaced explicitly; minimization result remains complete even if the visual trace is capped.

## Remaining work
- Execute frontend dependency installation and production build in a network-enabled environment.
- Browser interaction tests (desktop and mobile).
- Test Windows installation/run instructions on the user's machine.
- Final release hardening and packaging.


## v0.4 QA hardening
- Alphabet editing now uses a draft field and commits only on Enter or blur; intermediate comma keystrokes never mutate the automaton.
- React Flow uses fixed responsive node sizing, wrapped labels, aggregated parallel transition labels, and no oversized MiniMap overlay.
- Equivalence-class cards display each member as a separate chip.
- Algorithm Explorer keeps the selected phase filter when a step is selected; Previous/Next/Play/seek operate within the filtered event sequence.
- WHITE event labels use explicit dark text and a contrasting border.
- Builder page navigation scrolls to the top and the topbar has responsive wrapping/padding.
- Results include Section 6 state signatures; the filter can be toggled before minimization.
