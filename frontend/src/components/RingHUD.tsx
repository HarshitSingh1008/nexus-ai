import { useEffect, useRef, useState } from 'react'
import type { MutableRefObject } from 'react'
import * as THREE from 'three'
import {
  EffectComposer,
  RenderPass,
  EffectPass,
  BloomEffect,
} from 'postprocessing'
import type { Config, State } from '../types'
import { DEFAULT_CONFIG, DEFAULT_STATES } from '../config/hud.config'

interface RingHUDProps {
  state: State
  audioDataRef: MutableRefObject<AudioDataStore>
  config?: Partial<Config>
  onRingClick?: () => void
}

export interface AudioDataStore {
  current: {
    level: number
    bins: number[]
  }
  listeners: Set<(bins: number[]) => void>
}

const STATE_HINTS: Record<State, string> = {
  idle: 'IDLE · CLICK TO SPEAK',
  listening: 'LISTENING · CLICK TO STOP',
  thinking: 'PROCESSING...',
  speaking: 'SPEAKING · CLICK TO INTERRUPT',
  error: 'ERROR · CLICK TO RETRY',
}

export function RingHUD(props: RingHUDProps) {
  const containerRef = useRef<HTMLDivElement>(null)
  const canvasRef = useRef<HTMLCanvasElement>(null)
  const frameRef = useRef<number>(0)
  const [hovered, setHovered] = useState(false)
  const [bars, setBars] = useState<number[]>(() =>
    props.audioDataRef.current.current.bins.slice(0, DEFAULT_CONFIG.barCount)
  )

  // Live props ref so the animation loop always sees current values
  const propsRef = useRef(props)
  propsRef.current = props

  useEffect(() => {
    const container = containerRef.current!
    const canvas = canvasRef.current!
    const dpr = window.devicePixelRatio || 1

    const scene = new THREE.Scene()
    const camera = new THREE.PerspectiveCamera(70, 1, 0.1, 1000)
    camera.position.z = 6

    const renderer = new THREE.WebGLRenderer({ canvas, alpha: true, antialias: true })
    renderer.setPixelRatio(dpr)
    renderer.setClearColor(0x000000, 0)

    const composer = new EffectComposer(renderer)
    composer.addPass(new RenderPass(scene, camera))

    const bloom = new BloomEffect({
      intensity: DEFAULT_CONFIG.bloomStrength,
      luminanceThreshold: DEFAULT_CONFIG.bloomThreshold,
      luminanceSmoothing: 0.5,
      mipmapBlur: true,
      radius: DEFAULT_CONFIG.bloomRadius,
    })
    composer.addPass(new EffectPass(camera, bloom))

    const cfg: Config = { ...DEFAULT_CONFIG, ...props.config }

    const stateColors: Record<State, { color: THREE.Color; accent: THREE.Color }> = {
      idle: {
        color: new THREE.Color(DEFAULT_STATES.idle.color),
        accent: new THREE.Color(DEFAULT_STATES.idle.accent),
      },
      listening: {
        color: new THREE.Color(DEFAULT_STATES.listening.color),
        accent: new THREE.Color(DEFAULT_STATES.listening.accent),
      },
      thinking: {
        color: new THREE.Color(DEFAULT_STATES.thinking.color),
        accent: new THREE.Color(DEFAULT_STATES.thinking.accent),
      },
      speaking: {
        color: new THREE.Color(DEFAULT_STATES.speaking.color),
        accent: new THREE.Color(DEFAULT_STATES.speaking.accent),
      },
      error: {
        color: new THREE.Color(DEFAULT_STATES.error.color),
        accent: new THREE.Color(DEFAULT_STATES.error.accent),
      },
    }

    // rings
    const rings: THREE.Mesh[] = []
    for (let i = 0; i < cfg.ringCount; i++) {
      const geo = new THREE.TorusGeometry(1.2 * (cfg.ringMultipliers[i] ?? 1), 0.08, 16, 100)
      const mat = new THREE.MeshBasicMaterial({
        color: stateColors.idle.color.clone(),
        transparent: true,
        opacity: cfg.ringGlobalAlphas[i] ?? 0.8,
      })
      const mesh = new THREE.Mesh(geo, mat)
      rings.push(mesh)
      scene.add(mesh)
    }

    // core sphere
    const coreGeo = new THREE.SphereGeometry(0.5, 32, 32)
    const coreMat = new THREE.MeshBasicMaterial({ color: stateColors.idle.accent.clone() })
    const core = new THREE.Mesh(coreGeo, coreMat)
    scene.add(core)

    // particles (burst pool)
    const MAX_PARTICLES = 120
    const pGeo = new THREE.BufferGeometry()
    const positions = new Float32Array(MAX_PARTICLES * 3)
    const colors = new Float32Array(MAX_PARTICLES * 3)
    const particleVel = new Float32Array(MAX_PARTICLES * 2)
    const particleLife = new Float32Array(MAX_PARTICLES)
    const particleDecay = new Float32Array(MAX_PARTICLES)
    pGeo.setAttribute('position', new THREE.BufferAttribute(positions, 3))
    pGeo.setAttribute('color', new THREE.BufferAttribute(colors, 3))
    const pMat = new THREE.PointsMaterial({
      vertexColors: true,
      size: cfg.particleSize * 0.03,
      transparent: true,
      opacity: 0.9,
      blending: THREE.AdditiveBlending,
      depthWrite: false,
    })
    const points = new THREE.Points(pGeo, pMat)
    scene.add(points)
    let particleCursor = 0
    const accentColor = stateColors.idle.accent.clone()

    const spawnBurst = () => {
      const n = Math.min(cfg.particleBurstCount, MAX_PARTICLES)
      for (let k = 0; k < n; k++) {
        const idx = particleCursor % MAX_PARTICLES
        particleCursor++
        const angle = Math.random() * Math.PI * 2
        const radius = 1.4
        positions[idx * 3] = Math.cos(angle) * radius
        positions[idx * 3 + 1] = Math.sin(angle) * radius
        positions[idx * 3 + 2] = 0
        const speed = (cfg.particleBaseSpeed + Math.random() * cfg.particleSpeedVariance) * 0.05
        particleVel[idx * 2] = Math.cos(angle) * speed
        particleVel[idx * 2 + 1] = Math.sin(angle) * speed
        particleLife[idx] = cfg.particleBaseLife
        particleDecay[idx] = cfg.particleDecayMin + Math.random() * (cfg.particleDecayMax - cfg.particleDecayMin)
        colors[idx * 3] = accentColor.r
        colors[idx * 3 + 1] = accentColor.g
        colors[idx * 3 + 2] = accentColor.b
      }
    }

    const handleResize = () => {
      if (!container) return
      const rect = container.getBoundingClientRect()
      const width = Math.max(1, Math.floor(rect.width))
      const height = Math.max(1, Math.floor(rect.height))
      const aspect = width / height
      camera.aspect = aspect
      camera.position.z = aspect < 1 ? 6 / Math.max(0.55, aspect) : 6
      camera.updateProjectionMatrix()
      renderer.setSize(width, height, false)
      composer.setSize(width, height)
    }
    handleResize()
    const resizeObserver =
      typeof ResizeObserver !== 'undefined' ? new ResizeObserver(handleResize) : null
    resizeObserver?.observe(container)
    window.addEventListener('resize', handleResize)

    let rotation = 0
    let last = performance.now()
    let lastState: State = props.state

    const animate = () => {
      const now = performance.now()
      const dt = Math.min((now - last) / 1000, 0.1)
      last = now

      const cur = propsRef.current
      const state = cur.state
      const audioLevel = cur.audioDataRef.current.current.level
      const s = DEFAULT_STATES[state] ?? DEFAULT_STATES.idle
      const palette = stateColors[state] ?? stateColors.idle

      if (state !== lastState) {
        lastState = state
        accentColor.copy(palette.accent)
        rings.forEach((m) => {
          ;(m.material as THREE.MeshBasicMaterial).color.copy(palette.color)
        })
        ;(core.material as THREE.MeshBasicMaterial).color.copy(palette.accent)
        spawnBurst()
      }

      rotation += 0.4 * dt * s.speed

      const breathe =
        state === 'idle'
          ? 1 + Math.sin(now / cfg.idleBreatheSpeed) * cfg.idleBreatheAmplitude
          : 1 + audioLevel * cfg.activeBreatheFactor

      rings.forEach((m, i) => {
        const rotSpeed = cfg.ringRotationSpeeds[i] ?? 1
        m.rotation.z = rotation * rotSpeed
        const sc = breathe * (cfg.ringMultipliers[i] ?? 1)
        m.scale.setScalar(sc)
      })

      core.scale.setScalar(breathe)

      for (let i = 0; i < MAX_PARTICLES; i++) {
        if (particleLife[i] <= 0) continue
        positions[i * 3] += particleVel[i * 2]
        positions[i * 3 + 1] += particleVel[i * 2 + 1]
        particleLife[i] -= particleDecay[i]
        const a = Math.max(0, particleLife[i])
        colors[i * 3] = accentColor.r * a
        colors[i * 3 + 1] = accentColor.g * a
        colors[i * 3 + 2] = accentColor.b * a
      }
      pGeo.attributes.position.needsUpdate = true
      pGeo.attributes.color.needsUpdate = true

      bloom.intensity = cfg.bloomStrength * s.speed * 0.4

      composer.render()
      frameRef.current = requestAnimationFrame(animate)
    }
    animate()

    return () => {
      cancelAnimationFrame(frameRef.current)
      resizeObserver?.disconnect()
      window.removeEventListener('resize', handleResize)
      rings.forEach((m) => {
        m.geometry.dispose()
        ;(m.material as THREE.Material).dispose()
      })
      coreGeo.dispose()
      coreMat.dispose()
      pGeo.dispose()
      pMat.dispose()
      composer.dispose()
      renderer.dispose()
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  useEffect(() => {
    const store = props.audioDataRef.current
    const updateBars = (bins: number[]) =>
      setBars(bins.slice(0, DEFAULT_CONFIG.barCount))
    store.listeners.add(updateBars)
    return () => {
      store.listeners.delete(updateBars)
    }
  }, [props.audioDataRef])

  const activeState = DEFAULT_STATES[props.state] ?? DEFAULT_STATES.idle
  const hint = STATE_HINTS[props.state] ?? props.state.toUpperCase()

  return (
    <div
      ref={containerRef}
      role="button"
      tabIndex={0}
      aria-label={hint}
      title={hint}
      onClick={() => props.onRingClick?.()}
      onKeyDown={(e) => {
        if (e.key === 'Enter' || e.key === ' ') {
          e.preventDefault()
          props.onRingClick?.()
        }
      }}
      onMouseEnter={() => setHovered(true)}
      onMouseLeave={() => setHovered(false)}
      style={{
        position: 'relative',
        width: '100%',
        height: '100%',
        overflow: 'hidden',
        cursor: 'pointer',
        outline: 'none',
        background: hovered
          ? 'radial-gradient(circle at center, rgba(63,211,255,0.08) 0%, transparent 68%)'
          : 'transparent',
        transition: 'background 0.2s ease',
      }}
    >
      <canvas
        ref={canvasRef}
        style={{ position: 'absolute', inset: 0, width: '100%', height: '100%', display: 'block' }}
      />
      <svg
        style={{ position: 'absolute', top: 0, left: 0, width: '100%', height: '100%', pointerEvents: 'none' }}
        viewBox="0 0 400 400"
        preserveAspectRatio="xMidYMid meet"
      >
        {bars.map((v, i) => {
          const angle = (i / bars.length) * Math.PI * 2 - Math.PI / 2
          const len = 8 + v * 24
          const r1 = 96
          const r2 = r1 + len
          const cx = 200
          const cy = 200
          return (
            <line
              key={i}
              x1={cx + Math.cos(angle) * r1}
              y1={cy + Math.sin(angle) * r1}
              x2={cx + Math.cos(angle) * r2}
              y2={cy + Math.sin(angle) * r2}
              stroke={activeState.accent}
              strokeWidth={2}
              opacity={0.5 + v * 0.4}
            />
          )
        })}
        <text
          x="200"
          y="366"
          textAnchor="middle"
          fill={activeState.color}
          fontSize="11"
          letterSpacing="1.4"
          style={{ fontFamily: 'system-ui' }}
        >
          {hint}
        </text>
      </svg>
    </div>
  )
}
