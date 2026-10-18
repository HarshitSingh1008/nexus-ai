import { useEffect, useState, useRef } from 'react'
import { RingHUD } from './components/RingHUD'
import { WsClient } from './bridge/ws'
import type { State } from './types'

const dragRegion = { WebkitAppRegion: 'drag' } as any
const noDragRegion = { WebkitAppRegion: 'no-drag' } as any

interface Message {
  id: string
  role: 'user' | 'assistant'
  text: string
}

export default function App() {
  const [state, setState] = useState<State>('idle')
  const [audioLevel, setAudioLevel] = useState(0.2)
  const [audioBins, setAudioBins] = useState<number[]>(Array(40).fill(0.1))
  const [messages, setMessages] = useState<Message[]>([])
  const [input, setInput] = useState('')
  const wsRef = useRef<WsClient | null>(null)

  useEffect(() => {
    const client = new WsClient({
      onMessage: (data) => {
        if (data.type === 'state' && data.value) {
          setState(data.value as State)
        } else if (data.type === 'audio') {
          if (typeof data.level === 'number') setAudioLevel(data.level)
          if (Array.isArray(data.bins)) setAudioBins(data.bins)
        } else if (data.type === 'message') {
          if (data.role && data.text) {
            setMessages((prev) => [
              ...prev,
              { id: Date.now().toString() + Math.random(), role: data.role, text: data.text },
            ])
          }
        } else if (data.type === 'config') {
          // config can override visuals later
        }
      },
    })
    wsRef.current = client
    client.connect()
    return () => client.close()
  }, [])

  const send = () => {
    const text = input.trim()
    if (!text || !wsRef.current) return
    wsRef.current.sendUserInput(text)
    setMessages((prev) => [...prev, { id: Date.now().toString(), role: 'user', text }])
    setInput('')
  }

  return (
    <div
      style={{
        position: 'fixed',
        inset: 0,
        background: 'transparent',
        display: 'flex',
        flexDirection: 'column',
        color: '#e0f7ff',
        fontFamily: 'system-ui, -apple-system, Segoe UI, Roboto, Ubuntu, sans-serif',
        overflow: 'hidden',
      }}
    >
      <div style={{ flex: 1, position: 'relative', ...dragRegion }}>
        <RingHUD state={state} audioLevel={audioLevel} audioBins={audioBins} />
      </div>
      <div
        style={{
          height: '160px',
          display: 'flex',
          flexDirection: 'column',
          borderTop: '1px solid rgba(63,211,255,0.2)',
          background: 'rgba(0,10,20,0.4)',
        }}
      >
        <div style={{ flex: 1, overflowY: 'auto', padding: '8px 12px' }}>
          {messages.map((m) => (
            <div key={m.id} style={{ marginBottom: '6px', fontSize: '13px', textAlign: m.role === 'user' ? 'right' : 'left' }}>
              <span style={{ color: m.role === 'user' ? '#8be9ff' : '#3fffb0' }}>
                {m.role === 'user' ? 'YOU  ' : 'NEXUS  '}
              </span>
              <span>{m.text}</span>
            </div>
          ))}
        </div>
        <div style={{ display: 'flex', gap: '8px', padding: '8px 12px', ...noDragRegion }}>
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
              background: 'rgba(0,10,20,0.6)',
              color: '#e0f7ff',
              padding: '0 12px',
              outline: 'none',
            }}
          />
          <button
            onClick={send}
            style={{
              width: '40px',
              height: '40px',
              borderRadius: '50%',
              border: 'none',
              background: 'linear-gradient(135deg,#3fd3ff,#3fffb0)',
              cursor: 'pointer',
            }}
          >
            →
          </button>
        </div>
      </div>
    </div>
  )
}
