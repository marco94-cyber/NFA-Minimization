import { useCallback, useEffect, useMemo, useRef } from 'react'
import {
  ReactFlow,
  ReactFlowProvider,
  Background,
  Controls,
  MarkerType,
  useNodesInitialized,
  useReactFlow,
  type Edge,
  type Node
} from '@xyflow/react'
import type { NFA } from '../types'

type Props = { nfa:NFA; highlightStates?:string[]; editable?:boolean; onNodesChange?:any }
const NO_HIGHLIGHTS: string[] = []

function GraphCanvas({nfa,highlightStates=NO_HIGHLIGHTS,editable=false,onNodesChange}:Props) {
  const canvasRef = useRef<HTMLDivElement>(null)
  const animationFrames = useRef<number[]>([])
  const nodesInitialized = useNodesInitialized()
  const { fitView } = useReactFlow()

  const nodes:Node[] = useMemo(()=>{
    const positionsAreUsable = nfa.states.every(s =>
      Number.isFinite(s.x) && Number.isFinite(s.y)
    ) && (nfa.states.length <= 1 ||
      new Set(nfa.states.map(s => `${s.x},${s.y}`)).size === nfa.states.length)
    const columns = Math.max(1, Math.ceil(Math.sqrt(nfa.states.length)))
    return nfa.states.map((s,i)=>{
      const isInitial=nfa.initial_states.includes(s.id)
      const isFinal=nfa.final_states.includes(s.id)
      const isHighlighted=highlightStates.includes(s.id)
      const fallbackX = 100 + (i % columns) * 230
      const fallbackY = 90 + Math.floor(i / columns) * 170
      return {
        id:s.id,
        position:{
          x:positionsAreUsable ? s.x as number : fallbackX,
          y:positionsAreUsable ? s.y as number : fallbackY
        },
        data:{label:`${isInitial?'▶ ':''}${s.label}${isFinal?'  ◎':''}`},
        style:{
          width:156,
          minHeight:58,
          maxWidth:190,
          whiteSpace:'normal',
          overflowWrap:'anywhere',
          lineHeight:1.35,
          textAlign:'center',
          display:'flex',
          alignItems:'center',
          justifyContent:'center',
          background:isHighlighted?'#77542b':isFinal?'#123d3a':'#18273b',
          color:'#f3f7fb',
          border:isHighlighted?'3px solid #f4bd63':isInitial?'2px solid #38c8ae':'1px solid #45617d',
          borderRadius:14,
          padding:'12px 14px',
          fontWeight:700,
          boxShadow:isHighlighted?'0 0 0 5px #f4bd6328':'0 5px 16px #0003'
        }
      }
    })
  },[nfa.states,nfa.initial_states,nfa.final_states,highlightStates])

  const edges:Edge[] = useMemo(()=>{
    const grouped = new Map<string,{source:string;target:string;symbols:string[]}>()
    for(const transition of nfa.transitions){
      const key = `${transition.source}\\u0000${transition.target}`
      const current = grouped.get(key) || {source:transition.source,target:transition.target,symbols:[]}
      if(!current.symbols.includes(transition.symbol)) current.symbols.push(transition.symbol)
      grouped.set(key,current)
    }
    return [...grouped.values()].map((group,index)=>({
      id:`edge-${index}-${group.source}-${group.target}`,
      source:group.source,
      target:group.target,
      label:group.symbols.join(', '),
      markerEnd:{type:MarkerType.ArrowClosed,color:'#68a9b9'},
      style:{stroke:'#68a9b9',strokeWidth:2},
      labelStyle:{fill:'#f3f7fb',fontWeight:700,fontSize:12},
      labelBgStyle:{fill:'#142338',fillOpacity:0.98},
      labelBgPadding:[6,4] as [number,number],
      labelBgBorderRadius:5,
      type:'default'
    }))
  },[nfa.transitions])

  const scheduleFitView = useCallback(()=>{
    animationFrames.current.forEach(cancelAnimationFrame)
    animationFrames.current = []
    const first = requestAnimationFrame(()=>{
      const second = requestAnimationFrame(()=>{
        void fitView({padding:0.18,minZoom:0.1,maxZoom:1.2,duration:0})
      })
      animationFrames.current.push(second)
    })
    animationFrames.current.push(first)
  },[fitView])

  // Fit only after React Flow has measured every node and the canvas has a real size.
  useEffect(()=>{
    if(nodesInitialized) scheduleFitView()
  },[nodesInitialized,nodes,edges,scheduleFitView])

  // Results and Explorer can change width after their surrounding layout settles.
  useEffect(()=>{
    const element=canvasRef.current
    if(!element)return
    const observer=new ResizeObserver(()=>{
      if(nodesInitialized) scheduleFitView()
    })
    observer.observe(element)
    return ()=>{
      observer.disconnect()
      animationFrames.current.forEach(cancelAnimationFrame)
      animationFrames.current=[]
    }
  },[nodesInitialized,scheduleFitView])

  return <div ref={canvasRef} className="graph-canvas">
    <ReactFlow
      className="automaton-flow"
      nodes={nodes}
      edges={edges}
      onNodesChange={onNodesChange}
      minZoom={0.08}
      maxZoom={1.8}
      nodesDraggable={editable}
      nodesConnectable={false}
      elementsSelectable={editable}
      proOptions={{hideAttribution:true}}
    >
      <Background color="#33465d" gap={24}/>
      <Controls position="bottom-left" showInteractive={false}/>
    </ReactFlow>
  </div>
}

export default function AutomatonGraph(props:Props) {
  return <ReactFlowProvider><GraphCanvas {...props}/></ReactFlowProvider>
}
