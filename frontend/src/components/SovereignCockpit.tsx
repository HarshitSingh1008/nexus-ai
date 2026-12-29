// NEXUS AI v6.9 Sovereign Cockpit
import { useEffect, useRef, useState } from 'react'
import type { FormEvent } from 'react'
import type {
  CursorAccent,
  CursorMode,
  CursorSpeed,
  HudTelemetry,
  HudTheme,
  PendingApproval,
  McpServer,
  State,
  SubtitleUpdate,
  SystemTelemetry,
  ToolActivity,
} from '../types'

const THEMES: Array<{ id: HudTheme; label: string }> = [
  { id: 'cyber_cobalt', label: 'COBALT' },
  { id: 'crimson_sovereign', label: 'CRIMSON' },
  { id: 'stealth_obsidian', label: 'STEALTH' },
]

const PREVIEW_SERVERS = ['github', 'context7', 'notion', 'google_workspace', 'serena', 'blender', 'sqlite', 'postgres']

interface Props {
  state: State
  connected: boolean
  preview: SystemTelemetry
  systemTelemetry: SystemTelemetry | null
  telemetry: HudTelemetry | null
  subtitle: SubtitleUpdate | null
  tools: ToolActivity[]
  approvals: PendingApproval[]
  theme: HudTheme
  visionWatch: boolean
  stealthEnabled: boolean
  deleteGateEnabled: boolean
  maximized: boolean
  subtitlesEnabled: boolean
  dropped: boolean
  onTheme: (theme: HudTheme) => void
  onHudConfig: (patch: Partial<{ cursor_mode: CursorMode; cursor_speed: CursorSpeed; cursor_accent: CursorAccent }>) => void
  onCommand: (text: string) => void
  onControl: (action: string) => void
  onMicToggle: () => void
  onDrop: () => void
  onRecall: () => void
  onMinimize: () => void
  onToggleMaximize: () => void
  onClose: () => void
  onApproval: (id: string, decision: 'approve' | 'deny') => void
  onToggleVision: () => void
  onToggleStealth: () => void
  onToggleSubtitles: () => void
  onSelectAudio: (device: string) => void
  onTestVoice: () => void
}

function Gauge({ value, total, label, color, detail }: { value: number; total: number; label: string; color: string; detail: string }) {
  const progress = total > 0 ? Math.max(0, Math.min(1, value / total)) : 0
  return (
    <div className="metric-gauge">
      <svg viewBox="0 0 100 100" aria-hidden="true">
        <circle className="gauge-track" cx="50" cy="50" r="41" />
        <circle className="gauge-progress" cx="50" cy="50" r="41" stroke={color} strokeDasharray={`${progress * 258} 258`} />
        <circle className="gauge-inner" cx="50" cy="50" r="32" />
        <text x="50" y="48" textAnchor="middle" className="gauge-value">{detail}</text>
        <text x="50" y="63" textAnchor="middle" className="gauge-label">{label}</text>
      </svg>
    </div>
  )
}

