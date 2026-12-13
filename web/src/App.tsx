import { useCallback, useEffect, useState } from 'react'
import * as api from './api'
import type { CheckResult, Overrides, Preset, Settings, Voice } from './api'
import { SettingsPanel } from './components/SettingsPanel'
import { TopBar } from './components/TopBar'
import { Editor } from './components/Editor'
import { effective, formatTime } from './logic'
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
  const [, setSelection] = useState({ from: 0, to: 0, cursor: 0 })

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

  return (
    <div className="app">
      <TopBar fileName={null} edited={false} onOpen={() => {}} onSave={() => {}} onSaveAs={() => {}} onNew={() => {}} />
      <div>{banner && <div className="banner"><span>{banner}</span><button onClick={() => setBanner(null)} aria-label="Dismiss">×</button></div>}</div>
      <main className="main">
        <div className="editor-wrap">
          <Editor value={text} onChange={setText} error={checked && !checked.ok ? checked.error : null}
            onSelection={(from, to, cursor) => setSelection({ from, to, cursor })} />
          <StatusLine checked={checked} />
        </div>
        <SettingsPanel settings={settings} overrides={overrides} onOverride={onOverride} presets={presets} voices={voices}
          previewTarget="" previewOptions={[]} onPreviewTarget={() => {}} onPreview={() => {}} onGenerate={() => {}}
          canRender={false} rendering={false} onError={setBanner} />
      </main>
      <footer className="player"><span className="idle">Nothing rendered yet.</span></footer>
    </div>
  )
}
