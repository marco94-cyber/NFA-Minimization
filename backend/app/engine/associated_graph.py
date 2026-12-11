from __future__ import annotations

from dataclasses import dataclass
from itertools import product
import json
from typing import Iterable

from ..domain.models import NFA


@dataclass(frozen=True, slots=True)
class NodeRef:
    """A vertex in the paper's bipartite associated graph.

    P: V0 pair (p, q)
    L: V1 challenge (p', q, x), where the left state chose p'
    R: V1 challenge (p, q', x), where the right state chose q'
    """
    kind: str
    p: str
    q: str
    symbol: str = ""

    @property
    def id(self) -> str:
        return json.dumps([self.kind, self.p, self.q, self.symbol], ensure_ascii=False, separators=(",", ":"))

    def as_dict(self) -> dict:
        if self.kind == "P":
            return {"id": self.id, "kind": "V0_PAIR", "p": self.p, "q": self.q}
        if self.kind == "L":
            return {"id": self.id, "kind": "V1_LEFT_CHALLENGE", "chosen_left_target": self.p,
                    "opponent_state": self.q, "symbol": self.symbol}
        return {"id": self.id, "kind": "V1_RIGHT_CHALLENGE", "opponent_state": self.p,
                "chosen_right_target": self.q, "symbol": self.symbol}


class AssociatedBipartiteGraph:
    """Explicit construction of V0, V1, A0 and A1 from Definition 5."""

    def __init__(self, nfa: NFA):
        self.states = [s.id for s in nfa.states]
        self.alphabet = list(nfa.alphabet)
        self.delta: dict[tuple[str, str], tuple[str, ...]] = {}
        raw: dict[tuple[str, str], set[str]] = {}
        for transition in nfa.transitions:
            raw.setdefault((transition.source, transition.symbol), set()).add(transition.target)
        for state in self.states:
            for symbol in self.alphabet:
                self.delta[(state, symbol)] = tuple(
                    q for q in self.states if q in raw.get((state, symbol), set())
                )

        self.v0: list[NodeRef] = [NodeRef("P", p, q) for p, q in product(self.states, repeat=2)]
        self.v1_left: list[NodeRef] = [
            NodeRef("L", p_prime, q, symbol)
            for p_prime, q, symbol in product(self.states, self.states, self.alphabet)
        ]
        self.v1_right: list[NodeRef] = [
            NodeRef("R", p, q_prime, symbol)
            for p, q_prime, symbol in product(self.states, self.states, self.alphabet)
        ]
        self.v1: list[NodeRef] = self.v1_left + self.v1_right
        self.nodes: list[NodeRef] = self.v0 + self.v1
        self.node_set = set(self.nodes)
        self.adjacency: dict[NodeRef, list[NodeRef]] = {node: [] for node in self.nodes}
        self.a0_edges = 0
        self.a1_edges = 0

        # A0: a pair chooses one transition from either side.
        for pair in self.v0:
            p, q = pair.p, pair.q
            for symbol in self.alphabet:
                for p_prime in self.delta[(p, symbol)]:
                    challenge = NodeRef("L", p_prime, q, symbol)
                    self.adjacency[pair].append(challenge)
                    self.a0_edges += 1
                for q_prime in self.delta[(q, symbol)]:
                    challenge = NodeRef("R", p, q_prime, symbol)
                    self.adjacency[pair].append(challenge)
                    self.a0_edges += 1

        # A1: the other automaton responds with a matching transition.
        for challenge in self.v1_left:
            for q_prime in self.delta[(challenge.q, challenge.symbol)]:
                pair = NodeRef("P", challenge.p, q_prime)
                self.adjacency[challenge].append(pair)
                self.a1_edges += 1
        for challenge in self.v1_right:
            for p_prime in self.delta[(challenge.p, challenge.symbol)]:
                pair = NodeRef("P", p_prime, challenge.q)
                self.adjacency[challenge].append(pair)
                self.a1_edges += 1

    def neighbors(self, node: NodeRef) -> tuple[NodeRef, ...]:
        return tuple(self.adjacency[node])

    def summary(self) -> dict:
        return {
            "v0_nodes": len(self.v0),
            "v1_nodes": len(self.v1),
            "a0_edges": self.a0_edges,
            "a1_edges": self.a1_edges,
            "total_vertices": len(self.nodes),
            "total_edges": self.a0_edges + self.a1_edges,
        }
