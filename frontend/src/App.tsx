import { useEffect, useRef, useState } from 'react'
import { WsClient } from './bridge/ws'
import { SovereignCockpit } from './components/SovereignCockpit'
import type {
  CursorAccent,
  CursorMode,
  CursorSpeed,
  HudTelemetry,
  HudTheme,
  PendingApproval,
  State,
  SubtitleUpdate,
  SystemTelemetry,
  ToolActivity,
} from './types'

declare global {
  interface Window {
    pywebview?: {
      api?: {
        minimize?: () => void
        toggle_maximize?: () => Promise<{ maximized?: boolean }>
        sync_companion?: (brain_state?: string, mic_rms?: number, speaker_rms?: number, theme?: string) => void
        close?: () => void
        toggle_stealth?: (enabled?: boolean) => Promise<{ supported?: boolean; enabled?: boolean; reason?: string }>
        get_stealth_status?: () => Promise<{ supported?: boolean; enabled?: boolean; reason?: string }>
        summon_overlay?: () => Promise<{ supported?: boolean; summoned?: boolean; reason?: string }>
        demote_overlay?: () => Promise<{ supported?: boolean; demoted?: boolean; reason?: string }>
      }
    }
  }
}

const PREVIEW_TELEMETRY: SystemTelemetry = {
  type: 'system_telemetry',
  brain_state: 'STANDBY',
  active_engine: 'gemini-live-1',
  key_pool: {
    active_slot: 1,
    total_slots: 2,
    healthy_slots: 2,
    slots: [{ slot: 1, state: 'healthy' }, { slot: 2, state: 'healthy' }],
  },
  tools_armed: 12,
  tools_run_count: 0,
  mcp_calls_count: 0,
  recent_tools: [],
  task_progress: {
    active: false,
    phase: 'IDLE',
    step_current: 0,
    step_total: 0,
    current_tool: '',
    label: 'READY',
    can_abort: false,
    cpu_pct: 0,
    ram_pct: 0,
  },
  runtime: {
    rss_mb: 0,
    eye_rollover_pct: 0,
    eye_enabled: false,
    phone_remote_active: false,
    active_window_title: 'PREVIEW',
    cursor_xy: [0, 0],
  },
  audio_rms: { mic: 0.05, speaker: 0.05 },
}

const THEME_ALIASES: Record<string, HudTheme> = {
  cyber_cobalt: 'cyber_cobalt',
  crimson_sovereign: 'crimson_sovereign',
  stealth_obsidian: 'stealth_obsidian',
  obsidian_crimson: 'crimson_sovereign',
  stealth_monochrome: 'stealth_obsidian',
  tinted_frost: 'cyber_cobalt',
}

type HudConfigPatch = Partial<{
  theme: HudTheme
  cursor_mode: CursorMode
  cursor_speed: CursorSpeed
  cursor_accent: CursorAccent
}>

