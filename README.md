# Interactive NFA Minimizer

> **CS311 — Introduction to Theoretical Computer Science (Final Project, Phase 2)**
> Author: **Marco Magdy — 24030037** · Innovation University, Faculty of Computers and Information Technology
> Instructor: Dr Ahmed Abdelhafeez

A focused educational web application for building, simulating, and minimizing epsilon-free NFAs — and for watching the minimization algorithm work, step by step. It implements the incremental bisimulation-minimization method of Bianchini et al. (2024) with a live, interactive interface: no new features beyond what the paper and the course project require.

**Research basis:** Bianchini, C., Policriti, A., Riccardi, B., & Romanello, R. (2024). *Incremental NFA minimization*. Theoretical Computer Science, 1004, Article 114621. Elsevier. DOI: https://doi.org/10.1016/j.tcs.2024.114621

**What it does, in one sentence:** you build an NFA (or load a demo), press one button, and get back a smaller NFA that accepts exactly the same language — plus the full trace of how the algorithm got there.

---

## Screenshots

All screenshots below are real captures of v0.5 running in the browser, using the Phase 1 worked example (q0–q4).

### NFA Builder — the Phase 1 worked example loaded

![NFA Builder with the Phase 1 worked example](docs/screenshots/01-builder-phase1-example.jpg)

Define states, the alphabet, initial/final states, and transitions; validate the automaton, save/load it, or import/export it as JSON. Changing the alphabet remaps transition symbols positionally (for example `a, b` ↔ `0, 1`).

### Demo Library — six ready-made examples

![Demo Library](docs/screenshots/02-demo-library.jpg)

| Demo | What it shows |
|---|---|
| Strings Ending in a | A small deterministic automaton (beginner) |
| Branching NFA | Nondeterminism: one state, two destinations on the same symbol |
| Equivalent States | Two states with identical behaviour, ready to merge |
| Empty-Language Trap | An automaton that accepts nothing |
| **Phase 1 Worked Example: q0–q4** | **The worked example from the Phase 1 presentation — 5 states, 12 transitions, minimizes 5 → 4 by merging q0 and q1** |
| DOUBTS & RELAX Cycle | A case where the algorithm's DOUBTS counter actually rises |

### Minimization Results — before and after, side by side

![Minimization Results: original vs minimized NFA, 5 → 4 states, verification PASSED](docs/screenshots/03-minimization-results.jpg)

Original and quotient NFAs side by side, equivalence classes and the state mapping, engine statistics, a Section 6 state-signatures table, and a 20-word random language-preservation spot check. Every minimization is verified by the backend before it is shown.

### Algorithm Explorer — the 212-event trace, step by step

![Algorithm Explorer event log](docs/screenshots/04-algorithm-explorer.jpg)

Play, pause, step through, seek, or filter the algorithm's recorded execution trace by phase. Each event shows the pair being examined, its colour before/after, and the DOUBTS value.

### Word Simulator — does the minimized NFA accept the same words?

![Word Simulator: word "aa" accepted by both automata](docs/screenshots/05-word-simulator.jpg)

Run any word on the original and the minimized NFA side by side, with the full active-state trace for each. The empty word can be tested by leaving the field blank.

---

## The method (short version)

The implementation follows Section 5 (Algorithms 3–4) and Section 6 of the paper:

- **Associated bipartite graph** with V0 pair-nodes and V1 challenge-nodes.
- **Four colours** (WHITE / GREY / BLACK / BOTTOM) marking whether a pair of states is still possibly equivalent.
- **EQUIV LEFT / RIGHT** challenges, the **DOUBTS** counter, the dependency graph **H**, and **RELAX** propagation.
- **Section 6 state signatures**: the shortest, lexicographically least word each state accepts (`ε` for a final state, `∞` for a state that accepts nothing). Different signatures safely rule out bisimulation; equal signatures do not prove equivalence.
- Results are cross-checked by structural bisimulation validation and an independent greatest-fixed-point implementation.

The output is a **bisimulation-minimum NFA** — not necessarily a globally state-minimum NFA among all equivalent NFAs (exact NFA minimization is PSPACE-complete).

### Worked example (the demo)

Alphabet `{a, b}`, start state `q0`, final state `q4`:

| State | a | b |
|---|---|---|
| q0 | {q2, q3} | {q4} |
| q1 | {q2, q3} | {q4} |
| q2 | {q2} | {q4} |
| q3 | {q4} | {q3} |
| q4 | {q4} | {q4} |

