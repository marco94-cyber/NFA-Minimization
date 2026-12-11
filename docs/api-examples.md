# API Examples — Stage 2

Start FastAPI with `uvicorn app.main:app --reload` from `backend/`.

## Minimize an NFA

```http
POST http://127.0.0.1:8000/api/v1/nfas/minimize?include_trace=true&max_trace_events=100000&verify=true
Content-Type: application/json
```

Send an NFA object using the same JSON schema as the NFA Builder.

PowerShell example after loading a demo:

```powershell
$nfa = Invoke-RestMethod http://127.0.0.1:8000/api/v1/demos/merge-demo
$result = Invoke-RestMethod `
  -Method Post `
  -Uri "http://127.0.0.1:8000/api/v1/nfas/minimize?include_trace=true&verify=true" `
  -ContentType "application/json" `
  -Body ($nfa.nfa | ConvertTo-Json -Depth 50)

$result.equivalence_classes
$result.state_mapping
$result.verification
```

## Response fields

- `original_nfa`: exact submitted automaton.
- `working_nfa`: complete working copy used by the algorithm.
- `completion`: sink state and transitions added, if any.
- `minimized_nfa`: quotient NFA.
- `equivalence_classes`: WHITE bisimulation classes.
- `state_mapping`: original state ID to quotient state ID.
- `pair_results`: BLACK/WHITE classification for every ordered pair.
- `associated_graph`: V0/V1/A0/A1 counts.
- `statistics`: algorithm and trace counters.
- `verification`: structural checks and optional independent oracle result.
- `trace`: actual algorithm events in execution order.
- `trace_summary`: recorded/total event counts and truncation status.

## Trace controls

- `include_trace=false`: compute the same minimization without storing event objects.
- `max_trace_events=0`: store no events while still counting them.
- `verify=false`: skip the independent greatest-fixed-point cross-check; structural checks remain enabled.

The API rejects invalid NFA structures and never returns a fabricated minimization result.
