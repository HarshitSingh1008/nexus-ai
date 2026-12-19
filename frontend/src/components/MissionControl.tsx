import { useState } from 'react'

export interface MissionLayer {
  task_id: string
  title: string
  resource_type: 'headless' | 'gui' | string
  status: string
  summary?: string
  error?: string
}

export interface CompiledRoutine {
  routine_id: string
  name: string
  version: number
  run_count: number
  heal_count: number
  last_run_ms: number
}

export interface SixClocksData {
  summary: {
    count: number
    zero_llm_ratio: number
    verified_ratio: number
    clocks: Record<string, { avg: number; p50: number; p95: number }>
  }
  recent: Array<{
    tool: string
    action?: string
    tier?: number
    total_ms: number
    dispatch_ms: number
    inference_ms: number
    zero_llm?: boolean
    success?: boolean
  }>
}

export function MissionControl({
  layers,
  readyProviders,
  onControl,
  routines = [],
  clocksData,
  onRefreshRoutines,
  onRunRoutine,
  onRefreshClocks,
}: {
  layers: MissionLayer[]
  readyProviders: number
  onControl: (taskId: string, action: 'pause' | 'resume' | 'cancel') => void
  routines?: CompiledRoutine[]
  clocksData?: SixClocksData | null
  onRefreshRoutines?: () => void
  onRunRoutine?: (name: string) => void
  onRefreshClocks?: () => void
}) {
  const [open, setOpen] = useState(false)
  const [tab, setTab] = useState<'layers' | 'routines' | 'clocks'>('layers')

  const switchTab = (next: 'layers' | 'routines' | 'clocks') => {
    setTab(next)
    if (next === 'routines') onRefreshRoutines?.()
    if (next === 'clocks') onRefreshClocks?.()
  }

  const totalClock = clocksData?.summary?.clocks?.total_ms

  const activeLayers = layers.filter(
    (l) => !['done', 'completed', 'failed', 'cancelled'].includes(String(l.status || '').toLowerCase())
  )

  if (!open && activeLayers.length === 0) {
    return null
  }

  return (
    <div style={{ position: 'absolute', right: 18, top: 48, zIndex: 40, width: open ? 320 : 132 }}>
      <button
        onClick={() => setOpen((value) => !value)}
        style={{ width: '100%', border: '1px solid rgba(63,211,255,.25)', background: 'rgba(5,14,28,.92)', color: '#dff8ff', borderRadius: 10, padding: '7px 9px', fontSize: 11, cursor: 'pointer' }}
      >
        {open ? 'Mission Control v' : `Mission Control · ${readyProviders} ready`}
      </button>
      {open && (
        <div className="nexus-scroll" style={{ maxHeight: 340, overflowY: 'auto', marginTop: 6, padding: 8, border: '1px solid rgba(63,211,255,.18)', borderRadius: 12, background: 'rgba(5,14,28,.96)' }}>
          <div style={{ display: 'flex', gap: 4, marginBottom: 8 }}>
            {(['layers', 'routines', 'clocks'] as const).map((t) => (
              <button
                key={t}
                onClick={() => switchTab(t)}
                style={{
                  flex: 1,
                  fontSize: 10,
                  padding: '4px 6px',
                  borderRadius: 6,
                  cursor: 'pointer',
                  border: '1px solid rgba(63,211,255,.22)',
                  background: tab === t ? 'rgba(63,211,255,.22)' : 'transparent',
                  color: '#dff8ff',
                }}
              >
                {t.charAt(0).toUpperCase() + t.slice(1)}
              </button>
            ))}
          </div>

          {tab === 'layers' && (
            layers.length === 0 ? (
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
            ))
          )}

          {tab === 'routines' && (
            routines.length === 0 ? (
              <div style={{ fontSize: 11, color: 'rgba(224,247,255,.55)' }}>No compiled routines yet.</div>
            ) : routines.slice(0, 15).map((r) => (
              <div key={r.routine_id} style={{ borderBottom: '1px solid rgba(63,211,255,.10)', padding: '7px 2px', fontSize: 10 }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 6 }}>
                  <b style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{r.name}</b>
                  <span style={{ padding: '1px 5px', borderRadius: 6, background: 'rgba(16,185,129,.22)', color: '#6ee7b7', fontSize: 9 }}>0-LLM</span>
                </div>
                <div style={{ marginTop: 3, fontSize: 9, color: 'rgba(224,247,255,.68)' }}>
                  v{r.version} · runs:{r.run_count} · heals:{r.heal_count} · {Number(r.last_run_ms || 0).toFixed(1)}ms
                </div>
                <button
                  onClick={() => onRunRoutine?.(r.name)}
                  style={{ marginTop: 4, fontSize: 9, padding: '2px 8px', cursor: 'pointer' }}
                >
                  Run
                </button>
              </div>
            ))
          )}

          {tab === 'clocks' && (
            <div style={{ fontSize: 10 }}>
              <div style={{ padding: '4px 2px 8px', borderBottom: '1px solid rgba(63,211,255,.15)', color: '#9be7ff' }}>
                p50: {totalClock?.p50 ?? 0}ms · p95: {totalClock?.p95 ?? 0}ms · 0-LLM: {Math.round((clocksData?.summary?.zero_llm_ratio ?? 0) * 100)}%
              </div>
              {(clocksData?.recent || []).slice(-5).reverse().map((rec, i) => (
                <div key={i} style={{ borderBottom: '1px solid rgba(63,211,255,.10)', padding: '5px 2px', fontSize: 9 }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                    <b>{rec.tool}{rec.action ? `:${rec.action}` : ''}</b>
                    <span>{Number(rec.total_ms || 0).toFixed(1)}ms</span>
                  </div>
                  <div style={{ color: 'rgba(224,247,255,.62)' }}>
                    inf:{Number(rec.inference_ms || 0).toFixed(1)}ms · disp:{Number(rec.dispatch_ms || 0).toFixed(1)}ms · {rec.zero_llm ? '0-LLM' : 'LLM'}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  )
}
