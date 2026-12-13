// @vitest-environment jsdom
import { act, fireEvent, render, screen } from '@testing-library/react'
import { expect, test, vi } from 'vitest'
import { VoiceSelect } from './VoiceSelect'

test('the sample stops and its memory is freed when the panel goes away', async () => {
  const pause = vi.fn()
  class FakeAudio { onended: (() => void) | null = null; play = vi.fn(async () => {}); pause = pause; src: string; constructor(src: string) { this.src = src } }
  vi.stubGlobal('Audio', FakeAudio)
  vi.stubGlobal('fetch', vi.fn(async () => new Response(new Blob(['RIFF']), { status: 200 })))
  URL.createObjectURL = vi.fn(() => 'blob:sample')
  URL.revokeObjectURL = vi.fn()
  const voices = [{ id: 'af_heart', language: 'a', language_label: 'English (US)', gender: 'female' as const, grade: 'A' }]
  const { unmount } = render(<VoiceSelect voices={voices} value="af_heart" speed={1} disabled={false} onChange={() => {}} onError={() => {}} />)
  await act(async () => { fireEvent.click(screen.getByLabelText('Hear this voice')) })
  unmount()
  expect(pause).toHaveBeenCalled()
  expect(URL.revokeObjectURL).toHaveBeenCalledWith('blob:sample')
})
