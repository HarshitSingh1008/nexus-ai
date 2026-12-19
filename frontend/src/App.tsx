import { useEffect, useRef, useState } from 'react'
import { RingHUD } from './components/RingHUD'
import { MissionControl, type MissionLayer, type CompiledRoutine, type SixClocksData } from './components/MissionControl'
import type { AudioDataStore } from './components/RingHUD'
import { WsClient } from './bridge/ws'
import { DEFAULT_STATES } from './config/hud.config'
import type {
  AuditActionEntry,
  ConstellationSource,
  DueItem,
  KnowledgeEntity,
  KnowledgeRelation,
  ModelInfo,
  PendingApproval,
  State,
  ToolActivity,
  UiPointerTarget,
} from './types'

declare global {
  interface Window {
    pywebview?: {
      api?: {
        minimize?: () => void
        close?: () => void
        toggle_stealth?: (enabled?: boolean) => Promise<{ supported?: boolean; enabled?: boolean; reason?: string }>
        get_stealth_status?: () => Promise<{ supported?: boolean; enabled?: boolean; reason?: string }>
        summon_overlay?: () => Promise<{ supported?: boolean; summoned?: boolean; reason?: string }>
        demote_overlay?: () => Promise<{ supported?: boolean; demoted?: boolean; reason?: string }>
      }
    }
  }
}

