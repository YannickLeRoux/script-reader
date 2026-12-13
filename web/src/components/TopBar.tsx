interface Props {
  fileName: string | null
  edited: boolean
  onOpen: () => void
  onSave: () => void
  onSaveAs: () => void
  onNew: () => void
}

export function TopBar({ fileName, edited, onOpen, onSave, onSaveAs, onNew }: Props) {
  return (
    <header className="topbar">
      <div className="brand">
        <span className="logo" aria-hidden>▶</span>
        script-reader
      </div>
      <div className="file-state">
        <span className="file-name">{fileName ?? 'Scratch pad'}</span>
        {fileName && <span className={`badge ${edited ? 'edited' : 'saved'}`}>{edited ? 'edited' : 'saved'}</span>}
      </div>
      <div className="topbar-actions">
        <button className="btn ghost" onClick={onNew} title="Start a new scratch pad">New</button>
        <button className="btn" onClick={onOpen}>Open…</button>
        <button className="btn" onClick={onSave} title="Save (Ctrl+S)">Save</button>
        <button className="btn ghost" onClick={onSaveAs}>Save as…</button>
      </div>
    </header>
  )
}
