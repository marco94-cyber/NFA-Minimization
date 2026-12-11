from ..domain.models import NFA, State, Transition

def _nfa(name, alphabet, states, initial, final, edges):
    return NFA(
        id=name.lower().replace(" ", "_"),
        name=name,
        alphabet=alphabet,
        states=[State(id=q, label=q, x=x, y=y) for q, x, y in states],
        initial_states=initial,
        final_states=final,
        transitions=[
            Transition(id=f"t{i}", source=s, symbol=a, target=t)
            for i, (s, a, t) in enumerate(edges, start=1)
        ]
    )

DEMOS = {
    "basic-ending-a": {
        "title": "Strings Ending in a",
        "difficulty": "Beginner",
        "description": "A small deterministic automaton accepted by the same NFA model. It accepts exactly the strings whose final symbol is a.",
        "tags": ["basics", "simulation"],
        "nfa": _nfa(
            "Strings Ending in a", ["a", "b"],
            [("q0", 80, 150), ("q1", 300, 150)],
            ["q0"], ["q1"],
            [
                ("q0","a","q1"), ("q0","b","q0"),
                ("q1","a","q1"), ("q1","b","q0")
            ]
        ),
        "tests": [
            {"tokens": [], "accepted": False},
            {"tokens": ["a"], "accepted": True},
            {"tokens": ["b"], "accepted": False},
            {"tokens": ["a","b","a"], "accepted": True},
            {"tokens": ["a","b"], "accepted": False}
        ]
    },
    "branching-nfa": {
        "title": "Branching NFA",
        "difficulty": "Intermediate",
        "description": "Demonstrates nondeterminism: q0 has two possible destinations on the same input symbol a.",
        "tags": ["nondeterminism", "active-states"],
        "nfa": _nfa(
            "Branching NFA", ["a", "b"],
            [("q0", 70, 160), ("q1", 270, 70), ("q2", 270, 250), ("qf", 500, 160), ("qd", 700, 300)],
            ["q0"], ["qf"],
            [
                ("q0","a","q1"), ("q0","a","q2"), ("q0","b","qd"),
                ("q1","a","qd"), ("q1","b","qf"),
                ("q2","a","qf"), ("q2","b","qd"),
                ("qf","a","qd"), ("qf","b","qd"),
                ("qd","a","qd"), ("qd","b","qd")
            ]
        ),
        "tests": [
            {"tokens": ["a","b"], "accepted": True},
            {"tokens": ["a","a"], "accepted": True},
            {"tokens": ["a"], "accepted": False},
            {"tokens": ["b"], "accepted": False},
            {"tokens": ["a","b","a"], "accepted": False}
        ]
    },
    "merge-demo": {
        "title": "Equivalent States",
        "difficulty": "Intermediate",
        "description": "Contains two non-final states with identical transitions to the same target classes, making it useful for demonstrating a bisimulation merge.",
        "tags": ["bisimulation", "minimization"],
        "nfa": _nfa(
            "Equivalent States", ["a", "b"],
            [("s", 60, 160), ("p", 260, 70), ("q", 260, 250), ("f", 470, 160), ("d", 680, 160)],
            ["s"], ["f"],
            [
                ("s","a","p"), ("s","b","q"),
                ("p","a","f"), ("p","b","d"),
                ("q","a","f"), ("q","b","d"),
                ("f","a","d"), ("f","b","d"),
                ("d","a","d"), ("d","b","d")
            ]
        ),
        "tests": [
            {"tokens": ["a","a"], "accepted": True},
            {"tokens": ["b","a"], "accepted": True},
            {"tokens": ["a"], "accepted": False},
            {"tokens": ["b"], "accepted": False},
            {"tokens": ["a","b"], "accepted": False}
        ]
    },

    "empty-language-trap": {
        "title": "Empty-Language Trap",
        "difficulty": "Intermediate",
        "description": "A complete three-state NFA with transitions but no accepting states. Every state has the empty right-language, so the signature is ∞ for all states and the bisimulation quotient can merge them.",
        "tags": ["empty-language", "signatures", "sink-behaviour"],
        "nfa": _nfa(
            "Empty-Language Trap", ["a", "b"],
            [("q0", 60, 150), ("q1", 280, 65), ("q2", 500, 150)],
            ["q0"], [],
            [
                ("q0", "a", "q1"), ("q0", "b", "q0"),
                ("q1", "a", "q1"), ("q1", "b", "q2"),
                ("q2", "a", "q2"), ("q2", "b", "q2"),
            ]
        ),
        "tests": [
            {"tokens": [], "accepted": False},
            {"tokens": ["a"], "accepted": False},
            {"tokens": ["b"], "accepted": False},
            {"tokens": ["a", "b", "b", "a"], "accepted": False},
        ]
    },
    "q0-q4-contains-01": {
        "title": "Phase 1 Worked Example: q0–q4",
        "difficulty": "Intermediate",
        "description": "The exact five-state NFA from the approved Phase 1 presentation. Alphabet {a,b}, initial q0, final q4. Minimization merges q0 and q1, producing four equivalence classes.",
        "tags": ["phase-1", "q0-q4", "equivalent-states"],
        "nfa": _nfa(
            "Phase 1 Worked Example: q0-q4", ["a", "b"],
            [("q0", 70, 170), ("q1", 70, 390), ("q2", 330, 90), ("q3", 330, 330), ("q4", 650, 210)],
            ["q0"], ["q4"],
            [
                ("q0", "a", "q2"), ("q0", "a", "q3"), ("q0", "b", "q4"),
                ("q1", "a", "q2"), ("q1", "a", "q3"), ("q1", "b", "q4"),
                ("q2", "a", "q2"), ("q2", "b", "q4"),
                ("q3", "a", "q4"), ("q3", "b", "q3"),
                ("q4", "a", "q4"), ("q4", "b", "q4"),
            ]
        ),
        "tests": [
            {"tokens": [], "accepted": False},
            {"tokens": ["a"], "accepted": False},
            {"tokens": ["b"], "accepted": True},
            {"tokens": ["a", "a"], "accepted": True},
            {"tokens": ["a", "b"], "accepted": True},
            {"tokens": ["b", "a"], "accepted": True},
            {"tokens": ["b", "b"], "accepted": True},
        ]
    },
    "doubts-relax-cycle": {
        "title": "DOUBTS & RELAX Cycle",
        "difficulty": "Advanced",
        "description": "A two-state cyclic NFA with equal shortest-word signatures but different right-languages. It exercises GREY dependencies, DOUBTS counters, and RELAX propagation.",
        "tags": ["doubts", "relax", "dependency-graph"],
        "nfa": _nfa(
            "DOUBTS and RELAX Cycle", ["a", "b"],
            [("q0", 70, 150), ("q1", 330, 150)],
            ["q0"], ["q0", "q1"],
            [
                ("q0", "a", "q0"),
                ("q1", "a", "q1"), ("q1", "b", "q1"),
            ]
        ),
        "tests": [
            {"tokens": [], "accepted": True},
            {"tokens": ["a"], "accepted": True},
            {"tokens": ["a", "a"], "accepted": True},
            {"tokens": ["b"], "accepted": False},
            {"tokens": ["a", "b"], "accepted": False},
        ]
    }
}

def list_demos():
    return [
        {k: v[k] for k in ("title", "difficulty", "description", "tags")}
        | {"id": key, "test_count": len(v["tests"])}
        for key, v in DEMOS.items()
    ]

def get_demo(demo_id: str):
    if demo_id not in DEMOS:
        raise KeyError(demo_id)
    return DEMOS[demo_id]
