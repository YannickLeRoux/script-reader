import { useCallback, useEffect, useMemo, useState } from 'react'
import * as api from './api'
import type { CheckResult, Overrides, Preset, Settings, Voice } from './api'
import { SettingsPanel } from './components/SettingsPanel'
import { TopBar } from './components/TopBar'
import { Editor } from './components/Editor'
import { FileDialog } from './components/FileDialog'
import { PlayerBar } from './components/PlayerBar'
import type { PreviewOption } from './components/SettingsPanel'
import { effective, formatTime, sectionAt, selectionToLines } from './logic'
import { useRender } from './useRender'
import { usePersistentState } from './usePersistentState'

const DEFAULT_SETTINGS: Settings = { preset: 'default', narrator: 'af_heart', speed: 1, paragraph_gap: 1.7, format: 'mp3' }

function StatusLine({ checked }: { checked: CheckResult | null }) {
  if (!checked) return <div className="status-line">Checking…</div>
  if (!checked.ok) {
    const { line, message } = checked.error
    return <div className="status-line error">{line === null ? message : `Line ${line}: ${message}`}</div>
  }
  if (checked.segments === 0) return <div className="status-line">Nothing to read yet.</div>
  const lines = `${checked.segments} line${checked.segments === 1 ? '' : 's'}`
  return (
    <div className="status-line">
      ✓ About {formatTime(checked.estimate_seconds)} long · {lines} · {checked.cached} already rendered
      {checked.sections.length > 0 && ` · ${checked.sections.length} sections`}
    </div>
  )
}

