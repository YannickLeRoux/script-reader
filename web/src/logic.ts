import type { Overrides, Settings } from './api'

/** 1-based line range covered by a selection; a selection ending at column 0 excludes that line. */
export function selectionToLines(text: string, from: number, to: number): [number, number] | null {
  if (from === to) return null
  const [a, b] = from < to ? [from, to] : [to, from]
  const lineAt = (pos: number) => text.slice(0, pos).split('\n').length
  let end = b
  if (end > a && text[end - 1] === '\n') end -= 1
  return [lineAt(a), lineAt(end)]
}

/** Name of the nearest `# ` heading at or above `pos`. */
export function sectionAt(text: string, pos: number): string | null {
  const lineEnd = text.indexOf('\n', pos)
  const lines = text.slice(0, lineEnd === -1 ? undefined : lineEnd).split('\n')
  for (let i = lines.length - 1; i >= 0; i--) {
    const m = /^#\s+(.+?)\s*$/.exec(lines[i])
    if (m) return m[1]
  }
  return null
}

export function effective(base: Settings, overrides: Overrides): Settings {
  return { ...base, ...Object.fromEntries(Object.entries(overrides).filter(([, v]) => v !== undefined)) }
}

export function isOverridden(key: keyof Settings, overrides: Overrides): boolean {
  return overrides[key] !== undefined
}

export function formatTime(seconds: number): string {
  const s = Math.round(seconds)
  const h = Math.floor(s / 3600)
  const m = Math.floor((s % 3600) / 60)
  const sec = String(s % 60).padStart(2, '0')
  return h ? `${h}:${String(m).padStart(2, '0')}:${sec}` : `${m}:${sec}`
}
