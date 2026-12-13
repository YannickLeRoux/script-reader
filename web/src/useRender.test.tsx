// @vitest-environment jsdom
import { act, renderHook, waitFor } from '@testing-library/react'
import { beforeEach, expect, test, vi } from 'vitest'
import * as api from './api'
import { useRender } from './useRender'

vi.mock('./api', async (orig) => ({
  ...(await orig<typeof import('./api')>()),
  currentRender: vi.fn(),
  startRender: vi.fn(),
  followRender: vi.fn(() => () => {}),
}))

beforeEach(() => vi.clearAllMocks())

test('busy until we know whether a render is already running', async () => {
  let answer!: (v: null) => void
  vi.mocked(api.currentRender).mockReturnValue(new Promise((r) => { answer = r }))
  const { result } = renderHook(() => useRender())
  expect(result.current.busy).toBe(true)
  await act(async () => answer(null))
  expect(result.current.busy).toBe(false)
})

test('remembers the name of what it rendered, for the download', async () => {
  vi.mocked(api.currentRender).mockResolvedValue(null)
  vi.mocked(api.startRender).mockResolvedValue({ id: 'j1' })
  const { result } = renderHook(() => useRender())
  await waitFor(() => expect(result.current.busy).toBe(false))
  await act(() => result.current.start({ text: 'Hi.', overrides: {}, kind: 'full' }, 'example'))
  expect(result.current.state.name).toBe('example')
})

test('a reattached render has no known name', async () => {
  vi.mocked(api.currentRender).mockResolvedValue({ id: 'j2', kind: 'full' })
  const { result } = renderHook(() => useRender())
  await waitFor(() => expect(api.followRender).toHaveBeenCalled())
  expect(result.current.state.name).toBeNull()
})
