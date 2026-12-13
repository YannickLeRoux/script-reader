export type Format = 'mp3' | 'wav'

export interface Settings {
  preset: string
  narrator: string
  speed: number
  paragraph_gap: number
  format: Format
}
export type Overrides = Partial<Settings>

export interface Voice {
  id: string
  language: string
  language_label: string
  gender: 'female' | 'male'
  grade: string
}

export interface Preset {
  name: string
  origin: string
  values: Partial<Settings>
}

export interface ScriptProblem {
  line: number | null
  message: string
}

export type CheckResult =
  | {
      ok: true
      settings: Settings
      header: Record<string, unknown>
      sections: string[]
      segments: number
      cached: number
      estimate_seconds: number
    }
  | { ok: false; error: ScriptProblem }

export type RenderEvent =
  | { type: 'started'; total: number; kind: 'preview' | 'full'; narrator: string; speed: number; format: Format }
  | { type: 'progress'; n: number; total: number; kind: 'synth' | 'cached'; line: number; text: string; eta: number | null }
  | { type: 'assembling' }
  | { type: 'done'; seconds: number; audio_url: string; output_path: string | null; synthesised: number; cached: number; warning: string | null }
  | { type: 'error'; message: string }
  | { type: 'cancelled' }

export interface RenderBody {
  text: string
  overrides: Overrides
  kind: 'preview' | 'full'
  section?: string
  lines?: [number, number]
  reroll?: boolean
  path?: string
}

export interface DirEntry {
  name: string
  path: string
  kind: 'dir' | 'file'
}
export interface DirListing {
  path: string
  parent: string | null
  entries: DirEntry[]
}

export class ApiError extends Error {
  status: number
  line: number | null
  constructor(status: number, message: string, line: number | null = null) {
    super(message)
    this.status = status
    this.line = line
  }
}

async function call<T>(url: string, init?: RequestInit): Promise<T> {
  let res: Response
  try {
    res = await fetch(url, init)
  } catch {
    throw new ApiError(0, 'Cannot reach the script-reader server. Is `script-reader ui` still running?')
  }
  if (res.status === 204) return undefined as T
  const body = await res.json().catch(() => null)
  if (!res.ok) {
    const d = body?.detail
    throw new ApiError(res.status, d?.message ?? `request failed (${res.status})`, d?.line ?? null)
  }
  return body as T
}

const json = (method: string, body: unknown): RequestInit => ({
  method,
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify(body),
})

export const getVoices = () => call<Voice[]>('/api/voices')
export const getPresets = () => call<Preset[]>('/api/presets')
export const check = (text: string, overrides: Overrides) => call<CheckResult>('/api/check', json('POST', { text, overrides }))
export const startRender = (body: RenderBody) => call<{ id: string }>('/api/render', json('POST', body))
export const currentRender = () => call<{ id: string; kind: 'preview' | 'full' } | null>('/api/render/current')
export const cancelRender = (id: string) => call<void>(`/api/render/${id}`, { method: 'DELETE' })
export const voiceSampleUrl = (voice: string, speed: number) => `/api/voice-sample/${voice}?speed=${speed}`
export const listDir = (dir?: string | null) => call<DirListing>(`/api/files${dir ? `?dir=${encodeURIComponent(dir)}` : ''}`)
export const readFile = (path: string) => call<{ path: string; text: string }>(`/api/file?path=${encodeURIComponent(path)}`)
export const writeFile = (path: string, text: string) => call<{ path: string }>('/api/file', json('PUT', { path, text }))

/** Follow a render's events; returns a function that stops following. */
export function followRender(id: string, from: number, onEvent: (e: RenderEvent) => void, onLost: () => void): () => void {
  const es = new EventSource(`/api/render/${id}/events?from=${from}`)
  let finished = false
  es.onmessage = (m) => {
    const e = JSON.parse(m.data) as RenderEvent
    if (e.type === 'done' || e.type === 'error' || e.type === 'cancelled') {
      finished = true
      es.close()
    }
    onEvent(e)
  }
  es.onerror = () => {
    if (!finished) {
      es.close()
      onLost()
    }
  }
  return () => {
    finished = true
    es.close()
  }
}
