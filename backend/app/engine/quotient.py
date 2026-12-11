from __future__ import annotations

from collections import defaultdict
from ..domain.models import NFA, State, Transition
from .associated_graph import NodeRef


class UnionFind:
    def __init__(self, items: list[str]):
        self.parent = {item: item for item in items}
        self.rank = {item: 0 for item in items}

    def find(self, item: str) -> str:
        parent = self.parent[item]
        if parent != item:
            self.parent[item] = self.find(parent)
        return self.parent[item]

    def union(self, left: str, right: str) -> None:
        a, b = self.find(left), self.find(right)
        if a == b:
            return
        if self.rank[a] < self.rank[b]:
            a, b = b, a
        self.parent[b] = a
        if self.rank[a] == self.rank[b]:
            self.rank[a] += 1


def build_quotient(
    nfa: NFA,
    white_pairs: set[tuple[str, str]],
    black_pairs: set[tuple[str, str]],
) -> tuple[NFA, list[dict], dict[str, str]]:
    states = [s.id for s in nfa.states]
    uf = UnionFind(states)
    for p, q in white_pairs:
        uf.union(p, q)

    grouped: dict[str, list[str]] = {}
    for state in states:
        grouped.setdefault(uf.find(state), []).append(state)
    classes = list(grouped.values())
    mapping: dict[str, str] = {}
    class_records = []
    class_id_by_members: dict[tuple[str, ...], str] = {}
    for index, members in enumerate(classes):
        class_id = f"M{index}"
        class_id_by_members[tuple(members)] = class_id
        for member in members:
            mapping[member] = class_id
        class_records.append({"id": class_id, "states": members, "label": "{" + ", ".join(members) + "}"})

    final_set = set(nfa.final_states)
    for record in class_records:
        statuses = {state in final_set for state in record["states"]}
        if len(statuses) != 1:
            raise ValueError(f"Bisimulation class {record['states']} mixes final and non-final states.")
        record["is_final"] = statuses.pop()

    delta: dict[tuple[str, str], set[str]] = defaultdict(set)
    for transition in nfa.transitions:
        delta[(transition.source, transition.symbol)].add(transition.target)

    minimized_states: list[State] = []
    for record in class_records:
        members = record["states"]
        member_objects = [next(s for s in nfa.states if s.id == q) for q in members]
        positioned = [s for s in member_objects if s.x is not None and s.y is not None]
        x = sum(s.x for s in positioned) / len(positioned) if positioned else None
        y = sum(s.y for s in positioned) / len(positioned) if positioned else None
        minimized_states.append(State(id=record["id"], label=record["label"], x=x, y=y))

    minimized_transitions: list[Transition] = []
    transition_id = 1
    for record in class_records:
        members = record["states"]
        source_class = record["id"]
        for symbol in nfa.alphabet:
            member_target_classes = []
            for member in members:
                targets = {mapping[target] for target in delta[(member, symbol)]}
                member_target_classes.append(targets)
            if any(targets != member_target_classes[0] for targets in member_target_classes[1:]):
                raise ValueError(
                    f"Quotient is not well-defined: members {members} disagree on symbol '{symbol}'."
                )
            for target_class in sorted(member_target_classes[0], key=lambda c: int(c[1:])):
                minimized_transitions.append(Transition(
                    id=f"mt{transition_id}", source=source_class,
                    symbol=symbol, target=target_class
                ))
                transition_id += 1

    initial_classes = list(dict.fromkeys(mapping[q] for q in nfa.initial_states))
    final_classes = [record["id"] for record in class_records if record["is_final"]]
    minimized = NFA(
        id=f"minimized_{nfa.id}",
        name=f"{nfa.name} (minimized)",
        alphabet=list(nfa.alphabet),
        states=minimized_states,
        initial_states=initial_classes,
        final_states=final_classes,
        transitions=minimized_transitions,
    )
    return minimized, class_records, mapping