export default function App() {
  const [state, setState] = useState<State>('idle')
  const [connected, setConnected] = useState(false)
  const [subtitle, setSubtitle] = useState('')
  const [heard, setHeard] = useState('')
  const [statusNote, setStatusNote] = useState('')
  const [toolEvents, setToolEvents] = useState<ToolActivity[]>([])
  const [paletteOpen, setPaletteOpen] = useState(false)
  const [paletteTab, setPaletteTab] = useState<'models' | 'actions' | 'usage'>('models')
  const [models, setModels] = useState<ModelInfo[]>([])
  const [currentModel, setCurrentModel] = useState('')
  const [actionsLog, setActionsLog] = useState<AuditActionEntry[]>([])
  const [appUsage, setAppUsage] = useState<Array<{ app?: string; seconds?: number }>>([])
  const [stealthEnabled, setStealthEnabled] = useState(false)
  const [liveAvailable, setLiveAvailable] = useState(false)
  const [liveConnected, setLiveConnected] = useState(false)
  const [privateMode, setPrivateMode] = useState(false)
  const [visionWatch, setVisionWatch] = useState(true)
  const [handsFreeEnabled, setHandsFreeEnabled] = useState(false)
  const [constellationSources, setConstellationSources] = useState<ConstellationSource[]>([])
  const [pendingApprovals, setPendingApprovals] = useState<PendingApproval[]>([])
  const [editingApprovalId, setEditingApprovalId] = useState<string | null>(null)
  const [editedPayloadText, setEditedPayloadText] = useState('')
  const [kgDrawerOpen, setKgDrawerOpen] = useState(false)
  const [kgFilter, setKgFilter] = useState('')
  const [kgEntities, setKgEntities] = useState<KnowledgeEntity[]>([])
  const [kgRelations, setKgRelations] = useState<KnowledgeRelation[]>([])
  const [dueItems, setDueItems] = useState<DueItem[]>([])
  const [uiPointer, setUiPointer] = useState<UiPointerTarget | null>(null)
  const [missionLayers, setMissionLayers] = useState<MissionLayer[]>([])
  const [routines, setRoutines] = useState<CompiledRoutine[]>([])
  const [clocksData, setClocksData] = useState<SixClocksData | null>(null)
  const [readyProviders, setReadyProviders] = useState(0)

  const wsRef = useRef<WsClient | null>(null)
  const audioDataRef = useRef<AudioDataStore>({
    current: { level: 0.2, bins: Array(40).fill(0.1) },
    listeners: new Set(),
  })
  const pointerTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null)
  const mediaRecorderRef = useRef<MediaRecorder | null>(null)
  const mediaStreamRef = useRef<MediaStream | null>(null)
  const audioChunksRef = useRef<Blob[]>([])

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault()
        setPaletteOpen((open) => {
          const next = !open
          if (next) {
            wsRef.current?.sendGetModels()
            wsRef.current?.sendGetActions()
            wsRef.current?.sendGetAppUsage()
          }
          return next
        })
      } else if (e.key === 'Escape') {
        setPaletteOpen(false)
      }
    }
    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  }, [])

  useEffect(() => {
    const client = new WsClient({
      onOpen: () => {
        setConnected(true)
        setToolEvents((prev) => prev.filter((t) => t.status !== 'running'))
        client.sendGetModels()
        client.sendGetApprovals()
        client.sendGetLiveStatus()
        client.sendGetLayers()
      },
      onClose: () => {
        setConnected(false)
        setLiveConnected(false)
        setVisionWatch(false)
        setToolEvents((prev) => prev.filter((t) => t.status !== 'running'))
        setState('idle')
      },
      onMessage: (data) => {
        if (data.type === 'state' && data.value) {
          const nextState = data.value as State
          setState(nextState)
          if (nextState === 'idle') {
            setConstellationSources([])
            setToolEvents((prev) => prev.filter((t) => t.status !== 'running'))
            setStatusNote((prev) =>
              prev === 'Listening…' || prev === 'Transcribing…' ? '' : prev
            )
          } else if (nextState === 'thinking') {
            setStatusNote((prev) =>
              prev === 'Listening…' || prev === 'Listening (hold)...' || prev === 'Transcribing…' ? '' : prev
            )
          } else if (nextState === 'speaking') {
            setStatusNote('')
          }
        } else if (data.type === 'mic_fallback') {
          setStatusNote(
            data.reason
              ? `Using browser mic (${String(data.reason).slice(0, 60)})`
              : 'Using browser microphone…'
          )
          void startBrowserRecordingFallback()
        } else if (data.type === 'audio') {
          const audioData = audioDataRef.current
          if (typeof data.level === 'number') audioData.current.level = data.level
          if (Array.isArray(data.bins)) {
            audioData.current.bins = data.bins
            audioData.listeners.forEach((listener) => listener(audioData.current.bins))
          }
        } else if (data.type === 'context_constellation') {
          if (Array.isArray(data.sources)) {
            setConstellationSources(data.sources.slice(0, 8))
          }
        } else if (data.type === 'approval_request' && data.action) {
          const incoming = data.action as PendingApproval
          setPendingApprovals((prev) => {
            const exists = prev.some((a) => a.id === incoming.id)
            return exists ? prev.map((a) => (a.id === incoming.id ? incoming : a)) : [...prev, incoming]
          })
        } else if (data.type === 'approval_requests' && Array.isArray(data.actions)) {
          setPendingApprovals(data.actions)
        } else if (data.type === 'approval_updated') {
          if (Array.isArray(data.pending)) {
            setPendingApprovals(data.pending)
          } else if (data.action_id) {
            setPendingApprovals((prev) => prev.filter((a) => a.id !== data.action_id))
          }
          setEditingApprovalId(null)
        } else if (data.type === 'knowledge_graph') {
          if (Array.isArray(data.entities)) setKgEntities(data.entities)
          if (Array.isArray(data.relations)) setKgRelations(data.relations)
          if (Array.isArray(data.due_items)) setDueItems(data.due_items)
        } else if (data.type === 'ui_pointer' && typeof data.x === 'number' && typeof data.y === 'number') {
          setUiPointer({
            x: data.x,
            y: data.y,
            label: data.label,
            width: data.width,
            height: data.height,
            duration_ms: data.duration_ms,
          })
          if (pointerTimerRef.current !== null) clearTimeout(pointerTimerRef.current)
          pointerTimerRef.current = setTimeout(() => setUiPointer(null), data.duration_ms ?? 5000)
        } else if (data.type === 'tool_event' && data.tool) {
          setToolEvents((prev) => {
            const idx = prev.findIndex((t) => t.tool === data.tool && t.status === 'running')
            const entry: ToolActivity = {
              tool: data.tool,
              status: data.status ?? 'running',
              duration_ms: data.duration_ms,
            }
            if (idx >= 0) {
              const copy = [...prev]
              copy[idx] = entry
              return copy.slice(-4)
            }
            return [...prev.slice(-3), entry]
          })
        } else if (data.type === 'summon_overlay') {
          const api = window.pywebview?.api
          if (api?.summon_overlay) {
            void api.summon_overlay().catch(() => {})
          }
        } else if (data.type === 'demote_overlay') {
          const api = window.pywebview?.api
          if (api?.demote_overlay) {
            void api.demote_overlay().catch(() => {})
          }
        } else if (data.type === 'set_stealth') {
          const target = Boolean(data.enabled)
          const api = window.pywebview?.api
          if (api?.toggle_stealth) {
            void api
              .toggle_stealth(target)
              .then((res) => {
                const applied = Boolean(res?.enabled)
                setStealthEnabled(applied)
                client.sendStealthResult({
                  supported: Boolean(res?.supported),
                  enabled: applied,
                  reason: res?.reason,
                })
              })
              .catch((err) => {
                client.sendStealthResult({
                  supported: false,
                  enabled: false,
                  reason: String(err ?? 'toggle_stealth error'),
                })
              })
          } else {
            client.sendStealthResult({
              supported: false,
              enabled: false,
              reason: 'pywebview native API unavailable',
            })
          }
        } else if (data.type === 'stealth_status') {
          if (typeof data.enabled === 'boolean' && data.applied !== false) {
            setStealthEnabled(Boolean(data.enabled))
          }
        } else if (data.type === 'status_alert') {
          setStatusNote(String(data.message || ''))
        } else if (data.type === 'approval_diff_card') {
          setPendingApprovals((prev) => [
            ...prev.filter((item) => item.id !== data.action_id),
            {
              id: String(data.action_id || ''),
              action_type: String(data.description || data.action_type || 'Pending approval'),
              description: String(data.description || 'Pending approval'),
              payload: data.payload || {},
              permission_key: String(data.permission_key || ''),
              tier: String(data.tier || data.risk || 'high'),
              status: 'pending',
              created_at: String(data.timestamp || ''),
              expires_at: '',
            },
          ])
        } else if (data.type === 'live_status') {
          setLiveAvailable(Boolean(data.enabled))
          setLiveConnected(Boolean(data.connected))
          setPrivateMode(Boolean(data.private_mode))
          setHandsFreeEnabled(Boolean(data.hands_free))
          if (typeof data.vision_watch === 'boolean') setVisionWatch(data.vision_watch)
          if (data.private_mode) setVisionWatch(false)
        } else if (data.type === 'layer_update' && data.layer) {
          const incoming = data.layer as MissionLayer
          setMissionLayers((prev) => {
            const exists = prev.some((layer) => layer.task_id === incoming.task_id)
            return exists ? prev.map((layer) => (layer.task_id === incoming.task_id ? incoming : layer)) : [incoming, ...prev].slice(0, 30)
          })
        } else if (data.type === 'layers_snapshot' && Array.isArray(data.layers)) {
          setMissionLayers(data.layers as MissionLayer[])
        } else if (data.type === 'routines_snapshot' && Array.isArray(data.routines)) {
          setRoutines(data.routines as CompiledRoutine[])
        } else if (data.type === 'clocks_snapshot') {
          setClocksData({ summary: data.summary, recent: Array.isArray(data.recent) ? data.recent : [] })
        } else if (data.type === 'hydra_status') {
          setReadyProviders(typeof data.ready === 'number' ? data.ready : 0)
        } else if (data.type === 'hands_free_status') {
          setHandsFreeEnabled(Boolean(data.enabled))
        } else if (data.type === 'vision_status') {
          setVisionWatch(Boolean(data.enabled))
        } else if (data.type === 'models') {
          if (Array.isArray(data.models)) setModels(data.models)
          if (typeof data.current === 'string') setCurrentModel(data.current)
        } else if (data.type === 'actions_log') {
          if (Array.isArray(data.actions)) setActionsLog(data.actions)
        } else if (data.type === 'app_usage') {
          if (Array.isArray(data.summary)) setAppUsage(data.summary)
        } else if (data.type === 'model_changed' && data.model) {
          setCurrentModel(data.model)
        } else if (data.type === 'subtitle_delta') {
          const delta = typeof data.text === 'string' ? data.text : ''
          if (data.reset) {
            setSubtitle(delta)
            setStatusNote('')
          } else if (delta) {
            setSubtitle((prev) => prev + delta)
          }
        } else if (data.type === 'message') {
          const text = typeof data.text === 'string' ? data.text.trim() : ''
          if (!text) return
          if (data.role === 'user') {
            setHeard(text)
          } else if (data.role === 'assistant') {
            setSubtitle(text)
            setStatusNote('')
          } else {
            setStatusNote(text)
          }
        } else if (data.type === 'error' && data.message) {
          setStatusNote(String(data.message))
          setState('error')
        }
      },
    })
    wsRef.current = client
    client.connect()
    return () => {
      stopBrowserRecording()
      client.close()
    }
  }, [])

  const stopBrowserRecording = () => {
    if (mediaRecorderRef.current && mediaRecorderRef.current.state !== 'inactive') {
      try {
        mediaRecorderRef.current.stop()
      } catch {
        // ignore
      }
    }
    mediaRecorderRef.current = null
    if (mediaStreamRef.current) {
      mediaStreamRef.current.getTracks().forEach((t) => t.stop())
      mediaStreamRef.current = null
    }
  }

  const startBrowserRecordingFallback = async () => {
    try {
      if (!navigator.mediaDevices?.getUserMedia) {
        setStatusNote('Microphone API not available in this view.')
        return
      }
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
      mediaStreamRef.current = stream
      const recorder = new MediaRecorder(stream)
      mediaRecorderRef.current = recorder
      audioChunksRef.current = []

      recorder.ondataavailable = (ev) => {
        if (ev.data.size > 0) audioChunksRef.current.push(ev.data)
      }
      recorder.onstop = () => {
        const blob = new Blob(audioChunksRef.current, { type: 'audio/webm' })
        const reader = new FileReader()
        reader.onloadend = () => {
          const result = typeof reader.result === 'string' ? reader.result : ''
          const base64 = result.split(',')[1]
          if (base64 && wsRef.current) {
            setStatusNote('Transcribing…')
            wsRef.current.sendVoiceInput(base64, 'webm')
          }
        }
        reader.readAsDataURL(blob)
        stream.getTracks().forEach((t) => t.stop())
        mediaStreamRef.current = null
      }
      recorder.start(100)
      setStatusNote('Listening (browser mic)…')
      setState('listening')
    } catch {
      setStatusNote('Microphone access denied or unavailable.')
    }
  }

  const toggleMicOrAction = async () => {
    const client = wsRef.current
    if (!client || !client.isOpen()) {
      setStatusNote('Connecting to NEXUS core... please wait.')
      client?.connect()
      return
    }

    if (state === 'speaking') {
      client.sendStopSpeaking()
      return
    }

    if (mediaRecorderRef.current && mediaRecorderRef.current.state === 'recording') {
      stopBrowserRecording()
      setState('thinking')
      return
    }

    if (state === 'idle' || state === 'error') {
      setStatusNote('Listening…')
    }
    const sent = client.sendMicToggle()
    if (!sent) {
      await startBrowserRecordingFallback()
    }
  }

  const replaySubtitle = () => {
    const text = subtitle.trim()
    if (!text) {
      setStatusNote('Nothing to replay yet.')
      return
    }
    if (!wsRef.current?.sendSpeakText(text)) {
      setStatusNote('Not connected to NEXUS core yet.')
      wsRef.current?.connect()
    }
  }

  const clearSubtitle = () => {
    setSubtitle('')
    setStatusNote('')
  }

  const openPalette = () => {
    wsRef.current?.sendGetModels()
    setPaletteOpen((prev) => !prev)
  }

  const toggleKgDrawer = () => {
    setKgDrawerOpen((prev) => {
      const next = !prev
      if (next) {
        wsRef.current?.sendGetKnowledgeGraph()
        wsRef.current?.sendGetApprovals()
      }
      return next
    })
  }

  const handleTogglePrivateMode = () => {
    wsRef.current?.sendTogglePrivateMode()
  }

  const handleScreenVision = (event: { shiftKey: boolean; ctrlKey: boolean; metaKey: boolean }) => {
    // Click: toggle always-on EYE vision OFF/ON. Shift/Ctrl-click: send one fresh JPEG.
    if (event.shiftKey || event.ctrlKey || event.metaKey) {
      wsRef.current?.sendScreenVision('single')
    } else {
      wsRef.current?.sendScreenVision('toggle')
    }
  }

  const handleToggleStealth = async () => {
    const next = !stealthEnabled
    try {
      const api = window.pywebview?.api
      if (api?.toggle_stealth) {
        const res = await api.toggle_stealth(next)
        const applied = Boolean(res?.enabled)
        setStealthEnabled(applied)
        wsRef.current?.sendStealthResult({
          supported: Boolean(res?.supported),
          enabled: applied,
          reason: res?.reason,
        })
        return
      }
    } catch (err) {
      wsRef.current?.sendStealthResult({
        supported: false,
        enabled: false,
        reason: String(err ?? 'toggle_stealth failed'),
      })
    }
    wsRef.current?.sendToggleStealth(next)
  }

  const handleApprovalDecision = (
    act: PendingApproval,
    decision: 'approve' | 'always_allow' | 'deny'
  ) => {
    let customPayload: Record<string, any> | undefined
    if (editingApprovalId === act.id) {
      try {
        customPayload = JSON.parse(editedPayloadText)
      } catch {
        setStatusNote('Edited payload must be valid JSON before approving.')
        return
      }
    }
    wsRef.current?.sendApprovalDecision(act.id, decision, customPayload)
    setPendingApprovals((prev) => prev.filter((item) => item.id !== act.id))
    setEditingApprovalId(null)
  }

  const handleMinimize = () => {
    window.pywebview?.api?.minimize?.()
  }

  const handleClose = () => {
    if (window.pywebview?.api?.close) {
      window.pywebview.api.close()
    } else {
      window.close()
    }
  }

  const stateColor = (DEFAULT_STATES[state] ?? DEFAULT_STATES.idle).color
  const isListening = state === 'listening'
  const isSpeaking = state === 'speaking'
  const isThinking = state === 'thinking'

  return (
    <div
      style={{
        position: 'fixed',
        inset: 0,
        background: 'radial-gradient(circle at 50% 30%, #09182c 0%, #050a14 75%)',
        border: '1px solid rgba(63, 211, 255, 0.25)',
        display: 'flex',
        flexDirection: 'column',
        color: '#e0f7ff',
        fontFamily: "system-ui, -apple-system, 'Segoe UI', Roboto, Ubuntu, sans-serif",
        overflow: 'hidden',
      }}
    >
      {/* Top Drag & Window Controls Bar */}
      <div
        className="pywebview-drag-region"
        style={{
          height: '34px',
          flexShrink: 0,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          padding: '0 6px',
          background: 'rgba(0, 12, 24, 0.9)',
          borderBottom: '1px solid rgba(63, 211, 255, 0.16)',
          cursor: 'grab',
          userSelect: 'none',
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px', fontSize: '12px', fontWeight: 600, letterSpacing: '1px' }}>
          <span
            style={{
              width: '8px',
              height: '8px',
              borderRadius: '50%',
              background: connected ? stateColor : '#ff5252',
              boxShadow: `0 0 8px ${connected ? stateColor : '#ff5252'}`,
            }}
          />
          <span style={{ color: '#e0f7ff' }}>NEXUS</span>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '3px', flexShrink: 0 }}>
          <button
            type="button"
            onClick={handleTogglePrivateMode}
            title={
              privateMode
                ? 'LOCAL private mode — Live disconnected'
                : liveConnected
                  ? 'Native Gemini Live full-duplex connected'
                  : liveAvailable
                    ? 'Native Gemini Live full-duplex — connecting…'
                    : 'Gemini Live unavailable (check API key)'
            }
            aria-label={privateMode ? 'Enable local private mode' : 'Enable Gemini Live'}
            style={{
              height: '22px',
              padding: '0 5px',
              whiteSpace: 'nowrap',
              flexShrink: 0,
              borderRadius: '6px',
              border: privateMode
                ? '1px solid rgba(255, 171, 63, 0.65)'
                : liveConnected
                  ? '1px solid rgba(63, 255, 176, 0.65)'
                  : '1px solid rgba(63, 211, 255, 0.25)',
              background: privateMode
                ? 'rgba(90, 52, 10, 0.5)'
                : liveConnected
                  ? 'rgba(63, 255, 176, 0.16)'
                  : 'rgba(10, 24, 42, 0.85)',
              color: privateMode ? '#ffb83f' : liveConnected ? '#3fffb0' : '#8be9ff',
              boxShadow: liveConnected && !privateMode ? '0 0 8px rgba(63,255,176,0.45)' : 'none',
              cursor: 'pointer',
              fontSize: '9.5px',
              fontWeight: 700,
              letterSpacing: '0.3px',
            }}
          >
            {privateMode ? 'LOCAL' : 'LIVE'}
          </button>
          <button
            type="button"
            onClick={handleScreenVision}
            title="EYE: Always-On by default — click to toggle screen vision OFF/ON (Shift-click for single frame)"
            aria-label="Send screen vision frame"
            style={{
              height: '22px',
              padding: '0 5px',
              whiteSpace: 'nowrap',
              flexShrink: 0,
              borderRadius: '6px',
              border: visionWatch
                ? '1px solid rgba(63, 255, 176, 0.8)'
                : '1px solid rgba(63, 211, 255, 0.25)',
              background: visionWatch ? 'rgba(63, 255, 176, 0.22)' : 'rgba(10, 24, 42, 0.85)',
              color: visionWatch ? '#3fffb0' : '#8be9ff',
              boxShadow: visionWatch ? '0 0 12px rgba(63,255,176,0.9)' : 'none',
              cursor: 'pointer',
              fontSize: '9.5px',
              fontWeight: 700,
            }}
          >
            EYE
          </button>
          <button
            type="button"
            onClick={handleToggleStealth}
            title="Toggle Screen-Share Stealth Mode (WDA_EXCLUDEFROMCAPTURE)"
            aria-label="Toggle Stealth Mode"
            style={{
              height: '22px',
              padding: '0 5px',
              whiteSpace: 'nowrap',
              flexShrink: 0,
              borderRadius: '6px',
              border: stealthEnabled
                ? '1px solid rgba(63, 255, 176, 0.55)'
                : '1px solid rgba(63, 211, 255, 0.25)',
              background: stealthEnabled ? 'rgba(63, 255, 176, 0.16)' : 'rgba(10, 24, 42, 0.85)',
              color: stealthEnabled ? '#3fffb0' : '#8be9ff',
              cursor: 'pointer',
              fontSize: '9.5px',
              fontWeight: 600,
            }}
          >
            {stealthEnabled ? 'STEALTH' : 'HIDE'}
          </button>
          <button
            type="button"
            onClick={toggleKgDrawer}
            title="Knowledge Graph Explorer & Deadlines"
            aria-label="Toggle Knowledge Graph Explorer"
            style={{
              height: '22px',
              padding: '0 5px',
              whiteSpace: 'nowrap',
              flexShrink: 0,
              borderRadius: '6px',
              border: kgDrawerOpen
                ? '1px solid #3fd3ff'
                : '1px solid rgba(63, 211, 255, 0.25)',
              background: kgDrawerOpen ? 'rgba(63, 211, 255, 0.2)' : 'rgba(10, 24, 42, 0.85)',
              color: '#8be9ff',
              cursor: 'pointer',
              fontSize: '9.5px',
              fontWeight: 600,
            }}
          >
            KG
          </button>
          <button
            type="button"
            onClick={openPalette}
            title="Command & Model Palette (Ctrl+K)"
            aria-label="Open command palette"
            style={{
              height: '22px',
              padding: '0 5px',
              whiteSpace: 'nowrap',
              flexShrink: 0,
              borderRadius: '6px',
              border: '1px solid rgba(63, 211, 255, 0.25)',
              background: 'rgba(10, 24, 42, 0.85)',
              color: '#8be9ff',
              cursor: 'pointer',
              fontSize: '9.5px',
              fontWeight: 600,
            }}
          >
            ⌘K
          </button>
          <button
            type="button"
            onClick={handleMinimize}
            title="Minimize"
            aria-label="Minimize window"
            style={{
              width: '22px',
              height: '22px',
              borderRadius: '6px',
              border: '1px solid rgba(63, 211, 255, 0.2)',
              background: 'rgba(10, 24, 42, 0.85)',
              color: '#8be9ff',
              cursor: 'pointer',
              lineHeight: 1,
              fontSize: '13px',
              whiteSpace: 'nowrap',
              flexShrink: 0,
            }}
          >
            −
          </button>
          <button
            type="button"
            onClick={handleClose}
            title="Close"
            aria-label="Close window"
            style={{
              width: '22px',
              height: '22px',
              borderRadius: '6px',
              border: '1px solid rgba(255, 82, 82, 0.35)',
              background: 'rgba(40, 12, 18, 0.85)',
              color: '#ffb0b0',
              cursor: 'pointer',
              lineHeight: 1,
              fontSize: '13px',
              whiteSpace: 'nowrap',
              flexShrink: 0,
            }}
          >
            ×
          </button>
        </div>
      </div>

      {/* Interactive Ring HUD */}
      <div style={{ flex: 1, position: 'relative', minHeight: '170px', overflow: 'hidden' }}>
        <MissionControl
          layers={missionLayers}
          readyProviders={readyProviders}
          onControl={(taskId, action) => wsRef.current?.sendLayerControl(taskId, action)}
          routines={routines}
          clocksData={clocksData}
          onRefreshRoutines={() => wsRef.current?.sendGetRoutines()}
          onRunRoutine={(name) => wsRef.current?.sendRunRoutine(name)}
          onRefreshClocks={() => wsRef.current?.sendGetClocks()}
        />
        <RingHUD
          state={state}
          audioDataRef={audioDataRef}
          onRingClick={toggleMicOrAction}
        />

        {/* Visual UI Pointer / Highlight Reticle */}
        {uiPointer && (
          <div
            style={{
              position: 'absolute',
              bottom: '8px',
              left: '10px',
              right: '10px',
              padding: '6px 10px',
              borderRadius: '10px',
              background: 'rgba(6, 20, 38, 0.92)',
              border: '1px solid rgba(63, 255, 176, 0.65)',
              boxShadow: '0 0 12px rgba(63, 255, 176, 0.25)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
              fontSize: '11px',
              color: '#c9ffe8',
            }}
          >
            <span>
              ◎ Highlighting <strong>{uiPointer.label || 'Target'}</strong> at ({uiPointer.x}, {uiPointer.y})
            </span>
            <button
              type="button"
              onClick={() => setUiPointer(null)}
              style={{ border: 'none', background: 'transparent', color: '#8be9ff', cursor: 'pointer', fontSize: '12px' }}
            >
              ×
            </button>
          </div>
        )}
      </div>

      {/* Subtitle Stage: what Nexus heard + the latest spoken reply */}
      <div className="subtitle-stage">
        <div className="subtitle-heard">
          {heard ? `You: "${heard}"` : 'Tap the ring or the mic to speak'}
        </div>
        <div className={`subtitle-box${isSpeaking ? ' subtitle-speaking' : ''}`}>
          {subtitle ||
            (isThinking
              ? 'Thinking…'
              : isListening
              ? 'Listening…'
              : 'Ask by voice — Nexus answers out loud here.')}
        </div>
        {statusNote && <div className="subtitle-status">{statusNote}</div>}
      </div>

      {/* Live Context Constellation (shown while consulting tools/memories/KG) */}
      {(isThinking || constellationSources.length > 0) && (
        <div
          style={{
            display: 'flex',
            flexWrap: 'wrap',
            alignItems: 'center',
            gap: '5px',
            padding: '4px 10px',
            background: 'rgba(5, 14, 28, 0.95)',
            borderTop: '1px solid rgba(63, 211, 255, 0.14)',
            fontSize: '10px',
          }}
        >
          <span style={{ color: '#8be9ff', opacity: 0.75 }}>✦ Context:</span>
          {constellationSources.length === 0 ? (
            <span style={{ color: 'rgba(224,247,255,0.6)' }}>Indexing workspace & memory…</span>
          ) : (
            constellationSources.map((src, idx) => (
              <span
                key={`${src.kind}-${src.name}-${idx}`}
                style={{
                  padding: '1px 7px',
                  borderRadius: '10px',
                  background: 'rgba(63, 211, 255, 0.12)',
                  border: '1px solid rgba(63, 211, 255, 0.28)',
                  color: '#c9f6ff',
                }}
              >
                {src.kind}: {src.name}
              </span>
            ))
          )}
        </div>
      )}

      {/* Propose-Before-Write Approval Diff Cards */}
      {pendingApprovals.length > 0 && (
        <div
          className="nexus-scroll"
          style={{
            maxHeight: '165px',
            overflowY: 'auto',
            padding: '6px 10px',
            background: '#050d1a',
            borderTop: '1px solid rgba(255, 171, 63, 0.35)',
            display: 'flex',
            flexDirection: 'column',
            gap: '6px',
          }}
        >
          {pendingApprovals.map((act) => {
            const isEditing = editingApprovalId === act.id
            const canAlwaysAllow = act.tier !== 'high'
            return (
              <div
                key={act.id}
                style={{
                  padding: '8px',
                  borderRadius: '8px',
                  background: '#081629',
                  border: '1px solid rgba(255, 171, 63, 0.45)',
                  fontSize: '11px',
                }}
              >
                <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '4px' }}>
                  <span style={{ color: '#ffd180', fontWeight: 700 }}>
                    {act.action_type} · {act.tier.toUpperCase()}
                  </span>
                  <span style={{ color: 'rgba(224,247,255,0.55)', fontSize: '10px' }}>#{act.id}</span>
                </div>
                <div style={{ color: '#e0f7ff', marginBottom: '5px' }}>{act.description}</div>
                {isEditing ? (
                  <textarea
                    value={editedPayloadText}
                    onChange={(e) => setEditedPayloadText(e.target.value)}
                    rows={3}
                    style={{
                      width: '100%',
                      boxSizing: 'border-box',
                      borderRadius: '6px',
                      border: '1px solid rgba(63, 211, 255, 0.35)',
                      background: '#040a14',
                      color: '#c9f6ff',
                      fontFamily: 'monospace',
                      fontSize: '10px',
                      padding: '4px',
                      marginBottom: '6px',
                    }}
                  />
                ) : (
                  <pre
                    style={{
                      margin: '0 0 6px',
                      padding: '4px 6px',
                      borderRadius: '6px',
                      background: '#040a14',
                      color: '#8be9ff',
                      fontSize: '10px',
                      maxHeight: '58px',
                      overflow: 'auto',
                      whiteSpace: 'pre-wrap',
                    }}
                  >
                    {JSON.stringify(act.payload, null, 2)}
                  </pre>
                )}
                <div style={{ display: 'flex', gap: '4px', flexWrap: 'wrap' }}>
                  <button
                    type="button"
                    onClick={() => handleApprovalDecision(act, 'approve')}
                    style={{
                      padding: '3px 8px',
                      borderRadius: '6px',
                      border: 'none',
                      background: '#3fffb0',
                      color: '#050a14',
                      fontWeight: 700,
                      fontSize: '10px',
                      cursor: 'pointer',
                    }}
                  >
                    Approve
                  </button>
                  {canAlwaysAllow && (
                    <button
                      type="button"
                      onClick={() => handleApprovalDecision(act, 'always_allow')}
                      style={{
                        padding: '3px 8px',
                        borderRadius: '6px',
                        border: '1px solid rgba(63, 211, 255, 0.45)',
                        background: 'rgba(63, 211, 255, 0.14)',
                        color: '#8be9ff',
                        fontSize: '10px',
                        cursor: 'pointer',
                      }}
                    >
                      Always Allow
                    </button>
                  )}
                  <button
                    type="button"
                    onClick={() => {
                      if (isEditing) {
                        setEditingApprovalId(null)
                      } else {
                        setEditingApprovalId(act.id)
                        setEditedPayloadText(JSON.stringify(act.payload ?? {}, null, 2))
                      }
                    }}
                    style={{
                      padding: '3px 8px',
                      borderRadius: '6px',
                      border: '1px solid rgba(255, 255, 255, 0.2)',
                      background: '#0b1c32',
                      color: '#e0f7ff',
                      fontSize: '10px',
                      cursor: 'pointer',
                    }}
                  >
                    {isEditing ? 'Cancel Edit' : 'Edit Payload'}
                  </button>
                  <button
                    type="button"
                    onClick={() => handleApprovalDecision(act, 'deny')}
                    style={{
                      padding: '3px 8px',
                      borderRadius: '6px',
                      border: '1px solid rgba(255, 82, 82, 0.45)',
                      background: 'rgba(255, 82, 82, 0.15)',
                      color: '#ffb0b0',
                      fontSize: '10px',
                      cursor: 'pointer',
                    }}
                  >
                    Deny
                  </button>
                </div>
              </div>
            )
          })}
        </div>
      )}

      {/* Toggleable Knowledge Graph & Deadlines Drawer */}
      {kgDrawerOpen && (
        <div
          style={{
            maxHeight: '175px',
            display: 'flex',
            flexDirection: 'column',
            padding: '8px 10px',
            background: '#061222',
            borderTop: '1px solid rgba(63, 211, 255, 0.3)',
            gap: '6px',
          }}
        >
          <div style={{ display: 'flex', gap: '6px', alignItems: 'center' }}>
            <span style={{ fontSize: '11px', fontWeight: 700, color: '#8be9ff' }}>MEMORY GRAPH</span>
            <input
              value={kgFilter}
              onChange={(e) => setKgFilter(e.target.value)}
              placeholder="Filter entities or deadlines..."
              style={{
                flex: 1,
                height: '24px',
                borderRadius: '6px',
                border: '1px solid rgba(63, 211, 255, 0.25)',
                background: '#040a14',
                color: '#e0f7ff',
                fontSize: '11px',
                padding: '0 8px',
                outline: 'none',
              }}
            />
            <button
              type="button"
              onClick={() => wsRef.current?.sendGetKnowledgeGraph()}
              style={{
                height: '24px',
                padding: '0 7px',
                borderRadius: '6px',
                border: '1px solid rgba(63, 211, 255, 0.25)',
                background: '#0b1d34',
                color: '#8be9ff',
                fontSize: '10px',
                cursor: 'pointer',
              }}
            >
              ↻
            </button>
          </div>
          <div className="nexus-scroll" style={{ overflowY: 'auto', fontSize: '10px', display: 'flex', flexDirection: 'column', gap: '4px' }}>
            {dueItems
              .filter((d) => !kgFilter || `${d.title} ${d.due_date}`.toLowerCase().includes(kgFilter.toLowerCase()))
              .slice(0, 4)
              .map((d, idx) => (
                <div
                  key={`due-${idx}`}
                  style={{
                    padding: '4px 7px',
                    borderRadius: '6px',
                    background: 'rgba(255, 171, 63, 0.12)',
                    border: '1px solid rgba(255, 171, 63, 0.28)',
                    color: '#ffd9a0',
                  }}
                >
                  DUE {d.due_date}: {d.title}
                </div>
              ))}
            {kgEntities
              .filter((en) => !kgFilter || `${en.name} ${en.type}`.toLowerCase().includes(kgFilter.toLowerCase()))
              .slice(0, 10)
              .map((en) => (
                <div
                  key={en.id}
                  style={{
                    padding: '4px 7px',
                    borderRadius: '6px',
                    background: '#08182d',
                    border: '1px solid rgba(63, 211, 255, 0.14)',
                    color: '#d6f4ff',
                  }}
                >
                  <span style={{ color: '#3fffb0', fontWeight: 600 }}>{en.type}</span> · {en.name}
                </div>
              ))}
            {kgRelations
              .filter((rl) => !kgFilter || `${rl.source} ${rl.type} ${rl.target}`.toLowerCase().includes(kgFilter.toLowerCase()))
              .slice(0, 8)
              .map((rl, idx) => (
                <div key={`rel-${idx}`} style={{ color: '#8be9ff', paddingLeft: '4px' }}>
                  {rl.source} —[{rl.type}]→ {rl.target}
                </div>
              ))}
            {dueItems.length === 0 && kgEntities.length === 0 && (
              <div style={{ color: 'rgba(224,247,255,0.5)' }}>No Knowledge Graph entries yet.</div>
            )}
          </div>
        </div>
      )}

      {/* Live Tool Activity Bar */}
      {toolEvents.length > 0 && (
        <div
          style={{
            display: 'flex',
            flexWrap: 'wrap',
            gap: '6px',
            padding: '5px 10px',
            background: '#040912',
            borderTop: '1px solid rgba(63, 211, 255, 0.14)',
          }}
        >
          {toolEvents.map((t, idx) => (
            <span
              key={`${t.tool}-${idx}`}
              style={{
                fontSize: '10px',
                padding: '2px 7px',
                borderRadius: '10px',
                border: `1px solid ${
                  t.status === 'running'
                    ? 'rgba(255,171,63,0.4)'
                    : t.status === 'success'
                    ? 'rgba(63,255,176,0.35)'
                    : 'rgba(255,82,82,0.4)'
                }`,
                color:
                  t.status === 'running' ? '#ffd9a0' : t.status === 'success' ? '#3fffb0' : '#ffb0b0',
                background: 'rgba(10, 22, 38, 0.8)',
              }}
            >
              {t.status === 'running' ? '⟳ ' : t.status === 'success' ? '✓ ' : '✗ '}
              {t.tool}
              {t.duration_ms != null ? ` · ${Math.round(t.duration_ms)}ms` : ''}
            </span>
          ))}
        </div>
      )}

      {/* Centered Voice Dock */}
      <div className="voice-dock">
        <button
            type="button"
            onClick={toggleMicOrAction}
            title={
              isListening
                ? 'Listening (click to stop)'
                : isSpeaking
                ? 'Speaking (click to stop)'
                : 'Voice input (click to speak)'
            }
            aria-label="Toggle microphone"
            style={{
              width: '40px',
              height: '40px',
              flexShrink: 0,
              borderRadius: '50%',
              border: `1px solid ${
                isListening ? '#3fd3ff' : isSpeaking ? '#3fffb0' : isThinking ? '#ffab3f' : 'rgba(63,211,255,0.4)'
              }`,
              background: isListening
                ? 'rgba(63, 211, 255, 0.28)'
                : isSpeaking
                ? 'rgba(63, 255, 176, 0.25)'
                : isThinking
                ? 'rgba(255, 171, 63, 0.22)'
                : 'rgba(10, 26, 46, 0.9)',
              color: isListening ? '#c9f6ff' : isSpeaking ? '#3fffb0' : isThinking ? '#ffab3f' : '#3fd3ff',
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              animation: isListening ? 'micPulse 1.2s ease-in-out infinite' : 'none',
            }}
          >
            {isSpeaking ? (
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round">
                <polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5" />
                <line x1="23" y1="9" x2="17" y2="15" />
                <line x1="17" y1="9" x2="23" y2="15" />
              </svg>
            ) : (
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round">
                <path d="M12 2a3 3 0 0 0-3 3v7a3 3 0 0 0 6 0V5a3 3 0 0 0-3-3z" />
                <path d="M19 10v2a7 7 0 0 1-14 0v-2" />
                <line x1="12" y1="19" x2="12" y2="22" />
              </svg>
            )}
          </button>

        <button
          type="button"
          className="voice-btn"
          onClick={() => {
            const next = !handsFreeEnabled
            setHandsFreeEnabled(next)
            wsRef.current?.sendToggleHandsFree(next)
          }}
          title="Toggle Hey Nexus hands-free wake word"
          aria-label="Toggle hands-free mode"
        >
          HANDS-FREE {handsFreeEnabled ? 'ON' : 'OFF'}
        </button>

        <button
          type="button"
          className="voice-btn"
          onClick={replaySubtitle}
          title="Replay the current subtitle"
          aria-label="Replay subtitle"
        >
          🔊 Replay
        </button>
        <button
          type="button"
          className="voice-btn"
          onClick={clearSubtitle}
          title="Clear the subtitle"
          aria-label="Clear subtitle"
        >
          Clear
        </button>
      </div>

      {/* Ctrl+K Quick Command & Model Palette */}
      {paletteOpen && (
        <div
          onClick={() => setPaletteOpen(false)}
          style={{
            position: 'fixed',
            inset: 0,
            background: 'rgba(2, 6, 14, 0.78)',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            padding: '16px',
            zIndex: 50,
          }}
        >
          <div
            onClick={(e) => e.stopPropagation()}
            style={{
              width: '100%',
              maxWidth: '320px',
              background: '#081426',
              border: '1px solid rgba(63, 211, 255, 0.35)',
              borderRadius: '12px',
              padding: '12px',
              boxShadow: '0 12px 32px rgba(0, 0, 0, 0.6)',
            }}
          >
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '10px' }}>
              <span style={{ fontSize: '12px', fontWeight: 700, color: '#8be9ff' }}>COMMAND PALETTE</span>
              <button
                type="button"
                onClick={() => setPaletteOpen(false)}
                style={{ border: 'none', background: 'transparent', color: '#8be9ff', cursor: 'pointer', fontSize: '14px' }}
              >
                ×
              </button>
            </div>

            <div style={{ display: 'flex', flexDirection: 'column', gap: '6px', marginBottom: '10px' }}>
              <button
                type="button"
                onClick={() => {
                  setSubtitle('')
                  setStatusNote('')
                  setToolEvents([])
                  setPaletteOpen(false)
                }}
                style={{
                  textAlign: 'left',
                  padding: '6px 10px',
                  borderRadius: '8px',
                  border: '1px solid rgba(63,211,255,0.2)',
                  background: '#0c1c33',
                  color: '#e0f7ff',
                  cursor: 'pointer',
                  fontSize: '12px',
                }}
              >
                Clear subtitle & tool log
              </button>
              <button
                type="button"
                onClick={() => {
                  wsRef.current?.sendStopSpeaking()
                  setPaletteOpen(false)
                }}
                style={{
                  textAlign: 'left',
                  padding: '6px 10px',
                  borderRadius: '8px',
                  border: '1px solid rgba(63,211,255,0.2)',
                  background: '#0c1c33',
                  color: '#e0f7ff',
                  cursor: 'pointer',
                  fontSize: '12px',
                }}
              >
                Stop voice / TTS playback
              </button>
            </div>

            <div style={{ display: 'flex', gap: '4px', marginBottom: '8px' }}>
              {(['models', 'actions', 'usage'] as const).map((tab) => (
                <button
                  key={tab}
                  type="button"
                  onClick={() => {
                    setPaletteTab(tab)
                    if (tab === 'models') wsRef.current?.sendGetModels()
                    if (tab === 'actions') wsRef.current?.sendGetActions()
                    if (tab === 'usage') wsRef.current?.sendGetAppUsage()
                  }}
                  style={{
                    flex: 1,
                    padding: '4px 6px',
                    borderRadius: '6px',
                    border: paletteTab === tab ? '1px solid #3fd3ff' : '1px solid rgba(63,211,255,0.18)',
                    background: paletteTab === tab ? 'rgba(63,211,255,0.16)' : '#0a182b',
                    color: paletteTab === tab ? '#8be9ff' : 'rgba(224,247,255,0.65)',
                    cursor: 'pointer',
                    fontSize: '10px',
                    textTransform: 'uppercase',
                  }}
                >
                  {tab === 'models' ? 'Models' : tab === 'actions' ? 'Audit Log' : 'App Usage'}
                </button>
              ))}
            </div>

            {paletteTab === 'models' && (
              <div className="nexus-scroll" style={{ maxHeight: '140px', overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: '4px' }}>
                {models.length === 0 ? (
                  <div style={{ fontSize: '11px', color: 'rgba(224,247,255,0.5)' }}>No models reported.</div>
                ) : (
                  models.map((m) => (
                    <button
                      key={m.id}
                      type="button"
                      onClick={() => {
                        wsRef.current?.sendSetModel(m.id)
                        setPaletteOpen(false)
                      }}
                      style={{
                        display: 'flex',
                        justifyContent: 'space-between',
                        alignItems: 'center',
                        padding: '6px 8px',
                        borderRadius: '8px',
                        border: m.id === currentModel ? '1px solid #3fffb0' : '1px solid rgba(63,211,255,0.15)',
                        background: m.id === currentModel ? 'rgba(63,255,176,0.12)' : '#0a182b',
                        color: '#e0f7ff',
                        cursor: 'pointer',
                        fontSize: '11px',
                      }}
                    >
                      <span style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{m.id}</span>
                      <span style={{ fontSize: '9px', color: '#8be9ff', marginLeft: '6px' }}>{m.provider}</span>
                    </button>
                  ))
                )}
              </div>
            )}

            {paletteTab === 'actions' && (
              <div className="nexus-scroll" style={{ maxHeight: '140px', overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: '4px' }}>
                {actionsLog.length === 0 ? (
                  <div style={{ fontSize: '11px', color: 'rgba(224,247,255,0.5)' }}>No audited tool actions yet.</div>
                ) : (
                  actionsLog.slice(0, 15).map((a, idx) => {
                    const toolName = a.tool || 'unknown'
                    const tsLabel =
                      typeof a.ts === 'number'
                        ? new Date(a.ts * 1000).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' })
                        : ''
                    const rawRes = String(a.result ?? '')
                    let isErr = false
                    if (rawRes.trim().startsWith('{')) {
                      try {
                        const parsed = JSON.parse(rawRes)
                        if (parsed && typeof parsed === 'object' && parsed.success === false) isErr = true
                      } catch {
                        // keep non-JSON fallback check
                      }
                    } else if (/^(error|failed|blocked)\b/i.test(rawRes.trim())) {
                      isErr = true
                    }
                    const argsPreview = String(a.args ?? '').trim()
                    return (
                      <div
                        key={`${a.ts ?? idx}-${idx}`}
                        style={{
                          padding: '5px 8px',
                          borderRadius: '8px',
                          background: '#0a182b',
                          border: `1px solid ${isErr ? 'rgba(255,95,95,0.28)' : 'rgba(63,211,255,0.12)'}`,
                          fontSize: '10px',
                          color: '#d6f4ff',
                        }}
                      >
                        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '6px' }}>
                          <span style={{ color: isErr ? '#ff8b8b' : '#3fffb0', fontWeight: 600 }}>{toolName}</span>
                          <span style={{ fontSize: '9px', color: 'rgba(224,247,255,0.55)' }}>
                            {isErr ? 'FAIL' : 'OK'}{tsLabel ? ` · ${tsLabel}` : ''}
                          </span>
                        </div>
                        {argsPreview && argsPreview !== '{}' && (
                          <div style={{ fontSize: '9px', color: 'rgba(224,247,255,0.68)', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap', marginTop: '2px' }}>
                            {argsPreview.slice(0, 56)}
                          </div>
                        )}
                      </div>
                    )
                  })
                )}
              </div>
            )}

            {paletteTab === 'usage' && (
              <div className="nexus-scroll" style={{ maxHeight: '140px', overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: '4px' }}>
                {appUsage.length === 0 ? (
                  <div style={{ fontSize: '11px', color: 'rgba(224,247,255,0.5)' }}>No foreground app activity recorded today.</div>
                ) : (
                  appUsage.slice(0, 12).map((u, idx) => (
                    <div
                      key={u.app ?? idx}
                      style={{
                        display: 'flex',
                        justifyContent: 'space-between',
                        padding: '5px 8px',
                        borderRadius: '8px',
                        background: '#0a182b',
                        border: '1px solid rgba(63,211,255,0.12)',
                        fontSize: '10px',
                        color: '#d6f4ff',
                      }}
                    >
                      <span>{u.app}</span>
                      <span style={{ color: '#8be9ff' }}>{Math.round((u.seconds ?? 0) / 60)}m</span>
                    </div>
                  ))
                )}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  )
}
