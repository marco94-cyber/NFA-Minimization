from collections import defaultdict, deque
from .models import NFA, ValidationIssue, ValidationResult


def validate_nfa(nfa: NFA) -> ValidationResult:
    issues: list[ValidationIssue] = []
    state_ids = [s.id for s in nfa.states]
    state_set = set(state_ids)
    alphabet_set = set(nfa.alphabet)

    if len(state_ids) != len(state_set):
        issues.append(ValidationIssue(
            code="DUPLICATE_STATE_ID", severity="error",
            message="State IDs must be unique."
        ))
    if len(nfa.alphabet) != len(alphabet_set):
        issues.append(ValidationIssue(
            code="DUPLICATE_ALPHABET_SYMBOL", severity="error",
            message="Alphabet symbols must be unique."
        ))
    if any(not symbol for symbol in nfa.alphabet):
        issues.append(ValidationIssue(
            code="EMPTY_ALPHABET_SYMBOL", severity="error",
            message="Alphabet symbols cannot be empty."
        ))

    for q in nfa.initial_states:
        if q not in state_set:
            issues.append(ValidationIssue(
                code="UNKNOWN_INITIAL_STATE", severity="error",
                message=f"Initial state '{q}' does not exist.", related_ids=[q]
            ))
    for q in nfa.final_states:
        if q not in state_set:
            issues.append(ValidationIssue(
                code="UNKNOWN_FINAL_STATE", severity="error",
                message=f"Final state '{q}' does not exist.", related_ids=[q]
            ))

    seen_edges = set()
    outgoing = defaultdict(set)
    reverse = defaultdict(set)
    topology_outgoing = defaultdict(set)
    invalid_symbol_transitions = 0
    incoming_count = defaultdict(int)
    outgoing_count = defaultdict(int)

    for t in nfa.transitions:
        if t.source not in state_set:
            issues.append(ValidationIssue(
                code="UNKNOWN_TRANSITION_SOURCE", severity="error",
                message=f"Transition source '{t.source}' does not exist.",
                related_ids=[t.id, t.source]
            ))
            continue
        if t.target not in state_set:
            issues.append(ValidationIssue(
                code="UNKNOWN_TRANSITION_TARGET", severity="error",
                message=f"Transition target '{t.target}' does not exist.",
                related_ids=[t.id, t.target]
            ))
            continue
        # Keep graph connectivity independent of labels so a stale symbol does
        # not create misleading unreachable/unused-state warnings.
        topology_outgoing[t.source].add(t.target)
        reverse[t.target].add(t.source)
        incoming_count[t.target] += 1
        outgoing_count[t.source] += 1
        if t.symbol not in alphabet_set:
            invalid_symbol_transitions += 1
            issues.append(ValidationIssue(
                code="SYMBOL_OUTSIDE_ALPHABET", severity="error",
                message=f"Transition symbol '{t.symbol}' is not in the alphabet.",
                related_ids=[t.id, t.symbol]
            ))
            continue
        key = (t.source, t.symbol, t.target)
        if key in seen_edges:
            issues.append(ValidationIssue(
                code="DUPLICATE_TRANSITION", severity="warning",
                message=f"Duplicate transition: {t.source} --{t.symbol}--> {t.target}.",
                related_ids=[t.id]
            ))
        seen_edges.add(key)
        outgoing[(t.source, t.symbol)].add(t.target)

    if not nfa.initial_states:
        issues.append(ValidationIssue(
            code="NO_INITIAL_STATE", severity="warning",
            message="No initial states are selected; every input will be rejected."
        ))
    if not nfa.final_states:
        issues.append(ValidationIssue(
            code="NO_FINAL_STATE", severity="warning",
            message="No final states are selected; every input will be rejected."
        ))

    missing = []
    for q in state_ids:
        for symbol in nfa.alphabet:
            if not outgoing[(q, symbol)]:
                missing.append({"state": q, "symbol": symbol})
    if missing and invalid_symbol_transitions == 0:
        issues.append(ValidationIssue(
            code="INCOMPLETE_TRANSITIONS", severity="warning",
            message=f"{len(missing)} state-symbol transition(s) are missing. Simulation treats them as no available move; minimization will require an explicit completion step."
        ))

    # Reachability from all initial states.
    reachable = set(q for q in nfa.initial_states if q in state_set)
    queue = deque(reachable)
    while queue:
        q = queue.popleft()
        for target in topology_outgoing[q]:
            if target not in reachable:
                reachable.add(target)
                queue.append(target)
    for q in sorted(state_set - reachable):
        issues.append(ValidationIssue(
            code="UNREACHABLE_STATE", severity="warning",
            message=f"State '{q}' is unreachable from every initial state.",
            related_ids=[q]
        ))

    for q in sorted(state_set):
        if incoming_count[q] == 0 and outgoing_count[q] == 0:
            issues.append(ValidationIssue(
                code="UNUSED_STATE", severity="warning",
                message=f"State '{q}' has no incoming or outgoing transitions.",
                related_ids=[q]
            ))

    # States from which no final state can be reached.
    can_reach_final = set(q for q in nfa.final_states if q in state_set)
    queue = deque(can_reach_final)
    while queue:
        q = queue.popleft()
        for pred in reverse[q]:
            if pred not in can_reach_final:
                can_reach_final.add(pred)
                queue.append(pred)
    for q in sorted(state_set - can_reach_final):
        issues.append(ValidationIssue(
            code="CANNOT_REACH_FINAL", severity="info",
            message=f"No path from '{q}' reaches any final state.",
            related_ids=[q]
        ))

    return ValidationResult(
        valid=not any(i.severity == "error" for i in issues),
        issues=issues,
        missing_transitions=missing
    )
