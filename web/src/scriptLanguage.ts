import { HighlightStyle, StreamLanguage, syntaxHighlighting } from '@codemirror/language'
import { tags as t } from '@lezer/highlight'
import { HEADING } from './logic'

interface State {
  line: number
  inHeader: boolean
}

/** Highlighting for Scripts: the `---` header, `# Section` headings and `[marker]`s. */
const scriptStream = StreamLanguage.define<State>({
  name: 'script',
  startState: () => ({ line: 0, inHeader: false }),
  token(stream, state) {
    if (stream.sol()) {
      state.line += 1
      if (stream.match(/^---\s*$/)) {
        if (state.line === 1) state.inHeader = true
        else if (state.inHeader) state.inHeader = false
        return 'meta'
      }
      if (state.inHeader) {
        stream.skipToEnd()
        return 'meta'
      }
      if (HEADING.test(stream.string)) {
        stream.skipToEnd()
        return 'heading'
      }
    }
    if (state.inHeader) {
      stream.skipToEnd()
      return 'meta'
    }
    if (stream.match(/^\[[^\[\]\n]*\]/)) return 'keyword'
    stream.next()
    while (!stream.eol() && stream.peek() !== '[') stream.next()
    return null
  },
  blankLine(state) {
    state.line += 1
  },
})

const style = HighlightStyle.define([
  { tag: t.heading, color: '#8a6d00', fontWeight: '650' },
  { tag: t.keyword, color: '#3b5bdb', backgroundColor: '#eef1ff', borderRadius: '3px' },
  { tag: t.meta, color: '#8b8a85' },
])

export const scriptLanguage = [scriptStream, syntaxHighlighting(style)]
