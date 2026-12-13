import type { RenderState } from '../useRender'
import { formatTime } from '../logic'

interface Props {
  state: RenderState
  downloadName: string
  canReroll: boolean
  onCancel: () => void
  onReroll: () => void
}

export function PlayerBar({ state: s, downloadName, canReroll, onCancel, onReroll }: Props) {
  const verb = s.kind === 'full' ? 'Generating' : 'Previewing'
  const running = s.phase === 'starting' || s.phase === 'running' || s.phase === 'assembling'
  const pct = s.total ? (s.n / s.total) * 100 : 0

  return (
    <footer className="player">
      {s.audioUrl && (
        <audio key={s.audioUrl} src={s.audioUrl} controls autoPlay={s.phase === 'done' && s.kind === 'preview'} />
      )}

      {running && (
        <>
          <div className="progress">
            <div className={`bar ${s.phase !== 'running' ? 'indeterminate' : ''}`}><i style={{ width: `${pct}%` }} /></div>
            <div className="meta">
              <strong>
                {s.phase === 'starting' && `${verb}… loading the voice`}
                {s.phase === 'running' && `${verb} ${s.n}/${s.total}${s.eta !== null ? ` · ${formatTime(s.eta)} left` : ''}`}
                {s.phase === 'assembling' && 'Assembling and normalising…'}
              </strong>
              {s.phase === 'running' && s.text && <span className="now">“{s.text}”</span>}
            </div>
          </div>
          <button className="btn danger" onClick={onCancel} disabled={s.phase !== 'running'}>Cancel</button>
        </>
      )}

      {s.phase === 'done' && (
        <>
          <span className="msg">
            {s.kind === 'full' ? 'Recording' : 'Preview'} ready · {formatTime(s.seconds ?? 0)}
            {s.outputPath && <> · saved to <span className="path">{s.outputPath}</span></>}
            {s.message && <span className="warn"> · {s.message}</span>}
          </span>
          {s.kind === 'preview' && canReroll && (
            <button className="btn" onClick={onReroll} title="A fresh reading of the same part">↻ Re-roll</button>
          )}
          {s.audioUrl && <a className="btn" href={s.audioUrl} download={downloadName}>Download</a>}
        </>
      )}

      {s.phase === 'cancelled' && <span className="msg">Cancelled. Lines already read are kept, so the next run picks up where this one stopped.</span>}
      {s.phase === 'error' && <span className="msg error">{s.message}</span>}
      {(s.phase === 'idle' || s.phase === 'attaching') && !s.audioUrl && <span className="idle">Nothing rendered yet. Preview a Section, or Generate the whole Script.</span>}
      {s.phase === 'idle' && s.audioUrl && <span className="msg" />}
    </footer>
  )
}
