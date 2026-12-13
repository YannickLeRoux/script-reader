import { expect, test } from 'vitest'
import { effective, isOverridden, sectionAt, selectionToLines, formatTime } from './logic'

const T = '# One\n\nFirst.\n\n# Two\n\nSecond.\n'

test('selectionToLines', () => {
  expect(selectionToLines(T, T.indexOf('First'), T.indexOf('First') + 3)).toEqual([3, 3])
  expect(selectionToLines(T, 0, T.indexOf('# Two'))).toEqual([1, 4])
  expect(selectionToLines(T, T.indexOf('# Two'), 0)).toEqual([1, 4])
  expect(selectionToLines(T, 5, 5)).toBeNull()
})

test('sectionAt', () => {
  expect(sectionAt(T, T.indexOf('Second'))).toBe('Two')
  expect(sectionAt(T, 0)).toBe('One')
  expect(sectionAt('Intro.\n# A\n', 0)).toBeNull()
})

test('effective', () => {
  const base = { preset: 'somatic', narrator: 'af_heart', speed: 0.8, paragraph_gap: 2.4, format: 'mp3' as const }
  expect(effective(base, { speed: 1.1 }).speed).toBe(1.1)
  expect(effective(base, {}).narrator).toBe('af_heart')
  expect(isOverridden('speed', {})).toBe(false)
  expect(isOverridden('speed', { speed: 0.9 })).toBe(true)
})

test('formatTime', () => {
  expect(formatTime(95)).toBe('1:35')
  expect(formatTime(3725)).toBe('1:02:05')
  expect(formatTime(4.4)).toBe('0:04')
})
