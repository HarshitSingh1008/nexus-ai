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

export interface WsMessageCoreToUi {
  type: 'state' | 'audio' | 'message' | 'config' | 'pong' | 'response' | 'error' | 'tool_event' | 'models' | 'model_changed'
  [key: string]: any
}

export interface WsMessageUiToCore {
  type: 'user_input' | 'ping' | 'mic_toggle' | 'mic_start' | 'mic_stop' | 'stop_speaking' | 'voice_input' | 'speak_text' | 'get_models' | 'set_model'
  [key: string]: any
}
