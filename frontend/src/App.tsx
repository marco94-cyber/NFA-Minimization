import { useEffect, useMemo, useState } from 'react'
import { Activity, BookOpen, CheckCircle2, CircleHelp, Download, FileUp, FlaskConical, GitCompareArrows, Pause, Play, Plus, Save, ShieldAlert, SkipBack, SkipForward, Workflow, RotateCcw, ChevronLeft, WandSparkles } from 'lucide-react'
import { api } from './api'
import AutomatonGraph from './components/AutomatonGraph'
import { listSavedNFAs, saveNFA } from './storage'
import type { NFA, Simulation, Validation, MinimizationResult, AlgorithmEvent } from './types'

type Demo = { id:string; title:string; difficulty:string; description:string; tags:string[]; test_count:number }
const emptyNFA: NFA = {
  id: 'my_nfa', name: 'My NFA', alphabet: ['a','b'],
  states: [{id:'q0',label:'q0',x:80,y:130},{id:'q1',label:'q1',x:320,y:130}],
  initial_states:['q0'], final_states:['q1'],
  transitions:[{id:'t1',source:'q0',symbol:'a',target:'q1'}]
}

function tokensFromInput(word:string, alphabet:string[]) {
  if (alphabet.every(s=>s.length===1)) return [...word]
  if (!word.trim()) return []
  return word.split(',').map(s=>s.trim()).filter(Boolean)
}
function eventTitle(event:AlgorithmEvent) {
  const names:Record<string,string> = {
    associated_graph_built:'Associated graph constructed', signatures_computed:'State signatures computed', pair_initialized:'Pair initialized',
    color_change:'Color changed', doubts_update:'DOUBTS updated', dependency_added:'Dependency added',
    relax_dependency:'RELAX dependency', relax_propagation:'RELAX propagation',
    iteration_start:'Main-loop iteration started', iteration_end:'Main-loop iteration finished',
    cached_color:'Cached color reused', visit_end:'Vertex exploration finished',
    quotient_constructed:'Quotient NFA constructed', verification_passed:'Verification passed'
  }
  return names[event.action] || event.action.replace(/_/g,' ')
}
function eventNodeLabel(event:AlgorithmEvent) {
  const n=event.node
  if(!n)return 'Global algorithm event'
  if(n.kind==='V0_PAIR')return `V0 pair (${n.p}, ${n.q})`
  if(n.kind==='V1_LEFT_CHALLENGE')return `V1 left challenge: ${n.chosen_left_target}, opponent ${n.opponent_state}, symbol ${n.symbol}`
  if(n.kind==='V1_RIGHT_CHALLENGE')return `V1 right challenge: opponent ${n.opponent_state}, chosen ${n.chosen_right_target}, symbol ${n.symbol}`
  return n.id || 'Algorithm vertex'
}

