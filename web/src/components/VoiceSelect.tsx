import { useRef, useState } from 'react'
import { ApiError, voiceSampleUrl, type Voice } from '../api'

interface Props {
  voices: Voice[]
  value: string
  speed: number
  disabled: boolean
  onChange: (id: string) => void
  onError: (message: string) => void
}

export function VoiceSelect({ voices, value, speed, disabled, onChange, onError }: Props) {
  const audio = useRef<HTMLAudioElement | null>(null)
  const [playing, setPlaying] = useState(false)
  const groups = [...new Set(voices.map((v) => v.language_label))]

  async function play() {
    if (playing) {
      audio.current?.pause()
      setPlaying(false)
      return
    }
    setPlaying(true)
    try {
      const res = await fetch(voiceSampleUrl(value, speed))
      if (!res.ok) {
        const body = await res.json().catch(() => null)
        throw new ApiError(res.status, body?.detail?.message ?? 'could not play the sample')
      }
      const url = URL.createObjectURL(await res.blob())
      audio.current = new Audio(url)
      audio.current.onended = () => setPlaying(false)
      await audio.current.play()
    } catch (e) {
      setPlaying(false)
      onError(e instanceof Error ? e.message : String(e))
    }
  }

  return (
    <div className="voice-row">
      <select value={value} onChange={(e) => onChange(e.target.value)}>
        {groups.map((g) => (
          <optgroup key={g} label={g}>
            {voices
              .filter((v) => v.language_label === g)
              .map((v) => (
                <option key={v.id} value={v.id}>
                  {v.id} · {v.gender} · {v.grade}
                </option>
              ))}
          </optgroup>
        ))}
      </select>
      <button
        className="btn icon"
        onClick={play}
        disabled={disabled && !playing}
        title={playing ? 'Stop sample' : 'Hear this voice'}
        aria-label={playing ? 'Stop sample' : 'Hear this voice'}
      >
        {playing ? '■' : '▶'}
      </button>
    </div>
  )
}
