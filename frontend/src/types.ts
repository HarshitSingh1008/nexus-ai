export type State = 'idle' | 'listening' | 'thinking' | 'speaking' | 'error'
export type HudTheme = 'cyber_cobalt' | 'crimson_sovereign' | 'stealth_obsidian'
export type CursorMode = 'agent_cursor' | 'system_cursor'
export type CursorSpeed = 'slow' | 'balanced' | 'fast' | 'deliberate'
export type CursorAccent = 'sovereign_crimson' | 'skydive_cobalt'

export interface AudioDataStore {
  current: { level: number; bins: number[] }
  listeners: Set<(bins: number[]) => void>
}

export interface AudioDeviceInfo {
  index: number
  name: string
  hostapi: string
  channels: number
  default_samplerate: number
  is_default: boolean
}

export interface McpServer {
  id?: string
  name?: string
  status?: string
  transport?: string
  connected?: boolean
  ready?: boolean
  required_env?: string[]
  missing_env?: string[]
  description?: string
}

export interface HudTelemetry {
  audio_devices: AudioDeviceInfo[]
  active_audio_device: { index: number | null; name: string; hostapi: string; sample_rate: number }
  speaker_muted: boolean
  mic_muted: boolean
  key_pool: { slot_count: number; active_slot: number; env_names: string[]; total_slots?: number; healthy_slots?: number; slots?: Array<{ slot: number; state: string }> }
  mcp_hub: {
    ready: number
    total: number
    ready_count?: number
    total_count?: number
    servers: McpServer[]
  }
  hud_config: { theme: HudTheme; cursor_mode: CursorMode; cursor_speed: CursorSpeed; cursor_accent: CursorAccent }
  phone_remote: boolean
}

export interface SystemTelemetry {
  type: 'system_telemetry'
  brain_state: string
  active_engine: 'gemini-live-1' | 'gemini-4-live' | 'thinking_executor'
  key_pool: {
    active_slot: number
    total_slots: number
    healthy_slots: number
    slots: Array<{ slot: number; state: string }>
  }
  tools_armed: number
  tools_run_count: number
  mcp_calls_count: number
  recent_tools: Array<{
    name: string
    action: string
    duration_ms: number | null
    status: string
    ts: number
  }>
  task_progress?: {
    active: boolean
    phase: 'IDLE' | 'PLANNING' | 'EXECUTING' | 'VERIFYING' | 'VERIFIED' | 'FAILED'
    step_current: number
    step_total: number
    current_tool: string
    label: string
    can_abort: boolean
    cpu_pct?: number
    ram_pct?: number
  }
  runtime: {
    rss_mb: number
    eye_rollover_pct: number
    eye_enabled: boolean
    phone_remote_active: boolean
    active_window_title: string
    cursor_xy: [number, number]
  }
  audio_rms: { mic: number; speaker: number }
}

export interface SubtitleUpdate {
  speaker: 'user' | 'nexus'
  text: string
  action_badge: string
  is_final: boolean
  reset?: boolean
}

export interface ToolActivity {
  tool: string
  status: 'running' | 'success' | 'error'
  duration_ms?: number
}

export interface ModelInfo {
  id: string
  provider: string
}

export interface PendingApproval {
  id: string
  action_type: string
  description: string
  payload: Record<string, any>
  permission_key: string
  tier: string
  status: string
  created_at?: string
  expires_at?: string
}

export interface ConstellationSource {
  kind: string
  name: string
  status?: string
}

export interface KnowledgeEntity {
  id: string
  type: string
  name: string
  properties?: Record<string, any>
}

export interface KnowledgeRelation {
  source: string
  target: string
  type: string
}

export interface DueItem {
  title: string
  due_date: string
  course_or_project?: string
  is_exam?: boolean
}

export interface UiPointerTarget {
  x: number
  y: number
  label?: string
  width?: number
  height?: number
  duration_ms?: number
}

export interface AuditActionEntry {
  ts?: number
  channel?: string
  tool?: string
  args?: string
  result?: string
}

export interface WsMessageCoreToUi {
  type:
    | 'state'
    | 'audio'
    | 'message'
    | 'subtitle_delta'
    | 'config'
    | 'pong'
    | 'response'
    | 'error'
    | 'tool_event'
    | 'models'
    | 'model_changed'
    | 'actions_log'
    | 'app_usage'
    | 'approval_request'
    | 'approval_requests'
    | 'approval_updated'
    | 'context_constellation'
    | 'knowledge_graph'
    | 'ui_pointer'
    | 'set_stealth'
    | 'summon_overlay'
    | 'demote_overlay'
    | 'stealth_status'
    | 'status_alert'
    | 'approval_diff_card'
    | 'vision_status'
    | 'live_status'
    | 'hands_free_status'
    | 'layer_update'
    | 'layers_snapshot'
    | 'hydra_status'
    | 'routines_snapshot'
    | 'clocks_snapshot'
  [key: string]: any
}

export interface WsMessageUiToCore {
  type:
    | 'user_input'
    | 'ping'
    | 'mic_toggle'
    | 'mic_start'
    | 'mic_stop'
    | 'stop_speaking'
    | 'voice_input'
    | 'speak_text'
    | 'get_models'
    | 'set_model'
    | 'get_actions'
    | 'get_app_usage'
    | 'get_approvals'
    | 'approval_decision'
    | 'get_routines'
    | 'run_routine'
    | 'get_clocks'
    | 'get_knowledge_graph'
    | 'toggle_stealth'
    | 'stealth_result'
    | 'toggle_hands_free'
    | 'hands_free_status'
    | 'enroll_voiceprint'
    | 'get_layers'
    | 'layer_control'
  [key: string]: any
}