function Reactor({ state, engine, activeSlot, totalSlots, onClick }: { state: State; engine: string; activeSlot: number; totalSlots: number; onClick: () => void }) {
  const label = state === 'idle' ? 'STANDBY' : state.toUpperCase()
  return (
    <button className={`reactor ${state}`} onClick={onClick} aria-label="Toggle microphone listening">
      <svg viewBox="0 0 300 300" aria-hidden="true">
        <defs>
          <filter id="reactor-glow"><feGaussianBlur stdDeviation="3.5" result="blur" /><feMerge><feMergeNode in="blur" /><feMergeNode in="SourceGraphic" /></feMerge></filter>
        </defs>
        <circle className="reactor-halo" cx="150" cy="150" r="134" />
        <circle className="reactor-ring rotate-slow" cx="150" cy="150" r="119" strokeDasharray="2 8" />
        <circle className="reactor-ring rotate-reverse" cx="150" cy="150" r="105" strokeDasharray="42 10 8 10" filter="url(#reactor-glow)" />
        <circle className="reactor-ring reactor-segments" cx="150" cy="150" r="91" strokeDasharray="5 4" />
        <circle className="reactor-core-ring" cx="150" cy="150" r="72" />
        {Array.from({ length: 48 }, (_, i) => {
          const angle = (i * Math.PI * 2) / 48
          const inner = i % 4 === 0 ? 123 : 128
          const outer = 136
          return <line key={i} x1={150 + Math.cos(angle) * inner} y1={150 + Math.sin(angle) * inner} x2={150 + Math.cos(angle) * outer} y2={150 + Math.sin(angle) * outer} className="reactor-tick" />
        })}
        <text x="150" y="138" textAnchor="middle" className="reactor-state">{label}</text>
        <text x="150" y="160" textAnchor="middle" className="reactor-engine">{engine.toUpperCase()}</text>
        <text x="150" y="184" textAnchor="middle" className="reactor-key">KEY {activeSlot || '—'} / {totalSlots}</text>
      </svg>
      <span className="reactor-hit-label">TAP TO LISTEN</span>
    </button>
  )
}

function AudioSpline({ mic, speaker }: { mic: number; speaker: number }) {
  const canvasRef = useRef<HTMLCanvasElement>(null)
  useEffect(() => {
    const canvas = canvasRef.current
    if (!canvas) return
    const ctx = canvas.getContext('2d')
    if (!ctx) return
    let frame = 0
    let raf = 0
    const draw = () => {
      const rect = canvas.getBoundingClientRect()
      const dpr = window.devicePixelRatio || 1
      const width = Math.max(1, Math.floor(rect.width * dpr))
      const height = Math.max(1, Math.floor(rect.height * dpr))
      if (canvas.width !== width || canvas.height !== height) {
        canvas.width = width
        canvas.height = height
      }
      ctx.clearRect(0, 0, width, height)
      const values = [
        { level: mic, color: '#38BDF8', offset: 0 },
        { level: speaker, color: '#2563EB', offset: 2.4 },
      ]
      for (const wave of values) {
        ctx.beginPath()
        for (let x = 0; x <= width; x += 3) {
          const progress = x / width
          const amplitude = (5 + wave.level * height * 0.24) * dpr
          const y = height * 0.5 + Math.sin(progress * 10 + frame * 0.035 + wave.offset) * amplitude * Math.sin(progress * Math.PI)
          if (x === 0) ctx.moveTo(x, y)
          else ctx.lineTo(x, y)
        }
        ctx.strokeStyle = wave.color
        ctx.lineWidth = 1.6 * dpr
        ctx.shadowColor = wave.color
        ctx.shadowBlur = (8 + wave.level * 14) * dpr
        ctx.globalAlpha = 0.55 + Math.min(wave.level, 0.45)
        ctx.stroke()
        ctx.globalAlpha = 1
        ctx.shadowBlur = 0
      }
      frame += 1
      raf = requestAnimationFrame(draw)
    }
    draw()
    return () => cancelAnimationFrame(raf)
  }, [mic, speaker])
  return <canvas ref={canvasRef} className="audio-spline" aria-label="Live microphone and speaker waveform" />
}

