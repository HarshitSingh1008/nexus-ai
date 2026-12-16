import React, { useEffect, useRef, useState } from 'react';

interface ShapeItem {
  kind?: 'circle' | 'arrow' | 'box' | 'text' | 'stroke';
  x?: number;
  y?: number;
  x2?: number;
  y2?: number;
  r?: number;
  w?: number;
  h?: number;
  text?: string;
  color?: string;
  points?: Array<[number, number]>;
}

export const ScreenCanvas: React.FC = () => {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const wsRef = useRef<WebSocket | null>(null);
  const [mode, setMode] = useState<'click_through' | 'interactive' | 'hidden'>('click_through');
  const [preset, setPreset] = useState<string | null>(null);
  const modeRef = useRef(mode);
  const presetRef = useRef(preset);
  const shapesRef = useRef<ShapeItem[]>([]);
  const drawingRef = useRef<Array<[number, number]> | null>(null);

  const redraw = () => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    ctx.clearRect(0, 0, canvas.width, canvas.height);

    const currentMode = modeRef.current;
    const currentPreset = presetRef.current;
    if (currentMode === 'hidden') return;

    if (currentMode === 'interactive' && currentPreset === 'tictactoe') {
      const cx = canvas.width / 2;
      const cy = canvas.height / 2;
      const size = Math.min(canvas.width, canvas.height) * 0.45;
      const x0 = cx - size / 2;
      const y0 = cy - size / 2;
      ctx.strokeStyle = 'rgba(0, 229, 255, 0.85)';
      ctx.lineWidth = 3;
      for (let i = 1; i <= 2; i++) {
        const offset = (size / 3) * i;
        ctx.beginPath();
        ctx.moveTo(x0 + offset, y0);
        ctx.lineTo(x0 + offset, y0 + size);
        ctx.stroke();
        ctx.beginPath();
        ctx.moveTo(x0, y0 + offset);
        ctx.lineTo(x0 + size, y0 + offset);
        ctx.stroke();
      }
    }

    for (const s of shapesRef.current) {
      const color = s.color || '#00e5ff';
      ctx.strokeStyle = color;
      ctx.fillStyle = color;
      ctx.lineWidth = 3;
      ctx.shadowColor = color;
      ctx.shadowBlur = 10;

      if (s.kind === 'circle' && s.x != null && s.y != null) {
        ctx.beginPath();
        ctx.arc(s.x, s.y, s.r || 28, 0, Math.PI * 2);
        ctx.stroke();
      } else if (s.kind === 'box' && s.x != null && s.y != null) {
        ctx.strokeRect(s.x, s.y, s.w || 120, s.h || 60);
      } else if (s.kind === 'arrow' && s.x != null && s.y != null && s.x2 != null && s.y2 != null) {
        ctx.beginPath();
        ctx.moveTo(s.x, s.y);
        ctx.lineTo(s.x2, s.y2);
        ctx.stroke();
        const angle = Math.atan2(s.y2 - s.y, s.x2 - s.x);
        const head = 14;
        ctx.beginPath();
        ctx.moveTo(s.x2, s.y2);
        ctx.lineTo(s.x2 - head * Math.cos(angle - Math.PI / 6), s.y2 - head * Math.sin(angle - Math.PI / 6));
        ctx.lineTo(s.x2 - head * Math.cos(angle + Math.PI / 6), s.y2 - head * Math.sin(angle + Math.PI / 6));
        ctx.closePath();
        ctx.fill();
      } else if (s.kind === 'text' && s.x != null && s.y != null && s.text) {
        ctx.font = 'bold 16px Segoe UI, sans-serif';
        ctx.fillText(s.text, s.x, s.y);
      } else if (s.kind === 'stroke' && s.points && s.points.length > 1) {
        ctx.beginPath();
        ctx.moveTo(s.points[0][0], s.points[0][1]);
        for (let i = 1; i < s.points.length; i++) {
          ctx.lineTo(s.points[i][0], s.points[i][1]);
        }
        ctx.stroke();
      }
      ctx.shadowBlur = 0;
    }
  };

  useEffect(() => {
    const resize = () => {
      if (!canvasRef.current) return;
      canvasRef.current.width = window.innerWidth;
      canvasRef.current.height = window.innerHeight;
      redraw();
    };
    resize();
    window.addEventListener('resize', resize);

    const ws = new WebSocket('ws://127.0.0.1:8765/nexus/overlay');
    wsRef.current = ws;
    ws.onmessage = (ev) => {
      try {
        const msg = JSON.parse(ev.data);
        if (msg.type === 'canvas_draw' && Array.isArray(msg.shapes)) {
          shapesRef.current = [...shapesRef.current, ...msg.shapes];
          redraw();
        } else if (msg.type === 'canvas_clear') {
          shapesRef.current = [];
          redraw();
        } else if (msg.type === 'canvas_mode') {
          if (msg.mode) {
            modeRef.current = msg.mode;
            setMode(msg.mode);
          }
          presetRef.current = msg.preset || null;
          setPreset(msg.preset || null);
          setTimeout(redraw, 0);
        }
      } catch {
        // ignore non-JSON frames
      }
    };

    return () => {
      window.removeEventListener('resize', resize);
      ws.close();
    };
  }, []);

  useEffect(() => {
    modeRef.current = mode;
    presetRef.current = preset;
    redraw();
  }, [mode, preset]);

  const emitInput = (payload: Record<string, unknown>) => {
    if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
      wsRef.current.send(
        JSON.stringify({
          type: 'control',
          action: 'canvas_user_input:' + JSON.stringify(payload),
        })
      );
    }
  };

  const onPointerDown = (e: React.PointerEvent<HTMLCanvasElement>) => {
    if (modeRef.current !== 'interactive') return;
    if (presetRef.current === 'tictactoe') {
      emitInput({ preset: 'tictactoe', x: e.clientX, y: e.clientY });
      return;
    }
    const stroke: ShapeItem = { kind: 'stroke', points: [[e.clientX, e.clientY]], color: '#00e5ff' };
    drawingRef.current = stroke.points || null;
    shapesRef.current = [...shapesRef.current, stroke];
    redraw();
  };

  const onPointerMove = (e: React.PointerEvent<HTMLCanvasElement>) => {
    if (modeRef.current !== 'interactive' || !drawingRef.current) return;
    drawingRef.current.push([e.clientX, e.clientY]);
    redraw();
  };

  const onPointerUp = () => {
    if (modeRef.current !== 'interactive' || !drawingRef.current) return;
    const pts = drawingRef.current;
    drawingRef.current = null;
    if (pts.length > 1) {
      emitInput({ preset: presetRef.current || 'whiteboard', points: pts });
      redraw();
    }
  };

  return (
    <canvas
      ref={canvasRef}
      onPointerDown={onPointerDown}
      onPointerMove={onPointerMove}
      onPointerUp={onPointerUp}
      style={{
        position: 'fixed',
        inset: 0,
        width: '100vw',
        height: '100vh',
        pointerEvents: mode === 'interactive' ? 'auto' : 'none',
        background: 'transparent',
      }}
    />
  );
};
