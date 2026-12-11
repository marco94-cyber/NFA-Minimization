from __future__ import annotations

from collections import defaultdict, deque
from typing import Any

from ..domain.models import NFA


def compute_state_signatures(nfa: NFA) -> dict[str, Any]:
    """Compute the Section 6 shortest-lexicographic-accepted-word signature.

    This is the natural NFA/multiple-final-state generalization of the paper's
    simple signature: shortest distance to any final state is found by reverse
    BFS; a lexicographically least shortest token sequence is then selected.
    States whose accepted language is empty receive the infinity signature.

    Alphabet symbols are treated as atomic tokens and compared lexicographically.
    """
    states = [state.id for state in nfa.states]
    reverse: dict[str, list[str]] = defaultdict(list)
    outgoing: dict[str, list[tuple[str, str]]] = defaultdict(list)

    for transition in nfa.transitions:
        reverse[transition.target].append(transition.source)
        outgoing[transition.source].append((transition.symbol, transition.target))

    distance: dict[str, int | None] = {state: None for state in states}
    queue: deque[str] = deque()
    for final_state in nfa.final_states:
        if distance[final_state] is None:
            distance[final_state] = 0
            queue.append(final_state)

    while queue:
        target = queue.popleft()
        next_distance = int(distance[target]) + 1
        for predecessor in reverse[target]:
            if distance[predecessor] is None:
                distance[predecessor] = next_distance
                queue.append(predecessor)

    signature_tokens: dict[str, tuple[str, ...] | None] = {
        state: (() if distance[state] == 0 else None)
        for state in states
    }

    finite_states = sorted(
        (state for state in states if distance[state] not in (None, 0)),
        key=lambda state: (int(distance[state]), state),
    )
    for state in finite_states:
        d = int(distance[state])
        candidates: list[tuple[str, ...]] = []
        for symbol, target in outgoing[state]:
            if distance[target] == d - 1 and signature_tokens[target] is not None:
                candidates.append((symbol,) + signature_tokens[target])
        if not candidates:
            raise ValueError(
                f"Could not construct a shortest accepted-word signature for state {state!r}."
            )
        signature_tokens[state] = min(candidates)

    records = []
    by_state: dict[str, tuple[str, ...] | None] = {}
    for state in states:
        tokens = signature_tokens[state]
        by_state[state] = tokens
        records.append({
            "state": state,
            "distance": distance[state],
            "signature_tokens": list(tokens) if tokens is not None else None,
            "signature_display": (
                "∞" if tokens is None else ("ε" if not tokens else " ".join(tokens))
            ),
        })

    groups: dict[tuple[str, ...] | None, list[str]] = {}
    for state in states:
        groups.setdefault(by_state[state], []).append(state)

    return {
        "method": "shortest-lexicographic-accepted-word",
        "records": records,
        "by_state": by_state,
        "groups": [
            {
                "signature_tokens": list(signature) if signature is not None else None,
                "signature_display": "∞" if signature is None else ("ε" if not signature else " ".join(signature)),
                "states": members,
            }
            for signature, members in groups.items()
        ],
        "distinct_signatures": len(groups),
        "unproductive_states": sum(1 for state in states if by_state[state] is None),
    }
