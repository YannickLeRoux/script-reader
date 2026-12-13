// @vitest-environment jsdom
import { act, renderHook } from '@testing-library/react'
import { expect, test } from 'vitest'
import { usePersistentState } from './usePersistentState'

test('follows changes made in another tab', () => {
  localStorage.clear()
  const { result } = renderHook(() => usePersistentState('text', ''))
  act(() => {
    localStorage.setItem('script-reader:text', JSON.stringify('from the other tab'))
    window.dispatchEvent(new StorageEvent('storage', { key: 'script-reader:text', newValue: JSON.stringify('from the other tab') }))
  })
  expect(result.current[0]).toBe('from the other tab')
})
