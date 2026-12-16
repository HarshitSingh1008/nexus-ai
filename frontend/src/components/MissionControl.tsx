import { useState } from 'react'

export interface MissionLayer {
  task_id: string
  title: string
  resource_type: 'headless' | 'gui' | string
  status: string
  summary?: string
  error?: string
}

export function MissionControl({
  layers,
  readyProviders,
  onControl,
}: {
  layers: MissionLayer[]
  readyProviders: number
  onControl: (taskId: string, action: 'pause' | 'resume' | 'cancel') => void
}) {
  const [open, setOpen] = useState(false)
  return (
    <div style={{ position: 'absolute', right: 18, top: 48, zIndex: 40, width: open ? 300 : 132 }}>
      <button
        onClick={() => setOpen((value) => !value)}
        style={{ width: '100%', border: '1px solid rgba(63,211,255,.25)', background: 'rgba(5,14,28,.92)', color: '#dff8ff', borderRadius: 10, padding: '7px 9px', fontSize: 11, cursor: 'pointer' }}
      >
        {open ? 'Mission Control v' : `Mission Control · ${readyProviders} ready`}
      </button>
      {open && (
        <div className="nexus-scroll" style={{ maxHeight: 310, overflowY: 'auto', marginTop: 6, padding: 8, border: '1px solid rgba(63,211,255,.18)', borderRadius: 12, background: 'rgba(5,14,28,.96)' }}>
          {layers.length === 0 ? (
            <div style={{ fontSize: 11, color: 'rgba(224,247,255,.55)' }}>No task layers.</div>
          ) : layers.slice(0, 20).map((layer) => (
            <div key={layer.task_id} style={{ borderBottom: '1px solid rgba(63,211,255,.10)', padding: '7px 2px' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', gap: 6, fontSize: 10 }}>
                <b style={{ maxWidth: 150, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{layer.title}</b>
                <span>{layer.resource_type?.toUpperCase()} · {layer.status}</span>
              </div>
              {(layer.summary || layer.error) && <div style={{ marginTop: 4, fontSize: 9, color: 'rgba(224,247,255,.68)' }}>{layer.summary || layer.error}</div>}
              <div style={{ display: 'flex', gap: 4, marginTop: 5 }}>
                <button onClick={() => onControl(layer.task_id, 'pause')} style={{ fontSize: 9 }}>Pause</button>
                <button onClick={() => onControl(layer.task_id, 'resume')} style={{ fontSize: 9 }}>Resume</button>
                <button onClick={() => onControl(layer.task_id, 'cancel')} style={{ fontSize: 9 }}>Cancel</button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
