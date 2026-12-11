from collections import defaultdict
from .models import NFA, SimulationResult, SimulationStep


def simulate(nfa: NFA, tokens: list[str]) -> SimulationResult:
    alphabet = set(nfa.alphabet)
    for token in tokens:
        if token not in alphabet:
            raise ValueError(f"Input symbol '{token}' is not in the NFA alphabet.")

    state_ids = {s.id for s in nfa.states}
    if any(q not in state_ids for q in nfa.initial_states + nfa.final_states):
        raise ValueError("NFA contains invalid initial or final state references.")

    delta = defaultdict(set)
    for t in nfa.transitions:
        if t.source not in state_ids or t.target not in state_ids or t.symbol not in alphabet:
            raise ValueError(f"Invalid transition '{t.id}'. Validate the NFA first.")
        delta[(t.source, t.symbol)].add(t.target)

    active = set(nfa.initial_states)
    # Keep one witness path per currently active state.
    paths = {q: {"states": [q], "transitions": []} for q in active}
    trace = [SimulationStep(
        index=0,
        symbol=None,
        active_before=[],
        transitions_used=[],
        active_after=sorted(active)
    )]

    for index, symbol in enumerate(tokens, start=1):
        before = set(active)
        next_active = set()
        next_paths = {}
        used = []
        for source in sorted(before):
            for target in sorted(delta[(source, symbol)]):
                next_active.add(target)
                used.append({"source": source, "symbol": symbol, "target": target})
                if target not in next_paths:
                    prior = paths.get(source, {"states": [source], "transitions": []})
                    next_paths[target] = {
                        "states": prior["states"] + [target],
                        "transitions": prior["transitions"] + [
                            {"source": source, "symbol": symbol, "target": target}
                        ]
                    }
        trace.append(SimulationStep(
            index=index,
            symbol=symbol,
            active_before=sorted(before),
            transitions_used=used,
            active_after=sorted(next_active)
        ))
        active = next_active
        paths = next_paths

    accepting = sorted(active.intersection(nfa.final_states))
    accepted = bool(accepting)
    witness = None
    if accepted:
        witness = paths.get(accepting[0])
        explanation = (
            f"ACCEPT: at least one execution path ends in final state '{accepting[0]}'."
        )
    elif not active:
        explanation = (
            "REJECT: all possible execution paths became inactive before the input ended."
        )
    else:
        explanation = (
            "REJECT: input processing finished, but none of the active states is final."
        )

    return SimulationResult(
        accepted=accepted,
        tokens=tokens,
        final_active_states=sorted(active),
        trace=trace,
        accepting_path=witness,
        explanation=explanation
    )
