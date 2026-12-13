import { EditorState } from '@codemirror/state'
import { EditorView, keymap, lineNumbers, drawSelection, highlightActiveLine, placeholder } from '@codemirror/view'
import { defaultKeymap, history, historyKeymap, indentWithTab } from '@codemirror/commands'
import { linter, lintGutter, setDiagnostics, type Diagnostic } from '@codemirror/lint'
import { useEffect, useRef } from 'react'
import type { ScriptProblem } from '../api'
import { scriptLanguage } from '../scriptLanguage'

interface Props {
  value: string
  onChange: (text: string) => void
  error: ScriptProblem | null
  onSelection: (from: number, to: number, cursor: number) => void
}

const theme = EditorView.theme({
  '&': { height: '100%', fontSize: '13.5px' },
  '.cm-scroller': { fontFamily: 'var(--mono)', lineHeight: '1.7' },
  '.cm-content': { padding: '12px 0' },
  '.cm-line': { padding: '0 14px 0 6px' },
  '.cm-gutters': { background: 'transparent', border: 'none', color: '#b3b0a8' },
  '.cm-activeLine': { background: '#faf9f6' },
  '&.cm-focused': { outline: 'none' },
  '.cm-selectionBackground, &.cm-focused .cm-selectionBackground': { background: '#d9e1ff !important' },
  '.cm-lintRange-error': { backgroundImage: 'none', background: '#fff0f0' },
  '.cm-placeholder': { color: '#a9a69e' },
})

function diagnostics(state: EditorState, error: ScriptProblem | null): Diagnostic[] {
  if (!error || error.line === null || error.line < 1 || error.line > state.doc.lines) return []
  const line = state.doc.line(error.line)
  return [{ from: line.from, to: Math.max(line.to, line.from), severity: 'error', message: error.message }]
}

export function Editor({ value, onChange, error, onSelection }: Props) {
  const host = useRef<HTMLDivElement>(null)
  const view = useRef<EditorView | null>(null)
  const callbacks = useRef({ onChange, onSelection })
  callbacks.current = { onChange, onSelection }

  useEffect(() => {
    const v = new EditorView({
      parent: host.current!,
      state: EditorState.create({
        doc: value,
        extensions: [
          lineNumbers(),
          history(),
          drawSelection(),
          highlightActiveLine(),
          EditorView.lineWrapping,
          keymap.of([...defaultKeymap, ...historyKeymap, indentWithTab]),
          placeholder('Paste or write a Script here…  (# Section, [pause 20s], [speed 0.9])'),
          scriptLanguage,
          linter(null),
          lintGutter(),
          theme,
          EditorView.updateListener.of((u) => {
            if (u.docChanged) callbacks.current.onChange(u.state.doc.toString())
            if (u.docChanged || u.selectionSet) {
              const s = u.state.selection.main
              callbacks.current.onSelection(s.from, s.to, s.head)
            }
          }),
        ],
      }),
    })
    view.current = v
    return () => v.destroy()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  // Replace the document when it changes from outside (Open, New).
  useEffect(() => {
    const v = view.current
    if (v && v.state.doc.toString() !== value) {
      v.dispatch({ changes: { from: 0, to: v.state.doc.length, insert: value } })
    }
  }, [value])

  useEffect(() => {
    const v = view.current
    if (v) v.dispatch(setDiagnostics(v.state, diagnostics(v.state, error)))
  }, [error, value])

  return <div className="editor" ref={host} />
}
