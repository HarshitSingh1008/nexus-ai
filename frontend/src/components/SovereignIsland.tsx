import { useEffect, useState } from 'react'
import type { AudioDataStore, State, ToolActivity } from '../types'

interface SovereignIslandProps {
  state: State
  connected: boolean
  micMuted: boolean
  speakerMuted: boolean
  toolEvents: ToolActivity[]
  statusNote: string
  onOpenPalette: () => void
  onToggleMic: () => void
  onToggleSpeaker: () => void
  onSteer: (text: string) => void
  onStop: () => void
}

export function SovereignIsland({
  state,
  connected,
  micMuted,
  speakerMuted,
  toolEvents,
  statusNote,
  onOpenPalette,
  onToggleMic,
  onToggleSpeaker,
  onSteer,
  onStop,
  audioDataRef,
}: SovereignIslandProps & { audioDataRef: React.MutableRefObject<AudioDataStore> }) {
  const [align, setAlign] = useState<'center' | 'left' | 'right'>('center')
  const [feedOpen, setFeedOpen] = useState(false)
  const [steerOpen, setSteerOpen] = useState(false)
  const [steerText, setSteerText] = useState('')
  const [bars, setBars] = useState<number[]>(() => Array(12).fill(0.15))

  const isActive = state !== 'idle' || toolEvents.some((t) => t.status === 'running')

  useEffect(() => {
    const store = audioDataRef.current
    const listener = (bins: number[]) => {
      const next = Array.from({ length: 12 }, (_, i) => {
        const v = bins[Math.min(bins.length - 1, i * 3)] ?? 0.1
        return Math.max(0.15, Math.min(1, v))
      })
      setBars(next)
    }
    store.listeners.add(listener)
    return () => { store.listeners.delete(listener) }
  }, [audioDataRef])

  const lastTool = toolEvents[toolEvents.length - 1]
  const modeLabel =
    state === 'listening' ? 'VOICE • Listening'
      : state === 'speaking' ? 'VOICE • Speaking'
        : state === 'thinking' ? `THINKING${lastTool ? ` • ${lastTool.tool}` : ''}`
          : state === 'error' ? 'ERROR'
            : connected ? 'NEXUS • Ready' : 'OFFLINE'

  const alignStyle: React.CSSProperties =
    align === 'left' ? { alignSelf: 'flex-start' }
      : align === 'right' ? { alignSelf: 'flex-end' }
        : { alignSelf: 'center' }

  const cycleCorner = () => {
    setAlign((prev) => (prev === 'center' ? 'right' : prev === 'right' ? 'left' : 'center'))
  }

  return (
    <div style={{ width: '100%', display: 'flex', flexDirection: 'column', alignItems: align === 'left' ? 'flex-start' : align === 'right' ? 'flex-end' : 'center' }}>
      <div className={`sovereign-island ${isActive ? 'active' : 'idle'}`} style={alignStyle}>
        <span
          className={`status-dot ${state}`}
          title="Double-click to dock corner"
          onDoubleClick={cycleCorner}
        />

        {isActive ? (
          <>
            {(state === 'listening' || state === 'speaking') ? (
              <div className="wave-bars" aria-label="Live audio waveform">
                {bars.map((b, i) => (
                  <div key={i} className="wave-bar" style={{ height: `${Math.round(4 + b * 14)}px` }} />
                ))}
              </div>
            ) : null}
            <button className="hud-chip" onClick={() => setFeedOpen((o) => !o)} title="Toggle live execution feed">
              {modeLabel}
            </button>
            <div style={{ flex: 1 }} />
            <button className="hud-btn" onClick={() => setSteerOpen((o) => !o)}>Steer</button>
            <button className={`hud-btn ${micMuted ? 'muted' : ''}`} onClick={onToggleMic}>
              {micMuted ? 'Mic Off' : 'Mic'}
            </button>
            <button className={`hud-btn ${speakerMuted ? 'muted' : ''}`} onClick={onToggleSpeaker}>
              {speakerMuted ? 'Muted' : 'Speaker'}
            </button>
            <button className="hud-btn crimson" onClick={onStop}>Stop (Esc×2)</button>
          </>
        ) : (
          <>
            <button
              onClick={onOpenPalette}
              style={{ background: 'transparent', border: 'none', color: 'var(--text-primary)', fontSize: 11, fontWeight: 500, cursor: 'pointer', padding: 0 }}
            >
              {statusNote || modeLabel}
            </button>
            <span style={{ fontSize: 10, color: 'var(--text-muted)' }}>Alt+D</span>
          </>
        )}
      </div>

      {steerOpen && isActive && (
        <form
          className="exec-feed"
          style={{ display: 'flex', gap: 6 }}
          onSubmit={(e) => {
            e.preventDefault()
            if (steerText.trim()) {
              onSteer(steerText.trim())
              setSteerText('')
              setSteerOpen(false)
            }
          }}
        >
          <input
            autoFocus
            value={steerText}
            onChange={(e) => setSteerText(e.target.value)}
            placeholder="Redirect Nexus mid-turn…"
            style={{ flex: 1, background: 'var(--bg-elevated)', border: '1px solid var(--border-hairline)', borderRadius: 6, padding: '4px 8px', color: 'var(--text-primary)', fontSize: 11, outline: 'none' }}
          />
          <button type="submit" className="hud-btn">Send</button>
        </form>
      )}

      {feedOpen && (
        <div className="exec-feed nexus-scroll">
          <div style={{ fontSize: 10, color: 'var(--text-muted)', marginBottom: 6, display: 'flex', justifyContent: 'space-between' }}>
            <span>LIVE EXECUTION FEED</span>
            <button className="hud-btn" style={{ padding: '1px 6px', fontSize: 10 }} onClick={onOpenPalette}>Palette</button>
          </div>
          {toolEvents.length === 0 ? (
            <div style={{ fontSize: 11, color: 'var(--text-muted)' }}>No tool calls in current turn.</div>
          ) : (
            toolEvents.map((ev, i) => (
              <div key={`${ev.tool}-${i}`} style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '3px 0', fontSize: 11, borderBottom: '1px solid var(--border-hairline)' }}>
                <span>{ev.tool}</span>
                <span style={{ color: ev.status === 'error' ? '#f87171' : ev.status === 'success' ? 'var(--accent-ink)' : 'var(--text-muted)' }}>
                  {ev.status}{typeof ev.duration_ms === 'number' ? ` · ${Math.round(ev.duration_ms)}ms` : ''}
                </span>
              </div>
            ))
          )}
        </div>
      )}
    </div>
  )
}
