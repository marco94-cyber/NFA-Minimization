from copy import deepcopy
from .models import NFA, State, Transition, CompletionResult
from .validation import validate_nfa


def complete_nfa(nfa: NFA) -> CompletionResult:
    """
    Return a completed working copy. The user's original NFA is never mutated.
    Missing state-symbol moves are redirected to a fresh non-final sink state.
    """
    result = nfa.model_copy(deep=True)
    validation = validate_nfa(result)
    if not validation.valid:
        raise ValueError("Cannot complete an invalid NFA. Fix validation errors first.")

    missing = validation.missing_transitions
    if not missing:
        return CompletionResult(
            original_nfa=nfa,
            completed_nfa=result,
            added_sink_state=None,
            added_transitions=[],
            changed=False
        )

    existing_ids = {s.id for s in result.states}
    sink_id = "__sink__"
    suffix = 1
    while sink_id in existing_ids:
        sink_id = f"__sink_{suffix}__"
        suffix += 1

    result.states.append(State(id=sink_id, label="Sink (completion)"))
    added = []
    next_id = 1
    for item in missing:
        transition = Transition(
            id=f"completion_{next_id}",
            source=item["state"],
            symbol=item["symbol"],
            target=sink_id
        )
        result.transitions.append(transition)
        added.append({
            "id": transition.id,
            "source": transition.source,
            "symbol": transition.symbol,
            "target": transition.target
        })
        next_id += 1

    for index, symbol in enumerate(result.alphabet, start=1):
        transition = Transition(
            id=f"completion_sink_{index}",
            source=sink_id,
            symbol=symbol,
            target=sink_id
        )
        result.transitions.append(transition)
        added.append({
            "id": transition.id,
            "source": sink_id,
            "symbol": symbol,
            "target": sink_id
        })

    return CompletionResult(
        original_nfa=nfa,
        completed_nfa=result,
        added_sink_state=sink_id,
        added_transitions=added,
        changed=True
    )
