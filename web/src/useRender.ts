import { useCallback, useEffect, useRef, useState } from 'react'
import * as api from './api'
import type { Format, RenderBody, RenderEvent } from './api'

export type Phase = 'attaching' | 'idle' | 'starting' | 'running' | 'assembling' | 'done' | 'error' | 'cancelled'

export interface RenderState {
  phase: Phase
  kind: 'preview' | 'full' | null
  format: Format | null
  n: number
  total: number
  synthesised: number
  eta: number | null
  line: number | null
  text: string
  audioUrl: string | null
  outputPath: string | null
  seconds: number | null
  message: string | null
  /** File stem of the Script this render was made from, for the download name; null when unknown. */
  name: string | null
}

const IDLE: RenderState = {
  phase: 'idle', kind: null, format: null, n: 0, total: 0, synthesised: 0, eta: null, line: null, text: '',
  audioUrl: null, outputPath: null, seconds: null, message: null, name: null,
}

function reduce(s: RenderState, e: RenderEvent): RenderState {
  switch (e.type) {
    case 'started':
      return { ...IDLE, phase: 'running', kind: e.kind, format: e.format, total: e.total, audioUrl: s.audioUrl, name: s.name }
    case 'progress':
      return { ...s, phase: 'running', n: e.n, total: e.total, eta: e.eta ?? (e.kind === 'cached' ? s.eta : null),
        line: e.line, text: e.text, synthesised: s.synthesised + (e.kind === 'synth' ? 1 : 0) }
    case 'assembling':
      return { ...s, phase: 'assembling', eta: null }
    case 'done':
      return { ...s, phase: 'done', audioUrl: e.audio_url, outputPath: e.output_path, seconds: e.seconds, message: e.warning }
    case 'error':
      return { ...s, phase: 'error', message: e.message }
    case 'cancelled':
      return { ...s, phase: 'cancelled' }
  }
}

export function useRender() {
  // 'attaching' until we know whether a render is already running (e.g. after a reload).
  const [state, setState] = useState<RenderState>({ ...IDLE, phase: 'attaching' })
  const jobId = useRef<string | null>(null)
  const stop = useRef<(() => void) | null>(null)
  const lastPreview = useRef<RenderBody | null>(null)

  const follow = useCallback((id: string) => {
    stop.current?.()
    jobId.current = id
    stop.current = api.followRender(
      id, 0,
      (e) => setState((s) => reduce(s, e)),
      () => setState((s) => ({ ...s, phase: 'error', message: 'Lost contact with the server. Is `script-reader ui` still running?' })),
    )
  }, [])

  // A reload during a render picks the running job back up.
  useEffect(() => {
    const settle = () => setState((s) => (s.phase === 'attaching' ? { ...s, phase: 'idle' } : s))
    api.currentRender()
      .then((cur) => (cur ? follow(cur.id) : settle()))
      .catch(settle)
    return () => stop.current?.()
  }, [follow])

  const lastName = useRef<string | null>(null)
  const start = useCallback(async (body: RenderBody, name: string | null = null) => {
    if (body.kind === 'preview') {
      lastPreview.current = { ...body, reroll: false }
      lastName.current = name
    }
    setState((s) => ({ ...IDLE, phase: 'starting', kind: body.kind, audioUrl: s.audioUrl, name }))
    try {
      const { id } = await api.startRender(body)
      follow(id)
    } catch (e) {
      setState((s) => ({ ...s, phase: 'error', message: e instanceof Error ? e.message : String(e) }))
    }
  }, [follow])

  const cancel = useCallback(() => {
    if (jobId.current) api.cancelRender(jobId.current).catch(() => {})
  }, [])

  const reroll = useCallback(() => {
    if (lastPreview.current) start({ ...lastPreview.current, reroll: true }, lastName.current)
  }, [start])

  const busy = state.phase === 'attaching' || state.phase === 'starting' || state.phase === 'running' || state.phase === 'assembling'
  return { state, busy, start, cancel, reroll, canReroll: lastPreview.current !== null }
}