export default function App() {
  const [text, setText] = usePersistentState('text', '')
  const [overrides, setOverrides] = usePersistentState<Overrides>('overrides', {})
  const [voices, setVoices] = useState<Voice[]>([])
  const [presets, setPresets] = useState<Preset[]>([])
  const [checked, setChecked] = useState<CheckResult | null>(null)
  const [base, setBase] = useState<Settings>(DEFAULT_SETTINGS)
  const [banner, setBanner] = useState<string | null>(null)
  const [openPath, setOpenPath] = usePersistentState<string | null>('openPath', null)
  const [savedText, setSavedText] = usePersistentState('savedText', '')
  const [dialog, setDialog] = useState<'open' | 'save' | null>(null)
  const [selection, setSelection] = useState({ from: 0, to: 0, cursor: 0 })

  useEffect(() => {
    Promise.all([api.getVoices(), api.getPresets()])
      .then(([v, p]) => { setVoices(v); setPresets(p) })
      .catch((e) => setBanner(e.message))
  }, [])

  useEffect(() => {
    const t = setTimeout(() => {
      api.check(text, overrides).then((r) => {
        setChecked(r)
        if (r.ok) setBase(r.settings)
      }).catch((e) => setBanner(e.message))
    }, 500)
    return () => clearTimeout(t)
  }, [text, overrides])

  const onOverride = useCallback(<K extends keyof Settings>(key: K, value: Settings[K] | undefined) => {
    const next = { ...overrides }
    if (value === undefined) delete next[key]
    else next[key] = value
    setOverrides(next)
  }, [overrides, setOverrides])

  const settings = effective(base, overrides)
  const edited = openPath ? text !== savedText : text.trim() !== ''
  const baseName = (p: string) => p.slice(p.lastIndexOf('/') + 1)
  const dirName = (p: string) => p.slice(0, p.lastIndexOf('/')) || '/'
  const stem = openPath ? baseName(openPath).replace(/\.[^.]+$/, '') : 'recording'

  const fail = (e: unknown) => setBanner(e instanceof Error ? e.message : String(e))
  const confirmDiscard = () => !edited || window.confirm(openPath
    ? `You have unsaved changes to ${baseName(openPath)}. Discard them?`
    : 'Discard the text in the scratch pad?')

  async function openFile(path: string) {
    setDialog(null)
    try {
      const f = await api.readFile(path)
      setText(f.text); setSavedText(f.text); setOpenPath(f.path); setBanner(null)
    } catch (e) { fail(e) }
  }

  async function saveTo(path: string) {
    setDialog(null)
    try {
      const r = await api.writeFile(path, text)
      setOpenPath(r.path); setSavedText(text); setBanner(null)
    } catch (e) { fail(e) }
  }

  const save = () => (openPath ? saveTo(openPath) : setDialog('save'))

  function newScratch() {
    if (!confirmDiscard()) return
    setText(''); setSavedText(''); setOpenPath(null)
  }

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 's') {
        e.preventDefault()
        if (e.shiftKey) setDialog('save')
        else save()
      }
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  })

  useEffect(() => {
    if (!openPath || !edited) return
    const warn = (e: BeforeUnloadEvent) => { e.preventDefault() }
    window.addEventListener('beforeunload', warn)
    return () => window.removeEventListener('beforeunload', warn)
  }, [openPath, edited])
  const render = useRender()
  const [previewChoice, setPreviewChoice] = useState<string | null>(null)

  const sections = checked?.ok ? checked.sections : []
  const selLines = selectionToLines(text, selection.from, selection.to)
  const previewOptions: PreviewOption[] = useMemo(() => [
    ...(sections.length ? sections.map((n) => ({ value: `section:${n}`, label: n })) : [{ value: 'all', label: 'Whole script' }]),
    { value: 'selection', label: selLines ? `Selected text (lines ${selLines[0]}–${selLines[1]})` : 'Selected text (select some first)', disabled: !selLines },
  ], [sections, selLines])
  const cursorSection = sectionAt(text, selection.cursor)
  const autoTarget = cursorSection && sections.includes(cursorSection) ? `section:${cursorSection}` : previewOptions[0].value
  const valid = (v: string | null) => v !== null && previewOptions.some((o) => o.value === v && !o.disabled)
  const previewTarget = valid(previewChoice) ? previewChoice! : autoTarget

  const canRender = !!checked?.ok && checked.segments > 0 && !render.busy

  function onPreview() {
    const where = previewTarget === 'selection' && selLines ? { lines: selLines }
      : previewTarget.startsWith('section:') ? { section: previewTarget.slice(8) } : {}
    render.start({ text, overrides, kind: 'preview', ...where }, stem)
  }

  function onGenerate() {
    render.start({ text, overrides, kind: 'full', ...(openPath ? { path: openPath } : {}) }, stem)
  }

  return (
    <div className="app">
      <TopBar fileName={openPath ? baseName(openPath) : null} edited={edited}
        onOpen={() => { if (confirmDiscard()) setDialog('open') }} onSave={save} onSaveAs={() => setDialog('save')} onNew={newScratch} />
      <div>{banner && <div className="banner"><span>{banner}</span><button onClick={() => setBanner(null)} aria-label="Dismiss">×</button></div>}</div>
      <main className="main">
        <div className="editor-wrap">
          <Editor value={text} onChange={setText} error={checked && !checked.ok ? checked.error : null}
            onSelection={(from, to, cursor) => setSelection({ from, to, cursor })} />
          <StatusLine checked={checked} />
        </div>
        <SettingsPanel settings={settings} overrides={overrides} onOverride={onOverride} presets={presets} voices={voices}
          previewTarget={previewTarget} previewOptions={previewOptions} onPreviewTarget={setPreviewChoice}
          onPreview={onPreview} onGenerate={onGenerate} canRender={canRender} rendering={render.busy} onError={setBanner} />
      </main>
      <PlayerBar state={render.state} downloadName={`${render.state.name ?? 'recording'}.${render.state.format ?? settings.format}`}
        canReroll={render.canReroll} onCancel={render.cancel} onReroll={render.reroll} />
      {dialog && (
        <FileDialog mode={dialog} startDir={openPath ? dirName(openPath) : null}
          initialName={openPath ? baseName(openPath) : undefined}
          onPick={dialog === 'open' ? openFile : saveTo} onClose={() => setDialog(null)} />
      )}
    </div>
  )
}
