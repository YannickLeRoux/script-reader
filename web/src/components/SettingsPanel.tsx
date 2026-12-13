import { useState, type ReactNode } from 'react'
import type { Format, Overrides, Preset, Settings, Voice } from '../api'
import { commitNumber, isOverridden } from '../logic'
import { VoiceSelect } from './VoiceSelect'

export interface PreviewOption {
  value: string
  label: string
  disabled?: boolean
}

interface Props {
  settings: Settings
  overrides: Overrides
  onOverride: <K extends keyof Settings>(key: K, value: Settings[K] | undefined) => void
  presets: Preset[]
  voices: Voice[]
  previewTarget: string
  previewOptions: PreviewOption[]
  onPreviewTarget: (value: string) => void
  onPreview: () => void
  onGenerate: () => void
  canRender: boolean
  rendering: boolean
  onError: (message: string) => void
}

function Field({ label, value, modified, onReset, children }: {
  label: string
  value?: string
  modified: boolean
  onReset: () => void
  children: ReactNode
}) {
  return (
    <div className="field">
      <div className="field-label">
        <span>{label}</span>
        {modified && <span className="modified-dot" title="Changed here; overrides the Script header" />}
        {value && <span className="field-value">{value}</span>}
        {modified && (
          <button className="reset" onClick={onReset} title="Back to the Script's value" aria-label={`Reset ${label}`}>
            ↺
          </button>
        )}
      </div>
      {children}
    </div>
  )
}

function NumberSlider({ value, min, max, step, inputMax, onChange }: {
  value: number
  min: number
  max: number
  step: number
  inputMax: number
  onChange: (v: number) => void
}) {
  // What's being typed stays as typed; it is clamped and applied on Enter or leaving the box.
  const [draft, setDraft] = useState<string | null>(null)
  const commit = () => {
    if (draft === null) return
    const v = commitNumber(draft, min, inputMax)
    if (v !== null) onChange(v)
    setDraft(null)
  }
  return (
    <div className="slider-row">
      <input type="range" min={min} max={max} step={step} value={Math.min(value, max)}
        onChange={(e) => onChange(Number(e.target.value))} />
      <input type="number" min={min} max={inputMax} step={step} value={draft ?? String(value)}
        onChange={(e) => setDraft(e.target.value)}
        onBlur={commit}
        onKeyDown={(e) => {
          if (e.key === 'Enter') commit()
          if (e.key === 'Escape') setDraft(null)
        }} />
    </div>
  )
}

export function SettingsPanel(p: Props) {
  const { settings: s, overrides: o, onOverride } = p
  const mod = (k: keyof Settings) => isOverridden(k, o)
  return (
    <aside className="panel">
      <h2 className="panel-title">Settings</h2>

      <Field label="Preset" modified={mod('preset')} onReset={() => onOverride('preset', undefined)}>
        <select value={s.preset} onChange={(e) => onOverride('preset', e.target.value)}>
          {p.presets.map((pr) => (
            <option key={pr.name} value={pr.name}>
              {pr.name}{pr.origin === 'user' ? ' (yours)' : ''}
            </option>
          ))}
        </select>
      </Field>

      <Field label="Voice" modified={mod('narrator')} onReset={() => onOverride('narrator', undefined)}>
        <VoiceSelect voices={p.voices} value={s.narrator} speed={s.speed} disabled={p.rendering}
          onChange={(v) => onOverride('narrator', v)} onError={p.onError} />
      </Field>

      <Field label="Speed" value={s.speed.toFixed(2)} modified={mod('speed')} onReset={() => onOverride('speed', undefined)}>
        <NumberSlider value={s.speed} min={0.5} max={2} step={0.05} inputMax={2}
          onChange={(v) => onOverride('speed', Math.round(v * 100) / 100)} />
      </Field>

      <Field label="Paragraph gap" value={`${s.paragraph_gap.toFixed(1)} s`} modified={mod('paragraph_gap')}
        onReset={() => onOverride('paragraph_gap', undefined)}>
        <NumberSlider value={s.paragraph_gap} min={0} max={10} step={0.1} inputMax={60}
          onChange={(v) => onOverride('paragraph_gap', Math.round(v * 10) / 10)} />
      </Field>

      <Field label="Format" modified={mod('format')} onReset={() => onOverride('format', undefined)}>
        <div className="segmented" role="radiogroup">
          {(['mp3', 'wav'] as Format[]).map((f) => (
            <button key={f} role="radio" aria-checked={s.format === f}
              className={s.format === f ? 'on' : ''} onClick={() => onOverride('format', f)}>
              {f.toUpperCase()}
            </button>
          ))}
        </div>
      </Field>

      <div className="panel-divider" />

      <div className="field">
        <div className="field-label"><span>Preview</span></div>
        <select value={p.previewTarget} onChange={(e) => p.onPreviewTarget(e.target.value)}>
          {p.previewOptions.map((opt) => (
            <option key={opt.value} value={opt.value} disabled={opt.disabled}>{opt.label}</option>
          ))}
        </select>
      </div>

      <div className="actions">
        <button className="btn secondary" onClick={p.onPreview} disabled={!p.canRender}>▶ Preview</button>
        <button className="btn primary" onClick={p.onGenerate} disabled={!p.canRender}>Generate</button>
      </div>
    </aside>
  )
}