export default function App() {
  const [nfa,setNfa] = useState<NFA>(emptyNFA)
  const [alphabetDraft,setAlphabetDraft] = useState(emptyNFA.alphabet.join(', '))
  const [useSignatures,setUseSignatures] = useState(true)
  const [page,setPage] = useState('builder')
  const [demos,setDemos] = useState<Demo[]>([])
  const [validation,setValidation] = useState<Validation|null>(null)
  const [word,setWord] = useState('a')
  const [simulation,setSimulation] = useState<Simulation|null>(null)
  const [comparison,setComparison] = useState<{original:Simulation;minimized:Simulation}|null>(null)
  const [error,setError] = useState('')
  const [saved,setSaved] = useState<NFA[]>([])
  const [apiOnline,setApiOnline] = useState(false)
  const [busy,setBusy] = useState(false)
  const [minResult,setMinResult] = useState<MinimizationResult|null>(null)
  const [eventIndex,setEventIndex] = useState(0)
  const [playing,setPlaying] = useState(false)
  const [phaseFilter,setPhaseFilter] = useState('all')
  const [randomTests,setRandomTests] = useState<any[]>([])

  useEffect(() => {
    setAlphabetDraft(nfa.alphabet.join(', '))
  }, [nfa.alphabet])
  useEffect(() => { window.scrollTo(0,0) }, [page])
  useEffect(() => {
    api.health().then(()=>setApiOnline(true)).catch(()=>setApiOnline(false))
    api.demos().then(setDemos).catch(e=>setError(e.message))
    refreshSaved()
  }, [])
  const events=minResult?.trace || []
  const selectedEvent=events[Math.min(eventIndex,Math.max(0,events.length-1))]
  const filteredEvents=useMemo(()=>phaseFilter==='all'?events:events.filter(e=>e.phase===phaseFilter),[events,phaseFilter])
  const selectedFilteredIndex=selectedEvent?filteredEvents.findIndex(e=>e.step===selectedEvent.step):0
  const safeFilteredIndex=Math.max(0,selectedFilteredIndex)
  const visibleEvents=filteredEvents.slice(Math.max(0,safeFilteredIndex-50),Math.min(filteredEvents.length,safeFilteredIndex+51))
  useEffect(()=>{
    if(!playing || page!=='explorer' || !minResult || filteredEvents.length===0)return
    const timer=window.setTimeout(()=>{
      const current=filteredEvents.findIndex(event=>event.step-1===eventIndex)
      if(current<0){
        setEventIndex(filteredEvents[0].step-1)
        return
      }
      if(current>=filteredEvents.length-1){setPlaying(false);return}
      setEventIndex(filteredEvents[current+1].step-1)
    },850)
    return ()=>window.clearTimeout(timer)
  },[playing,page,minResult,filteredEvents,eventIndex])

  function moveFilteredStep(direction:number){
    if(filteredEvents.length===0)return
    const current=selectedEvent?filteredEvents.findIndex(e=>e.step===selectedEvent.step):-1
    const next=current<0?0:Math.max(0,Math.min(filteredEvents.length-1,current+direction))
    setPlaying(false)
    setEventIndex(filteredEvents[next].step-1)
  }
  function commitAlphabet(){
    const tokens=alphabetDraft.split(',').map(token=>token.trim()).filter(Boolean)
    if(tokens.length===0){
      setAlphabetDraft(nfa.alphabet.join(', '))
      setError('The alphabet must contain at least one symbol. No changes were made.')
      return
    }
    if(new Set(tokens).size!==tokens.length){
      setAlphabetDraft(nfa.alphabet.join(', '))
      setError('Alphabet symbols must be unique. No changes were made.')
      return
    }
    const unchanged=tokens.length===nfa.alphabet.length&&tokens.every((token,index)=>token===nfa.alphabet[index])
    if(unchanged){
      setAlphabetDraft(tokens.join(', '))
      return
    }
    if(tokens.length!==nfa.alphabet.length){
      const removedSymbols=nfa.alphabet.slice(tokens.length)
      const affectedTransitions=nfa.transitions.filter(t=>removedSymbols.includes(t.symbol)).length
      const warning=`The alphabet size is changing from ${nfa.alphabet.length} to ${tokens.length}. Matching positions will be remapped. ${affectedTransitions} transition(s) using removed symbols will be kept unchanged and flagged by Validate. Continue?`
      if(!window.confirm(warning)){
        setAlphabetDraft(nfa.alphabet.join(', '))
        setError('Alphabet change cancelled. The original alphabet and transitions were kept.')
        return
      }
    }
    const oldAlphabet=[...nfa.alphabet]
    update(d=>{
      const positionByOldSymbol=new Map<string,number>(oldAlphabet.map((symbol,index)=>[symbol,index] as const))
      d.transitions.forEach(transition=>{
        const position=positionByOldSymbol.get(transition.symbol)
        if(position!==undefined && position<tokens.length) transition.symbol=tokens[position]
      })
      d.alphabet=[...tokens]
    })
    setAlphabetDraft(tokens.join(', '))
    setError('')
  }

  async function refreshSaved(){ try { setSaved(await listSavedNFAs()) } catch {} }
  async function validateCurrent() {
    setError('')
    try { const result = await api.validate(nfa); setValidation(result); return result }
    catch(e:any){ setError(e.message); return null }
  }
  async function loadDemo(id:string) {
    setBusy(true); setError('')
    try { const d=await api.demo(id); setNfa({...d.nfa,id:`copy_${d.nfa.id}`}); setPage('builder'); setSimulation(null); setComparison(null); setValidation(null); setMinResult(null); setRandomTests([]) }
    catch(e:any){setError(e.message)} finally{setBusy(false)}
  }
  function update(mutator:(draft:NFA)=>void) {
    setNfa(old=>{ const draft=structuredClone(old); mutator(draft); return draft })
    setSimulation(null); setComparison(null); setValidation(null); setMinResult(null); setRandomTests([])
  }
  async function runSimulation() {
    setBusy(true); setError(''); setSimulation(null); setComparison(null)
    try { setSimulation(await api.simulate(nfa,tokensFromInput(word,nfa.alphabet))) }
    catch(e:any){setError(e.message)} finally{setBusy(false)}
  }
  async function runMinimization() {
    setBusy(true); setError(''); setPlaying(false); setMinResult(null); setComparison(null); setRandomTests([])
    try {
      const result=await api.minimize(nfa,20000,useSignatures)
      if(!result.verification.passed) throw new Error('The backend did not verify this minimization result.')
      setMinResult(result); setEventIndex(0); setPhaseFilter('all'); setPage('results')
    } catch(e:any){setError(e.message)} finally{setBusy(false)}
  }
  async function compareInput() {
    if(!minResult){await runSimulation();return}
    setBusy(true); setError(''); setComparison(null)
    try {
      const tokens=tokensFromInput(word,minResult.original_nfa.alphabet)
      const [original,minimized]=await Promise.all([
        api.simulate(minResult.original_nfa,tokens),
        api.simulate(minResult.minimized_nfa,tokens)
      ])
      setComparison({original,minimized})
    } catch(e:any){setError(e.message)} finally{setBusy(false)}
  }
  async function generateRandomTests() {
    setBusy(true);setError('')
    try {
      const result=await api.generateTests(minResult?.original_nfa || nfa,20,0,8,20261211)
      const checked=await Promise.all(result.tests.map(async (test:any)=>{
        const minimized=await api.simulate(minResult!.minimized_nfa,test.tokens)
        return {...test,minimized_accepted:minimized.accepted,matches:test.accepted===minimized.accepted}
      }))
      setRandomTests(checked)
    }
    catch(e:any){setError(e.message)} finally{setBusy(false)}
  }
  async function saveCurrent(){await saveNFA(nfa);await refreshSaved()}
  async function loadSaved(id:string){const item=saved.find(x=>x.id===id);if(item){setNfa(item);setPage('builder');setSimulation(null);setComparison(null);setValidation(null);setMinResult(null);setRandomTests([])}}
  function exportJSON(){
    const blob=new Blob([JSON.stringify(nfa,null,2)],{type:'application/json'});const url=URL.createObjectURL(blob);const a=document.createElement('a');a.href=url;a.download=`${nfa.name.replace(/\s+/g,'_')}.json`;a.click();URL.revokeObjectURL(url)
  }
  async function importJSON(file?:File){if(!file)return;try{const parsed=JSON.parse(await file.text()) as NFA;setNfa(parsed);setValidation(null);setSimulation(null);setComparison(null);setMinResult(null);setRandomTests([]);setError('JSON loaded. Run validation before using the automaton.')}catch{setError('Invalid JSON file.')}}
  const eventHighlights=selectedEvent?.node?['p','q','chosen_left_target','opponent_state','chosen_right_target'].map(k=>selectedEvent.node?.[k]).filter((v):v is string=>typeof v==='string'):[]

  return <div className="app-shell">
    <aside className="sidebar">
      <div className="brand"><div className="brand-mark"><Workflow size={22}/></div><div><b>NFA LAB</b><small>Interactive Minimizer</small></div></div>
      <div className="nav-label">WORKSPACE</div>
      <button className={page==='builder'?'nav active':'nav'} onClick={()=>setPage('builder')}><Workflow size={17}/> NFA Builder</button>
      <button className={page==='demos'?'nav active':'nav'} onClick={()=>setPage('demos')}><BookOpen size={17}/> Demo Library</button>
      <button className={page==='simulator'?'nav active':'nav'} onClick={()=>setPage('simulator')}><Play size={17}/> Word Simulator</button>
      <div className="nav-label">ANALYSIS</div>
      <button className={page==='results'?'nav active':'nav'} onClick={()=>minResult?setPage('results'):setError('Run minimization first to view results.')}><GitCompareArrows size={17}/> Minimization Results</button>
      <button className={page==='explorer'?'nav active':'nav'} onClick={()=>minResult?setPage('explorer'):setError('Run minimization first to explore the algorithm.')}><Activity size={17}/> Algorithm Explorer</button>
      <div className="sidebar-bottom"><div className={`api-status ${apiOnline?'online':'offline'}`}><span/>{apiOnline?'Backend connected':'Backend offline'}</div><small>v0.5 · QA candidate</small></div>
    </aside>

    <main className="main">
      <header className="topbar">
        <div><div className="eyebrow">AUTOMATA THEORY WORKSPACE</div><h1>{page==='builder'?'NFA Builder':page==='demos'?'Demo Library':page==='simulator'?'Word Simulator':page==='results'?'Minimization Results':'Algorithm Explorer'}</h1></div>
        <div className="top-actions">
          <button className="secondary-btn" onClick={saveCurrent}><Save size={16}/> Save</button>
          <select className="saved-select" defaultValue="" onChange={e=>e.target.value&&loadSaved(e.target.value)} aria-label="Load saved NFA"><option value="">Load saved ({saved.length})</option>{saved.map(item=><option key={item.id} value={item.id}>{item.name}</option>)}</select>
          <button className="secondary-btn" onClick={exportJSON}><Download size={16}/> Export JSON</button>
          <label className="secondary-btn upload-btn"><FileUp size={16}/> Import JSON<input type="file" accept=".json,application/json" onChange={e=>importJSON(e.target.files?.[0])}/></label>
        </div>
      </header>
      {error&&<div className="alert error"><ShieldAlert size={17}/>{error}<button onClick={()=>setError('')}>×</button></div>}

      {page==='builder'&&<div className="workspace-grid">
        <section className="panel editor-panel">
          <div className="panel-head"><div><span className="kicker">AUTOMATON DEFINITION</span><h2>Configure your NFA</h2></div><button className="icon-btn" onClick={()=>{setNfa(emptyNFA);setValidation(null);setSimulation(null);setMinResult(null);setRandomTests([])}} title="Reset editor">↺</button></div>
          <label className="field-label">Automaton name</label><input className="text-input" value={nfa.name} onChange={e=>update(d=>d.name=e.target.value)}/>
          <label className="field-label">Alphabet <small>comma-separated symbols · commit on Enter or blur</small></label><input className="text-input" value={alphabetDraft} onChange={e=>setAlphabetDraft(e.target.value)} onBlur={commitAlphabet} onKeyDown={e=>{if(e.key==='Enter')e.currentTarget.blur()}} placeholder="e.g. 0, 1"/>
          <div className="section-line"><b>States</b><button className="text-action" onClick={()=>update(d=>{const id=`q${d.states.length}`;d.states.push({id,label:id,x:100+(d.states.length%3)*180,y:100+Math.floor(d.states.length/3)*120})})}><Plus size={14}/> Add state</button></div>
          <div className="state-list">{nfa.states.map(s=><div className="state-row" key={s.id}><input value={s.label} onChange={e=>update(d=>{const st=d.states.find(x=>x.id===s.id);if(st)st.label=e.target.value})} aria-label="State label"/><label title="Initial state"><input type="checkbox" checked={nfa.initial_states.includes(s.id)} onChange={e=>update(d=>{d.initial_states=e.target.checked?[...d.initial_states,s.id]:d.initial_states.filter(x=>x!==s.id)})}/> Start</label><label title="Final state"><input type="checkbox" checked={nfa.final_states.includes(s.id)} onChange={e=>update(d=>{d.final_states=e.target.checked?[...d.final_states,s.id]:d.final_states.filter(x=>x!==s.id)})}/> Final</label><button className="remove" onClick={()=>update(d=>{d.states=d.states.filter(x=>x.id!==s.id);d.initial_states=d.initial_states.filter(x=>x!==s.id);d.final_states=d.final_states.filter(x=>x!==s.id);d.transitions=d.transitions.filter(t=>t.source!==s.id&&t.target!==s.id)})}>×</button></div>)}</div>
          <div className="section-line"><b>Transitions</b><button className="text-action" onClick={()=>update(d=>d.transitions.push({id:`t${Date.now()}`,source:d.states[0]?.id||'',symbol:d.alphabet[0]||'',target:d.states[1]?.id||d.states[0]?.id||''}))}><Plus size={14}/> Add transition</button></div>
          <div className="transition-list">{nfa.transitions.map(t=><div className="transition-row" key={t.id}><select value={t.source} onChange={e=>update(d=>{const x=d.transitions.find(z=>z.id===t.id);if(x)x.source=e.target.value})}>{nfa.states.map(s=><option key={s.id} value={s.id}>{s.label}</option>)}</select><input value={t.symbol} onChange={e=>update(d=>{const x=d.transitions.find(z=>z.id===t.id);if(x)x.symbol=e.target.value})}/><select value={t.target} onChange={e=>update(d=>{const x=d.transitions.find(z=>z.id===t.id);if(x)x.target=e.target.value})}>{nfa.states.map(s=><option key={s.id} value={s.id}>{s.label}</option>)}</select><button className="remove" onClick={()=>update(d=>d.transitions=d.transitions.filter(x=>x.id!==t.id))}>×</button></div>)}</div>
          <div className="panel-actions"><button className="primary-btn" onClick={validateCurrent}><ShieldAlert size={16}/> Validate NFA</button><button className="secondary-btn" onClick={()=>setPage('simulator')}><Play size={16}/> Test a word</button></div>
          <label className="signature-toggle"><input type="checkbox" checked={useSignatures} onChange={e=>setUseSignatures(e.target.checked)}/><span><b>Use Section 6 state signatures</b><small>Pre-classify states with different shortest accepted words. Matching signatures do not prove equivalence.</small></span></label>
          <button className="primary-btn full minimize-cta" onClick={runMinimization} disabled={busy}><WandSparkles size={16}/>{busy?'Minimizing…':'Run Research Minimization'}</button>
          {validation&&<div className="validation-box"><b>{validation.valid?'Structure valid':'Validation errors'}</b>{validation.issues.length===0?<p>No warnings.</p>:validation.issues.map((i,k)=><div className={`issue ${i.severity}`} key={k}><span>{i.severity.toUpperCase()}</span>{i.message}</div>)}</div>}
        </section>
        <section className="panel graph-panel"><div className="panel-head"><div><span className="kicker">LIVE GRAPH</span><h2>{nfa.name}</h2></div><span className="graph-meta">{nfa.states.length} states · {nfa.transitions.length} transitions</span></div><AutomatonGraph nfa={nfa} editable={false}/><div className="legend"><span><i className="start-dot"/> Initial state</span><span><i className="final-dot"/> Final state</span><span><i className="edge-dot"/> Transition</span></div></section>
      </div>}

      {page==='demos'&&<section className="demo-grid">{demos.map(d=><article className="demo-card" key={d.id}><div className="demo-icon"><FlaskConical size={22}/></div><div className="demo-meta">{d.difficulty} · {d.test_count} test cases</div><h2>{d.title}</h2><p>{d.description}</p><div className="tags">{d.tags.map(t=><span key={t}>{t}</span>)}</div><button className="primary-btn full" disabled={busy} onClick={()=>loadDemo(d.id)}>Load demo <span>→</span></button></article>)}</section>}

      {page==='simulator'&&<section className="sim-layout"><div className="panel sim-controls"><span className="kicker">INPUT EXECUTION</span><h2>Test your NFA</h2><p className="muted">Enter a word over the current alphabet. For multi-character symbols, separate tokens with commas.</p><label className="field-label">Input word / tokens</label><input className="text-input word-input" value={word} onChange={e=>setWord(e.target.value)} placeholder="e.g. abba or token1, token2"/><button className="primary-btn full" onClick={minResult?compareInput:runSimulation} disabled={busy}><Play size={16}/>{busy?'Running…':minResult?'Compare Original vs Minimized':'Run simulation'}</button><div className="small-note">Empty input can be tested by leaving this field blank. {minResult?'The same token sequence is executed on both automata.':''}</div></div>
        <div className="panel sim-results"><div className="panel-head"><div><span className="kicker">EXECUTION TRACE</span><h2>{minResult?'Side-by-side comparison':'Simulation result'}</h2></div></div>
          {comparison&&minResult?<div className="compare-results"><div className="compare-verdict"><b>{comparison.original.accepted===comparison.minimized.accepted?'LANGUAGE RESULT MATCH':'MISMATCH DETECTED'}</b><span>{comparison.original.accepted===comparison.minimized.accepted?'Both automata agree on this input.':'The automata disagree. This requires investigation.'}</span></div><div className="compare-columns">{[{title:'Original NFA',data:comparison.original},{title:'Minimized NFA',data:comparison.minimized}].map(item=><div className="compare-card" key={item.title}><h3>{item.title}</h3><div className={`result-banner compact ${item.data.accepted?'accept':'reject'}`}><b>{item.data.accepted?'ACCEPT':'REJECT'}</b><span>{item.data.explanation}</span></div><div className="trace-table"><div className="trace-row trace-head"><span>Step</span><span>Symbol</span><span>Active states</span></div>{item.data.trace.map(t=><div className="trace-row" key={t.index}><span>{t.index}</span><span>{t.symbol??'ε (start)'}</span><span>{t.active_after.length?`{ ${t.active_after.join(', ')} }`:'∅'}</span></div>)}</div></div>)}</div></div>:simulation?<><div className={`result-banner ${simulation.accepted?'accept':'reject'}`}><div>{simulation.accepted?<CheckCircle2/>:<CircleHelp/>}</div><div><b>{simulation.accepted?'ACCEPT':'REJECT'}</b><span>{simulation.explanation}</span></div></div><div className="trace-table"><div className="trace-row trace-head"><span>Step</span><span>Symbol</span><span>Active states</span></div>{simulation.trace.map(t=><div className="trace-row" key={t.index}><span>{t.index}</span><span>{t.symbol??'ε (start)'}</span><span>{t.active_after.length?`{ ${t.active_after.join(', ')} }`:'∅'}</span></div>)}</div>{simulation.accepting_path&&<div className="witness"><b>Accepting witness path</b><p>{simulation.accepting_path.states.join(' → ')}</p></div>}</>:<div className="empty-state"><Activity size={34}/><b>No simulation yet</b><span>Run an input to inspect active states and transitions.</span></div>}
        </div>
      </section>}

      {page==='results'&&minResult&&<section className="results-page">
        <div className="result-summary-grid"><div className="metric-card"><span>Original states</span><b>{minResult.original_nfa.states.length}</b></div><div className="metric-card"><span>Working states</span><b>{minResult.working_nfa.states.length}</b></div><div className="metric-card"><span>Minimized states</span><b>{minResult.minimized_nfa.states.length}</b></div><div className="metric-card verified"><span>Correctness verification</span><b><CheckCircle2 size={17}/> PASSED</b></div></div>
        {minResult.completion.changed&&<div className="notice info"><ShieldAlert size={17}/><div><b>Completion preprocessing was applied to a separate working copy.</b><span>Sink state: {minResult.completion.added_sink_state}. Your original NFA remains unchanged.</span></div></div>}
        <div className="graphs-comparison"><section className="panel graph-panel"><div className="panel-head"><div><span className="kicker">BEFORE</span><h2>Original NFA</h2></div><span className="graph-meta">{minResult.original_nfa.states.length} states</span></div><AutomatonGraph nfa={minResult.original_nfa}/></section><section className="panel graph-panel"><div className="panel-head"><div><span className="kicker">AFTER</span><h2>Minimized NFA</h2></div><span className="graph-meta">{minResult.minimized_nfa.states.length} states</span></div><AutomatonGraph nfa={minResult.minimized_nfa}/></section></div>
        <section className="panel data-panel"><div className="panel-head"><div><span className="kicker">QUOTIENT MAPPING</span><h2>Equivalence classes and state mapping</h2></div><button className="secondary-btn" onClick={()=>setPage('explorer')}><Activity size={15}/> Explore algorithm</button></div><div className="class-grid">{minResult.equivalence_classes.map(c=><div className="class-card" key={c.id}><b>{c.id}</b><div className="class-members" aria-label={`Members of ${c.id}`}>{c.states.map(member=><span className="member-chip" key={member}>{member}</span>)}</div><small>{c.states.length} member{c.states.length===1?'':'s'} · {c.is_final?'Final class':'Non-final class'}</small></div>)}</div><div className="mapping-table"><div className="mapping-head"><span>Original state</span><span>Minimized state</span><span>Class members</span></div>{Object.entries(minResult.state_mapping).map(([state,target])=><div className="mapping-row" key={state}><span>{state}</span><b>{target}</b><span>{minResult.equivalence_classes.find(c=>c.id===target)?.label}</span></div>)}</div></section>
        {minResult.signature_analysis?.enabled&&<section className="panel data-panel"><div className="panel-head"><div><span className="kicker">SECTION 6 · SIGNATURE PREFILTER</span><h2>State signatures</h2></div><span className="graph-meta">{minResult.signature_analysis.distinct_signatures} distinct signatures</span></div><p className="scope-note">A signature is the lexicographically least accepted word among all shortest accepted words from a state. ∞ means the state accepts no word. Different signatures safely rule out bisimulation; equal signatures only identify pairs worth checking.</p><div className="signature-table"><div className="signature-head"><span>State</span><span>Signature</span><span>Minimum length</span></div>{minResult.signature_analysis.records.map(record=><div className="signature-row" key={record.state}><b>{record.state}</b><code>{record.signature_display}</code><span>{record.distance===null?'∞ · no accepted word':record.distance}</span></div>)}</div><p className="scope-note">Ordered pairs pre-classified BLACK by the signature filter: {minResult.signature_analysis.prefiltered_ordered_pairs}.</p></section>}
        <section className="panel data-panel"><div className="panel-head"><div><span className="kicker">ENGINE STATISTICS</span><h2>Execution summary</h2></div><span className="verified-pill"><CheckCircle2 size={14}/> Independently verified</span></div><div className="stats-grid"><div><span>V0 nodes</span><b>{minResult.associated_graph.v0_nodes}</b></div><div><span>V1 nodes</span><b>{minResult.associated_graph.v1_nodes}</b></div><div><span>Associated graph edges</span><b>{minResult.associated_graph.total_edges}</b></div><div><span>Algorithm events</span><b>{minResult.trace_summary.total_events}</b></div><div><span>EQUIV LEFT calls</span><b>{minResult.statistics.equiv_left_calls}</b></div><div><span>EQUIV RIGHT calls</span><b>{minResult.statistics.equiv_right_calls}</b></div></div><p className="scope-note">{minResult.verification.scope}</p></section>
        <section className="panel data-panel random-test-panel"><div className="panel-head"><div><span className="kicker">LANGUAGE PRESERVATION SPOT CHECK</span><h2>Generate random test strings</h2></div><button className="secondary-btn" onClick={generateRandomTests} disabled={busy}><WandSparkles size={15}/> Generate 20 tests</button></div><p className="scope-note">A reproducible random sample is generated from the original alphabet, then every word is simulated independently on both automata. This is a practical spot check, not a mathematical proof of language equivalence.</p>{randomTests.length>0&&<div className="random-test-table"><div className="random-head"><span>Input tokens</span><span>Original</span><span>Minimized</span><span>Match</span></div>{randomTests.map((test:any)=><div className="random-row" key={test.id}><code>{test.tokens.length?test.tokens.join(' '):'ε'}</code><span className={test.accepted?'accept-text':'reject-text'}>{test.accepted?'ACCEPT':'REJECT'}</span><span className={test.minimized_accepted?'accept-text':'reject-text'}>{test.minimized_accepted?'ACCEPT':'REJECT'}</span><b className={test.matches?'match-text':'mismatch-text'}>{test.matches?'MATCH':'MISMATCH'}</b></div>)}</div>}</section>
        <div className="bottom-actions"><button className="secondary-btn" onClick={()=>setPage('builder')}><ChevronLeft size={16}/> Back to builder</button><button className="primary-btn" onClick={()=>setPage('explorer')}><Activity size={16}/> Explore algorithm step by step</button><button className="secondary-btn" onClick={()=>setPage('simulator')}><GitCompareArrows size={16}/> Test both automata</button></div>
      </section>}

      {page==='explorer'&&minResult&&<section className="explorer-layout">
        <div className="explorer-main">
          <section className="panel explorer-stage"><div className="panel-head"><div><span className="kicker">LIVE ALGORITHM STATE</span><h2>Step-by-step execution</h2></div><span className="step-counter">{filteredEvents.length?safeFilteredIndex+1:0} / {filteredEvents.length} filtered steps</span></div>
            <div className="player-controls"><button className="icon-btn" disabled={!filteredEvents.length} onClick={()=>{setPlaying(false);if(filteredEvents[0])setEventIndex(filteredEvents[0].step-1)}} title="Reset to first filtered step"><RotateCcw size={16}/></button><button className="icon-btn" disabled={!filteredEvents.length||safeFilteredIndex===0} onClick={()=>moveFilteredStep(-1)} title="Previous"><SkipBack size={16}/></button><button className="play-btn" disabled={!filteredEvents.length} onClick={()=>setPlaying(p=>!p)}>{playing?<Pause size={17}/>:<Play size={17}/>} {playing?'Pause':'Play'}</button><button className="icon-btn" disabled={!filteredEvents.length||safeFilteredIndex>=filteredEvents.length-1} onClick={()=>moveFilteredStep(1)} title="Next"><SkipForward size={16}/></button><input aria-label="Filtered algorithm step" type="range" min={0} max={Math.max(0,filteredEvents.length-1)} value={safeFilteredIndex} disabled={!filteredEvents.length} onChange={e=>{setPlaying(false);const event=filteredEvents[Number(e.target.value)];if(event)setEventIndex(event.step-1)}}/></div>
            {selectedEvent&&<div className="event-detail"><div className="event-topline"><span className="phase-tag">{selectedEvent.phase.replace(/_/g,' ')}</span><span className="action-tag">{eventTitle(selectedEvent)}</span></div><h3>{eventNodeLabel(selectedEvent)}</h3><p>{selectedEvent.reason}</p><div className="event-facts">{selectedEvent.color_before&&<div><span>Color before</span><b className={`color-label ${selectedEvent.color_before.toLowerCase()}`}>{selectedEvent.color_before}</b></div>}{selectedEvent.color_after&&<div><span>Color after</span><b className={`color-label ${selectedEvent.color_after.toLowerCase()}`}>{selectedEvent.color_after}</b></div>}{(selectedEvent.doubts_before!==null&&selectedEvent.doubts_before!==undefined)||(selectedEvent.doubts_after!==null&&selectedEvent.doubts_after!==undefined)?<><div><span>DOUBTS before</span><b>{selectedEvent.doubts_before??'—'}</b></div><div><span>DOUBTS after</span><b>{selectedEvent.doubts_after??'—'}</b></div></>:null}</div>{(selectedEvent.dependency_from||selectedEvent.dependency_to)&&<div className="dependency-facts"><div><span>Dependency from</span><code>{selectedEvent.dependency_from||'—'}</code></div><div><span>Dependency to</span><code>{selectedEvent.dependency_to||'—'}</code></div></div>}{selectedEvent.details&&<pre className="event-json">{JSON.stringify(selectedEvent.details,null,2)}</pre>}</div>}
          </section>
          <section className="panel explorer-graph"><div className="panel-head"><div><span className="kicker">RELATED AUTOMATON STATES</span><h2>States involved in this event</h2></div></div><AutomatonGraph nfa={minResult.working_nfa} highlightStates={eventHighlights}/><div className="legend"><span><i className="highlight-dot"/> States referenced by current event</span></div></section>
        </div>
        <aside className="panel event-list-panel"><div className="panel-head"><div><span className="kicker">EVENT LOG</span><h2>Algorithm trace</h2></div><span className="graph-meta">{minResult.trace.length} events</span></div><select className="text-input" value={phaseFilter} onChange={e=>{const next=e.target.value;setPlaying(false);setPhaseFilter(next);const first=next==='all'?events[0]:events.find(event=>event.phase===next);if(first)setEventIndex(first.step-1)}}><option value="all">All phases</option>{[...new Set(events.map(e=>e.phase))].map(phase=><option value={phase} key={phase}>{phase.replace(/_/g,' ')}</option>)}</select><div className="event-list">{visibleEvents.map(event=><button className={`event-list-item ${event.step===selectedEvent?.step?'selected':''}`} key={event.step} onClick={()=>{setPlaying(false);setEventIndex(event.step-1)}}><span className="event-number">{event.step}</span><span className="event-list-text"><b>{eventTitle(event)}</b><small>{eventNodeLabel(event)}</small></span>{event.color_after&&<i className={`event-color ${event.color_after.toLowerCase()}`}/>}</button>)}</div>{minResult.trace_summary.truncated&&<div className="notice warning"><ShieldAlert size={15}/> Trace was truncated at the configured event limit. The minimization result is complete.</div>}</aside>
      </section>}

      <footer className="footer"><span>Research basis: Bianchini et al. (2024) · Theoretical Computer Science</span><span>v0.5 · QA candidate · signatures + stability fixes</span></footer>
    </main>
  </div>
}
