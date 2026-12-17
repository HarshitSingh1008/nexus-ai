export type State = 'idle' | 'listening' | 'thinking' | 'speaking' | 'error'

export interface StateConfig {
  color: string
  accent: string
  speed: number
}

export interface Config {
  ringCount: number
  ringBaseRadiusRatio: number
  ringMultipliers: number[]
  ringLineWidths: number[]
  ringDashPatterns: [number, number][]
  ringRotationSpeeds: number[]
  ringGlobalAlphas: number[]
  barCount: number
  barBaseRadiusRatio: number
  barMinLength: number
  barMaxLength: number
  barLineWidth: number
  barShadowBlur: number
  coreRadiusRatio: number
  coreShadowBlur: number
  particleBurstCount: number
  particleBaseSpeed: number
  particleSpeedVariance: number
  particleBaseLife: number
  particleDecayMin: number
  particleDecayMax: number
  particleSize: number
  particleShadowBlur: number
  idleBreatheSpeed: number
  idleBreatheAmplitude: number
  activeBreatheFactor: number
  sweepSpeedFactor: number
  sweepArcAngle: number
  errorJitterProbability: number
  errorJitterAlpha: number
  bloomStrength: number
  bloomThreshold: number
  bloomRadius: number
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
