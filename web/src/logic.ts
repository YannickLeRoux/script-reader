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

/** A Section heading, by the parser's rule: a line whose first non-space character is `#`. */
export const HEADING = /^\s*#+\s*(\S.*?)\s*$/

/** Index of the first body line: after the `---` header block, if the Script has one. */
function bodyStart(lines: string[]): number {
  if (lines[0]?.trim() !== '---') return 0
  const end = lines.findIndex((l, i) => i > 0 && l.trim() === '---')
  return end === -1 ? lines.length : end + 1
}

/** Name of the nearest Section heading at or above `pos`. */
export function sectionAt(text: string, pos: number): string | null {
  const all = text.split('\n')
  const cursorLine = text.slice(0, pos).split('\n').length - 1
  for (let i = cursorLine; i >= bodyStart(all); i--) {
    const m = HEADING.exec(all[i])
    if (m) return m[1]
  }
  return null
}

/** The value of a finished number entry, clamped to its range; null when it isn't a number. */
export function commitNumber(text: string, min: number, max: number): number | null {
  const v = Number(text)
  if (text.trim() === '' || Number.isNaN(v)) return null
  return Math.min(Math.max(v, min), max)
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
