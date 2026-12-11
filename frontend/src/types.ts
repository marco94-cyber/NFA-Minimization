export type NFAState = { id: string; label: string; x?: number | null; y?: number | null }
export type NFATransition = { id: string; source: string; symbol: string; target: string }
export type NFA = {
  id: string; name: string; alphabet: string[]; states: NFAState[];
  initial_states: string[]; final_states: string[]; transitions: NFATransition[]
}
export type Issue = { code: string; severity: string; message: string; related_ids: string[] }
export type Validation = { valid: boolean; issues: Issue[]; missing_transitions: {state:string;symbol:string}[] }
export type Simulation = {
  accepted: boolean; tokens: string[]; final_active_states: string[];
  trace: { index:number; symbol:string|null; active_before:string[]; transitions_used:{source:string;symbol:string;target:string}[]; active_after:string[] }[];
  accepting_path?: {states:string[];transitions:{source:string;symbol:string;target:string}[]}|null;
  explanation: string
}
export type AlgorithmEvent = {
  step: number; phase: string; action: string; node_id: string|null;
  node: Record<string, any>|null; color_before: string|null; color_after: string|null;
  doubts_before: number|null; doubts_after: number|null;
  dependency_from: string|null; dependency_to: string|null;
  reason: string; details: Record<string, any>|null
}
export type EquivalenceClass = { id:string; states:string[]; label:string; is_final:boolean }
export type MinimizationResult = {
  original_nfa:NFA; working_nfa:NFA; minimized_nfa:NFA;
  completion:{changed:boolean;added_sink_state:string|null;added_transitions:{id:string;source:string;symbol:string;target:string}[]};
  equivalence_classes:EquivalenceClass[]; state_mapping:Record<string,string>;
  signature_analysis:{enabled:boolean;method:string|null;records:{state:string;distance:number|null;signature_tokens:string[]|null;signature_display:string}[];groups:{signature_tokens:string[]|null;signature_display:string;states:string[]}[];distinct_signatures:number|null;unproductive_states:number|null;prefiltered_ordered_pairs:number};
  pair_results:{p:string;q:string;color:string}[];
  pair_classifications:{white_pairs:{p:string;q:string}[];black_pairs:{p:string;q:string}[]};
  associated_graph:{v0_nodes:number;v1_nodes:number;a0_edges:number;a1_edges:number;total_vertices:number;total_edges:number};
  statistics:Record<string,any>;
  verification:{passed:boolean;structural:Record<string,any>;independent_reference:Record<string,any>|null;scope:string};
  trace:AlgorithmEvent[];
  trace_summary:{recorded_events:number;total_events:number;truncated:boolean;action_counts:Record<string,number>}
}