export function SovereignCockpit(props: Props) {
  const [command, setCommand] = useState('')
  const [audioOpen, setAudioOpen] = useState(false)
  const [selectedMcp, setSelectedMcp] = useState<McpServer | null>(null)
  const [idleShowLoad, setIdleShowLoad] = useState(false)
  const live = props.systemTelemetry ?? props.preview
  const hud = props.telemetry
  const servers: McpServer[] = hud?.mcp_hub?.servers?.length
    ? hud.mcp_hub.servers
    : PREVIEW_SERVERS.map((name, index) => ({ id: name, name, status: index < 6 ? 'ready' : 'needs_auth', transport: name === 'github' || name === 'notion' || name === 'context7' ? 'http' : 'stdio' }))
  const mcpReady = hud?.mcp_hub?.ready_count ?? hud?.mcp_hub?.ready ?? (props.connected ? 0 : 6)
  const mcpTotal = hud?.mcp_hub?.total_count ?? hud?.mcp_hub?.total ?? 8
  const runningMcp = servers.filter((server) => server.status === 'running').length
  const tp = live.task_progress ?? {
    active: false,
    phase: 'IDLE' as const,
    step_current: 0,
    step_total: 0,
    current_tool: '',
    label: 'READY',
    can_abort: false,
    cpu_pct: 0,
    ram_pct: 0,
  }
  const executionActive = tp.active || props.state === 'thinking' || props.tools.some((tool) => tool.status === 'running')
  const taskPhase = executionActive ? (tp.phase === 'IDLE' ? 'EXECUTING' : tp.phase) : tp.phase
  const totalSteps = Math.max(1, tp.step_total || tp.step_current || 1)
  const stepRatio = executionActive ? Math.max(0.12, Math.min(1, (tp.step_current || 1) / totalSteps)) : (taskPhase === 'VERIFIED' ? 1 : 0.25)
  const ringMain = executionActive
    ? (tp.step_current > 0 ? `STEP ${String(tp.step_current).padStart(2, '0')} / ${String(totalSteps).padStart(2, '0')}` : taskPhase)
    : taskPhase === 'VERIFIED'
      ? 'VERIFIED'
      : taskPhase === 'FAILED'
        ? 'FAILED'
        : idleShowLoad
          ? `${Math.round(tp.cpu_pct ?? 0)}% · ${Math.round(tp.ram_pct ?? 0)}%`
          : 'READY'
  const ringSub = executionActive
    ? (tp.current_tool ? tp.current_tool.replaceAll('_', ' ').toUpperCase() : (tp.label || 'RUNNING'))
    : taskPhase === 'VERIFIED'
      ? `${tp.step_current || 0} STEPS`
      : idleShowLoad
        ? 'CPU · RAM'
        : 'TASK ENGINE'
  const cfg = hud?.hud_config ?? {
    cursor_mode: 'agent_cursor' as CursorMode,
    cursor_speed: 'balanced' as CursorSpeed,
    cursor_accent: 'skydive_cobalt' as CursorAccent,
    theme: props.theme,
  }

  const submitCommand = (event: FormEvent) => {
    event.preventDefault()
    const text = command.trim()
    if (!text) return
    props.onCommand(text)
    setCommand('')
  }

  if (props.dropped) {
    return (
      <div className="desktop-return">
        <span className="connection-dot connected" />
        <span>SKYDIVE OVERLAY ACTIVE</span>
        <button className="mini-action" onClick={props.onRecall}>RECALL COCKPIT · ALT+D</button>
      </div>
    )
  }

  return (
    <main className="cockpit">
      <header className="topbar">
        <div className="brand-lockup pywebview-drag-region"><span className={`connection-dot ${props.connected ? 'connected' : ''}`} /><strong>NEXUS AI</strong><span>// v6.7 SOVEREIGN COCKPIT</span>{!props.connected && <b className="preview-tag">PREVIEW</b>}</div>
        <div className="target-readout pywebview-drag-region">DUAL-BRAIN ONLINE <i /> ZERO-CAPTURE OVERLAY</div>
        <div className="top-actions">
          <div className="theme-switch" aria-label="Cockpit theme">
            {THEMES.map((item) => <button key={item.id} className={props.theme === item.id ? 'selected' : ''} onClick={() => props.onTheme(item.id)}>{item.label}</button>)}
          </div>
          <button className="icon-action voice-check" onClick={props.onTestVoice} title="Test voice output">♫ <span>VOICE CHECK</span></button>
          <button className="icon-action" onClick={props.onDrop} title="Drop to Desktop (Alt+D)">↘ <span>DROP TO DESKTOP</span></button>
          <button className="minimize-action" onClick={props.onMinimize} aria-label="Minimize cockpit" title="Minimize to taskbar">—</button>
          <button className="maximize-action" onClick={props.onToggleMaximize} aria-label={props.maximized ? 'Restore window' : 'Maximize window'} title={props.maximized ? 'Restore down' : 'Maximize'}>{props.maximized ? '❐' : '☐'}</button>
          <button className="close-action" onClick={props.onClose} aria-label="Close cockpit">×</button>
        </div>
      </header>

      <section className="cockpit-grid">
        <div className="column left-column">
          <section className="hud-panel audio-panel chamfer">
            <div className="panel-heading"><span>01 / AUDIO SPECTRUM</span><span className="live-mark">{props.connected ? 'LIVE' : 'AMBIENT'}</span></div>
            <AudioSpline mic={live.audio_rms.mic} speaker={live.audio_rms.speaker} />
            <div className="audio-controls">
              <div className="custom-select-wrap">
                <button className="glass-select" onClick={() => setAudioOpen((open) => !open)} aria-expanded={audioOpen}>
                  <span>OUTPUT · {hud?.active_audio_device?.name || 'SYSTEM DEFAULT'}</span><b>⌄</b>
                </button>
                {audioOpen && <div className="popover-list">{hud?.audio_devices?.length ? hud.audio_devices.map((device) => <button key={device.index} onClick={() => { props.onSelectAudio(String(device.index)); setAudioOpen(false) }}>{device.name}{device.is_default ? ' · DEFAULT' : ''}</button>) : <span className="popover-empty">{props.connected ? 'NO AUDIO OUTPUTS REPORTED' : 'CONNECT NEXUS TO LOAD OUTPUT DEVICES'}</span>}</div>}
              </div>
              <button className="mini-action" onClick={props.onTestVoice}>♫ TEST VOICE</button>
              <button className={`sound-toggle ${hud?.mic_muted ? 'muted' : ''}`} onClick={() => props.onControl('toggle_mic_mute')} title="Mute microphone">MIC {hud?.mic_muted ? 'OFF' : 'ON'}</button>
              <button className={`sound-toggle ${hud?.speaker_muted ? 'muted' : ''}`} onClick={() => props.onControl('toggle_speaker_mute')} title="Mute speaker">SPK {hud?.speaker_muted ? 'OFF' : 'ON'}</button>
            </div>
          </section>

          <section className="hud-panel metrics-panel chamfer">
            <div className="panel-heading"><span>02 / SYSTEM TELEMETRY</span><span>READ ONLY</span></div>
            <div className="metric-row">
              <Gauge value={mcpReady} total={mcpTotal} label="MCP HUB" detail={`${mcpReady}/${mcpTotal}`} color="var(--accent)" />
              <Gauge value={live.key_pool.healthy_slots} total={live.key_pool.total_slots} label="KEY POOL" detail={`${live.key_pool.healthy_slots}/${live.key_pool.total_slots}`} color="var(--accent-2)" />
              <Gauge value={live.tools_armed} total={live.tools_armed} label="TOOLS" detail={`${live.tools_armed}/${live.tools_armed}`} color="var(--accent)" />
              <Gauge value={live.runtime.rss_mb} total={Math.max(1, live.runtime.rss_mb)} label="MEMORY" detail={`${Math.round(live.runtime.rss_mb)} MB`} color="var(--accent-2)" />
            </div>
          </section>

          <section className="lower-cards">
            <article className="hud-panel mini-panel chamfer">
              <div className="panel-heading"><span>03 / SKYDIVE CURSOR</span><span>{cfg.cursor_mode === 'agent_cursor' ? 'PARKED' : 'SYSTEM'}</span></div>
              <div className="segment-row">
                <Segment active={cfg.cursor_mode === 'agent_cursor'} label="PARKED" onClick={() => props.onHudConfig({ cursor_mode: 'agent_cursor' })} />
                <Segment active={cfg.cursor_mode === 'system_cursor'} label="SYSTEM" onClick={() => props.onHudConfig({ cursor_mode: 'system_cursor' })} />
              </div>
              <div className="segment-row">
                {(['slow', 'balanced', 'fast'] as const).map((speed) => {
                  const active = cfg.cursor_speed === speed || (speed === 'slow' && cfg.cursor_speed === 'deliberate')
                  return <Segment key={speed} active={active} label={speed.toUpperCase()} onClick={() => props.onHudConfig({ cursor_speed: speed === 'slow' ? 'deliberate' : speed })} />
                })}
              </div>
              <div className="segment-row">
                <Segment active={cfg.cursor_accent === 'skydive_cobalt'} label="COBALT" onClick={() => props.onHudConfig({ cursor_accent: 'skydive_cobalt' })} />
                <Segment active={cfg.cursor_accent === 'sovereign_crimson'} label="CRIMSON" onClick={() => props.onHudConfig({ cursor_accent: 'sovereign_crimson' })} />
              </div>
            </article>
            <article className="hud-panel mini-panel chamfer safety-panel">
              <div className="panel-heading"><span>04 / SAFETY & VISION</span><span>GUARDRAILS</span></div>
              <div className="toggle-grid">
                <ToggleChip active={props.visionWatch} label="EYE VISION" onClick={props.onToggleVision} />
                <ToggleChip active={props.deleteGateEnabled} onClick={() => props.onControl('toggle_delete_gate')} label={props.deleteGateEnabled ? 'DELETE GATE' : 'DELETE AUTO'} />
                <ToggleChip active={props.subtitlesEnabled} label="SUBTITLES" onClick={props.onToggleSubtitles} />
                <ToggleChip active={props.stealthEnabled} label="CAPTURE HIDE" onClick={props.onToggleStealth} />
              </div>
            </article>
            <article className="hud-panel mini-panel quick-panel chamfer">
              <div className="panel-heading"><span>05 / QUICK OPS</span><span>LOCAL</span></div>
              <div className="quick-ops">
                <button onClick={() => { props.onControl('ink_guide'); setCommand('/ink ') }}>✎ <span>INK GUIDE</span></button>
                <button onClick={() => props.onControl('checkpoint_save')}>◈ <span>CHECKPOINT</span></button>
                <button onClick={props.onDrop}>↘ <span>DROP DESKTOP</span></button>
              </div>
            </article>
          </section>
        </div>

        <div className="column center-column">
          <section className="reactor-panel">
            <div className="center-kicker">NEXUS NEURAL CORE <span>·</span> {live.active_engine.toUpperCase()}</div>
            <Reactor state={props.state} engine={live.active_engine === 'thinking_executor' ? 'THINKING EXECUTOR' : (live.active_engine || 'gemini-live-1').replaceAll('-', ' ').toUpperCase()} activeSlot={live.key_pool.active_slot} totalSlots={live.key_pool.total_slots} onClick={props.onMicToggle} />
            <div className="center-state"><span className={`state-led ${props.state}`} />{live.brain_state}<span className="center-divider">/</span>KEY {live.key_pool.active_slot || '—'} / {live.key_pool.total_slots}</div>
            <div className="center-microcopy">CLICK REACTOR TO TOGGLE LIVE LISTENING</div>
          </section>
          <section className={`orbital-panel ${executionActive ? 'executing' : taskPhase === 'VERIFIED' ? 'verified' : taskPhase === 'FAILED' ? 'failed' : ''}`}>
            <div className="orbital-label">{executionActive ? `TASK ENGINE · ${taskPhase}` : 'TASK ENGINE'}</div>
            <button
              className="orbital-ring"
              onClick={executionActive ? () => props.onControl('emergency_stop') : () => setIdleShowLoad((v) => !v)}
              aria-label={executionActive ? 'Abort active execution' : 'Toggle Task Engine readout'}
            >
              <svg viewBox="0 0 250 250" aria-hidden="true">
                <circle cx="125" cy="125" r="105" className="orbital-track" />
                <circle cx="125" cy="125" r="105" className="orbital-progress" strokeDasharray={`${stepRatio * 660} 660`} />
                <circle cx="125" cy="125" r="88" className="orbital-dash" />
                <text x="125" y="120" textAnchor="middle" className="orbital-value">{ringMain}</text>
                <text x="125" y="145" textAnchor="middle" className="orbital-sub">{ringSub}</text>
                {executionActive && <text x="125" y="166" textAnchor="middle" className="orbital-abort">ABORT · ESC×2</text>}
              </svg>
            </button>
            <div className="subtitle-stream">
              {props.subtitle && props.subtitlesEnabled ? <><b>{props.subtitle.speaker === 'user' ? 'YOU' : 'NEXUS'}:</b> <span>{props.subtitle.text}</span></> : <span className="muted-copy">VOICE TRANSCRIPTS WILL APPEAR HERE</span>}
            </div>
          </section>
        </div>

        <div className="column right-column">
          <section className="hud-panel execution-panel chamfer">
            <div className="panel-heading"><span>06 / EXECUTION SPECTRUM</span><span>{live.tools_run_count} RUNS</span></div>
            <div className="execution-content">
              <div className="spectrum-bars">{Array.from({ length: 24 }, (_, index) => {
                const tool = live.recent_tools[index % Math.max(1, live.recent_tools.length)]
                const latency = tool?.duration_ms ?? (index * 31 + live.audio_rms.speaker * 30)
                const height = Math.max(7, Math.min(100, 14 + latency / 5))
                return <i key={index} style={{ height: `${height}%`, animationDelay: `${index * 22}ms` }} />
              })}</div>
              <div className="tool-feed">
                {live.recent_tools.slice(-5).reverse().map((tool, index) => <div className="tool-row" key={`${tool.name}-${tool.ts}-${index}`}><span className={tool.status === 'error' ? 'tool-error' : tool.status === 'running' ? 'tool-running' : 'tool-pass'}>{tool.status === 'error' ? 'ERR' : tool.status === 'running' ? 'RUN' : 'PASS'}</span><b>{tool.name}{tool.action ? ` · ${tool.action}` : ''}</b><em>{Math.round(tool.duration_ms ?? 0)}ms</em></div>)}
                {!live.recent_tools.length && <div className="empty-feed">AWAITING TOOL ACTIVITY</div>}
              </div>
            </div>
          </section>

          <section className="hud-panel mcp-panel chamfer">
            <div className="panel-heading"><span>07 / LAZY MCP MATRIX</span><span>{mcpReady}/{mcpTotal} READY · {runningMcp} RUNNING</span></div>
            <div className="mcp-led-grid">
              {servers.slice(0, 8).map((server, index) => {
                const name = server.name || server.id || PREVIEW_SERVERS[index]
                const ready = server.status === 'ready' || server.status === 'running' || server.ready || server.connected
                const badge = ready ? 'READY' : server.missing_env?.length ? 'ADD KEY' : server.status === 'needs_auth' ? 'NEEDS AUTH' : (server.status || 'OFFLINE').toUpperCase()
                return <button key={server.id || name} className={`mcp-led ${ready ? 'ready' : 'needs-auth'}`} onClick={() => setSelectedMcp((cur) => (cur?.name === server.name ? null : server))} title={`${name} · ${server.transport || 'lazy'}`}><span>{name.replaceAll('_', ' ').toUpperCase()}</span><i>{badge}</i></button>
              })}
            </div>
            {selectedMcp && (
              <div className="mcp-detail">
                {selectedMcp.description ? `${selectedMcp.description} ` : ''}
                {selectedMcp.missing_env?.length ? `Set ${selectedMcp.missing_env.join(', ')} in ~/.nexus_ai/.env to enable.` : 'Lazy-loaded on demand (0 idle processes).'}
              </div>
            )}
          </section>

          <section className="hud-panel radar-panel chamfer">
            <div className="panel-heading"><span>08 / SPATIAL TARGET</span><span>CURSOR {live.runtime.cursor_xy.join(', ')}</span></div>
            <div className="radar-content">
              <svg className="radar" viewBox="0 0 300 130" aria-label="Cursor position radar">
                <ellipse cx="150" cy="96" rx="130" ry="28" />
                <ellipse cx="150" cy="96" rx="96" ry="21" />
                <ellipse cx="150" cy="96" rx="61" ry="14" />
                <ellipse cx="150" cy="96" rx="27" ry="7" />
                <path d="M20 96H280M150 15V122" />
                <circle cx={Math.max(25, Math.min(275, 150 + (live.runtime.cursor_xy[0] % 120 - 60)))} cy="78" r="4" className="radar-target" />
              </svg>
              <div className="active-window"><span>ACTIVE WINDOW</span><b>{live.runtime.active_window_title || 'DESKTOP'}</b></div>
              <div className="counter-rings"><Counter value={live.tools_run_count} label="TOOLS RUN" /><Counter value={live.mcp_calls_count} label="MCP CALLS" /></div>
            </div>
          </section>
        </div>
      </section>

      <footer className="command-dock-area">
        {props.approvals.slice(0, 1).map((approval) => <div className="hazard-bar" key={approval.id}><strong>REVIEW REQUIRED · {approval.action_type}</strong><span>{approval.description}</span><button onClick={() => props.onApproval(approval.id, 'approve')}>APPROVE ↵</button><button onClick={() => props.onControl('steer_turn:Please review this action')}>STEER</button><button className="hazard-abort" onClick={() => props.onApproval(approval.id, 'deny')}>ABORT ESC</button></div>)}
        <div className="dock-quick-chips">
          <button onClick={() => props.onCommand('/ink')}>✎ INK GUIDE</button>
          <button onClick={() => { setSelectedMcp((cur) => cur ?? servers[0] ?? null); props.onControl('request_status') }}>◈ MCP MATRIX</button>
          <button onClick={props.onTestVoice}>♫ VOICE CHECK</button>
          <button onClick={props.onDrop}>⬇ DESKTOP OVERLAY</button>
        </div>
        <form className="command-dock chamfer" onSubmit={submitCommand}>
          <div className="dock-emblem">N</div>
          <input value={command} onChange={(event) => setCommand(event.target.value)} placeholder="Command Nexus, speak, or type /…" aria-label="Command Nexus" />
          <button type="button" className={`dock-mic ${props.state === 'listening' ? 'active' : ''}`} onClick={props.onMicToggle} title="Toggle live microphone">♫</button>
          <button type="submit" className="run-button" aria-label="Run command">↑</button>
          <button type="button" className="clear-command" onClick={() => setCommand('')} aria-label="Clear command">×</button>
        </form>
      </footer>
    </main>
  )
}

function Segment({ active, label, onClick }: { active: boolean; label: string; onClick: () => void }) {
  return <button className={`segment ${active ? 'active' : ''}`} onClick={onClick}>{label}</button>
}

function ToggleChip({ active, label, onClick }: { active: boolean; label: string; onClick: () => void }) {
  return <button className={`toggle-chip ${active ? 'active' : ''}`} onClick={onClick}><i />{label}</button>
}

function Counter({ value, label }: { value: number; label: string }) {
  return <div className="counter-ring"><svg viewBox="0 0 74 74"><circle cx="37" cy="37" r="31" /><circle cx="37" cy="37" r="31" className="counter-progress" /></svg><b>{value}</b><span>{label}</span></div>
}