export default function App() {
  const [state, setState] = useState<State>('idle')
  const [connected, setConnected] = useState(false)
  const [theme, setTheme] = useState<HudTheme>('cyber_cobalt')
  const [telemetry, setTelemetry] = useState<HudTelemetry | null>(null)
  const [systemTelemetry, setSystemTelemetry] = useState<SystemTelemetry | null>(null)
  const [subtitle, setSubtitle] = useState<SubtitleUpdate | null>(null)
  const [toolEvents, setToolEvents] = useState<ToolActivity[]>([])
  const [pendingApprovals, setPendingApprovals] = useState<PendingApproval[]>([])
  const [visionWatch, setVisionWatch] = useState(false)
  const [stealthEnabled, setStealthEnabled] = useState(false)
  const [deleteGateEnabled, setDeleteGateEnabled] = useState(true)
  const [maximized, setMaximized] = useState(true)
  const [subtitlesEnabled, setSubtitlesEnabled] = useState(true)
  const [dropped, setDropped] = useState(false)
  const wsRef = useRef<WsClient | null>(null)
  const themeRef = useRef<HudTheme>(theme)
  const lastAudioSyncRef = useRef(0)
  const lastEscapeRef = useRef(0)

  useEffect(() => {
    themeRef.current = theme
    document.documentElement.setAttribute('data-theme', theme)
  }, [theme])

  useEffect(() => {
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.altKey && event.key.toLowerCase() === 'd') {
        event.preventDefault()
        if (window.pywebview?.api?.minimize) window.pywebview.api.minimize()
        else setDropped(true)
        return
      }
      if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 'k') {
        event.preventDefault()
        document.querySelector<HTMLInputElement>('.command-dock input')?.focus()
        return
      }
      if (event.key === 'Escape') {
        const now = Date.now()
        if (now - lastEscapeRef.current < 700 && (state === 'thinking' || toolEvents.some((tool) => tool.status === 'running'))) {
          wsRef.current?.sendControl('emergency_stop')
        }
        lastEscapeRef.current = now
      }
    }
    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  }, [state, toolEvents])

  useEffect(() => {
    const client = new WsClient({
      onOpen: () => {
        setConnected(true)
        client.sendGetApprovals()
        client.sendGetLiveStatus()
        client.sendControl('request_status')
      },
      onClose: () => {
        setConnected(false)
        setSystemTelemetry(null)
        setTelemetry(null)
        setVisionWatch(false)
        setToolEvents((previous) => previous.filter((tool) => tool.status !== 'running'))
        setState('idle')
      },
      onMessage: (data) => {
        if (data.type === 'state' && (data.value || data.state)) {
          const nextState = (data.value || data.state) as State
          setState(nextState)
          const mapped = nextState === 'idle' ? 'STANDBY' : nextState.toUpperCase()
          window.pywebview?.api?.sync_companion?.(mapped, undefined, undefined, themeRef.current)
        } else if (data.type === 'system_telemetry') {
          const st = data as SystemTelemetry
          setSystemTelemetry(st)
          window.pywebview?.api?.sync_companion?.(st.brain_state, st.audio_rms?.mic ?? 0, st.audio_rms?.speaker ?? 0, themeRef.current)
        } else if (data.type === 'audio') {
          const lvl = Math.max(0, Math.min(1, Number(data.level) || 0))
          const isMic = data.source === 'mic'
          const now = Date.now()
          if (now - lastAudioSyncRef.current >= 35) {
            lastAudioSyncRef.current = now
            window.pywebview?.api?.sync_companion?.(undefined, isMic ? lvl : undefined, isMic ? undefined : lvl, themeRef.current)
          }
          setSystemTelemetry((previous) => ({
            ...(previous ?? PREVIEW_TELEMETRY),
            audio_rms: {
              ...(previous ?? PREVIEW_TELEMETRY).audio_rms,
              [isMic ? 'mic' : 'speaker']: lvl,
            },
          }))
        } else if (data.type === 'subtitle_update') {
          const incoming: SubtitleUpdate = {
            speaker: data.speaker === 'user' ? 'user' : 'nexus',
            text: String(data.text || ''),
            action_badge: String(data.action_badge || ''),
            is_final: Boolean(data.is_final),
            reset: Boolean(data.reset),
          }
          setSubtitle((previous) => {
            if (incoming.reset || !previous || previous.speaker !== incoming.speaker) return incoming
            return { ...incoming, text: previous.text + incoming.text }
          })
        } else if (data.type === 'subtitle_delta') {
          const incoming = String(data.text || '')
          setSubtitle((previous) => ({
            speaker: 'nexus',
            text: data.reset || !previous ? incoming : previous.text + incoming,
            action_badge: 'NEXUS // VOICE',
            is_final: false,
          }))
        } else if (data.type === 'response' || (data.type === 'message' && data.role === 'assistant')) {
          const incoming = String(data.text || '').trim()
          if (incoming) {
            setSubtitle({
              speaker: 'nexus',
              text: incoming,
              action_badge: 'NEXUS // REPLY',
              is_final: true,
              reset: true,
            })
          }
        } else if (data.type === 'tool_event' && data.tool) {
          setToolEvents((previous) => {
            const index = previous.findIndex((entry) => entry.tool === data.tool && entry.status === 'running')
            const entry: ToolActivity = {
              tool: String(data.tool),
              status: data.status ?? 'running',
              duration_ms: data.duration_ms,
            }
            if (index >= 0) {
              const next = [...previous]
              next[index] = entry
              return next.slice(-12)
            }
            return [...previous.slice(-11), entry]
          })
        } else if (data.type === 'vision_status') {
          setVisionWatch(Boolean(data.enabled))
        } else if (data.type === 'live_status') {
          setVisionWatch(Boolean(data.vision_watch))
        } else if (data.type === 'approval_request' && data.action) {
          const incoming = data.action as PendingApproval
          setPendingApprovals((previous) => previous.some((item) => item.id === incoming.id) ? previous : [...previous, incoming])
        } else if (data.type === 'approval_requests' && Array.isArray(data.actions)) {
          setPendingApprovals(data.actions)
        } else if (data.type === 'approval_updated') {
          if (Array.isArray(data.pending)) setPendingApprovals(data.pending)
          else if (data.action_id) setPendingApprovals((previous) => previous.filter((item) => item.id !== data.action_id))
        } else if (data.type === 'hud_telemetry') {
          const incoming = data as HudTelemetry
          setTelemetry(incoming)
          const savedTheme = THEME_ALIASES[String(incoming.hud_config?.theme || '')]
          if (savedTheme) setTheme(savedTheme)
        } else if (data.type === 'hud_config_updated' && data.hud_config) {
          const savedTheme = THEME_ALIASES[String(data.hud_config.theme || '')]
          if (savedTheme) setTheme(savedTheme)
          setTelemetry((previous) => {
            const base: HudTelemetry = previous ?? {
              audio_devices: [],
              active_audio_device: { index: null, name: 'SYSTEM DEFAULT', hostapi: 'WASAPI', sample_rate: 48000 },
              speaker_muted: false,
              mic_muted: false,
              key_pool: { slot_count: 2, active_slot: 1, total_slots: 2, healthy_slots: 2, env_names: [], slots: [] },
              mcp_hub: { ready: 0, total: 8, ready_count: 0, total_count: 8, servers: [] },
              hud_config: { theme: 'cyber_cobalt', cursor_mode: 'agent_cursor', cursor_speed: 'balanced', cursor_accent: 'skydive_cobalt' },
              phone_remote: false,
            }
            return { ...base, hud_config: { ...base.hud_config, ...data.hud_config, theme: savedTheme || base.hud_config.theme } }
          })
        } else if (data.type === 'speaker_mute_status') {
          setTelemetry((previous) => previous ? { ...previous, speaker_muted: Boolean(data.muted) } : previous)
        } else if (data.type === 'mic_mute_status') {
          setTelemetry((previous) => previous ? { ...previous, mic_muted: Boolean(data.muted) } : previous)
        } else if (data.type === 'stealth_status') {
          setStealthEnabled(Boolean(data.enabled))
        } else if (data.type === 'delete_gate_status') {
          setDeleteGateEnabled(Boolean(data.enabled))
        } else if (data.type === 'subtitle_preference') {
          setSubtitlesEnabled(Boolean(data.enabled))
        } else if (data.type === 'summon_overlay') {
          if (window.pywebview?.api?.summon_overlay) void window.pywebview.api.summon_overlay().then(() => setDropped(false))
          else setDropped(false)
        } else if (data.type === 'demote_overlay') {
          if (window.pywebview?.api?.demote_overlay) void window.pywebview.api.demote_overlay().then(() => setDropped(true))
          else setDropped(true)
        } else if (data.type === 'minimize_cockpit') {
          if (window.pywebview?.api?.minimize) window.pywebview.api.minimize()
          else setDropped(true)
        }
      },
    })
    wsRef.current = client
    client.connect()
    const syncStealth = () => {
      void window.pywebview?.api?.get_stealth_status?.()
        .then((result) => setStealthEnabled(Boolean(result.enabled)))
        .catch(() => {})
    }
    syncStealth()
    window.addEventListener('pywebviewready', syncStealth)
    return () => {
      window.removeEventListener('pywebviewready', syncStealth)
      client.close()
      wsRef.current = null
    }
  }, [])

  // Keep latest model response visible in subtitle box until next turn replaces it

  function setHudConfig(patch: HudConfigPatch) {
    if (patch.theme) setTheme(patch.theme)
    wsRef.current?.sendControl(`set_hud_config:${JSON.stringify(patch)}`)
  }

  const updateTheme = (next: HudTheme) => setHudConfig({ theme: next })
  const control = (action: string) => wsRef.current?.sendControl(action)
  const drop = () => {
    if (window.pywebview?.api?.minimize) window.pywebview.api.minimize()
    else setDropped(true)
  }
  const recall = () => {
    if (window.pywebview?.api?.summon_overlay) void window.pywebview.api.summon_overlay().then(() => setDropped(false))
    else setDropped(false)
  }
  const toggleSubtitles = () => {
    const next = !subtitlesEnabled
    setSubtitlesEnabled(next)
    control(`set_subtitles_enabled:${next}`)
  }

  return (
    <SovereignCockpit
      state={state}
      connected={connected}
      preview={PREVIEW_TELEMETRY}
      systemTelemetry={systemTelemetry}
      telemetry={telemetry}
      subtitle={subtitle}
      tools={toolEvents}
      approvals={pendingApprovals}
      theme={theme}
      visionWatch={visionWatch}
      stealthEnabled={stealthEnabled}
      deleteGateEnabled={deleteGateEnabled}
      maximized={maximized}
      subtitlesEnabled={subtitlesEnabled}
      dropped={dropped}
      onTheme={updateTheme}
      onHudConfig={setHudConfig}
      onCommand={(text) => wsRef.current?.sendUserInput(text)}
      onControl={control}
      onMicToggle={() => wsRef.current?.sendMicToggle()}
      onDrop={drop}
      onRecall={recall}
      onMinimize={() => {
        if (window.pywebview?.api?.minimize) window.pywebview.api.minimize()
      }}
      onToggleMaximize={() => {
        if (window.pywebview?.api?.toggle_maximize) {
          void window.pywebview.api.toggle_maximize().then((res) => setMaximized(Boolean(res?.maximized)))
        }
      }}
      onClose={() => {
        if (window.pywebview?.api?.close) window.pywebview.api.close()
        else setDropped(true)
      }}
      onApproval={(id, decision) => wsRef.current?.sendApprovalDecision(id, decision === 'approve' ? 'approve' : 'deny')}
      onToggleVision={() => control('screen_vision:toggle')}
      onToggleStealth={() => control(`set_stealth:${!stealthEnabled}`)}
      onToggleSubtitles={toggleSubtitles}
      onSelectAudio={(device) => control(`set_audio_device:${device}`)}
      onTestVoice={() => control('test_voice')}
    />
  )
}
