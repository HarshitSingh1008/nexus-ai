import { useState } from 'react'
import type { CursorAccent, CursorMode, CursorSpeed, HudTelemetry, HudTheme } from '../types'

interface CommandPaletteProps {
  open: boolean
  telemetry: HudTelemetry | null
  visionWatch: boolean
  onClose: () => void
  onSubmitPrompt: (text: string) => void
  onSelectAudioDevice: (indexOrName: string) => void
  onTestVoice: () => void
  onUpdateHudConfig: (patch: Partial<{ theme: HudTheme; cursor_mode: CursorMode; cursor_speed: CursorSpeed; cursor_accent: CursorAccent }>) => void
}

const SLASH_TRIGGERS = [
  { cmd: '/ink', desc: 'Zero-click Ink Tutor annotation' },
  { cmd: '/mcp', desc: 'Inspect Lazy MCP Hub servers' },
  { cmd: '/checkpoint', desc: 'Start autonomous checkpoint loop' },
  { cmd: '/voice-test', desc: 'Test speaker output chime & voice' },
  { cmd: '/theme', desc: 'Cycle Obsidian / Monochrome / Frost' },
]

export function CommandPalette({
  open,
  telemetry,
  visionWatch,
  onClose,
  onSubmitPrompt,
  onSelectAudioDevice,
  onTestVoice,
  onUpdateHudConfig,
}: CommandPaletteProps) {
  const [query, setQuery] = useState('')
  const [mcpPopover, setMcpPopover] = useState(false)

  if (!open) return null

  const cfg = telemetry?.hud_config ?? {
    theme: 'cyber_cobalt' as HudTheme,
    cursor_mode: 'agent_cursor' as CursorMode,
    cursor_speed: 'balanced' as CursorSpeed,
    cursor_accent: 'skydive_cobalt' as CursorAccent,
  }

  const handleTrigger = (cmd: string) => {
    if (cmd === '/voice-test') {
      onTestVoice()
      return
    }
    if (cmd === '/theme') {
      const order: HudTheme[] = ['cyber_cobalt', 'crimson_sovereign', 'stealth_obsidian']
      const next = order[(order.indexOf(cfg.theme) + 1) % order.length]
      onUpdateHudConfig({ theme: next })
      return
    }
    if (cmd === '/mcp') {
      setMcpPopover((o) => !o)
      return
    }
    setQuery(cmd + ' ')
  }

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    const trimmed = query.trim()
    if (!trimmed) return
    if (trimmed === '/voice-test') {
      onTestVoice()
      setQuery('')
      return
    }
    if (trimmed === '/theme') {
      handleTrigger('/theme')
      setQuery('')
      return
    }
    onSubmitPrompt(trimmed)
    setQuery('')
    onClose()
  }

  return (
    <div className="palette-backdrop" onClick={onClose}>
      <div className="palette-card" onClick={(e) => e.stopPropagation()}>
        <form onSubmit={handleSubmit}>
          <input
            autoFocus
            className="palette-input"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Ask Nexus anything or type /ink, /mcp, /checkpoint, /voice-test, /theme…"
          />
        </form>

        <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6, padding: '8px 12px' }}>
          {SLASH_TRIGGERS.map((t) => (
            <button key={t.cmd} className="hud-btn" onClick={() => handleTrigger(t.cmd)} title={t.desc}>
              {t.cmd}
            </button>
          ))}
        </div>

        {mcpPopover && (
          <div style={{ padding: '6px 12px', borderTop: '1px solid var(--border-hairline)', fontSize: 11, color: 'var(--text-muted)' }}>
            <strong style={{ color: 'var(--text-primary)' }}>MCP Hub:</strong>{' '}
            {telemetry?.mcp_hub.servers.length
              ? telemetry.mcp_hub.servers.map((s) => `${s.name ?? 'server'} (${s.connected || s.ready ? 'ready' : 'idle'})`).join(' · ')
              : 'Lazy catalog ready (on-demand)'}
          </div>
        )}

        <div className="telemetry-footer">
          <button className="hud-btn" aria-label="Audio output device" onClick={() => {
            const devices = telemetry?.audio_devices ?? []
            if (!devices.length) return
            const current = devices.findIndex((device) => device.index === telemetry?.active_audio_device.index)
            onSelectAudioDevice(String(devices[(current + 1) % devices.length].index))
          }}>
            OUTPUT · {telemetry?.active_audio_device.name || 'SYSTEM DEFAULT'}
          </button>
          <button className="hud-btn" onClick={onTestVoice}>Test Voice</button>

          <span className="hud-chip" title="Active Gemini API key slot (zero raw keys)">
            KEY {telemetry?.key_pool.active_slot || 1}/{telemetry?.key_pool.total_slots || telemetry?.key_pool.slot_count || 1}
          </span>

          <button className="hud-chip" onClick={() => setMcpPopover((o) => !o)}>
            MCP {telemetry?.mcp_hub.ready ?? 0}/{telemetry?.mcp_hub.total ?? 0} Ready
          </button>

          <button className="hud-btn" aria-label="Cursor mode" onClick={() => onUpdateHudConfig({ cursor_mode: cfg.cursor_mode === 'agent_cursor' ? 'system_cursor' : 'agent_cursor' })}>
            {cfg.cursor_mode === 'agent_cursor' ? 'PARKED' : 'SYSTEM'}
          </button>
          <button className="hud-btn" aria-label="Action speed" onClick={() => {
            const order: CursorSpeed[] = ['slow', 'balanced', 'fast']
            onUpdateHudConfig({ cursor_speed: order[(order.indexOf(cfg.cursor_speed) + 1) % order.length] })
          }}>
            {cfg.cursor_speed.toUpperCase()}
          </button>
          <button className="hud-btn" aria-label="Cursor accent" onClick={() => onUpdateHudConfig({ cursor_accent: cfg.cursor_accent === 'sovereign_crimson' ? 'skydive_cobalt' : 'sovereign_crimson' })}>
            {cfg.cursor_accent === 'sovereign_crimson' ? 'CRIMSON' : 'COBALT'}
          </button>
          <button className="hud-btn" aria-label="HUD theme" onClick={() => handleTrigger('/theme')}>
            {cfg.theme.replaceAll('_', ' ').toUpperCase()}
          </button>

          <span style={{ marginLeft: 'auto', fontSize: 10 }}>
            {visionWatch ? 'EYE On' : 'EYE Off'}{telemetry?.phone_remote ? ' · Phone' : ''}
          </span>
        </div>
      </div>
    </div>
  )
}
