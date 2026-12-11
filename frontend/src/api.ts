import type { NFA, Validation, Simulation, MinimizationResult } from './types'

// When opened from another device, use the host PC's LAN IP for the API too.
// VITE_API_URL can override this when frontend and backend are on different hosts.
const API = import.meta.env.VITE_API_URL || `${window.location.protocol}//${window.location.hostname}:8000/api/v1`

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API}${path}`, {
    ...init,
    headers: { 'Content-Type': 'application/json', ...(init?.headers || {}) }
  })
  if (!response.ok) {
    const body = await response.json().catch(() => ({}))
    const detail = body.detail
    throw new Error(typeof detail === 'string' ? detail : detail?.message || JSON.stringify(detail || body))
  }
  return response.json()
}

export const api = {
  health: () => request<{status:string;version:string}>('/health'),
  demos: () => request<any[]>('/demos'),
  demo: (id: string) => request<any>(`/demos/${id}`),
  validate: (nfa: NFA) => request<Validation>('/nfas/validate', { method:'POST', body:JSON.stringify(nfa) }),
  simulate: (nfa: NFA, tokens: string[]) => request<Simulation>('/nfas/simulate', { method:'POST', body:JSON.stringify({nfa,tokens}) }),
  complete: (nfa: NFA) => request<any>('/nfas/complete', { method:'POST', body:JSON.stringify(nfa) }),
  minimize: (nfa: NFA, maxTraceEvents = 20000, useSignatures = true) => request<MinimizationResult>(`/nfas/minimize?include_trace=true&max_trace_events=${maxTraceEvents}&verify=true&use_signatures=${useSignatures}`, { method:'POST', body:JSON.stringify(nfa) }),
  generateTests: (nfa:NFA, count=20, minLength=0, maxLength=8, seed=42) => request<any>('/nfas/generate-tests', {method:'POST',body:JSON.stringify({nfa,count,min_length:minLength,max_length:maxLength,seed})})
}
