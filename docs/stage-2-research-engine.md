# Stage 2 — Research-Based NFA Minimization Engine

## Research basis
Bianchini, C., Policriti, A., Riccardi, B., & Romanello, R. (2024), *Incremental NFA Minimization*, Theoretical Computer Science 1004, Article 114621, Section 5, especially Definition 5 and Algorithms 3–4.

## Implemented structures
- `associated_graph.py`: explicit V0 pairs, V1 left/right challenge (shadow) vertices, A0 and A1 edges.
- `trace.py`: structured event recorder with bounded storage and truncation metadata.
- `minimizer.py`: four-color algorithm, EQUIV LEFT, EQUIV RIGHT, DOUBTS, dependency graph H, RELAX, main loop, and independent verification.
- `quotient.py`: union-find over WHITE pairs, equivalence classes, state mapping, and quotient NFA construction.
- `signatures.py`: Section 6 simple signature, generalized to epsilon-free NFAs with multiple final states by reverse BFS plus shortest-word dynamic programming.

## Paper-to-code mapping

| Paper concept | Implementation |
|---|---|
| Definition 5: V0 = Q × Q | `NodeRef(kind="P")` |
| Definition 5: V1 shadow/challenge vertices | `NodeRef(kind="L")` and `NodeRef(kind="R")` |
| A0 | pair-to-challenge adjacency |
| A1 | challenge-to-response-pair adjacency |
| Algorithm 3 initialization | `_initialize_pair_colors` |
| Algorithm 3 main loop | `run` |
| Algorithm 3 RELAX | `_relax` |
| Algorithm 4 EQUIV LEFT | `_equiv_left` |
| Algorithm 4 EQUIV RIGHT | `_equiv_right` |
| Section 6 simple signature | `compute_state_signatures` in `signatures.py` |
| Section 6 prefilter | Different signatures initialize a V0 pair as BLACK; equal signatures are only a candidate filter, not proof of equivalence. |
| Dependency graph H | `h_dependents`, `h_dependencies`, `h_vertices` |
| WHITE relation / quotient | `build_quotient` |

## Determinism and implementation details
- State, alphabet, and transition traversal are deterministic.
- Duplicate transition triples are treated as one graph edge, consistent with transition-relation set semantics.
- The paper's left-side DOUBTS update is set to 1 when a grey dependency is encountered; a V0 pair needs one BLACK successor to become BLACK. RELAX ignores dependents already resolved WHITE or BLACK to prevent repeated decrements after their color is final.
- The paper's right-side DOUBTS value counts grey response-pair dependencies; every outstanding dependency must become BLACK unless a WHITE response settles the challenge first.
- EQUIV LEFT and EQUIV RIGHT are implemented as the paper's permitted combined side-aware EQUIV procedure, using an explicit DFS frame stack. This preserves depth-first traversal and avoids Python recursion-depth failures.
- RELAX also uses an explicit stack.

## Partial transition functions
The source explains the algorithm under a completeness assumption. The application preserves the user's original NFA and completes a separate working copy with a non-final sink state before minimization when needed. Completion metadata is returned to the UI.

## Verification
Every result is checked for:
1. Complete and disjoint BLACK/WHITE classification of V0.
2. Reflexivity and symmetry of WHITE pairs.
3. Bisimulation transition-matching conditions.
4. Agreement with an independent greatest-fixed-point bisimulation implementation.
5. Quotient well-definedness across every member of each equivalence class.

The independent verifier is a correctness cross-check and is not part of the paper's O(nm) algorithmic complexity claim.

## Scope statement
The result is a bisimulation-minimum NFA as described by Theorem 4. It is not claimed to be a globally minimum NFA among all automata accepting the same language.

## Complexity and practical limits

The research algorithm targets O(nm) time for a complete NFA, where n is the number of states and m is the number of transitions. The associated graph is materialized explicitly for educational tracing; its V0/V1 and edge counts are returned in the result. The independent greatest-fixed-point verifier is an additional correctness cross-check and can cost more than the research algorithm. It can be disabled with the API `verify=false` parameter; structural bisimulation and quotient checks still run.

Trace storage is bounded by `max_trace_events` (API maximum 500,000). If the limit is reached, minimization continues and the response explicitly reports `truncated=true` together with the total event count.


## Section 6 signature prefilter

The optional signature is the lexicographically least token sequence among all shortest words accepted from a state. Reverse BFS from all final states computes the shortest accepted-word length; a distance-ordered dynamic-programming pass chooses the least shortest word. A state from which no final state is reachable receives the `∞` signature.

The paper presents Algorithm 5 for a deterministic automaton with one final state and states that it generalizes to NFAs with multiple final states. This project implements that stated generalization directly for the supported epsilon-free NFA model. Alphabet symbols are treated as atomic tokens and ordered lexicographically.

By Lemma 5, states with different signatures cannot be bisimilar and their pair can be initialized BLACK. Equal signatures do not establish bisimilarity; those pairs still go through Algorithms 3–4. The user can disable this optimization in the Builder and compare the result with the unfiltered research algorithm.
