// No shared runtime imports needed; all types are local.

export type MessageHandler = (data: any) => void

export interface WsClientOptions {
  url?: string
  reconnectInitialDelay?: number
  reconnectMaxDelay?: number
  heartbeatIntervalMs?: number
  onMessage?: MessageHandler
  onOpen?: () => void
  onClose?: () => void
  onError?: (err: any) => void
}

export class WsClient {
  private ws: WebSocket | null = null
  private url: string
  private reconnectInitialDelay: number
  private reconnectMaxDelay: number
  private heartbeatIntervalMs: number
  private onMessage: MessageHandler | undefined
  private onOpen: (() => void) | undefined
  private onClose: (() => void) | undefined
  private onError: ((err: any) => void) | undefined
  private reconnectTimer: ReturnType<typeof setTimeout> | null = null
  private heartbeatTimer: ReturnType<typeof setInterval> | null = null
  private closedByUser = false
  private reconnectAttempts = 0

  constructor(options: WsClientOptions = {}) {
    this.url = options.url ?? 'ws://127.0.0.1:8765/nexus/overlay'
    this.reconnectInitialDelay = options.reconnectInitialDelay ?? 1000
    this.reconnectMaxDelay = options.reconnectMaxDelay ?? 30000
    this.heartbeatIntervalMs = options.heartbeatIntervalMs ?? 10000
    this.onMessage = options.onMessage
    this.onOpen = options.onOpen
    this.onClose = options.onClose
    this.onError = options.onError
  }

  connect(): void {
    if (this.ws && (this.ws.readyState === WebSocket.OPEN || this.ws.readyState === WebSocket.CONNECTING)) {
      return
    }
    this.closedByUser = false
    this.ws = new WebSocket(this.url)
    this.ws.onopen = () => {
      this.reconnectAttempts = 0
      if (this.heartbeatTimer !== null) {
        clearInterval(this.heartbeatTimer)
      }
      this.heartbeatTimer = setInterval(() => {
        if (this.ws && this.ws.readyState === WebSocket.OPEN) {
          this.send({ type: 'ping', ts: Date.now() })
        }
      }, this.heartbeatIntervalMs)
      if (this.onOpen) this.onOpen()
    }
    this.ws.onmessage = (ev) => {
      try {
        const data = JSON.parse(ev.data)
        if (this.onMessage) this.onMessage(data)
      } catch (e) {
        if (this.onError) this.onError(e)
      }
    }
    this.ws.onclose = () => {
      if (this.heartbeatTimer !== null) {
        clearInterval(this.heartbeatTimer)
        this.heartbeatTimer = null
      }
      if (this.closedByUser) {
        if (this.onClose) this.onClose()
        return
      }
      this.scheduleReconnect()
      if (this.onClose) this.onClose()
    }
    this.ws.onerror = (err) => {
      if (this.onError) this.onError(err)
    }
  }

  private scheduleReconnect(): void {
    if (this.reconnectTimer !== null) {
      clearTimeout(this.reconnectTimer)
    }
    this.reconnectAttempts += 1
    const delay = Math.min(
      this.reconnectInitialDelay * Math.pow(2, this.reconnectAttempts - 1),
      this.reconnectMaxDelay
    )
    this.reconnectTimer = setTimeout(() => {
      this.connect()
    }, delay)
  }

  send(data: any): boolean {
    if (this.ws && this.ws.readyState === WebSocket.OPEN) {
      this.ws.send(JSON.stringify(data))
      return true
    }
    return false
  }

  sendUserInput(text: string): boolean {
    return this.send({ type: 'user_input', text })
  }

  sendMicToggle(): boolean {
    return this.send({ type: 'mic_toggle' })
  }

  sendStopSpeaking(): boolean {
    return this.send({ type: 'stop_speaking' })
  }

  sendVoiceInput(audioBase64: string, format = 'webm'): boolean {
    return this.send({ type: 'voice_input', audio: audioBase64, format })
  }

  sendSpeakText(text: string): boolean {
    return this.send({ type: 'speak_text', text })
  }

  sendGetModels(): boolean {
    return this.send({ type: 'get_models' })
  }

  sendSetModel(model: string): boolean {
    return this.send({ type: 'set_model', model })
  }

  sendGetActions(): boolean {
    return this.send({ type: 'get_actions' })
  }

  sendGetAppUsage(): boolean {
    return this.send({ type: 'get_app_usage' })
  }

  sendGetApprovals(): boolean {
    return this.send({ type: 'get_approvals' })
  }

  sendApprovalDecision(
    actionId: string,
    decision: 'approve' | 'always_allow' | 'deny',
    payload?: Record<string, any>
  ): boolean {
    const body: Record<string, any> = {
      type: 'approval_decision',
      action_id: actionId,
      decision,
    }
    if (payload !== undefined) {
      body.payload = payload
    }
    return this.send(body)
  }

  sendGetKnowledgeGraph(): boolean {
    return this.send({ type: 'get_knowledge_graph' })
  }

  sendToggleStealth(enabled?: boolean): boolean {
    return this.send({ type: 'toggle_stealth', enabled })
  }

  sendStealthResult(result: { supported?: boolean; enabled?: boolean; reason?: string }): boolean {
    return this.send({ type: 'stealth_result', ...result })
  }

  sendSetPrivateMode(enabled: boolean): boolean {
    return this.send({ type: 'set_private_mode', enabled })
  }

  sendTogglePrivateMode(): boolean {
    return this.send({ type: 'toggle_private_mode' })
  }

  sendScreenVision(mode: 'single' | 'watch' | 'toggle' = 'single'): boolean {
    return this.send({ type: 'screen_vision', mode })
  }

  sendLiveToggle(): boolean {
    return this.send({ type: 'live_toggle' })
  }

  sendToggleHandsFree(enabled?: boolean): boolean {
    return this.send({ type: 'toggle_hands_free', enabled })
  }

  sendEnrollVoiceprint(): boolean {
    return this.send({ type: 'enroll_voiceprint' })
  }

  sendGetLiveStatus(): boolean {
    return this.send({ type: 'get_live_status' })
  }

  sendGetLayers(): boolean {
    return this.send({ type: 'get_layers' })
  }

  sendLayerControl(taskId: string, action: 'pause' | 'resume' | 'cancel'): boolean {
    return this.send({ type: 'layer_control', task_id: taskId, action })
  }

  sendGetRoutines(): boolean {
    return this.send({ type: 'control', action: 'get_routines' } as any)
  }

  sendRunRoutine(name: string): boolean {
    return this.send({ type: 'control', action: `run_routine:${name}` } as any)
  }

  sendGetClocks(): boolean {
    return this.send({ type: 'control', action: 'get_clocks' } as any)
  }

  sendControl(action: string): boolean {
    return this.send({ type: 'control', action })
  }

  close(): void {
    this.closedByUser = true
    if (this.reconnectTimer !== null) {
      clearTimeout(this.reconnectTimer)
      this.reconnectTimer = null
    }
    if (this.heartbeatTimer !== null) {
      clearInterval(this.heartbeatTimer)
      this.heartbeatTimer = null
    }
    if (this.ws) {
      this.ws.close()
      this.ws = null
    }
  }

  isOpen(): boolean {
    return this.ws !== null && this.ws.readyState === WebSocket.OPEN
  }
}
