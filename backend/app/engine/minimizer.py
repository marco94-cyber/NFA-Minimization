from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any

from ..domain.models import NFA
from ..domain.validation import validate_nfa
from ..domain.completion import complete_nfa
from .associated_graph import AssociatedBipartiteGraph, NodeRef
from .quotient import build_quotient
from .signatures import compute_state_signatures
from .trace import TraceRecorder

BOTTOM = "BOTTOM"
GREY = "GREY"
BLACK = "BLACK"
WHITE = "WHITE"


def greatest_bisimulation_reference(nfa: NFA) -> set[tuple[str, str]]:
    """Independent greatest-fixed-point oracle, used for verification/tests."""
    states = [s.id for s in nfa.states]
    final = set(nfa.final_states)
    delta: dict[tuple[str, str], set[str]] = defaultdict(set)
    for t in nfa.transitions:
        delta[(t.source, t.symbol)].add(t.target)

    relation = {
        (p, q)
        for p in states for q in states
        if (p in final) == (q in final)
    }
    changed = True
    while changed:
        changed = False
        remove: set[tuple[str, str]] = set()
        for p, q in relation:
            for symbol in nfa.alphabet:
                p_targets = delta[(p, symbol)]
                q_targets = delta[(q, symbol)]
                if any(not any((p2, q2) in relation for q2 in q_targets) for p2 in p_targets):
                    remove.add((p, q))
                    break
                if any(not any((p2, q2) in relation for p2 in p_targets) for q2 in q_targets):
                    remove.add((p, q))
                    break
        if remove:
            relation.difference_update(remove)
            changed = True
    return relation


def verify_bisimulation_partition(nfa: NFA, white_pairs: set[tuple[str, str]],
                                  black_pairs: set[tuple[str, str]]) -> dict[str, Any]:
    states = [s.id for s in nfa.states]
    all_pairs = {(p, q) for p in states for q in states}
    partition_complete = white_pairs.isdisjoint(black_pairs) and white_pairs | black_pairs == all_pairs
    reflexive = all((q, q) in white_pairs for q in states)
    symmetric = all((q, p) in white_pairs for p, q in white_pairs)

    final = set(nfa.final_states)
    delta: dict[tuple[str, str], set[str]] = defaultdict(set)
    for t in nfa.transitions:
        delta[(t.source, t.symbol)].add(t.target)

    transition_condition = True
    counterexample = None
    for p, q in white_pairs:
        if (p in final) != (q in final):
            transition_condition = False
            counterexample = {"pair": [p, q], "reason": "finality mismatch"}
            break
        for symbol in nfa.alphabet:
            p_targets = delta[(p, symbol)]
            q_targets = delta[(q, symbol)]
            for p2 in p_targets:
                if not any((p2, q2) in white_pairs for q2 in q_targets):
                    transition_condition = False
                    counterexample = {"pair": [p, q], "symbol": symbol,
                                      "unmatched_transition": [p, symbol, p2],
                                      "reason": "left transition has no bisimilar response"}
                    break
            if not transition_condition:
                break
            for q2 in q_targets:
                if not any((p2, q2) in white_pairs for p2 in p_targets):
                    transition_condition = False
                    counterexample = {"pair": [p, q], "symbol": symbol,
                                      "unmatched_transition": [q, symbol, q2],
                                      "reason": "right transition has no bisimilar response"}
                    break
            if not transition_condition:
                break
        if not transition_condition:
            break

    return {
        "partition_complete": partition_complete,
        "reflexive": reflexive,
        "symmetric": symmetric,
        "white_relation_is_bisimulation": transition_condition,
        "counterexample": counterexample,
        "passed": partition_complete and reflexive and symmetric and transition_condition,
    }


