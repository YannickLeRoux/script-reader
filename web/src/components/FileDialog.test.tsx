// @vitest-environment jsdom
import { render, screen } from '@testing-library/react'
import { expect, test, vi } from 'vitest'
import * as api from '../api'
import { FileDialog } from './FileDialog'

vi.mock('../api', async (orig) => ({ ...(await orig<typeof import('../api')>()), listDir: vi.fn() }))

test('says why it fell back to the home folder', async () => {
  vi.mocked(api.listDir).mockImplementation(async (dir) => {
    if (dir) throw new api.ApiError(400, 'not a folder: /home/y/gone')
    return { path: '/home/y', parent: null, entries: [] }
  })
  render(<FileDialog mode="open" startDir="/home/y/gone" onPick={() => {}} onClose={() => {}} />)
  expect(await screen.findByText(/No folders/)).toBeTruthy()
  expect(screen.getByText(/not a folder: \/home\/y\/gone/)).toBeTruthy()
})
