import { useEffect, useState } from 'react'
import * as api from '../api'
import type { DirListing } from '../api'

interface Props {
  mode: 'open' | 'save'
  startDir: string | null
  initialName?: string
  onPick: (path: string) => void
  onClose: () => void
}

export function FileDialog({ mode, startDir, initialName, onPick, onClose }: Props) {
  const [listing, setListing] = useState<DirListing | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [selected, setSelected] = useState<string | null>(null)
  const [name, setName] = useState(initialName ?? 'script.txt')

  async function go(dir: string | null, notice: string | null = null) {
    try {
      setListing(await api.listDir(dir))
      setSelected(null)
      setError(notice)
    } catch (e) {
      const message = e instanceof Error ? e.message : String(e)
      // Nothing shown yet: fall back to the home folder, and keep saying why.
      if (!listing && dir !== null) go(null, message)
      else setError(message)
    }
  }

  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(() => { go(startDir) }, [])

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => { if (e.key === 'Escape') onClose() }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [onClose])

  function save() {
    if (!listing) return
    let n = name.trim()
    if (!n) return
    if (!/\.(txt|md)$/i.test(n)) n += '.txt'
    const exists = listing.entries.some((e) => e.kind === 'file' && e.name === n)
    if (exists && !window.confirm(`${n} already exists. Replace it?`)) return
    onPick(`${listing.path}/${n}`)
  }

  const crumbs = listing ? listing.path.split('/').filter(Boolean) : []

  return (
    <div className="backdrop" onMouseDown={(e) => { if (e.target === e.currentTarget) onClose() }}>
      <div className="dialog" role="dialog" aria-label={mode === 'open' ? 'Open a Script' : 'Save the Script'}>
        <header>{mode === 'open' ? 'Open a Script' : 'Save the Script'}</header>
        <nav className="crumbs">
          {crumbs.map((c, i) => (
            <span key={i}>
              /<button onClick={() => go('/' + crumbs.slice(0, i + 1).join('/'))}>{c}</button>
            </span>
          ))}
        </nav>
        {error && <div className="dialog-error">{error}</div>}
        <div className="entries">
          {listing?.parent && (
            <button className="entry" onClick={() => go(listing.parent)}><span className="kind">↑</span>..</button>
          )}
          {listing?.entries.map((e) => (
            <button
              key={e.path}
              className={`entry ${selected === e.path ? 'selected' : ''}`}
              onClick={() => {
                if (e.kind === 'dir') go(e.path)
                else if (mode === 'open') setSelected(e.path)
                else setName(e.name)
              }}
              onDoubleClick={() => { if (e.kind === 'file' && mode === 'open') onPick(e.path) }}
            >
              <span className="kind">{e.kind === 'dir' ? '📁' : '📄'}</span>
              {e.name}
            </button>
          ))}
          {listing && listing.entries.length === 0 && <div className="empty">No folders or .txt / .md files here.</div>}
        </div>
        <footer>
          {mode === 'save' ? (
            <input value={name} onChange={(e) => setName(e.target.value)} aria-label="File name"
              onKeyDown={(e) => { if (e.key === 'Enter') save() }} autoFocus />
          ) : (
            <span className="spacer" />
          )}
          <button className="btn ghost" onClick={onClose}>Cancel</button>
          {mode === 'open' ? (
            <button className="btn primary" disabled={!selected} onClick={() => selected && onPick(selected)}>Open</button>
          ) : (
            <button className="btn primary" disabled={!name.trim() || !listing} onClick={save}>Save</button>
          )}
        </footer>
      </div>
    </div>
  )
}