class NFAMinimizer:
    """Implementation of Algorithms 3 and 4, Section 5.1, Bianchini et al. (2024)."""

    def __init__(self, nfa: NFA, include_trace: bool = True, max_trace_events: int = 100_000, use_signatures: bool = True):
        validation = validate_nfa(nfa)
        if not validation.valid:
            messages = [issue.message for issue in validation.issues if issue.severity == "error"]
            raise ValueError("Invalid NFA: " + " ".join(messages))

        self.original_nfa = nfa.model_copy(deep=True)
        completion = complete_nfa(nfa)
        self.working_nfa = completion.completed_nfa
        self.completion = completion
        self.graph = AssociatedBipartiteGraph(self.working_nfa)
        self.colors: dict[NodeRef, str] = {node: BOTTOM for node in self.graph.nodes}
        self.doubts: dict[NodeRef, int] = {}
        self.h_dependents: dict[NodeRef, set[NodeRef]] = defaultdict(set)
        self.h_dependencies: dict[NodeRef, set[NodeRef]] = defaultdict(set)
        self.h_vertices: set[NodeRef] = set()
        self.trace = TraceRecorder(enabled=include_trace, max_events=max_trace_events)
        self.stats = {
            "equiv_left_calls": 0,
            "equiv_right_calls": 0,
            "relax_processed_vertices": 0,
            "dependency_edges_added": 0,
            "main_loop_iterations": 0,
        }
        self.final_set = set(self.working_nfa.final_states)
        self.use_signatures = use_signatures
        self.signature_info = compute_state_signatures(self.working_nfa) if use_signatures else None
        self.signature_by_state = self.signature_info["by_state"] if self.signature_info else None
        self.signature_prefiltered_pairs = 0

    def _set_color(self, node: NodeRef, new_color: str, phase: str, reason: str) -> None:
        old = self.colors[node]
        if old == new_color:
            return
        self.colors[node] = new_color
        self.trace.record(
            phase, "color_change", node,
            color_before=old, color_after=new_color,
            doubts_before=self.doubts.get(node), doubts_after=self.doubts.get(node),
            reason=reason,
        )

    def _set_doubts(self, node: NodeRef, value: int, phase: str, reason: str) -> None:
        old = self.doubts.get(node)
        self.doubts[node] = value
        if old != value:
            self.trace.record(
                phase, "doubts_update", node,
                doubts_before=old, doubts_after=value, reason=reason,
            )

    def _add_h_edge(self, dependency: NodeRef, dependent: NodeRef, phase: str) -> None:
        if dependent in self.h_dependents[dependency]:
            return
        self.h_dependents[dependency].add(dependent)
        self.h_dependencies[dependent].add(dependency)
        self.h_vertices.add(dependency)
        self.h_vertices.add(dependent)
        self.stats["dependency_edges_added"] += 1
        self.trace.record(
            phase, "dependency_added", dependent,
            dependency_from=dependency, dependency_to=dependent,
            reason="The dependent vertex may change color if this grey child is later resolved as BLACK/WHITE.",
        )

    def _relax(self, start: NodeRef) -> None:
        """Propagate BLACK through H; iterative form avoids recursive RELAX stack growth."""
        stack = [start]
        while stack:
            vertex = stack.pop()
            self.stats["relax_processed_vertices"] += 1
            dependents = sorted(self.h_dependents.get(vertex, ()), key=lambda node: node.id, reverse=True)
            for dependent in dependents:
                # A WHITE vertex has already found a WHITE witness; a BLACK vertex is final.
                if self.colors[dependent] != GREY:
                    continue
                before = self.doubts.get(dependent, 0)
                after = before - 1
                self.doubts[dependent] = after
                self.trace.record(
                    "relax", "relax_dependency", dependent,
                    doubts_before=before, doubts_after=after,
                    dependency_from=vertex, dependency_to=dependent,
                    reason="A dependency became BLACK, so one outstanding doubt is discharged.",
                )
                if after == 0:
                    self._set_color(
                        dependent, BLACK, "relax",
                        "All required BLACK dependencies have been resolved."
                    )
                    self.trace.record(
                        "relax", "relax_propagation", dependent,
                        reason="BLACK status is propagated to this vertex's dependents.",
                    )
                    stack.append(dependent)

    def _process_child_result(self, parent: NodeRef, child: NodeRef, color: str) -> None:
        """Apply Algorithm 4's parent-side rule after one child returns."""
        if parent.kind == "P":
            if color == BLACK:
                self._set_color(
                    parent, BLACK, "equiv_left",
                    "A V0 pair has at least one BLACK successor; one counterexample is sufficient."
                )
                self._set_doubts(parent, 0, "equiv_left", "A BLACK successor settles this pair.")
            elif color == GREY:
                self._add_h_edge(child, parent, "equiv_left")
                # Algorithm 4, line 15: one BLACK successor is sufficient for V0.
                self._set_doubts(parent, 1, "equiv_left", "V0 needs one of its grey dependencies to become BLACK.")
        else:
            if color == WHITE:
                self._set_color(
                    parent, WHITE, "equiv_right",
                    "A V1 challenge has at least one WHITE response; one matching response is sufficient."
                )
                self._set_doubts(parent, 0, "equiv_right", "A WHITE response settles this challenge.")
            elif color == GREY:
                self._add_h_edge(child, parent, "equiv_right")
                self._set_doubts(
                    parent, self.doubts.get(parent, 0) + 1, "equiv_right",
                    "V1 needs every outstanding grey response candidate to become BLACK before it is BLACK."
                )

    def _equiv_iterative(self, root: NodeRef) -> str:
        """Combined EQUIV(u, side) from Algorithm 4, using explicit DFS frames.

        The paper explicitly notes that EQUIV LEFT and EQUIV RIGHT can be
        combined into one side-aware function. An explicit stack preserves
        depth-first return semantics while avoiding Python recursion limits.
        """
        stack: list[dict] = [{
            "node": root,
            "entered": False,
            "neighbors": (),
            "index": 0,
            "awaiting": None,
        }]

        while stack:
            frame = stack[-1]
            node: NodeRef = frame["node"]
            phase = "equiv_left" if node.kind == "P" else "equiv_right"

            if not frame["entered"]:
                if node.kind == "P":
                    self.stats["equiv_left_calls"] += 1
                else:
                    self.stats["equiv_right_calls"] += 1

                current = self.colors[node]
                if current != BOTTOM:
                    self.trace.record(
                        phase, "cached_color", node,
                        color_before=current, color_after=current,
                        reason=f"{phase.upper()} returns the already assigned color."
                    )
                    stack.pop()
                    continue

                self._set_color(node, GREY, phase,
                                "Start exploring a V0 pair." if node.kind == "P"
                                else "Start exploring a V1 challenge vertex.")
                self._set_doubts(node, 0, phase, "Initialize DOUBTS to zero.")
                frame["neighbors"] = self.graph.neighbors(node)
                frame["entered"] = True

            # Process the result of the child frame that just returned.
            if frame["awaiting"] is not None:
                child = frame["awaiting"]
                frame["awaiting"] = None
                self._process_child_result(node, child, self.colors[child])
                continue

            # Algorithm 4's loop guard differs on the two sides:
            # LEFT continues until BLACK; RIGHT continues until WHITE.
            stop = (node.kind == "P" and self.colors[node] == BLACK) or (
                node.kind != "P" and self.colors[node] == WHITE
            )
            if stop or frame["index"] >= len(frame["neighbors"]):
                if node.kind == "P":
                    if self.colors[node] == GREY and self.doubts.get(node, 0) == 0:
                        self._set_color(
                            node, WHITE, "equiv_left",
                            "Every successor was resolved WHITE; the V0 pair is bisimilar."
                        )
                else:
                    if self.colors[node] == GREY and self.doubts.get(node, 0) == 0:
                        self._set_color(
                            node, BLACK, "equiv_right",
                            "No WHITE response exists and no grey response remains; this challenge is BLACK."
                        )

                if self.colors[node] == BLACK:
                    self._relax(node)
                self.trace.record(
                    phase, "visit_end", node,
                    color_before=self.colors[node], color_after=self.colors[node],
                    doubts_before=self.doubts.get(node, 0),
                    doubts_after=self.doubts.get(node, 0),
                    reason=f"{phase.upper()} returns the final or currently pending color."
                )
                stack.pop()
                continue

            child = frame["neighbors"][frame["index"]]
            frame["index"] += 1
            child_color = self.colors[child]
            if child_color != BOTTOM:
                child_phase = "equiv_left" if child.kind == "P" else "equiv_right"
                if child.kind == "P":
                    self.stats["equiv_left_calls"] += 1
                else:
                    self.stats["equiv_right_calls"] += 1
                self.trace.record(
                    child_phase, "cached_color", child,
                    color_before=child_color, color_after=child_color,
                    reason=f"{child_phase.upper()} returns the already assigned color."
                )
                self._process_child_result(node, child, child_color)
            else:
                frame["awaiting"] = child
                stack.append({
                    "node": child,
                    "entered": False,
                    "neighbors": (),
                    "index": 0,
                    "awaiting": None,
                })

        return self.colors[root]

    def _equiv_left(self, node: NodeRef) -> str:
        if node.kind != "P":
            raise ValueError("EQUIV LEFT expects a V0 pair vertex.")
        return self._equiv_iterative(node)

    def _equiv_right(self, node: NodeRef) -> str:
        if node.kind == "P":
            raise ValueError("EQUIV RIGHT expects a V1 challenge vertex.")
        return self._equiv_iterative(node)

    def _initialize_pair_colors(self) -> None:
        if self.signature_info is not None:
            self.trace.record(
                "signature_prefilter", "signatures_computed",
                details={
                    "method": self.signature_info["method"],
                    "distinct_signatures": self.signature_info["distinct_signatures"],
                    "unproductive_states": self.signature_info["unproductive_states"],
                    "state_signatures": self.signature_info["records"],
                },
                reason=(
                    "Section 6 prefilter: each state is classified by its shortest "
                    "lexicographically least accepted word; empty-language states use ∞."
                ),
            )

        for node in self.graph.v0:
            p_final = node.p in self.final_set
            q_final = node.q in self.final_set
            if node.p == node.q:
                self._set_color(
                    node, WHITE, "initialization",
                    "Identity pair: every state is bisimilar to itself."
                )
            elif (
                self.signature_by_state is not None
                and self.signature_by_state[node.p] != self.signature_by_state[node.q]
            ):
                self.signature_prefiltered_pairs += 1
                self._set_color(
                    node, BLACK, "signature_prefilter",
                    "Different Section 6 signatures imply that these states cannot be bisimilar."
                )
            elif p_final != q_final:
                self._set_color(
                    node, BLACK, "initialization",
                    "Trivially distinguishable: exactly one state is final."
                )
            else:
                self.trace.record(
                    "initialization", "pair_initialized", node,
                    color_before=BOTTOM, color_after=BOTTOM,
                    reason="Nontrivial pair has matching signatures and starts unexplored."
                    if self.signature_info is not None
                    else "Nontrivial pair starts unexplored."
                )

    def run(self, verify: bool = True) -> dict:
        self.trace.record(
            "graph_construction", "associated_graph_built",
            details=self.graph.summary(),
            reason="Constructed V0, V1, A0 and A1 according to Definition 5."
        )
        self._initialize_pair_colors()

        for root in self.graph.v0:
            self.stats["main_loop_iterations"] += 1
            self.h_dependents = defaultdict(set)
            self.h_dependencies = defaultdict(set)
            self.h_vertices = set()
            self.trace.record(
                "main_loop", "iteration_start", root,
                reason="Start one Algorithm 3 main-loop iteration with a fresh dependency graph H."
            )
            self._equiv_left(root)
            cycle_pairs = sorted(
                (node for node in self.h_vertices if node.kind == "P"),
                key=lambda node: node.id
            )
            for pair in cycle_pairs:
                if self.colors[pair] != BLACK:
                    self._set_color(
                        pair, WHITE, "cycle_resolution",
                        "Algorithm 3 line 15: a V0 vertex in H that is not BLACK is resolved as WHITE."
                    )
            self.trace.record(
                "main_loop", "iteration_end", root,
                reason=f"Finished iteration; {len(cycle_pairs)} V0 pair(s) occurred in H."
            )

        self.stats["signature_prefiltered_pairs"] = self.signature_prefiltered_pairs
        pair_results = []
        white_pairs: set[tuple[str, str]] = set()
        black_pairs: set[tuple[str, str]] = set()
        unresolved = []
        for node in self.graph.v0:
            color = self.colors[node]
            pair_results.append({"p": node.p, "q": node.q, "color": color})
            if color == WHITE:
                white_pairs.add((node.p, node.q))
            elif color == BLACK:
                black_pairs.add((node.p, node.q))
            else:
                unresolved.append({"p": node.p, "q": node.q, "color": color})
        if unresolved:
            raise ValueError(f"Algorithm terminated with unresolved V0 pairs: {unresolved[:5]}")

        minimized, classes, state_mapping = build_quotient(
            self.working_nfa, white_pairs, black_pairs
        )
        structural_verification = verify_bisimulation_partition(
            self.working_nfa, white_pairs, black_pairs
        )
        reference_verification = None
        if verify:
            reference_relation = greatest_bisimulation_reference(self.working_nfa)
            reference_verification = {
                "matches_independent_greatest_fixed_point": reference_relation == white_pairs,
                "reference_white_pair_count": len(reference_relation),
                "engine_white_pair_count": len(white_pairs),
            }
        verification_passed = structural_verification["passed"] and (
            reference_verification is None or reference_verification["matches_independent_greatest_fixed_point"]
        )
        if not verification_passed:
            raise ValueError(
                "Minimization verification failed. The result is withheld. "
                f"Structural={structural_verification}; reference={reference_verification}"
            )

        self.trace.record(
            "quotient", "quotient_constructed",
            details={"class_count": len(classes), "state_mapping": state_mapping},
            reason="Constructed the quotient NFA from the WHITE bisimulation classes."
        )
        self.trace.record(
            "verification", "verification_passed",
            details={"structural": structural_verification, "reference": reference_verification},
            reason="The WHITE relation is a bisimulation and agrees with the independent greatest-fixed-point verifier."
        )

        return {
            "original_nfa": self.original_nfa.model_dump(),
            "working_nfa": self.working_nfa.model_dump(),
            "completion": self.completion.model_dump(),
            "minimized_nfa": minimized.model_dump(),
            "equivalence_classes": classes,
            "state_mapping": state_mapping,
            "pair_results": pair_results,
            "signature_analysis": ({
                "enabled": True,
                "method": self.signature_info["method"],
                "records": self.signature_info["records"],
                "groups": self.signature_info["groups"],
                "distinct_signatures": self.signature_info["distinct_signatures"],
                "unproductive_states": self.signature_info["unproductive_states"],
                "prefiltered_ordered_pairs": self.signature_prefiltered_pairs,
            } if self.signature_info is not None else {
                "enabled": False, "method": None, "records": [], "groups": [],
                "distinct_signatures": None, "unproductive_states": None,
                "prefiltered_ordered_pairs": 0,
            }),
            "pair_classifications": {
                "white_pairs": [{"p": p, "q": q} for p, q in sorted(white_pairs)],
                "black_pairs": [{"p": p, "q": q} for p, q in sorted(black_pairs)],
            },
            "associated_graph": self.graph.summary(),
            "statistics": {
                **self.stats,
                "input_state_count": len(self.original_nfa.states),
                "working_state_count": len(self.working_nfa.states),
                "minimized_state_count": len(minimized.states),
                "input_transition_count": len(self.original_nfa.transitions),
                "working_transition_count": len(self.working_nfa.transitions),
                "minimized_transition_count": len(minimized.transitions),
                "state_reduction": len(self.working_nfa.states) - len(minimized.states),
                "trace": self.trace.summary(),
            },
            "verification": {
                "passed": verification_passed,
                "structural": structural_verification,
                "independent_reference": reference_verification,
                "scope": "Bisimulation-minimum NFA; not a claim of globally minimum NFA by language equivalence.",
            },
            "trace": self.trace.events,
            "trace_summary": self.trace.summary(),
        }


def minimize_nfa(nfa: NFA, include_trace: bool = True, max_trace_events: int = 100_000,
                 verify: bool = True, use_signatures: bool = True) -> dict:
    return NFAMinimizer(
        nfa, include_trace=include_trace, max_trace_events=max_trace_events,
        use_signatures=use_signatures,
    ).run(verify=verify)
