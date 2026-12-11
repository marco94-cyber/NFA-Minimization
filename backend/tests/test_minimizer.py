import itertools
import random
import unittest

from app.domain.models import NFA, State, Transition
from app.domain.simulator import simulate
from app.domain.validation import validate_nfa
from app.engine.associated_graph import AssociatedBipartiteGraph
from app.engine.minimizer import minimize_nfa, greatest_bisimulation_reference
from app.services.demos import DEMOS


class MinimizerTests(unittest.TestCase):
    def test_research_demo_merges_equivalent_states(self):
        nfa = DEMOS["merge-demo"]["nfa"]
        result = minimize_nfa(nfa, include_trace=True, verify=True)
        self.assertTrue(result["verification"]["passed"])
        self.assertEqual(result["statistics"]["working_state_count"], 5)
        self.assertEqual(result["statistics"]["minimized_state_count"], 4)
        self.assertEqual(result["state_mapping"]["p"], result["state_mapping"]["q"])
        self.assertTrue(result["verification"]["structural"]["white_relation_is_bisimulation"])

    def test_dependency_graph_and_relax_are_exercised(self):
        nfa = NFA(
            id="dependency-cycle", name="Dependency cycle", alphabet=["a", "b"],
            states=[State(id="q0", label="q0"), State(id="q1", label="q1")],
            initial_states=["q0"], final_states=["q0", "q1"],
            transitions=[
                Transition(id="t1", source="q0", symbol="a", target="q1"),
                Transition(id="t2", source="q0", symbol="a", target="q0"),
                Transition(id="t3", source="q0", symbol="b", target="q0"),
                Transition(id="t4", source="q1", symbol="a", target="q1"),
                Transition(id="t5", source="q1", symbol="b", target="q0"),
                Transition(id="t6", source="q1", symbol="b", target="q1"),
            ],
        )
        result = minimize_nfa(nfa, include_trace=True, verify=True)
        actions = result["trace_summary"]["action_counts"]
        self.assertGreater(actions.get("dependency_added", 0), 0)
        self.assertGreater(actions.get("doubts_update", 0), 0)
        self.assertTrue(result["verification"]["passed"])

    def test_demo_results_match_independent_oracle(self):
        for demo_id, demo in DEMOS.items():
            with self.subTest(demo=demo_id):
                result = minimize_nfa(demo["nfa"], include_trace=False, verify=True)
                self.assertTrue(result["verification"]["independent_reference"][
                    "matches_independent_greatest_fixed_point"])

    def test_quotient_preserves_language_for_short_words(self):
        for demo_id, demo in DEMOS.items():
            with self.subTest(demo=demo_id):
                original = demo["nfa"]
                minimized = minimize_nfa(original, include_trace=False)["minimized_nfa"]
                from app.domain.models import NFA as NFAType
                quotient = NFAType.model_validate(minimized)
                for length in range(5):
                    for word in itertools.product(original.alphabet, repeat=length):
                        self.assertEqual(
                            simulate(original, list(word)).accepted,
                            simulate(quotient, list(word)).accepted,
                            msg=f"{demo_id}: {word}",
                        )

    def test_partial_nfa_is_completed_on_copy(self):
        original = DEMOS["basic-ending-a"]["nfa"].model_copy(deep=True)
        original.transitions = original.transitions[:-1]
        original_transition_count = len(original.transitions)
        result = minimize_nfa(original, include_trace=False, verify=True)
        self.assertTrue(result["completion"]["changed"])
        self.assertIsNotNone(result["completion"]["added_sink_state"])
        self.assertEqual(len(original.transitions), original_transition_count)
        self.assertGreater(len(result["working_nfa"]["transitions"]), original_transition_count)

    def test_multiple_initial_states_and_no_final_states(self):
        nfa = NFA(
            id="multi", name="Multi initial",
            alphabet=["a"],
            states=[State(id=q, label=q) for q in ["q0", "q1", "q2"]],
            initial_states=["q0", "q1"], final_states=[],
            transitions=[
                Transition(id="t1", source="q0", symbol="a", target="q2"),
                Transition(id="t2", source="q1", symbol="a", target="q2"),
                Transition(id="t3", source="q2", symbol="a", target="q2"),
            ],
        )
        result = minimize_nfa(nfa, include_trace=False, verify=True)
        self.assertEqual(result["state_mapping"]["q0"], result["state_mapping"]["q1"])
        self.assertEqual(len(result["minimized_nfa"]["initial_states"]), 1)
        self.assertEqual(result["minimized_nfa"]["final_states"], [])

    def test_associated_graph_sizes_match_definition(self):
        nfa = DEMOS["merge-demo"]["nfa"]
        graph = AssociatedBipartiteGraph(nfa)
        n = len(nfa.states)
        self.assertEqual(len(graph.v0), n * n)
        self.assertEqual(len(graph.v1), 2 * n * n * len(nfa.alphabet))
        self.assertEqual(graph.a0_edges, graph.a1_edges)

    def test_trace_setting_does_not_change_minimization_result(self):
        nfa = DEMOS["merge-demo"]["nfa"]
        with_trace = minimize_nfa(nfa, include_trace=True, verify=True)
        without_trace = minimize_nfa(nfa, include_trace=False, verify=True)
        self.assertEqual(with_trace["minimized_nfa"], without_trace["minimized_nfa"])
        self.assertEqual(with_trace["state_mapping"], without_trace["state_mapping"])
        self.assertGreater(with_trace["trace_summary"]["total_events"], 0)
        self.assertEqual(without_trace["trace"], [])

    def test_seeded_random_quotients_preserve_short_word_acceptance(self):
        rng = random.Random(22026)
        for trial in range(35):
            count = rng.randint(2, 4)
            states = [f"r{i}" for i in range(count)]
            alphabet = ["a", "b"]
            transitions = []
            tid = 0
            for state in states:
                for symbol in alphabet:
                    for target in rng.sample(states, rng.randint(0, min(count, 2))):
                        tid += 1
                        transitions.append(Transition(
                            id=f"rt{tid}", source=state, symbol=symbol, target=target
                        ))
            nfa = NFA(
                id=f"random_partial_{trial}", name=f"Random partial {trial}",
                alphabet=alphabet,
                states=[State(id=q, label=q) for q in states],
                initial_states=rng.sample(states, rng.randint(1, count)),
                final_states=rng.sample(states, rng.randint(0, count)),
                transitions=transitions,
            )
            result = minimize_nfa(nfa, include_trace=False, verify=True)
            quotient = NFA.model_validate(result["minimized_nfa"])
            for length in range(4):
                for word in itertools.product(alphabet, repeat=length):
                    self.assertEqual(
                        simulate(nfa, list(word)).accepted,
                        simulate(quotient, list(word)).accepted,
                        msg=f"trial={trial}, word={word}",
                    )

    def test_seeded_random_complete_nfas_match_fixed_point_oracle(self):
        rng = random.Random(20261211)
        for trial in range(120):
            n = rng.randint(1, 6)
            states = [f"q{i}" for i in range(n)]
            alphabet = ["a", "b"]
            transitions = []
            tid = 0
            for state in states:
                for symbol in alphabet:
                    targets = rng.sample(states, rng.randint(1, min(n, 3)))
                    for target in targets:
                        tid += 1
                        transitions.append(Transition(
                            id=f"t{tid}", source=state, symbol=symbol, target=target
                        ))
            nfa = NFA(
                id=f"random_{trial}", name=f"Random {trial}", alphabet=alphabet,
                states=[State(id=q, label=q) for q in states],
                initial_states=rng.sample(states, rng.randint(1, n)),
                final_states=rng.sample(states, rng.randint(0, n)),
                transitions=transitions,
            )
            result = minimize_nfa(nfa, include_trace=False, verify=True)
            self.assertTrue(result["verification"]["passed"], msg=f"trial={trial}")


    def test_section_six_signatures_are_computed_for_all_states(self):
        from app.engine.signatures import compute_state_signatures
        nfa = DEMOS["empty-language-trap"]["nfa"]
        info = compute_state_signatures(nfa)
        self.assertEqual(info["unproductive_states"], 3)
        self.assertEqual({record["signature_display"] for record in info["records"]}, {"∞"})
        minimized = minimize_nfa(nfa, include_trace=False, verify=True)
        self.assertEqual(len(minimized["minimized_nfa"]["states"]), 1)

    def test_signature_prefilter_matches_unfiltered_minimization(self):
        rng = random.Random(20261212)
        for trial in range(80):
            count = rng.randint(1, 5)
            states = [f"s{i}" for i in range(count)]
            alphabet = ["a", "b"]
            transitions = []
            tid = 0
            for state in states:
                for symbol in alphabet:
                    for target in rng.sample(states, rng.randint(0, min(count, 2))):
                        tid += 1
                        transitions.append(Transition(
                            id=f"sig{trial}_{tid}", source=state, symbol=symbol, target=target
                        ))
            nfa = NFA(
                id=f"signature_random_{trial}", name=f"Signature random {trial}",
                alphabet=alphabet,
                states=[State(id=q, label=q) for q in states],
                initial_states=[states[0]],
                final_states=rng.sample(states, rng.randint(0, count)),
                transitions=transitions,
            )
            optimized = minimize_nfa(nfa, include_trace=False, verify=True, use_signatures=True)
            baseline = minimize_nfa(nfa, include_trace=False, verify=True, use_signatures=False)
            self.assertEqual(
                optimized["pair_classifications"]["white_pairs"],
                baseline["pair_classifications"]["white_pairs"],
                msg=f"signature prefilter changed bisimulation at trial {trial}",
            )
            self.assertTrue(optimized["verification"]["passed"])

    def test_doubts_demo_exercises_real_relax_propagation(self):
        result = minimize_nfa(DEMOS["doubts-relax-cycle"]["nfa"], include_trace=True, verify=True)
        actions = result["trace_summary"]["action_counts"]
        self.assertGreater(actions.get("dependency_added", 0), 0)
        self.assertGreater(actions.get("doubts_update", 0), 0)
        self.assertGreater(actions.get("relax_dependency", 0), 0)
        self.assertGreater(actions.get("relax_propagation", 0), 0)
        doubts = [event for event in result["trace"] if event["action"] == "doubts_update"]
        self.assertTrue(any(event["doubts_after"] and event["doubts_after"] > 0 for event in doubts))
        self.assertTrue(any(event["doubts_before"] == 1 and event["doubts_after"] == 0 for event in doubts))
        self.assertTrue(result["verification"]["passed"])

    def test_phase1_q0_to_q4_demo_matches_exact_transition_table_and_minimizes(self):
        demo = DEMOS["q0-q4-contains-01"]
        nfa = demo["nfa"]
        self.assertEqual([state.id for state in nfa.states], ["q0", "q1", "q2", "q3", "q4"])
        self.assertEqual(nfa.alphabet, ["a", "b"])
        self.assertEqual(nfa.initial_states, ["q0"])
        self.assertEqual(nfa.final_states, ["q4"])
        expected = {
            ("q0", "a", "q2"), ("q0", "a", "q3"), ("q0", "b", "q4"),
            ("q1", "a", "q2"), ("q1", "a", "q3"), ("q1", "b", "q4"),
            ("q2", "a", "q2"), ("q2", "b", "q4"),
            ("q3", "a", "q4"), ("q3", "b", "q3"),
            ("q4", "a", "q4"), ("q4", "b", "q4"),
        }
        actual = {(t.source, t.symbol, t.target) for t in nfa.transitions}
        self.assertEqual(actual, expected)
        self.assertEqual(len(nfa.transitions), 12)
        self.assertTrue(validate_nfa(nfa).valid)
        from app.engine.signatures import compute_state_signatures
        signature_map = {
            record["state"]: record["signature_display"]
            for record in compute_state_signatures(nfa)["records"]
        }
        self.assertEqual(
            signature_map,
            {"q0": "b", "q1": "b", "q2": "b", "q3": "a", "q4": "ε"},
        )
        result = minimize_nfa(nfa, include_trace=False, verify=True)
        self.assertFalse(result["completion"]["changed"])
        self.assertEqual(result["statistics"]["working_state_count"], 5)
        self.assertEqual(result["statistics"]["working_transition_count"], 12)
        self.assertEqual(result["statistics"]["minimized_state_count"], 4)
        self.assertEqual(result["state_mapping"]["q0"], result["state_mapping"]["q1"])
        self.assertEqual(
            {tuple(group["states"]) for group in result["equivalence_classes"]},
            {("q0", "q1"), ("q2",), ("q3",), ("q4",)},
        )
        self.assertTrue(result["verification"]["passed"])



    def test_signature_is_shortest_then_lexicographically_least(self):
        from app.engine.signatures import compute_state_signatures
        nfa = NFA(
            id="signature-lex", name="Signature lexicographic",
            alphabet=["a", "b"],
            states=[State(id=q, label=q) for q in ["s", "f1", "f2", "dead"]],
            initial_states=["s"], final_states=["f1", "f2"],
            transitions=[
                Transition(id="t1", source="s", symbol="b", target="f2"),
                Transition(id="t2", source="s", symbol="a", target="f1"),
                Transition(id="t3", source="dead", symbol="a", target="dead"),
            ],
        )
        records = {item["state"]: item for item in compute_state_signatures(nfa)["records"]}
        self.assertEqual(records["s"]["signature_tokens"], ["a"])
        self.assertEqual(records["f1"]["signature_tokens"], [])
        self.assertEqual(records["f2"]["signature_tokens"], [])
        self.assertIsNone(records["dead"]["signature_tokens"])

    def test_exhaustive_two_state_signature_prefilter_matches_baseline(self):
        from itertools import combinations, product
        checked = 0
        for n in (1, 2):
            states = [f"q{i}" for i in range(n)]
            target_choices = [list(group) for size in range(n + 1) for group in combinations(states, size)]
            for transition_sets in product(target_choices, repeat=n * 2):
                transitions = []
                index = 0
                for state in states:
                    for symbol in ("a", "b"):
                        for target in transition_sets[index]:
                            transitions.append(Transition(
                                id=f"ex{checked}_{len(transitions)}",
                                source=state, symbol=symbol, target=target
                            ))
                        index += 1
                for final_mask in range(1 << n):
                    finals = [states[i] for i in range(n) if final_mask & (1 << i)]
                    nfa = NFA(
                        id=f"exhaustive_signature_{checked}",
                        name="Exhaustive signature check",
                        alphabet=["a", "b"],
                        states=[State(id=q, label=q) for q in states],
                        initial_states=[states[0]],
                        final_states=finals,
                        transitions=transitions,
                    )
                    with_signatures = minimize_nfa(
                        nfa, include_trace=False, verify=True, use_signatures=True
                    )
                    without_signatures = minimize_nfa(
                        nfa, include_trace=False, verify=True, use_signatures=False
                    )
                    self.assertEqual(
                        with_signatures["pair_classifications"]["white_pairs"],
                        without_signatures["pair_classifications"]["white_pairs"],
                    )
                    checked += 1
        self.assertEqual(checked, 1032)


if __name__ == "__main__":
    unittest.main()
