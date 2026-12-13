import { useEffect, useState } from 'react'

/** State that survives a reload: JSON in localStorage under `script-reader:<key>`. */
export function usePersistentState<T>(key: string, initial: T): [T, (v: T) => void] {
  const storageKey = `script-reader:${key}`
  const [value, setValue] = useState<T>(() => {
    try {
      const raw = localStorage.getItem(storageKey)
      return raw === null ? initial : (JSON.parse(raw) as T)
    } catch {
      return initial
    }
  })
  useEffect(() => {
    localStorage.setItem(storageKey, JSON.stringify(value))
  }, [storageKey, value])
  // Another tab changed it: follow, so tabs show the same text instead of silently overwriting each other.
  useEffect(() => {
    const onStorage = (e: StorageEvent) => {
      if (e.key !== storageKey || e.newValue === null) return
      try {
        setValue(JSON.parse(e.newValue) as T)
      } catch {
        /* ignore values we can't read */
      }
    }
    window.addEventListener('storage', onStorage)
    return () => window.removeEventListener('storage', onStorage)
  }, [storageKey])
  return [value, setValue]
}
