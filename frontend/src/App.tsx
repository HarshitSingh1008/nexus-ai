import { useEffect, useRef, useState } from 'react'
import { RingHUD } from './components/RingHUD'
import { WsClient } from './bridge/ws'
import { DEFAULT_STATES } from './config/hud.config'
import type { State } from './types'

interface Message {
  id: string
  role: 'user' | 'assistant' | 'system'
  text: string
}

declare global {
  interface Window {
    pywebview?: {
      api?: {
        minimize?: () => void
        close?: () => void
      }
    }
  }
}

export default function App() {
  const [state, setState] = useState<State>('idle')
  const [connected, setConnected] = useState(false)
  const [audioLevel, setAudioLevel] = useState(0.2)
  const [audioBins, setAudioBins] = useState<number[]>(Array(40).fill(0.1))
  const [messages, setMessages] = useState<Message[]>([])
  const [input, setInput] = useState('')

  const wsRef = useRef<WsClient | null>(null)
  const messagesEndRef = useRef<HTMLDivElement | null>(null)
  const mediaRecorderRef = useRef<MediaRecorder | null>(null)
  const mediaStreamRef = useRef<MediaStream | null>(null)
  const audioChunksRef = useRef<Blob[]>([])
  const lastLocalUserMsgRef = useRef<{ text: string; ts: number } | null>(null)

  const appendMessage = (role: Message['role'], text: string) => {
    const clean = text.trim()
    if (!clean) return
    setMessages((prev) => [
      ...prev.slice(-99),
      { id: `${Date.now()}-${Math.random().toString(36).slice(2, 7)}`, role, text: clean },
    ])
  }

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  useEffect(() => {
    const client = new WsClient({
      onOpen: () => {
        setConnected(true)
      },
      onClose: () => {
        setConnected(false)
      },
      onMessage: (data) => {
        if (data.type === 'state' && data.value) {
          setState(data.value as State)
        } else if (data.type === 'audio') {
          if (typeof data.level === 'number') setAudioLevel(data.level)
          if (Array.isArray(data.bins)) setAudioBins(data.bins)
        } else if (data.type === 'message') {
          if (data.role && data.text) {
            if (data.role === 'user') {
              const last = lastLocalUserMsgRef.current
              if (last && last.text === data.text.trim() && Date.now() - last.ts < 5000) {
                lastLocalUserMsgRef.current = null
                return
              }
            }
            appendMessage(data.role, data.text)
          }
        } else if (data.type === 'response' && data.text) {
          // Handled via EventBus message when available; ignore if duplicate
        } else if (data.type === 'error' && data.message) {
          appendMessage('system', data.message)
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
        appendMessage('system', 'Microphone API not available in this view.')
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
            wsRef.current.sendVoiceInput(base64, 'webm')
          }
        }
        reader.readAsDataURL(blob)
        stream.getTracks().forEach((t) => t.stop())
        mediaStreamRef.current = null
      }
      recorder.start(100)
      setState('listening')
    } catch {
      appendMessage('system', 'Microphone access denied or unavailable.')
    }
  }

  const toggleMicOrAction = async () => {
    const client = wsRef.current
    if (!client || !client.isOpen()) {
      appendMessage('system', 'Connecting to NEXUS core... please wait.')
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

    const sent = client.sendMicToggle()
    if (!sent) {
      await startBrowserRecordingFallback()
    }
  }

  const send = () => {
    const text = input.trim()
    if (!text) return
    const client = wsRef.current
    if (!client || !client.isOpen()) {
      appendMessage('system', 'Not connected to NEXUS core yet.')
      client?.connect()
      return
    }
    lastLocalUserMsgRef.current = { text, ts: Date.now() }
    client.sendUserInput(text)
    appendMessage('user', text)
    setInput('')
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
          padding: '0 10px 0 12px',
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
          <span style={{ fontSize: '10px', color: connected ? '#3fffb0' : '#ffab3f', fontWeight: 500 }}>
            {connected ? state.toUpperCase() : 'CONNECTING'}
          </span>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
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
            }}
          >
            ×
          </button>
        </div>
      </div>

      {/* Interactive Ring HUD */}
      <div style={{ flex: 1, position: 'relative', minHeight: '200px' }}>
        <RingHUD
          state={state}
          audioLevel={audioLevel}
          audioBins={audioBins}
          onRingClick={toggleMicOrAction}
        />
      </div>

      {/* Conversation + Input Area */}
      <div
        style={{
          height: '180px',
          flexShrink: 0,
          display: 'flex',
          flexDirection: 'column',
          borderTop: '1px solid rgba(63,211,255,0.22)',
          background: '#06101e',
        }}
      >
        <div className="nexus-scroll" style={{ flex: 1, overflowY: 'auto', padding: '8px 12px' }}>
          {messages.length === 0 ? (
            <div style={{ fontSize: '12px', color: 'rgba(139, 233, 255, 0.55)', textAlign: 'center', marginTop: '18px' }}>
              Click the ring or mic button to speak, or type below.
            </div>
          ) : (
            messages.map((m) => (
              <div
                key={m.id}
                style={{
                  marginBottom: '6px',
                  fontSize: '13px',
                  lineHeight: 1.4,
                  textAlign: m.role === 'user' ? 'right' : m.role === 'system' ? 'center' : 'left',
                  color: m.role === 'system' ? '#ffab3f' : '#e0f7ff',
                  fontStyle: m.role === 'system' ? 'italic' : 'normal',
                }}
              >
                {m.role !== 'system' && (
                  <span style={{ color: m.role === 'user' ? '#8be9ff' : '#3fffb0', fontWeight: 600 }}>
                    {m.role === 'user' ? 'YOU  ' : 'NEXUS  '}
                  </span>
                )}
                <span>{m.text}</span>
              </div>
            ))
          )}
          <div ref={messagesEndRef} />
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '8px', padding: '8px 12px', background: '#050c17' }}>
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

          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === 'Enter') send()
            }}
            placeholder="Ask NEXUS anything..."
            style={{
              flex: 1,
              height: '40px',
              borderRadius: '20px',
              border: '1px solid rgba(63,211,255,0.3)',
              background: '#081426',
              color: '#e0f7ff',
              padding: '0 14px',
              outline: 'none',
              fontSize: '13px',
            }}
          />

          <button
            type="button"
            onClick={send}
            aria-label="Send message"
            title="Send (Enter)"
            style={{
              width: '40px',
              height: '40px',
              flexShrink: 0,
              borderRadius: '50%',
              border: 'none',
              background: 'linear-gradient(135deg,#3fd3ff,#3fffb0)',
              color: '#050a14',
              fontWeight: 700,
              fontSize: '16px',
              cursor: 'pointer',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
            }}
          >
            →
          </button>
        </div>
      </div>
    </div>
  )
}
