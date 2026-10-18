import { useEffect, useRef, useState } from 'react'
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
  audioLevel: number
  audioBins: number[]
  config?: Partial<Config>
}

export function RingHUD(props: RingHUDProps) {
  const containerRef = useRef<HTMLDivElement>(null)
  const canvasRef = useRef<HTMLCanvasElement>(null)
  const frameRef = useRef<number>(0)
  const [status, setStatus] = useState('')
  const [bars, setBars] = useState<number[]>([])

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

    // rings
    const rings: THREE.Mesh[] = []
    for (let i = 0; i < cfg.ringCount; i++) {
      const geo = new THREE.TorusGeometry(1.2 * (cfg.ringMultipliers[i] ?? 1), 0.08, 16, 100)
      const mat = new THREE.MeshBasicMaterial({
        color: new THREE.Color(DEFAULT_STATES.idle.color),
        transparent: true,
        opacity: cfg.ringGlobalAlphas[i] ?? 0.8,
      })
      const mesh = new THREE.Mesh(geo, mat)
      rings.push(mesh)
      scene.add(mesh)
    }

    // core sphere
    const coreGeo = new THREE.SphereGeometry(0.5, 32, 32)
    const coreMat = new THREE.MeshBasicMaterial({ color: new THREE.Color(DEFAULT_STATES.idle.accent) })
    const core = new THREE.Mesh(coreGeo, coreMat)
    scene.add(core)

    // particles (burst pool)
    const MAX_PARTICLES = 120
    const pGeo = new THREE.BufferGeometry()
    const positions = new Float32Array(MAX_PARTICLES * 3)
    const colors = new Float32Array(MAX_PARTICLES * 3)
    const particleVel = new Float32Array(MAX_PARTICLES * 2) // vx, vy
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
    const accentColor = new THREE.Color(DEFAULT_STATES.idle.accent)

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
      const width = rect.width || 1
      const height = rect.height || 1
      camera.aspect = width / height
      camera.updateProjectionMatrix()
      renderer.setSize(width, height)
      composer.setSize(width, height)
    }
    handleResize()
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
      const audioLevel = cur.audioLevel
      const s = DEFAULT_STATES[state] ?? DEFAULT_STATES.idle

      if (state !== lastState) {
        lastState = state
        spawnBurst()
      }

      rotation += 0.4 * dt * s.speed

      const breathe =
        state === 'idle'
          ? 1 + Math.sin(now / cfg.idleBreatheSpeed) * cfg.idleBreatheAmplitude
          : 1 + audioLevel * cfg.activeBreatheFactor

      // rings: color, breathing scale, counter-rotation
      rings.forEach((m, i) => {
        const rotSpeed = cfg.ringRotationSpeeds[i] ?? 1
        m.rotation.z = rotation * rotSpeed
        const sc = breathe * (cfg.ringMultipliers[i] ?? 1)
        m.scale.setScalar(sc)
        ;(m.material as THREE.MeshBasicMaterial).color.set(s.color)
      })

      core.scale.setScalar(breathe)
      ;(core.material as THREE.MeshBasicMaterial).color.set(s.accent)

      // particles update (fade via vertex color under additive blending)
      accentColor.set(s.accent)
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

      // per-state bloom strength via intensity (threshold/radius are constructor-only in postprocessing)
      bloom.intensity = cfg.bloomStrength * s.speed * 0.4

      composer.render()
      frameRef.current = requestAnimationFrame(animate)
    }
    animate()

    return () => {
      cancelAnimationFrame(frameRef.current)
      window.removeEventListener('resize', handleResize)
      composer.dispose()
      renderer.dispose()
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  useEffect(() => {
    setStatus(props.state.toUpperCase())
  }, [props.state])

  useEffect(() => {
    setBars(props.audioBins.slice(0, DEFAULT_CONFIG.barCount))
  }, [props.audioBins])

  return (
    <div
      ref={containerRef}
      style={{ position: 'relative', width: '100%', height: '100%', background: 'transparent' }}
    >
      <canvas ref={canvasRef} style={{ width: '100%', height: '100%', display: 'block' }} />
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
              stroke="#8be9ff"
              strokeWidth={2}
              opacity={0.5 + v * 0.4}
            />
          )
        })}
        <text x="200" y="360" textAnchor="middle" fill="#3fd3ff" fontSize="12" style={{ fontFamily: 'system-ui' }}>
          {status}
        </text>
      </svg>
    </div>
  )
}
