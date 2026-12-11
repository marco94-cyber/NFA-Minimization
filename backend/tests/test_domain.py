import unittest
from app.services.demos import DEMOS
from app.domain.validation import validate_nfa
from app.domain.simulator import simulate
from app.domain.completion import complete_nfa

class DomainTests(unittest.TestCase):
    def test_all_demo_structures_validate(self):
        for demo in DEMOS.values():
            with self.subTest(demo=demo["title"]):
                result = validate_nfa(demo["nfa"])
                self.assertTrue(result.valid)

    def test_demo_expected_words(self):
        for demo in DEMOS.values():
            for case in demo["tests"]:
                with self.subTest(demo=demo["title"], tokens=case["tokens"]):
                    result = simulate(demo["nfa"], case["tokens"])
                    self.assertEqual(result.accepted, case["accepted"])

    def test_branching_active_states(self):
        nfa = DEMOS["branching-nfa"]["nfa"]
        result = simulate(nfa, ["a"])
        self.assertEqual(set(result.final_active_states), {"q1", "q2"})
        self.assertFalse(result.accepted)

    def test_empty_string(self):
        nfa = DEMOS["basic-ending-a"]["nfa"]
        result = simulate(nfa, [])
        self.assertFalse(result.accepted)

    def test_invalid_transition_symbols_do_not_cascade_graph_warnings(self):
        from app.domain.models import NFA, State, Transition
        nfa = NFA(
            id="alphabet-mismatch",
            name="Alphabet mismatch",
            alphabet=["0", "1"],
            states=[State(id="q0", label="q0"), State(id="q1", label="q1")],
            initial_states=["q0"],
            final_states=["q1"],
            transitions=[
                Transition(id="t1", source="q0", symbol="a", target="q1"),
                Transition(id="t2", source="q1", symbol="b", target="q1"),
            ],
        )
        result = validate_nfa(nfa)
        codes = [issue.code for issue in result.issues]
        self.assertEqual(codes.count("SYMBOL_OUTSIDE_ALPHABET"), 2)
        self.assertNotIn("UNREACHABLE_STATE", codes)
        self.assertNotIn("UNUSED_STATE", codes)
        self.assertNotIn("CANNOT_REACH_FINAL", codes)
        self.assertNotIn("INCOMPLETE_TRANSITIONS", codes)

    def test_completion_preserves_original_and_adds_sink(self):
        nfa = DEMOS["basic-ending-a"]["nfa"].model_copy(deep=True)
        nfa.transitions = nfa.transitions[:-1]
        before = len(nfa.transitions)
        completed = complete_nfa(nfa)
        self.assertTrue(completed.changed)
        self.assertEqual(len(nfa.transitions), before)
        self.assertIsNotNone(completed.added_sink_state)
        self.assertTrue(any(t.source == completed.added_sink_state and t.target == completed.added_sink_state
                            for t in completed.completed_nfa.transitions))

if __name__ == "__main__":
    unittest.main()