Signatures: q0, q1, q2 = `b`; q3 = `a`; q4 = `ε`. Only the pair (q0, q1) is WHITE, so the quotient has 4 states: `{q0, q1}`, `{q2}`, `{q3}`, `{q4}`.

---

## Tech stack

| Layer | Technology |
|---|---|
| Frontend | React 18, TypeScript, Vite, React Flow |
| Backend | Python 3.10+, FastAPI, Pydantic |
| Persistence | IndexedDB (saved NFAs in the browser) |
| API tests | FastAPI TestClient / httpx |

## Project layout

```
Interactive_NFA_Minimizer_v0_5/
├── README.md                  # this file
├── backend/
│   ├── app/
│   │   ├── main.py            # FastAPI app, /api/v1 endpoints
│   │   ├── domain/            # NFA model, validation, completion, simulator
│   │   ├── engine/            # associated graph, minimizer, quotient, trace
│   │   └── services/          # built-in demos
│   ├── tests/                 # 27 tests (16 minimizer, 6 domain, 5 API)
│   └── requirements.txt
├── frontend/
│   └── src/
│       ├── App.tsx            # all five pages
│       ├── api.ts             # backend client
│       └── components/
│           └── AutomatonGraph.tsx
└── docs/
    ├── screenshots/           # screenshots used in this README
    ├── architecture-v1.md
    ├── stage-2-research-engine.md
    ├── stage-3-frontend-integration.md
    ├── api-examples.md
    ├── BUGFIX_LOG_v0_5.md
    └── TEST_REPORT_v0_5.md
```

## Run it

### Requirements

- Python 3.10+
- Node.js 20+ and npm

### 1. Backend

```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m unittest discover -s tests -v    # 27 tests, should all pass
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

- API: http://127.0.0.1:8000
- Swagger docs: http://127.0.0.1:8000/docs

### 2. Frontend (second terminal)

```powershell
cd frontend
npm install
npm run dev
```

Open the Vite URL (normally http://localhost:5173).

### LAN access (same Wi-Fi, for a live demo)

Vite and Uvicorn listen on `0.0.0.0` in the commands above. Find the host PC's IPv4 address (`ipconfig` on Windows) and open `http://<PC-LAN-IP>:5173` on the second device. The frontend calls the API on port 8000 of the same host. If Windows Firewall blocks access, allow TCP ports 5173 and 8000 on the **Private** profile only. Do not configure router port forwarding or expose the development server to the public internet.

## Supported NFA model

- Epsilon-free NFAs only; epsilon transitions are not supported.
- Multiple initial states and multiple final states.
- Multiple destinations for one state/symbol pair.
- Partial transitions in the editor and simulator.
- Minimization completes a separate working copy with a non-final sink state when needed; the original NFA is preserved.
- For multi-character alphabet symbols, enter comma-separated tokens. When the alphabet changes, transitions are remapped positionally; if the number of symbols changes, the app asks before applying the change.

## Tests

```powershell
cd backend
$env:PYTHONPATH = "."
python -m unittest discover -s tests -v
```

The v0.5 suite contains **27 test methods**: 16 minimizer, 6 domain/validation, 5 API — including a dedicated test for the Phase 1 worked example that checks all 12 transitions, the initial/final states, all five signature values, the 5 → 4 result, and that only q0/q1 merge.

## QA status (verified 11 Dec 2026)

| Check | Result |
|---|---|
| Backend tests, clean install | **27/27 passed** |
| Python compilation | Passed |
| TypeScript transpilation + Vite production build | Passed |
| Live browser test (real browser, user's machine) | **Passed** — Phase 1 demo 5 → 4, verification PASSED; alphabet remap `a, b` ↔ `0, 1` works; 20/20 random tests match; Word Simulator empty word REJECT and `aa` ACCEPT, both automata agree |
| Graph legibility | Graphs render and are adjustable with zoom/pan (Fit View); exact on-arrival framing may vary by viewport |

## Documentation

- `docs/architecture-v1.md` — system architecture
- `docs/stage-2-research-engine.md` — the research engine
- `docs/stage-3-frontend-integration.md` — frontend integration
- `docs/api-examples.md` — API usage examples
- `docs/BUGFIX_LOG_v0_5.md` — what changed in v0.5
- `docs/TEST_REPORT_v0_5.md` — v0.5 test report

## License / course note

Course project for CS311, Innovation University. The paper (Bianchini et al. 2024) is open access (CC BY); the implementation and interface in this repository are the author's own work for the course project.
