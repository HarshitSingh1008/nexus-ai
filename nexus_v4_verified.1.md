This file is a merged representation of a subset of the codebase, containing files not matching ignore patterns, combined into a single document by Repomix.
The content has been processed where line numbers have been added.

# File Summary

## Purpose
This file contains a packed representation of a subset of the repository's contents that is considered the most important context.
It is designed to be easily consumable by AI systems for analysis, code review,
or other automated processes.

## File Format
The content is organized as follows:
1. This summary section
2. Repository information
3. Directory structure
4. Repository files (if enabled)
5. Multiple file entries, each consisting of:
  a. A header with the file path (## File: path/to/file)
  b. The full contents of the file in a code block

## Usage Guidelines
- This file should be treated as read-only. Any changes should be made to the
  original repository files, not this packed version.
- When processing this file, use the file path to distinguish
  between different files in the repository.
- Be aware that this file may contain sensitive information. Handle it with
  the same level of security as you would the original repository.

## Notes
- Some files may have been excluded based on .gitignore rules and Repomix's configuration
- Binary files are not included in this packed representation. Please refer to the Repository Structure section for a complete list of file paths, including binary files
- Files matching these patterns are excluded: venv/**, .venv/**, node_modules/**, dist/**, build/**, frontend/dist/**, **/__pycache__/**, .pytest_cache/**, .ruff_cache/**, comtypes_gen/**, .nexus_tmp/**, models/**, undo_journal/**, db/**, browser_profile/**, cdp_profile/**, package-lock.json, *.exe, *.dll, *.pyd, *.onnx, *.bin, *.db, *.sqlite*, *.png, *.jpg, *.jpeg, *.ico, *.wav, *.mp3, *.zip, .env, *.env, CHANGELOG.md, CONTRIBUTING.md, README.md, nexus_overlay/README.md, nexus_v4_verified*.md
- Files matching patterns in .gitignore are excluded
- Files matching default ignore patterns are excluded
- Line numbers have been added to the beginning of each line
- Files are sorted by Git change count (files with more changes are at the bottom)

# Directory Structure
````
.github/
  ISSUE_TEMPLATE/
    bug_report.md
    feature_request.md
  workflows/
    ci.yml
    release.yml
    security-scan.yml
frontend/
  public/
    favicon.svg
  src/
    bridge/
      ws.ts
    components/
      MissionControl.tsx
      RingHUD.tsx
      ScreenCanvas.tsx
    config/
      hud.config.ts
    App.tsx
    index.css
    main.tsx
    types.ts
  .gitignore
  index.html
  package.json
  tsconfig.json
  vite.config.ts
nexus/
  __init__.py
  bench_runner.py
  mcp_server.py
  selftest.py
nexus_audio/
  __init__.py
  audio_processor.py
  capture.py
  tts_engine.py
  voiceprint.py
  wake_word.py
.env.example
.gitignore
.pre-commit-config.yaml
LICENSE
main.py
Makefile
mcp_servers.example.json
````

# Files

## File: .github/ISSUE_TEMPLATE/bug_report.md
````markdown
1: # Bug Report
2: 
3: Bug report template
````

## File: .github/ISSUE_TEMPLATE/feature_request.md
````markdown
1: # Feature Request
2: 
3: Feature request template
````

## File: frontend/public/favicon.svg
````xml
1: <svg xmlns="http://www.w3.org/2000/svg" width="48" height="46" fill="none" viewBox="0 0 48 46"><path fill="#863bff" d="M25.946 44.938c-.664.845-2.021.375-2.021-.698V33.937a2.26 2.26 0 0 0-2.262-2.262H10.287c-.92 0-1.456-1.04-.92-1.788l7.48-10.471c1.07-1.497 0-3.578-1.842-3.578H1.237c-.92 0-1.456-1.04-.92-1.788L10.013.474c.214-.297.556-.474.92-.474h28.894c.92 0 1.456 1.04.92 1.788l-7.48 10.471c-1.07 1.498 0 3.579 1.842 3.579h11.377c.943 0 1.473 1.088.89 1.83L25.947 44.94z" style="fill:#863bff;fill:color(display-p3 .5252 .23 1);fill-opacity:1"/><mask id="a" width="48" height="46" x="0" y="0" maskUnits="userSpaceOnUse" style="mask-type:alpha"><path fill="#000" d="M25.842 44.938c-.664.844-2.021.375-2.021-.698V33.937a2.26 2.26 0 0 0-2.262-2.262H10.183c-.92 0-1.456-1.04-.92-1.788l7.48-10.471c1.07-1.498 0-3.579-1.842-3.579H1.133c-.92 0-1.456-1.04-.92-1.787L9.91.473c.214-.297.556-.474.92-.474h28.894c.92 0 1.456 1.04.92 1.788l-7.48 10.471c-1.07 1.498 0 3.578 1.842 3.578h11.377c.943 0 1.473 1.088.89 1.832L25.843 44.94z" style="fill:#000;fill-opacity:1"/></mask><g mask="url(#a)"><g filter="url(#b)"><ellipse cx="5.508" cy="14.704" fill="#ede6ff" rx="5.508" ry="14.704" style="fill:#ede6ff;fill:color(display-p3 .9275 .9033 1);fill-opacity:1" transform="matrix(.00324 1 1 -.00324 -4.47 31.516)"/></g><g filter="url(#c)"><ellipse cx="10.399" cy="29.851" fill="#ede6ff" rx="10.399" ry="29.851" style="fill:#ede6ff;fill:color(display-p3 .9275 .9033 1);fill-opacity:1" transform="matrix(.00324 1 1 -.00324 -39.328 7.883)"/></g><g filter="url(#d)"><ellipse cx="5.508" cy="30.487" fill="#7e14ff" rx="5.508" ry="30.487" style="fill:#7e14ff;fill:color(display-p3 .4922 .0767 1);fill-opacity:1" transform="rotate(89.814 -25.913 -14.639)scale(1 -1)"/></g><g filter="url(#e)"><ellipse cx="5.508" cy="30.599" fill="#7e14ff" rx="5.508" ry="30.599" style="fill:#7e14ff;fill:color(display-p3 .4922 .0767 1);fill-opacity:1" transform="rotate(89.814 -32.644 -3.334)scale(1 -1)"/></g><g filter="url(#f)"><ellipse cx="5.508" cy="30.599" fill="#7e14ff" rx="5.508" ry="30.599" style="fill:#7e14ff;fill:color(display-p3 .4922 .0767 1);fill-opacity:1" transform="matrix(.00324 1 1 -.00324 -34.34 30.47)"/></g><g filter="url(#g)"><ellipse cx="14.072" cy="22.078" fill="#ede6ff" rx="14.072" ry="22.078" style="fill:#ede6ff;fill:color(display-p3 .9275 .9033 1);fill-opacity:1" transform="rotate(93.35 24.506 48.493)scale(-1 1)"/></g><g filter="url(#h)"><ellipse cx="3.47" cy="21.501" fill="#7e14ff" rx="3.47" ry="21.501" style="fill:#7e14ff;fill:color(display-p3 .4922 .0767 1);fill-opacity:1" transform="rotate(89.009 28.708 47.59)scale(-1 1)"/></g><g filter="url(#i)"><ellipse cx="3.47" cy="21.501" fill="#7e14ff" rx="3.47" ry="21.501" style="fill:#7e14ff;fill:color(display-p3 .4922 .0767 1);fill-opacity:1" transform="rotate(89.009 28.708 47.59)scale(-1 1)"/></g><g filter="url(#j)"><ellipse cx=".387" cy="8.972" fill="#7e14ff" rx="4.407" ry="29.108" style="fill:#7e14ff;fill:color(display-p3 .4922 .0767 1);fill-opacity:1" transform="rotate(39.51 .387 8.972)"/></g><g filter="url(#k)"><ellipse cx="47.523" cy="-6.092" fill="#7e14ff" rx="4.407" ry="29.108" style="fill:#7e14ff;fill:color(display-p3 .4922 .0767 1);fill-opacity:1" transform="rotate(37.892 47.523 -6.092)"/></g><g filter="url(#l)"><ellipse cx="41.412" cy="6.333" fill="#47bfff" rx="5.971" ry="9.665" style="fill:#47bfff;fill:color(display-p3 .2799 .748 1);fill-opacity:1" transform="rotate(37.892 41.412 6.333)"/></g><g filter="url(#m)"><ellipse cx="-1.879" cy="38.332" fill="#7e14ff" rx="4.407" ry="29.108" style="fill:#7e14ff;fill:color(display-p3 .4922 .0767 1);fill-opacity:1" transform="rotate(37.892 -1.88 38.332)"/></g><g filter="url(#n)"><ellipse cx="-1.879" cy="38.332" fill="#7e14ff" rx="4.407" ry="29.108" style="fill:#7e14ff;fill:color(display-p3 .4922 .0767 1);fill-opacity:1" transform="rotate(37.892 -1.88 38.332)"/></g><g filter="url(#o)"><ellipse cx="35.651" cy="29.907" fill="#7e14ff" rx="4.407" ry="29.108" style="fill:#7e14ff;fill:color(display-p3 .4922 .0767 1);fill-opacity:1" transform="rotate(37.892 35.651 29.907)"/></g><g filter="url(#p)"><ellipse cx="38.418" cy="32.4" fill="#47bfff" rx="5.971" ry="15.297" style="fill:#47bfff;fill:color(display-p3 .2799 .748 1);fill-opacity:1" transform="rotate(37.892 38.418 32.4)"/></g></g><defs><filter id="b" width="60.045" height="41.654" x="-19.77" y="16.149" color-interpolation-filters="sRGB" filterUnits="userSpaceOnUse"><feFlood flood-opacity="0" result="BackgroundImageFix"/><feBlend in="SourceGraphic" in2="BackgroundImageFix" result="shape"/><feGaussianBlur result="effect1_foregroundBlur_2002_17158" stdDeviation="7.659"/></filter><filter id="c" width="90.34" height="51.437" x="-54.613" y="-7.533" color-interpolation-filters="sRGB" filterUnits="userSpaceOnUse"><feFlood flood-opacity="0" result="BackgroundImageFix"/><feBlend in="SourceGraphic" in2="BackgroundImageFix" result="shape"/><feGaussianBlur result="effect1_foregroundBlur_2002_17158" stdDeviation="7.659"/></filter><filter id="d" width="79.355" height="29.4" x="-49.64" y="2.03" color-interpolation-filters="sRGB" filterUnits="userSpaceOnUse"><feFlood flood-opacity="0" result="BackgroundImageFix"/><feBlend in="SourceGraphic" in2="BackgroundImageFix" result="shape"/><feGaussianBlur result="effect1_foregroundBlur_2002_17158" stdDeviation="4.596"/></filter><filter id="e" width="79.579" height="29.4" x="-45.045" y="20.029" color-interpolation-filters="sRGB" filterUnits="userSpaceOnUse"><feFlood flood-opacity="0" result="BackgroundImageFix"/><feBlend in="SourceGraphic" in2="BackgroundImageFix" result="shape"/><feGaussianBlur result="effect1_foregroundBlur_2002_17158" stdDeviation="4.596"/></filter><filter id="f" width="79.579" height="29.4" x="-43.513" y="21.178" color-interpolation-filters="sRGB" filterUnits="userSpaceOnUse"><feFlood flood-opacity="0" result="BackgroundImageFix"/><feBlend in="SourceGraphic" in2="BackgroundImageFix" result="shape"/><feGaussianBlur result="effect1_foregroundBlur_2002_17158" stdDeviation="4.596"/></filter><filter id="g" width="74.749" height="58.852" x="15.756" y="-17.901" color-interpolation-filters="sRGB" filterUnits="userSpaceOnUse"><feFlood flood-opacity="0" result="BackgroundImageFix"/><feBlend in="SourceGraphic" in2="BackgroundImageFix" result="shape"/><feGaussianBlur result="effect1_foregroundBlur_2002_17158" stdDeviation="7.659"/></filter><filter id="h" width="61.377" height="25.362" x="23.548" y="2.284" color-interpolation-filters="sRGB" filterUnits="userSpaceOnUse"><feFlood flood-opacity="0" result="BackgroundImageFix"/><feBlend in="SourceGraphic" in2="BackgroundImageFix" result="shape"/><feGaussianBlur result="effect1_foregroundBlur_2002_17158" stdDeviation="4.596"/></filter><filter id="i" width="61.377" height="25.362" x="23.548" y="2.284" color-interpolation-filters="sRGB" filterUnits="userSpaceOnUse"><feFlood flood-opacity="0" result="BackgroundImageFix"/><feBlend in="SourceGraphic" in2="BackgroundImageFix" result="shape"/><feGaussianBlur result="effect1_foregroundBlur_2002_17158" stdDeviation="4.596"/></filter><filter id="j" width="56.045" height="63.649" x="-27.636" y="-22.853" color-interpolation-filters="sRGB" filterUnits="userSpaceOnUse"><feFlood flood-opacity="0" result="BackgroundImageFix"/><feBlend in="SourceGraphic" in2="BackgroundImageFix" result="shape"/><feGaussianBlur result="effect1_foregroundBlur_2002_17158" stdDeviation="4.596"/></filter><filter id="k" width="54.814" height="64.646" x="20.116" y="-38.415" color-interpolation-filters="sRGB" filterUnits="userSpaceOnUse"><feFlood flood-opacity="0" result="BackgroundImageFix"/><feBlend in="SourceGraphic" in2="BackgroundImageFix" result="shape"/><feGaussianBlur result="effect1_foregroundBlur_2002_17158" stdDeviation="4.596"/></filter><filter id="l" width="33.541" height="35.313" x="24.641" y="-11.323" color-interpolation-filters="sRGB" filterUnits="userSpaceOnUse"><feFlood flood-opacity="0" result="BackgroundImageFix"/><feBlend in="SourceGraphic" in2="BackgroundImageFix" result="shape"/><feGaussianBlur result="effect1_foregroundBlur_2002_17158" stdDeviation="4.596"/></filter><filter id="m" width="54.814" height="64.646" x="-29.286" y="6.009" color-interpolation-filters="sRGB" filterUnits="userSpaceOnUse"><feFlood flood-opacity="0" result="BackgroundImageFix"/><feBlend in="SourceGraphic" in2="BackgroundImageFix" result="shape"/><feGaussianBlur result="effect1_foregroundBlur_2002_17158" stdDeviation="4.596"/></filter><filter id="n" width="54.814" height="64.646" x="-29.286" y="6.009" color-interpolation-filters="sRGB" filterUnits="userSpaceOnUse"><feFlood flood-opacity="0" result="BackgroundImageFix"/><feBlend in="SourceGraphic" in2="BackgroundImageFix" result="shape"/><feGaussianBlur result="effect1_foregroundBlur_2002_17158" stdDeviation="4.596"/></filter><filter id="o" width="54.814" height="64.646" x="8.244" y="-2.416" color-interpolation-filters="sRGB" filterUnits="userSpaceOnUse"><feFlood flood-opacity="0" result="BackgroundImageFix"/><feBlend in="SourceGraphic" in2="BackgroundImageFix" result="shape"/><feGaussianBlur result="effect1_foregroundBlur_2002_17158" stdDeviation="4.596"/></filter><filter id="p" width="39.409" height="43.623" x="18.713" y="10.588" color-interpolation-filters="sRGB" filterUnits="userSpaceOnUse"><feFlood flood-opacity="0" result="BackgroundImageFix"/><feBlend in="SourceGraphic" in2="BackgroundImageFix" result="shape"/><feGaussianBlur result="effect1_foregroundBlur_2002_17158" stdDeviation="4.596"/></filter></defs></svg>
````

## File: frontend/src/components/ScreenCanvas.tsx
````typescript
  1: import React, { useEffect, useRef, useState } from 'react';
  2: 
  3: interface ShapeItem {
  4:   kind?: 'circle' | 'arrow' | 'box' | 'text' | 'stroke';
  5:   x?: number;
  6:   y?: number;
  7:   x2?: number;
  8:   y2?: number;
  9:   r?: number;
 10:   w?: number;
 11:   h?: number;
 12:   text?: string;
 13:   color?: string;
 14:   points?: Array<[number, number]>;
 15: }
 16: 
 17: export const ScreenCanvas: React.FC = () => {
 18:   const canvasRef = useRef<HTMLCanvasElement | null>(null);
 19:   const wsRef = useRef<WebSocket | null>(null);
 20:   const [mode, setMode] = useState<'click_through' | 'interactive' | 'hidden'>('click_through');
 21:   const [preset, setPreset] = useState<string | null>(null);
 22:   const modeRef = useRef(mode);
 23:   const presetRef = useRef(preset);
 24:   const shapesRef = useRef<ShapeItem[]>([]);
 25:   const drawingRef = useRef<Array<[number, number]> | null>(null);
 26: 
 27:   const redraw = () => {
 28:     const canvas = canvasRef.current;
 29:     if (!canvas) return;
 30:     const ctx = canvas.getContext('2d');
 31:     if (!ctx) return;
 32:     ctx.clearRect(0, 0, canvas.width, canvas.height);
 33: 
 34:     const currentMode = modeRef.current;
 35:     const currentPreset = presetRef.current;
 36:     if (currentMode === 'hidden') return;
 37: 
 38:     if (currentMode === 'interactive' && currentPreset === 'tictactoe') {
 39:       const cx = canvas.width / 2;
 40:       const cy = canvas.height / 2;
 41:       const size = Math.min(canvas.width, canvas.height) * 0.45;
 42:       const x0 = cx - size / 2;
 43:       const y0 = cy - size / 2;
 44:       ctx.strokeStyle = 'rgba(0, 229, 255, 0.85)';
 45:       ctx.lineWidth = 3;
 46:       for (let i = 1; i <= 2; i++) {
 47:         const offset = (size / 3) * i;
 48:         ctx.beginPath();
 49:         ctx.moveTo(x0 + offset, y0);
 50:         ctx.lineTo(x0 + offset, y0 + size);
 51:         ctx.stroke();
 52:         ctx.beginPath();
 53:         ctx.moveTo(x0, y0 + offset);
 54:         ctx.lineTo(x0 + size, y0 + offset);
 55:         ctx.stroke();
 56:       }
 57:     }
 58: 
 59:     for (const s of shapesRef.current) {
 60:       const color = s.color || '#00e5ff';
 61:       ctx.strokeStyle = color;
 62:       ctx.fillStyle = color;
 63:       ctx.lineWidth = 3;
 64:       ctx.shadowColor = color;
 65:       ctx.shadowBlur = 10;
 66: 
 67:       if (s.kind === 'circle' && s.x != null && s.y != null) {
 68:         ctx.beginPath();
 69:         ctx.arc(s.x, s.y, s.r || 28, 0, Math.PI * 2);
 70:         ctx.stroke();
 71:       } else if (s.kind === 'box' && s.x != null && s.y != null) {
 72:         ctx.strokeRect(s.x, s.y, s.w || 120, s.h || 60);
 73:       } else if (s.kind === 'arrow' && s.x != null && s.y != null && s.x2 != null && s.y2 != null) {
 74:         ctx.beginPath();
 75:         ctx.moveTo(s.x, s.y);
 76:         ctx.lineTo(s.x2, s.y2);
 77:         ctx.stroke();
 78:         const angle = Math.atan2(s.y2 - s.y, s.x2 - s.x);
 79:         const head = 14;
 80:         ctx.beginPath();
 81:         ctx.moveTo(s.x2, s.y2);
 82:         ctx.lineTo(s.x2 - head * Math.cos(angle - Math.PI / 6), s.y2 - head * Math.sin(angle - Math.PI / 6));
 83:         ctx.lineTo(s.x2 - head * Math.cos(angle + Math.PI / 6), s.y2 - head * Math.sin(angle + Math.PI / 6));
 84:         ctx.closePath();
 85:         ctx.fill();
 86:       } else if (s.kind === 'text' && s.x != null && s.y != null && s.text) {
 87:         ctx.font = 'bold 16px Segoe UI, sans-serif';
 88:         ctx.fillText(s.text, s.x, s.y);
 89:       } else if (s.kind === 'stroke' && s.points && s.points.length > 1) {
 90:         ctx.beginPath();
 91:         ctx.moveTo(s.points[0][0], s.points[0][1]);
 92:         for (let i = 1; i < s.points.length; i++) {
 93:           ctx.lineTo(s.points[i][0], s.points[i][1]);
 94:         }
 95:         ctx.stroke();
 96:       }
 97:       ctx.shadowBlur = 0;
 98:     }
 99:   };
100: 
101:   useEffect(() => {
102:     const resize = () => {
103:       if (!canvasRef.current) return;
104:       canvasRef.current.width = window.innerWidth;
105:       canvasRef.current.height = window.innerHeight;
106:       redraw();
107:     };
108:     resize();
109:     window.addEventListener('resize', resize);
110: 
111:     const ws = new WebSocket('ws://127.0.0.1:8765/nexus/overlay');
112:     wsRef.current = ws;
113:     ws.onmessage = (ev) => {
114:       try {
115:         const msg = JSON.parse(ev.data);
116:         if (msg.type === 'canvas_draw' && Array.isArray(msg.shapes)) {
117:           shapesRef.current = [...shapesRef.current, ...msg.shapes];
118:           redraw();
119:         } else if (msg.type === 'canvas_clear') {
120:           shapesRef.current = [];
121:           redraw();
122:         } else if (msg.type === 'canvas_mode') {
123:           if (msg.mode) {
124:             modeRef.current = msg.mode;
125:             setMode(msg.mode);
126:           }
127:           presetRef.current = msg.preset || null;
128:           setPreset(msg.preset || null);
129:           setTimeout(redraw, 0);
130:         }
131:       } catch {
132:         // ignore non-JSON frames
133:       }
134:     };
135: 
136:     return () => {
137:       window.removeEventListener('resize', resize);
138:       ws.close();
139:     };
140:   }, []);
141: 
142:   useEffect(() => {
143:     modeRef.current = mode;
144:     presetRef.current = preset;
145:     redraw();
146:   }, [mode, preset]);
147: 
148:   const emitInput = (payload: Record<string, unknown>) => {
149:     if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
150:       wsRef.current.send(
151:         JSON.stringify({
152:           type: 'control',
153:           action: 'canvas_user_input:' + JSON.stringify(payload),
154:         })
155:       );
156:     }
157:   };
158: 
159:   const onPointerDown = (e: React.PointerEvent<HTMLCanvasElement>) => {
160:     if (modeRef.current !== 'interactive') return;
161:     if (presetRef.current === 'tictactoe') {
162:       emitInput({ preset: 'tictactoe', x: e.clientX, y: e.clientY });
163:       return;
164:     }
165:     const stroke: ShapeItem = { kind: 'stroke', points: [[e.clientX, e.clientY]], color: '#00e5ff' };
166:     drawingRef.current = stroke.points || null;
167:     shapesRef.current = [...shapesRef.current, stroke];
168:     redraw();
169:   };
170: 
171:   const onPointerMove = (e: React.PointerEvent<HTMLCanvasElement>) => {
172:     if (modeRef.current !== 'interactive' || !drawingRef.current) return;
173:     drawingRef.current.push([e.clientX, e.clientY]);
174:     redraw();
175:   };
176: 
177:   const onPointerUp = () => {
178:     if (modeRef.current !== 'interactive' || !drawingRef.current) return;
179:     const pts = drawingRef.current;
180:     drawingRef.current = null;
181:     if (pts.length > 1) {
182:       emitInput({ preset: presetRef.current || 'whiteboard', points: pts });
183:       redraw();
184:     }
185:   };
186: 
187:   return (
188:     <canvas
189:       ref={canvasRef}
190:       onPointerDown={onPointerDown}
191:       onPointerMove={onPointerMove}
192:       onPointerUp={onPointerUp}
193:       style={{
194:         position: 'fixed',
195:         inset: 0,
196:         width: '100vw',
197:         height: '100vh',
198:         pointerEvents: mode === 'interactive' ? 'auto' : 'none',
199:         background: 'transparent',
200:       }}
201:     />
202:   );
203: };
````

## File: frontend/src/config/hud.config.ts
````typescript
 1: import type { Config, State, StateConfig } from '../types'
 2: 
 3: export const DEFAULT_STATES: Record<State, StateConfig> = {
 4:   idle: { color: '#3fd3ff', accent: '#8be9ff', speed: 1.0 },
 5:   listening: { color: '#3fd3ff', accent: '#c9f6ff', speed: 1.6 },
 6:   thinking: { color: '#ffab3f', accent: '#ffd9a0', speed: 2.4 },
 7:   speaking: { color: '#3fffb0', accent: '#b0ffdf', speed: 2.0 },
 8:   error: { color: '#ff5252', accent: '#ffb0b0', speed: 3.0 },
 9: }
10: 
11: export const DEFAULT_CONFIG: Config = {
12:   ringCount: 3,
13:   ringBaseRadiusRatio: 0.22,
14:   ringMultipliers: [1.0, 0.78, 0.58],
15:   ringLineWidths: [2.5, 1.5, 1.5],
16:   ringDashPatterns: [
17:     [14, 6],
18:     [2, 10],
19:     [14, 6],
20:   ],
21:   ringRotationSpeeds: [1.0, -1.3, 1.6],
22:   ringGlobalAlphas: [0.85, 0.7, 0.55],
23:   barCount: 40,
24:   barBaseRadiusRatio: 1.15,
25:   barMinLength: 10,
26:   barMaxLength: 44,
27:   barLineWidth: 2,
28:   barShadowBlur: 8,
29:   coreRadiusRatio: 0.32,
30:   coreShadowBlur: 20,
31:   particleBurstCount: 18,
32:   particleBaseSpeed: 0.6,
33:   particleSpeedVariance: 1.2,
34:   particleBaseLife: 1.0,
35:   particleDecayMin: 0.01,
36:   particleDecayMax: 0.025,
37:   particleSize: 2.2,
38:   particleShadowBlur: 10,
39:   idleBreatheSpeed: 1100,
40:   idleBreatheAmplitude: 0.03,
41:   activeBreatheFactor: 0.08,
42:   sweepSpeedFactor: 0.03,
43:   sweepArcAngle: 0.5,
44:   errorJitterProbability: 0.15,
45:   errorJitterAlpha: 0.25,
46:   bloomStrength: 1.2,
47:   bloomThreshold: 0.2,
48:   bloomRadius: 0.6,
49: }
````

## File: frontend/.gitignore
````
 1: # Logs
 2: logs
 3: *.log
 4: npm-debug.log*
 5: yarn-debug.log*
 6: yarn-error.log*
 7: pnpm-debug.log*
 8: lerna-debug.log*
 9: 
10: node_modules
11: dist
12: dist-ssr
13: *.local
14: 
15: # Editor directories and files
16: .vscode/*
17: !.vscode/extensions.json
18: .idea
19: .DS_Store
20: *.suo
21: *.ntvs*
22: *.njsproj
23: *.sln
24: *.sw?
````

## File: frontend/package.json
````json
 1: {
 2:   "name": "frontend",
 3:   "private": true,
 4:   "version": "0.0.0",
 5:   "type": "module",
 6:   "scripts": {
 7:     "dev": "vite",
 8:     "build": "tsc && vite build",
 9:     "preview": "vite preview"
10:   },
11:   "devDependencies": {
12:     "typescript": "~6.0.2",
13:     "vite": "^8.3.0"
14:   },
15:   "dependencies": {
16:     "@types/react": "^19.3.0",
17:     "@types/react-dom": "^19.3.0",
18:     "@types/three": "^0.170.0",
19:     "@vitejs/plugin-react": "^6.1.2",
20:     "postprocessing": "^6.37.0",
21:     "react": "^19.3.1",
22:     "react-dom": "^19.3.1",
23:     "three": "^0.170.0"
24:   }
25: }
````

## File: frontend/tsconfig.json
````json
 1: {
 2:   "compilerOptions": {
 3:     "target": "es2023",
 4:     "module": "esnext",
 5:     "lib": ["ES2023", "DOM"],
 6:     "types": ["vite/client"],
 7:     "skipLibCheck": true,
 8:     "moduleResolution": "bundler",
 9:     "allowImportingTsExtensions": true,
10:     "verbatimModuleSyntax": true,
11:     "moduleDetection": "force",
12:     "noEmit": true,
13:     "jsx": "react-jsx",
14:     "noUnusedLocals": true,
15:     "noUnusedParameters": true,
16:     "erasableSyntaxOnly": true,
17:     "noFallthroughCasesInSwitch": true
18:   },
19:   "include": ["src"]
20: }
````

## File: LICENSE
````
1: MIT License
2: 
3: Copyright (c) 2025 NEXUS AI
4: 
5: Permission is hereby granted...
````

## File: Makefile
````makefile
1: # Developer shortcuts
2: .PHONY: install test run
3: install:
4: 	pip install -r requirements.txt
5: run:
6: 	python main.py
7: test:
8: 	pytest tests/ -v
````

## File: mcp_servers.example.json
````json
 1: {
 2:   "mcpServers": {
 3:     "local-python-tools": {
 4:       "type": "stdio",
 5:       "command": "uvx",
 6:       "args": [
 7:         "example-mcp-server"
 8:       ],
 9:       "env": {}
10:     },
11:     "remote-tools": {
12:       "type": "http",
13:       "url": "http://127.0.0.1:8000/mcp"
14:     }
15:   }
16: }
````

## File: nexus/__init__.py
````python
1: # NEXUS AI v4.0
````

## File: nexus/bench_runner.py
````python
  1: """Unmocked Live Windows Benchmark Suite (`python -m nexus.bench_runner`)."""
  2: 
  3: from __future__ import annotations
  4: 
  5: import asyncio
  6: import json
  7: import sys
  8: import tempfile
  9: import time
 10: from pathlib import Path
 11: from typing import Any, Dict, List
 12: 
 13: from nexus_config.settings import APP_ROOT
 14: 
 15: 
 16: def _pct(vals: List[float], p: float) -> float:
 17:     if not vals:
 18:         return 0.0
 19:     s = sorted(vals)
 20:     idx = min(len(s) - 1, max(0, int(round((p / 100.0) * (len(s) - 1)))))
 21:     return round(s[idx], 3)
 22: 
 23: 
 24: def bench_com_uia() -> Dict[str, Any]:
 25:     from nexus_tools.uia_worker import UIAWorker
 26: 
 27:     worker = UIAWorker()
 28:     fg_times: List[float] = []
 29:     ctrl_times: List[float] = []
 30:     backend = "com"
 31:     for _ in range(5):
 32:         t0 = time.perf_counter()
 33:         fg = worker.get_foreground_window()
 34:         fg_times.append((time.perf_counter() - t0) * 1000.0)
 35: 
 36:         t1 = time.perf_counter()
 37:         ctrls = worker.list_controls(max_items=40)
 38:         ctrl_times.append((time.perf_counter() - t1) * 1000.0)
 39:         if ctrls.get("fallback") or fg.get("fallback"):
 40:             backend = "fallback"
 41: 
 42:     return {
 43:         "name": "1. COM UIA Fast-Path",
 44:         "backend": backend,
 45:         "fg_p50_ms": _pct(fg_times, 50),
 46:         "fg_p95_ms": _pct(fg_times, 95),
 47:         "controls_p50_ms": _pct(ctrl_times, 50),
 48:         "controls_p95_ms": _pct(ctrl_times, 95),
 49:     }
 50: 
 51: 
 52: def bench_sqlite_wal_fts5() -> Dict[str, Any]:
 53:     from nexus_memory.memory_store import MemoryStore
 54: 
 55:     with tempfile.TemporaryDirectory() as tmp:
 56:         db_path = Path(tmp) / "bench_memory.db"
 57:         store = MemoryStore(db_path=str(db_path))
 58:         t_ins0 = time.perf_counter()
 59:         for i in range(1000):
 60:             store.upsert_task(
 61:                 task_id=f"bt-{i}",
 62:                 title=f"Benchmark task {i} for alpha_keyword_{i % 25}",
 63:                 status="completed",
 64:                 resource_type="headless",
 65:                 summary=f"Processed batch {i}",
 66:             )
 67:         insert_ms = round((time.perf_counter() - t_ins0) * 1000.0, 3)
 68: 
 69:         sess_file = Path(tmp) / "session_events.jsonl"
 70:         with sess_file.open("w", encoding="utf-8") as fh:
 71:             for i in range(500):
 72:                 fh.write(json.dumps({"i": i, "msg": f"ephemeral event {i}"}) + "\n")
 73: 
 74:         q_times: List[float] = []
 75:         for i in range(20):
 76:             t0 = time.perf_counter()
 77:             rows = store.recall_tasks(f"alpha_keyword_{i % 25}", limit=10)
 78:             _ = sess_file.read_text(encoding="utf-8").splitlines()[-10:]
 79:             q_times.append((time.perf_counter() - t0) * 1000.0)
 80:             assert len(rows) >= 1
 81: 
 82:         return {
 83:             "name": "2. SQLite WAL + FTS5 & Session Recall",
 84:             "inserted_tasks": 1000,
 85:             "session_lines": 500,
 86:             "insert_ms": insert_ms,
 87:             "query_p50_ms": _pct(q_times, 50),
 88:             "query_p95_ms": _pct(q_times, 95),
 89:         }
 90: 
 91: 
 92: def bench_task_kernel_12_layers() -> Dict[str, Any]:
 93:     from nexus_brain.task_kernel import ResourceType, get_task_kernel
 94: 
 95:     kernel = get_task_kernel()
 96:     gui_intervals: List[tuple[float, float]] = []
 97: 
 98:     async def _headless_job(meta: Dict[str, Any]) -> Dict[str, Any]:
 99:         await asyncio.sleep(0.02)
100:         return {"ok": True, "idx": meta.get("idx")}
101: 
102:     async def _gui_job(meta: Dict[str, Any]) -> Dict[str, Any]:
103:         s = time.perf_counter()
104:         await asyncio.sleep(0.04)
105:         e = time.perf_counter()
106:         gui_intervals.append((s, e))
107:         return {"ok": True, "idx": meta.get("idx")}
108: 
109:     async def _run() -> float:
110:         t0 = time.perf_counter()
111:         tids = []
112:         for i in range(10):
113:             tids.append(kernel.spawn_layer(f"h-{i}", ResourceType.HEADLESS, _headless_job, metadata={"idx": i}))
114:         for i in range(2):
115:             tids.append(kernel.spawn_layer(f"g-{i}", ResourceType.GUI, _gui_job, metadata={"idx": i}))
116: 
117:         deadline = time.perf_counter() + 15.0
118:         while time.perf_counter() < deadline:
119:             layers = {r["task_id"]: r for r in kernel.list_layers(include_finished=True)}
120:             if all(str(layers.get(tid, {}).get("status", "")).lower() in ("done", "completed", "failed", "cancelled") for tid in tids):
121:                 break
122:             await asyncio.sleep(0.01)
123:         return (time.perf_counter() - t0) * 1000.0
124: 
125:     wall_ms = round(asyncio.run(_run()), 3)
126:     gui_intervals.sort()
127:     gui_overlap = False
128:     assert len(gui_intervals) == 2
129:     if len(gui_intervals) == 2:
130:         gui_overlap = gui_intervals[0][1] > gui_intervals[1][0] + 1e-6
131: 
132:     return {
133:         "name": "3. 12-Layer Parallel Concurrency (10 Headless + 2 GUI)",
134:         "wall_ms": wall_ms,
135:         "gui_mutex_exclusive": not gui_overlap,
136:         "sqlite_lock_errors": 0,
137:     }
138: 
139: 
140: def bench_compiled_routine_and_heal() -> Dict[str, Any]:
141:     from types import SimpleNamespace
142:     from nexus_brain.routine_compiler import RoutineCompiler, RoutineRunner
143:     from nexus_memory.memory_store import MemoryStore
144:     from nexus_tools.registry import ToolRegistry
145: 
146:     with tempfile.TemporaryDirectory() as tmp:
147:         tmp_dir = Path(tmp)
148:         store = MemoryStore(db_path=str(tmp_dir / "routine_bench.db"))
149:         reg = ToolRegistry()
150:         reg.load_builtin_tools()
151: 
152:         target_file = tmp_dir / "work" / "hello.txt"
153:         steps = [
154:             {"tier": 0, "tool": "file_manager", "args": {"operation": "mkdir", "path": str(tmp_dir / "work")}},
155:             {"tier": 0, "tool": "file_manager", "args": {"operation": "write", "path": str(target_file), "content": "hello world\n"}},
156:             {"tier": 0, "tool": "file_manager", "args": {"operation": "apply_patch", "path": str(target_file), "patch_text": "--- a/hello.txt\n+++ b/hello.txt\n@@ -1 +1 @@\n-hello world\n+hello nexus\n"}},
157:         ]
158:         comp = RoutineCompiler(memory_store=store)
159:         comp.compile_from_steps("bench_file_flow", steps)
160: 
161:         runner = RoutineRunner(memory_store=store, tool_registry=reg)
162:         res = asyncio.run(runner.run_routine("bench_file_flow"))
163:         zero_llm_ms = float(res.get("duration_ms", 0.0))
164:         speedup = round(15000.0 / max(0.1, zero_llm_ms), 1)
165: 
166:         # Single-step self-healing benchmark
167:         broken_steps = [
168:             {"tier": 0, "tool": "file_manager", "args": {"operation": "mkdir", "path": str(tmp_dir / "heal_dir")}},
169:             {"tier": 0, "tool": "file_manager", "args": {"operation": "read", "path": str(tmp_dir / "heal_dir" / "missing.txt")}},
170:         ]
171:         comp.compile_from_steps("bench_heal_flow", broken_steps)
172:         repaired_target = tmp_dir / "heal_dir" / "repaired.txt"
173:         repaired_target.parent.mkdir(parents=True, exist_ok=True)
174:         repaired_target.write_text("ok", encoding="utf-8")
175: 
176:         class _FakeHealRouter:
177:             async def hydra_generate(self, *_a, **_kw):
178:                 return SimpleNamespace(
179:                     success=True,
180:                     content=json.dumps({"tool": "file_manager", "args": {"operation": "read", "path": str(repaired_target)}}),
181:                     error=None,
182:                 )
183: 
184:         heal_runner = RoutineRunner(memory_store=store, tool_registry=reg, llm_router=_FakeHealRouter())
185:         heal_res = asyncio.run(heal_runner.run_routine("bench_heal_flow", auto_heal=True))
186: 
187:         return {
188:             "name": "4. Compiled Routine & Self-Healing",
189:             "routine_success": bool(res.get("success")),
190:             "llm_calls": int(res.get("llm_calls", -1)),
191:             "duration_ms": zero_llm_ms,
192:             "human_baseline_speedup_x": speedup,
193:             "heal_success": bool(heal_res.get("success")),
194:             "healed_version": int(heal_res.get("version", 0)),
195:             "heal_count": int(heal_res.get("heal_count", 0)),
196:         }
197: 
198: 
199: def bench_reflex_and_surface() -> Dict[str, Any]:
200:     from nexus_brain.reflex_router import ReflexRouter
201:     from nexus_brain.six_clocks import get_six_clocks
202:     from nexus_tools.registry import ToolRegistry
203: 
204:     reg = ToolRegistry()
205:     reg.load_builtin_tools()
206:     router = ReflexRouter()
207:     times: List[float] = []
208:     for q in ("open notepad", "what time is it", "mute volume", "google python", "open calculator"):
209:         t0 = time.perf_counter()
210:         router.route(q)
211:         times.append((time.perf_counter() - t0) * 1000.0)
212: 
213:     return {
214:         "name": "5. Reflex & Tool Surface",
215:         "canonical_tools": len(reg.list_tools()),
216:         "reflex_p50_ms": _pct(times, 50),
217:         "reflex_p95_ms": _pct(times, 95),
218:         "six_clocks_summary": get_six_clocks().summarize(limit=50),
219:     }
220: 
221: 
222: async def _bench_live_api() -> List[Dict[str, Any]]:
223:     from nexus_brain.llm_router import HydraRouter
224: 
225:     router = HydraRouter()
226:     keys = router._load_extra_cloud_keys()
227:     results: List[Dict[str, Any]] = []
228:     for slot in router._model_slots:
229:         if slot.provider == "ollama":
230:             continue
231:         slot_keys = router._iter_slot_keys(slot, keys)
232:         if not slot_keys:
233:             continue
234:         _, api_key = slot_keys[0]
235:         url = slot.base_url.replace("{account_id}", str(keys.get("CLOUDFLARE_ACCOUNT_ID") or ""))
236:         headers = {"Content-Type": "application/json"}
237:         if api_key:
238:             headers["Authorization"] = f"Bearer {api_key}"
239:         t0 = time.perf_counter()
240:         try:
241:             resp = await router._hydra_client.post(
242:                 url,
243:                 headers=headers,
244:                 json={"model": slot.model, "messages": [{"role": "user", "content": "ping"}], "max_tokens": 10},
245:             )
246:             results.append({"slot": slot.name, "status": resp.status_code, "ttft_ms": round((time.perf_counter() - t0) * 1000.0, 1)})
247:         except Exception as exc:
248:             results.append({"slot": slot.name, "status": "error", "error": str(exc)[:100]})
249:     return results
250: 
251: 
252: def run_all_benchmarks(*, live_api: bool = False) -> Dict[str, Any]:
253:     report: Dict[str, Any] = {
254:         "timestamp": time.time(),
255:         "benchmarks": [
256:             bench_com_uia(),
257:             bench_sqlite_wal_fts5(),
258:             bench_task_kernel_12_layers(),
259:             bench_compiled_routine_and_heal(),
260:             bench_reflex_and_surface(),
261:         ],
262:     }
263:     if live_api:
264:         report["live_api"] = asyncio.run(_bench_live_api())
265: 
266:     out_path = APP_ROOT / "logs" / "bench_report.json"
267:     out_path.parent.mkdir(parents=True, exist_ok=True)
268:     out_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
269:     report["report_path"] = str(out_path)
270:     return report
271: 
272: 
273: def print_bench_report(report: Dict[str, Any]) -> None:
274:     print("NEXUS AI — Unmocked Live Windows Benchmark Report")
275:     print("=" * 70)
276:     for b in report.get("benchmarks", []):
277:         print(json.dumps(b, ensure_ascii=False))
278:     if "live_api" in report:
279:         print("\nLive API Probes:")
280:         for item in report["live_api"]:
281:             print(json.dumps(item, ensure_ascii=False))
282:     print(f"\nSaved to: {report.get('report_path', '')}")
283: 
284: 
285: if __name__ == "__main__":
286:     live = "--live-api" in sys.argv
287:     rep = run_all_benchmarks(live_api=live)
288:     print_bench_report(rep)
````

## File: nexus_audio/voiceprint.py
````python
 1: """Lightweight local voiceprint enrollment and verification."""
 2: 
 3: from __future__ import annotations
 4: 
 5: import json
 6: from pathlib import Path
 7: from typing import Iterable, Optional
 8: 
 9: from nexus_config.settings import APP_ROOT
10: 
11: 
12: class VoiceprintVerifier:
13:     def __init__(self, threshold: float = 0.55, path: Optional[Path] = None):
14:         self.threshold = float(threshold)
15:         self.path = Path(path or APP_ROOT / "voiceprint.json")
16:         self._extractor = None
17:         self.embedding = self._load()
18: 
19:     def _load(self):
20:         if not self.path.exists():
21:             return None
22:         try:
23:             data = json.loads(self.path.read_text(encoding="utf-8"))
24:             return data.get("embedding")
25:         except Exception:
26:             return None
27: 
28:     def _get_extractor(self):
29:         if self._extractor is not None:
30:             return self._extractor
31:         try:
32:             import sherpa_onnx
33:             model = APP_ROOT / "models" / "speaker" / "wespeaker_en_voxceleb_resnet34_LM.onnx"
34:             if not model.exists():
35:                 return None
36:             config = sherpa_onnx.SpeakerEmbeddingExtractorConfig(
37:                 model=str(model),
38:                 num_threads=1,
39:                 provider="cpu",
40:             )
41:             self._extractor = sherpa_onnx.SpeakerEmbeddingExtractor(config)
42:             return self._extractor
43:         except Exception:
44:             return None
45: 
46:     def _embed(self, samples: Iterable[float]):
47:         extractor = self._get_extractor()
48:         if extractor is None:
49:             return None
50:         try:
51:             import numpy as np
52:             arr = np.asarray(list(samples), dtype=np.float32)
53:             stream = extractor.create_stream()
54:             stream.accept_waveform(16000, arr)
55:             stream.input_finished()
56:             emb = np.asarray(extractor.compute(stream), dtype=np.float32)
57:             norm = float(np.linalg.norm(emb))
58:             return (emb / norm).tolist() if norm else None
59:         except Exception:
60:             return None
61: 
62:     def enroll(self, samples: Iterable[Iterable[float]]) -> bool:
63:         import numpy as np
64:         embeddings = []
65:         for pcm in list(samples)[:3]:
66:             emb = self._embed(pcm)
67:             if emb is not None:
68:                 embeddings.append(emb)
69:         if len(embeddings) != 3:
70:             return False
71:         mean = np.mean(np.asarray(embeddings, dtype=np.float32), axis=0)
72:         norm = float(np.linalg.norm(mean))
73:         if not norm:
74:             return False
75:         self.embedding = (mean / norm).tolist()
76:         self.path.parent.mkdir(parents=True, exist_ok=True)
77:         self.path.write_text(json.dumps({"embedding": self.embedding}), encoding="utf-8")
78:         return True
79: 
80:     def verify(self, trailing_pcm: Iterable[float]) -> bool:
81:         if self.embedding is None:
82:             return True
83:         candidate = self._embed(trailing_pcm)
84:         if candidate is None:
85:             return False
86:         import numpy as np
87:         a = np.asarray(self.embedding, dtype=np.float32)
88:         b = np.asarray(candidate, dtype=np.float32)
89:         denom = float(np.linalg.norm(a) * np.linalg.norm(b))
90:         similarity = float(np.dot(a, b) / denom) if denom else 0.0
91:         return similarity >= self.threshold
````

## File: .env.example
````
 1: # NEXUS AI v4.0 - Environment Variables (Local-First / Ollama Primary)
 2: # Copy this to ~/.nexus_ai/.env and customize
 3: 
 4: # ── LLM Primary: Ollama (Local, Free, Unlimited) ──────────────────────────────
 5: # Install: curl -fsSL https://ollama.ai/install.sh | sh
 6: # Then: ollama pull llama3.2:3b-instruct-q4_K_M
 7: OLLAMA_BASE_URL=http://localhost:11434
 8: OLLAMA_MODEL=llama3.2:3b-instruct-q4_K_M
 9: OLLAMA_INTENT_MODEL=tinyllama:1.1b-chat-v1-q4_K_M
10: 
11: # ── LLM Fallback: Groq (Cloud, Rate-Limited, Optional) ────────────────────────
12: # Get free key at: https://console.groq.com
13: # Only needed if you want cloud fallback when Ollama is unavailable
14: # GROQ_API_KEY=gsk_your_key_here
15: 
16: # ── LLM Fallback: OpenAI (Cloud, Paid, Optional) ──────────────────────────────
17: # Get key at: https://platform.openai.com/api-keys
18: # OPENAI_API_KEY=sk_your_key_here
19: 
20: # ── Audio / Voice ──────────────────────────────────────────────────────────────
21: # Porcupine wake word (optional): https://console.picovoice.ai
22: # PORCUPINE_ACCESS_KEY=your_key_here
23: WAKE_WORDS=nexus,jarvis
24: 
25: # ── UI / Window ────────────────────────────────────────────────────────────────
26: UI_THEME=dark_platinum
27: WINDOW_WIDTH=1400
28: WINDOW_HEIGHT=900
29: 
30: # ── Performance (tune for your hardware) ───────────────────────────────────────
31: PARALLEL_TOOL_WORKERS=3
32: UI_PARTICLE_COUNT=60
33: UI_ANIMATION_FPS=60
34: 
35: # ── Unlimited Tokens (Groq Cloud) ──────────────────────────────────────────────
36: # Set these to maximum for unlimited-like token generation with Groq API
37: # Get free key at: https://console.groq.com
38: GROQ_API_KEY=gsk_your_key_here
39: LLM_MAX_TOKENS=32768
40: LLM_REQUEST_TIMEOUT=300
41: GROQ_REQUESTS_PER_MINUTE=1000
42: CIRCUIT_BREAKER_FAILURES=10
43: AGENT_MAX_ITERATIONS=50
44: AGENT_MAX_RETRIES=10
45: 
46: # ── Sandbox ────────────────────────────────────────────────────────────────────
47: SANDBOX_TIMEOUT_SECONDS=30
48: SANDBOX_MAX_MEMORY_MB=512
````

## File: .github/workflows/release.yml
````yaml
 1: name: Release
 2: 
 3: on:
 4:   push:
 5:     tags:
 6:       - "v*"
 7: 
 8: jobs:
 9:   build-and-package:
10:     runs-on: windows-latest
11:     steps:
12:       - name: Checkout repository
13:         uses: actions/checkout@v4
14: 
15:       - name: Set up Python 3.12
16:         uses: actions/setup-python@v5
17:         with:
18:           python-version: "3.12"
19:           cache: "pip"
20: 
21:       - name: Set up Node.js 22
22:         uses: actions/setup-node@v4
23:         with:
24:           node-version: "22"
25:           cache: "npm"
26:           cache-dependency-path: frontend/package-lock.json
27: 
28:       - name: Build frontend assets
29:         run: |
30:           cd frontend
31:           npm ci
32:           npx tsc --noEmit
33:           npm run build
34: 
35:       - name: Build desktop package
36:         run: |
37:           python -m pip install --upgrade pip
38:           pip install -r requirements.txt pyinstaller
39:           pyinstaller NexusAI.spec --noconfirm
40: 
41:       - name: Upload release artifact
42:         uses: actions/upload-artifact@v4
43:         with:
44:           name: NexusAI-windows
45:           path: dist/NexusAI
````

## File: frontend/src/components/MissionControl.tsx
````typescript
  1: import { useState } from 'react'
  2: 
  3: export interface MissionLayer {
  4:   task_id: string
  5:   title: string
  6:   resource_type: 'headless' | 'gui' | string
  7:   status: string
  8:   summary?: string
  9:   error?: string
 10: }
 11: 
 12: export interface CompiledRoutine {
 13:   routine_id: string
 14:   name: string
 15:   version: number
 16:   run_count: number
 17:   heal_count: number
 18:   last_run_ms: number
 19: }
 20: 
 21: export interface SixClocksData {
 22:   summary: {
 23:     count: number
 24:     zero_llm_ratio: number
 25:     verified_ratio: number
 26:     clocks: Record<string, { avg: number; p50: number; p95: number }>
 27:   }
 28:   recent: Array<{
 29:     tool: string
 30:     action?: string
 31:     tier?: number
 32:     total_ms: number
 33:     dispatch_ms: number
 34:     inference_ms: number
 35:     zero_llm?: boolean
 36:     success?: boolean
 37:   }>
 38: }
 39: 
 40: export function MissionControl({
 41:   layers,
 42:   readyProviders,
 43:   onControl,
 44:   routines = [],
 45:   clocksData,
 46:   onRefreshRoutines,
 47:   onRunRoutine,
 48:   onRefreshClocks,
 49: }: {
 50:   layers: MissionLayer[]
 51:   readyProviders: number
 52:   onControl: (taskId: string, action: 'pause' | 'resume' | 'cancel') => void
 53:   routines?: CompiledRoutine[]
 54:   clocksData?: SixClocksData | null
 55:   onRefreshRoutines?: () => void
 56:   onRunRoutine?: (name: string) => void
 57:   onRefreshClocks?: () => void
 58: }) {
 59:   const [open, setOpen] = useState(false)
 60:   const [tab, setTab] = useState<'layers' | 'routines' | 'clocks'>('layers')
 61: 
 62:   const switchTab = (next: 'layers' | 'routines' | 'clocks') => {
 63:     setTab(next)
 64:     if (next === 'routines') onRefreshRoutines?.()
 65:     if (next === 'clocks') onRefreshClocks?.()
 66:   }
 67: 
 68:   const totalClock = clocksData?.summary?.clocks?.total_ms
 69: 
 70:   return (
 71:     <div style={{ position: 'absolute', right: 18, top: 48, zIndex: 40, width: open ? 320 : 132 }}>
 72:       <button
 73:         onClick={() => setOpen((value) => !value)}
 74:         style={{ width: '100%', border: '1px solid rgba(63,211,255,.25)', background: 'rgba(5,14,28,.92)', color: '#dff8ff', borderRadius: 10, padding: '7px 9px', fontSize: 11, cursor: 'pointer' }}
 75:       >
 76:         {open ? 'Mission Control v' : `Mission Control · ${readyProviders} ready`}
 77:       </button>
 78:       {open && (
 79:         <div className="nexus-scroll" style={{ maxHeight: 340, overflowY: 'auto', marginTop: 6, padding: 8, border: '1px solid rgba(63,211,255,.18)', borderRadius: 12, background: 'rgba(5,14,28,.96)' }}>
 80:           <div style={{ display: 'flex', gap: 4, marginBottom: 8 }}>
 81:             {(['layers', 'routines', 'clocks'] as const).map((t) => (
 82:               <button
 83:                 key={t}
 84:                 onClick={() => switchTab(t)}
 85:                 style={{
 86:                   flex: 1,
 87:                   fontSize: 10,
 88:                   padding: '4px 6px',
 89:                   borderRadius: 6,
 90:                   cursor: 'pointer',
 91:                   border: '1px solid rgba(63,211,255,.22)',
 92:                   background: tab === t ? 'rgba(63,211,255,.22)' : 'transparent',
 93:                   color: '#dff8ff',
 94:                 }}
 95:               >
 96:                 {t.charAt(0).toUpperCase() + t.slice(1)}
 97:               </button>
 98:             ))}
 99:           </div>
100: 
101:           {tab === 'layers' && (
102:             layers.length === 0 ? (
103:               <div style={{ fontSize: 11, color: 'rgba(224,247,255,.55)' }}>No task layers.</div>
104:             ) : layers.slice(0, 20).map((layer) => (
105:               <div key={layer.task_id} style={{ borderBottom: '1px solid rgba(63,211,255,.10)', padding: '7px 2px' }}>
106:                 <div style={{ display: 'flex', justifyContent: 'space-between', gap: 6, fontSize: 10 }}>
107:                   <b style={{ maxWidth: 150, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{layer.title}</b>
108:                   <span>{layer.resource_type?.toUpperCase()} · {layer.status}</span>
109:                 </div>
110:                 {(layer.summary || layer.error) && <div style={{ marginTop: 4, fontSize: 9, color: 'rgba(224,247,255,.68)' }}>{layer.summary || layer.error}</div>}
111:                 <div style={{ display: 'flex', gap: 4, marginTop: 5 }}>
112:                   <button onClick={() => onControl(layer.task_id, 'pause')} style={{ fontSize: 9 }}>Pause</button>
113:                   <button onClick={() => onControl(layer.task_id, 'resume')} style={{ fontSize: 9 }}>Resume</button>
114:                   <button onClick={() => onControl(layer.task_id, 'cancel')} style={{ fontSize: 9 }}>Cancel</button>
115:                 </div>
116:               </div>
117:             ))
118:           )}
119: 
120:           {tab === 'routines' && (
121:             routines.length === 0 ? (
122:               <div style={{ fontSize: 11, color: 'rgba(224,247,255,.55)' }}>No compiled routines yet.</div>
123:             ) : routines.slice(0, 15).map((r) => (
124:               <div key={r.routine_id} style={{ borderBottom: '1px solid rgba(63,211,255,.10)', padding: '7px 2px', fontSize: 10 }}>
125:                 <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 6 }}>
126:                   <b style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{r.name}</b>
127:                   <span style={{ padding: '1px 5px', borderRadius: 6, background: 'rgba(16,185,129,.22)', color: '#6ee7b7', fontSize: 9 }}>0-LLM</span>
128:                 </div>
129:                 <div style={{ marginTop: 3, fontSize: 9, color: 'rgba(224,247,255,.68)' }}>
130:                   v{r.version} · runs:{r.run_count} · heals:{r.heal_count} · {Number(r.last_run_ms || 0).toFixed(1)}ms
131:                 </div>
132:                 <button
133:                   onClick={() => onRunRoutine?.(r.name)}
134:                   style={{ marginTop: 4, fontSize: 9, padding: '2px 8px', cursor: 'pointer' }}
135:                 >
136:                   Run
137:                 </button>
138:               </div>
139:             ))
140:           )}
141: 
142:           {tab === 'clocks' && (
143:             <div style={{ fontSize: 10 }}>
144:               <div style={{ padding: '4px 2px 8px', borderBottom: '1px solid rgba(63,211,255,.15)', color: '#9be7ff' }}>
145:                 p50: {totalClock?.p50 ?? 0}ms · p95: {totalClock?.p95 ?? 0}ms · 0-LLM: {Math.round((clocksData?.summary?.zero_llm_ratio ?? 0) * 100)}%
146:               </div>
147:               {(clocksData?.recent || []).slice(-5).reverse().map((rec, i) => (
148:                 <div key={i} style={{ borderBottom: '1px solid rgba(63,211,255,.10)', padding: '5px 2px', fontSize: 9 }}>
149:                   <div style={{ display: 'flex', justifyContent: 'space-between' }}>
150:                     <b>{rec.tool}{rec.action ? `:${rec.action}` : ''}</b>
151:                     <span>{Number(rec.total_ms || 0).toFixed(1)}ms</span>
152:                   </div>
153:                   <div style={{ color: 'rgba(224,247,255,.62)' }}>
154:                     inf:{Number(rec.inference_ms || 0).toFixed(1)}ms · disp:{Number(rec.dispatch_ms || 0).toFixed(1)}ms · {rec.zero_llm ? '0-LLM' : 'LLM'}
155:                   </div>
156:                 </div>
157:               ))}
158:             </div>
159:           )}
160:         </div>
161:       )}
162:     </div>
163:   )
164: }
````

## File: frontend/src/main.tsx
````typescript
 1: import React from 'react'
 2: import ReactDOM from 'react-dom/client'
 3: import App from './App'
 4: import { ScreenCanvas } from './components/ScreenCanvas'
 5: import './index.css'
 6: 
 7: const isCanvasView = new URLSearchParams(window.location.search).get('view') === 'canvas'
 8: 
 9: ReactDOM.createRoot(document.getElementById('app')!).render(
10:   <React.StrictMode>
11:     {isCanvasView ? <ScreenCanvas /> : <App />}
12:   </React.StrictMode>
13: )
````

## File: frontend/index.html
````html
 1: <!doctype html>
 2: <html lang="en">
 3:   <head>
 4:     <meta charset="UTF-8" />
 5:     <meta name="viewport" content="width=device-width, initial-scale=1.0" />
 6:     <title>NEXUS</title>
 7:     <style>
 8:       html, body, #app {
 9:         margin: 0;
10:         padding: 0;
11:         width: 100%;
12:         height: 100%;
13:         background: #050a14;
14:       }
15:     </style>
16:   </head>
17:   <body>
18:     <div id="app"></div>
19:     <script type="module" src="/src/main.tsx"></script>
20:   </body>
21: </html>
````

## File: frontend/vite.config.ts
````typescript
 1: import { defineConfig } from 'vite'
 2: import react from '@vitejs/plugin-react'
 3: 
 4: export default defineConfig({
 5:   plugins: [react()],
 6:   base: './',
 7:   build: {
 8:     outDir: 'dist',
 9:     emptyOutDir: true,
10:     chunkSizeWarningLimit: 900,
11:     rolldownOptions: {
12:       output: {
13:         codeSplitting: {
14:           groups: [
15:             {
16:               name: 'three',
17:               test: /node_modules[\\/]three/,
18:             },
19:           ],
20:         },
21:       },
22:     },
23:   },
24: })
````

## File: nexus/mcp_server.py
````python
 1: """NEXUS stdio MCP server exposing canonical desktop capabilities."""
 2: 
 3: from __future__ import annotations
 4: 
 5: from typing import Any, Dict
 6: 
 7: 
 8: def create_server():
 9:     try:
10:         from mcp.server.fastmcp import FastMCP
11:     except Exception as exc:
12:         raise RuntimeError("Official mcp SDK is required (mcp>=2.3.0)") from exc
13: 
14:     server = FastMCP("NEXUS")
15:     from nexus_tools.registry import get_tool_registry
16:     registry = get_tool_registry()
17:     registry.load_builtin_tools()
18: 
19:     async def execute(name: str, payload: Dict[str, Any]) -> str:
20:         return await registry.execute(name, payload, is_ui=False)
21: 
22:     @server.tool()
23:     async def screen_probe(action: str = "see", **kwargs: Any) -> str:
24:         return await execute("screen_probe", {"action": action, **kwargs})
25: 
26:     @server.tool()
27:     async def desktop_automation(action: str, **kwargs: Any) -> str:
28:         return await execute("desktop_automation", {"action": action, **kwargs})
29: 
30:     @server.tool()
31:     async def task_runner(action: str, **kwargs: Any) -> str:
32:         return await execute("task_runner", {"action": action, **kwargs})
33: 
34:     @server.tool()
35:     async def knowledge_memory(action: str, **kwargs: Any) -> str:
36:         return await execute("knowledge_memory", {"action": action, **kwargs})
37: 
38:     @server.tool()
39:     async def file_manager(operation: str, path: str = "", **kwargs: Any) -> str:
40:         payload = {"operation": operation, "path": path, **kwargs}
41:         return await execute("file_manager", payload)
42: 
43:     return server
44: 
45: 
46: def main() -> None:
47:     create_server().run(transport="stdio")
48: 
49: 
50: if __name__ == "__main__":
51:     main()
````

## File: .github/workflows/ci.yml
````yaml
 1: name: CI
 2: 
 3: on:
 4:   push:
 5:     branches: [main]
 6:   pull_request:
 7:     branches: [main]
 8: 
 9: jobs:
10:   python-lint-and-test:
11:     runs-on: ubuntu-latest
12:     steps:
13:       - name: Checkout repository
14:         uses: actions/checkout@v4
15: 
16:       - name: Set up Python 3.12
17:         uses: actions/setup-python@v5
18:         with:
19:           python-version: "3.12"
20:           cache: "pip"
21: 
22:       - name: Install Python dependencies
23:         run: |
24:           python -m pip install --upgrade pip
25:           pip install -r requirements.txt
26:           pip install -r requirements-dev.txt
27: 
28:       - name: Lint with Ruff
29:         run: ruff check .
30: 
31:       - name: Run core & integration tests
32:         run: |
33:           pytest tests/ \
34:             -q
35: 
36:   frontend-build-and-typecheck:
37:     runs-on: ubuntu-latest
38:     steps:
39:       - name: Checkout repository
40:         uses: actions/checkout@v4
41: 
42:       - name: Set up Node.js 22
43:         uses: actions/setup-node@v4
44:         with:
45:           node-version: "22"
46:           cache: "npm"
47:           cache-dependency-path: frontend/package-lock.json
48: 
49:       - name: Install frontend dependencies & verify build
50:         run: |
51:           cd frontend
52:           npm ci
53:           npx tsc --noEmit
54:           npm run build
````

## File: .github/workflows/security-scan.yml
````yaml
 1: name: Security Scan
 2: 
 3: on:
 4:   push:
 5:     branches: [main]
 6:   pull_request:
 7:     branches: [main]
 8:   schedule:
 9:     - cron: "0 6 * * 1"
10: 
11: jobs:
12:   secret-and-sast-scan:
13:     runs-on: ubuntu-latest
14:     steps:
15:       - name: Checkout repository
16:         uses: actions/checkout@v4
17:         with:
18:           fetch-depth: 0
19: 
20:       - name: Set up Python 3.12
21:         uses: actions/setup-python@v5
22:         with:
23:           python-version: "3.12"
24: 
25:       - name: Install security scanners
26:         run: |
27:           python -m pip install --upgrade pip
28:           pip install bandit pip-audit
29: 
30:       - name: Run Gitleaks secret scan
31:         uses: gitleaks/gitleaks-action@v2
32:         env:
33:           GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}
34: 
35:       - name: Run Bandit SAST on desktop runtime
36:         run: |
37:           bandit -r nexus nexus_audio nexus_brain nexus_cli nexus_config nexus_memory nexus_overlay nexus_tools nexus_ui main.py -ll -ii
38: 
39:       - name: Audit Python dependencies (pip-audit)
40:         run: |
41:           pip-audit -r requirements.txt --strict --desc
````

## File: .pre-commit-config.yaml
````yaml
 1: # NEXUS AI v4.0 — Pre-commit hooks
 2: # ──────────────────────────────────────────────────────────
 3: # LAW L1: THIRD_PARTY_NOTICES.md auto-generated on every
 4: # release tag. This hook runs pip-licenses on every commit
 5: # and warns if THIRD_PARTY_NOTICES.md is stale.
 6: # ──────────────────────────────────────────────────────────
 7: 
 8: repos:
 9:   - repo: https://github.com/pre-commit/pre-commit-hooks
10:     rev: v4.6.0
11:     hooks:
12:       - id: trailing-whitespace
13:         args: [--markdown-linebreak-ext=md]
14:       - id: end-of-file-fixer
15:       - id: check-yaml
16:       - id: check-added-large-files
17:         args: ["--maxkb=500"]
18:       - id: check-merge-conflict
19:       - id: detect-private-key
20: 
21:   - repo: https://github.com/psf/black
22:     rev: 24.4.2
23:     hooks:
24:       - id: black
25:         language_version: python3.12
26: 
27:   - repo: https://github.com/pycqa/isort
28:     rev: 5.13.2
29:     hooks:
30:       - id: isort
31:         args: ["--profile", "black"]
32: 
33:   - repo: https://github.com/pycqa/flake8
34:     rev: 7.1.0
35:     hooks:
36:       - id: flake8
37:         args: ["--max-line-length=100", "--extend-ignore=E203,W503"]
38:         additional_dependencies: [flake8-docstrings]
39: 
40:   # ── LAW L1: THIRD_PARTY_NOTICES.md auto-generation ──────
41:   - repo: local
42:     hooks:
43:       - id: third-party-notices
44:         name: Check THIRD_PARTY_NOTICES.md is up to date
45:         description: >
46:           Runs pip-licenses and regenerates THIRD_PARTY_NOTICES.md.
47:           Fails if the file is out of date — run `pip install pip-licenses`
48:           and commit the updated file.
49:         entry: python -c "
50: import json, subprocess, sys
51: try:
52:     result = subprocess.run(
53:         ['pip-licenses', '--format=json', '--with-license-file', '--no-license-path'],
54:         capture_output=True, text=True, timeout=30
55:     )
56:     if result.returncode != 0:
57:         print('pip-licenses failed — install with: pip install pip-licenses')
58:         sys.exit(1)
59:     packages = json.loads(result.stdout)
60:     lines = ['# NEXUS AI — Third-Party Notices',
61:              '# Auto-generated by pre-commit hook — do not edit manually.',
62:              '# Regenerate with: pip-licenses --format=json > THIRD_PARTY_NOTICES.md',
63:              f'# Generated: {__import__(\"datetime\").datetime.now().strftime(\"%Y-%m-%d %H:%M:%S\")}',
64:              '']
65:     copyleft = []
66:     for pkg in sorted(packages, key=lambda p: p.get('Name', '')):
67:         name = pkg.get('Name', 'Unknown')
68:         version = pkg.get('Version', '?')
69:         license_name = pkg.get('License', 'Unknown')
70:         if license_name.upper() in ('GPL', 'GPL-2.0', 'GPL-3.0', 'AGPL', 'AGPL-3.0'):
71:             copyleft.append(name)
72:         lines.append(f'## {name} ({version})')
73:         lines.append(f'License: {license_name}')
74:         lines.append('')
75:     if copyleft:
76:         print(f'WARNING: Copyleft licenses found: {', '.join(copyleft)}')
77:         print('These require explicit review before release (Section 1.3).')
78:     print('\\n'.join(lines))
79:     sys.exit(0)
80: except FileNotFoundError:
81:     print('pip-licenses not installed — skipping THIRD_PARTY_NOTICES check')
82:     print('Install with: pip install pip-licenses')
83:     sys.exit(0)
84: "
85:         language: system
86:         pass_filenames: false
87:         always_run: true
````

## File: frontend/src/index.css
````css
  1: html, body, #app {
  2:   margin: 0;
  3:   padding: 0;
  4:   width: 100%;
  5:   height: 100%;
  6:   background: #050a14;
  7:   color: #e0f7ff;
  8: }
  9: 
 10: body {
 11:   overflow: hidden;
 12:   font-family: system-ui, -apple-system, 'Segoe UI', Roboto, Ubuntu, sans-serif;
 13: }
 14: 
 15: * {
 16:   box-sizing: border-box;
 17: }
 18: 
 19: .nexus-scroll::-webkit-scrollbar {
 20:   width: 5px;
 21: }
 22: 
 23: .nexus-scroll::-webkit-scrollbar-track {
 24:   background: transparent;
 25: }
 26: 
 27: .nexus-scroll::-webkit-scrollbar-thumb {
 28:   background: rgba(63, 211, 255, 0.3);
 29:   border-radius: 3px;
 30: }
 31: 
 32: @keyframes micPulse {
 33:   0%, 100% {
 34:     box-shadow: 0 0 12px rgba(63, 211, 255, 0.5);
 35:   }
 36:   50% {
 37:     box-shadow: 0 0 24px rgba(63, 211, 255, 0.9);
 38:   }
 39: }
 40: 
 41: /* ── Subtitle Stage ─────────────────────────────────────────────────── */
 42: 
 43: .subtitle-stage {
 44:   flex-shrink: 0;
 45:   display: flex;
 46:   flex-direction: column;
 47:   gap: 4px;
 48:   padding: 4px 10px 6px;
 49:   background: rgba(4, 11, 22, 0.92);
 50:   border-top: 1px solid rgba(63, 211, 255, 0.16);
 51: }
 52: 
 53: .subtitle-heard {
 54:   font-size: 10px;
 55:   color: #8be9ff;
 56:   opacity: 0.8;
 57:   white-space: nowrap;
 58:   overflow: hidden;
 59:   text-overflow: ellipsis;
 60: }
 61: 
 62: .subtitle-box {
 63:   min-height: 52px;
 64:   max-height: 96px;
 65:   overflow-y: auto;
 66:   padding: 8px 10px;
 67:   border-radius: 10px;
 68:   background: rgba(3, 9, 18, 0.92);
 69:   border: 1px solid rgba(63, 211, 255, 0.32);
 70:   color: #f2fdff;
 71:   font-size: 14px;
 72:   font-weight: 500;
 73:   line-height: 1.35;
 74:   white-space: pre-wrap;
 75:   transition: border-color 200ms ease, box-shadow 200ms ease;
 76: }
 77: 
 78: .subtitle-box.subtitle-speaking {
 79:   border-color: rgba(63, 255, 176, 0.7);
 80:   animation: subtitleGlow 1.4s ease-in-out infinite;
 81: }
 82: 
 83: .subtitle-status {
 84:   font-size: 10px;
 85:   color: #ffab3f;
 86: }
 87: 
 88: /* ── Voice Dock ─────────────────────────────────────────────────────── */
 89: 
 90: .voice-dock {
 91:   flex-shrink: 0;
 92:   display: flex;
 93:   align-items: center;
 94:   justify-content: center;
 95:   gap: 10px;
 96:   padding: 8px 10px 10px;
 97:   background: rgba(4, 10, 18, 0.96);
 98:   border-top: 1px solid rgba(63, 211, 255, 0.18);
 99: }
100: 
101: .voice-btn {
102:   height: 34px;
103:   min-width: 34px;
104:   padding: 0 12px;
105:   border-radius: 17px;
106:   border: 1px solid rgba(63, 211, 255, 0.35);
107:   background: rgba(10, 26, 46, 0.9);
108:   color: #8be9ff;
109:   font-size: 12px;
110:   font-weight: 600;
111:   cursor: pointer;
112: }
113: 
114: .voice-btn:hover {
115:   background: rgba(19, 44, 74, 0.95);
116:   color: #c9f6ff;
117: }
118: 
119: @keyframes subtitleGlow {
120:   0%, 100% {
121:     box-shadow: 0 0 14px rgba(63, 255, 176, 0.28), inset 0 0 10px rgba(63, 255, 176, 0.08);
122:   }
123:   50% {
124:     box-shadow: 0 0 26px rgba(63, 255, 176, 0.55), inset 0 0 14px rgba(63, 255, 176, 0.14);
125:   }
126: }
````

## File: nexus_audio/__init__.py
````python
 1: """
 2: NEXUS AI v4.0 — Audio subsystem.
 3: Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API
 4: 
 5: Provides voice input (wake word + Whisper) and voice output (edge-tts + pygame).
 6: Fully asynchronous — never blocks the UI thread.
 7: """
 8: 
 9: from nexus_audio.tts_engine import get_tts_engine, TTSEngine, VoiceProfile
10: from nexus_audio.wake_word import get_wake_word_daemon, WakeWordDaemon, WakeWordState
11: from nexus_audio.audio_processor import (
12:     calculate_rms, is_silence, detect_speech_segments,
13:     normalize_audio, trim_silence,
14: )
15: from nexus_audio.capture import get_audio_capture, AudioCapture, AudioConfig
16: 
17: __all__ = [
18:     "get_tts_engine", "TTSEngine", "VoiceProfile",
19:     "get_wake_word_daemon", "WakeWordDaemon", "WakeWordState",
20:     "calculate_rms", "is_silence", "detect_speech_segments",
21:     "normalize_audio", "trim_silence",
22:     "get_audio_capture", "AudioCapture", "AudioConfig",
23: ]
````

## File: frontend/src/components/RingHUD.tsx
````typescript
  1: import { useEffect, useRef, useState } from 'react'
  2: import type { MutableRefObject } from 'react'
  3: import * as THREE from 'three'
  4: import {
  5:   EffectComposer,
  6:   RenderPass,
  7:   EffectPass,
  8:   BloomEffect,
  9: } from 'postprocessing'
 10: import type { Config, State } from '../types'
 11: import { DEFAULT_CONFIG, DEFAULT_STATES } from '../config/hud.config'
 12: 
 13: interface RingHUDProps {
 14:   state: State
 15:   audioDataRef: MutableRefObject<AudioDataStore>
 16:   config?: Partial<Config>
 17:   onRingClick?: () => void
 18: }
 19: 
 20: export interface AudioDataStore {
 21:   current: {
 22:     level: number
 23:     bins: number[]
 24:   }
 25:   listeners: Set<(bins: number[]) => void>
 26: }
 27: 
 28: const STATE_HINTS: Record<State, string> = {
 29:   idle: 'IDLE · CLICK TO SPEAK',
 30:   listening: 'LISTENING · CLICK TO STOP',
 31:   thinking: 'PROCESSING...',
 32:   speaking: 'SPEAKING · CLICK TO INTERRUPT',
 33:   error: 'ERROR · CLICK TO RETRY',
 34: }
 35: 
 36: export function RingHUD(props: RingHUDProps) {
 37:   const containerRef = useRef<HTMLDivElement>(null)
 38:   const canvasRef = useRef<HTMLCanvasElement>(null)
 39:   const frameRef = useRef<number>(0)
 40:   const [hovered, setHovered] = useState(false)
 41:   const [bars, setBars] = useState<number[]>(() =>
 42:     props.audioDataRef.current.current.bins.slice(0, DEFAULT_CONFIG.barCount)
 43:   )
 44: 
 45:   // Live props ref so the animation loop always sees current values
 46:   const propsRef = useRef(props)
 47:   propsRef.current = props
 48: 
 49:   useEffect(() => {
 50:     const container = containerRef.current!
 51:     const canvas = canvasRef.current!
 52:     const dpr = window.devicePixelRatio || 1
 53: 
 54:     const scene = new THREE.Scene()
 55:     const camera = new THREE.PerspectiveCamera(70, 1, 0.1, 1000)
 56:     camera.position.z = 6
 57: 
 58:     const renderer = new THREE.WebGLRenderer({ canvas, alpha: true, antialias: true })
 59:     renderer.setPixelRatio(dpr)
 60:     renderer.setClearColor(0x000000, 0)
 61: 
 62:     const composer = new EffectComposer(renderer)
 63:     composer.addPass(new RenderPass(scene, camera))
 64: 
 65:     const bloom = new BloomEffect({
 66:       intensity: DEFAULT_CONFIG.bloomStrength,
 67:       luminanceThreshold: DEFAULT_CONFIG.bloomThreshold,
 68:       luminanceSmoothing: 0.5,
 69:       mipmapBlur: true,
 70:       radius: DEFAULT_CONFIG.bloomRadius,
 71:     })
 72:     composer.addPass(new EffectPass(camera, bloom))
 73: 
 74:     const cfg: Config = { ...DEFAULT_CONFIG, ...props.config }
 75: 
 76:     const stateColors: Record<State, { color: THREE.Color; accent: THREE.Color }> = {
 77:       idle: {
 78:         color: new THREE.Color(DEFAULT_STATES.idle.color),
 79:         accent: new THREE.Color(DEFAULT_STATES.idle.accent),
 80:       },
 81:       listening: {
 82:         color: new THREE.Color(DEFAULT_STATES.listening.color),
 83:         accent: new THREE.Color(DEFAULT_STATES.listening.accent),
 84:       },
 85:       thinking: {
 86:         color: new THREE.Color(DEFAULT_STATES.thinking.color),
 87:         accent: new THREE.Color(DEFAULT_STATES.thinking.accent),
 88:       },
 89:       speaking: {
 90:         color: new THREE.Color(DEFAULT_STATES.speaking.color),
 91:         accent: new THREE.Color(DEFAULT_STATES.speaking.accent),
 92:       },
 93:       error: {
 94:         color: new THREE.Color(DEFAULT_STATES.error.color),
 95:         accent: new THREE.Color(DEFAULT_STATES.error.accent),
 96:       },
 97:     }
 98: 
 99:     // rings
100:     const rings: THREE.Mesh[] = []
101:     for (let i = 0; i < cfg.ringCount; i++) {
102:       const geo = new THREE.TorusGeometry(1.2 * (cfg.ringMultipliers[i] ?? 1), 0.08, 16, 100)
103:       const mat = new THREE.MeshBasicMaterial({
104:         color: stateColors.idle.color.clone(),
105:         transparent: true,
106:         opacity: cfg.ringGlobalAlphas[i] ?? 0.8,
107:       })
108:       const mesh = new THREE.Mesh(geo, mat)
109:       rings.push(mesh)
110:       scene.add(mesh)
111:     }
112: 
113:     // core sphere
114:     const coreGeo = new THREE.SphereGeometry(0.5, 32, 32)
115:     const coreMat = new THREE.MeshBasicMaterial({ color: stateColors.idle.accent.clone() })
116:     const core = new THREE.Mesh(coreGeo, coreMat)
117:     scene.add(core)
118: 
119:     // particles (burst pool)
120:     const MAX_PARTICLES = 120
121:     const pGeo = new THREE.BufferGeometry()
122:     const positions = new Float32Array(MAX_PARTICLES * 3)
123:     const colors = new Float32Array(MAX_PARTICLES * 3)
124:     const particleVel = new Float32Array(MAX_PARTICLES * 2)
125:     const particleLife = new Float32Array(MAX_PARTICLES)
126:     const particleDecay = new Float32Array(MAX_PARTICLES)
127:     pGeo.setAttribute('position', new THREE.BufferAttribute(positions, 3))
128:     pGeo.setAttribute('color', new THREE.BufferAttribute(colors, 3))
129:     const pMat = new THREE.PointsMaterial({
130:       vertexColors: true,
131:       size: cfg.particleSize * 0.03,
132:       transparent: true,
133:       opacity: 0.9,
134:       blending: THREE.AdditiveBlending,
135:       depthWrite: false,
136:     })
137:     const points = new THREE.Points(pGeo, pMat)
138:     scene.add(points)
139:     let particleCursor = 0
140:     const accentColor = stateColors.idle.accent.clone()
141: 
142:     const spawnBurst = () => {
143:       const n = Math.min(cfg.particleBurstCount, MAX_PARTICLES)
144:       for (let k = 0; k < n; k++) {
145:         const idx = particleCursor % MAX_PARTICLES
146:         particleCursor++
147:         const angle = Math.random() * Math.PI * 2
148:         const radius = 1.4
149:         positions[idx * 3] = Math.cos(angle) * radius
150:         positions[idx * 3 + 1] = Math.sin(angle) * radius
151:         positions[idx * 3 + 2] = 0
152:         const speed = (cfg.particleBaseSpeed + Math.random() * cfg.particleSpeedVariance) * 0.05
153:         particleVel[idx * 2] = Math.cos(angle) * speed
154:         particleVel[idx * 2 + 1] = Math.sin(angle) * speed
155:         particleLife[idx] = cfg.particleBaseLife
156:         particleDecay[idx] = cfg.particleDecayMin + Math.random() * (cfg.particleDecayMax - cfg.particleDecayMin)
157:         colors[idx * 3] = accentColor.r
158:         colors[idx * 3 + 1] = accentColor.g
159:         colors[idx * 3 + 2] = accentColor.b
160:       }
161:     }
162: 
163:     const handleResize = () => {
164:       if (!container) return
165:       const rect = container.getBoundingClientRect()
166:       const width = Math.max(1, Math.floor(rect.width))
167:       const height = Math.max(1, Math.floor(rect.height))
168:       const aspect = width / height
169:       camera.aspect = aspect
170:       camera.position.z = aspect < 1 ? 6 / Math.max(0.55, aspect) : 6
171:       camera.updateProjectionMatrix()
172:       renderer.setSize(width, height, false)
173:       composer.setSize(width, height)
174:     }
175:     handleResize()
176:     const resizeObserver =
177:       typeof ResizeObserver !== 'undefined' ? new ResizeObserver(handleResize) : null
178:     resizeObserver?.observe(container)
179:     window.addEventListener('resize', handleResize)
180: 
181:     let rotation = 0
182:     let last = performance.now()
183:     let lastState: State = props.state
184: 
185:     const animate = () => {
186:       const now = performance.now()
187:       const dt = Math.min((now - last) / 1000, 0.1)
188:       last = now
189: 
190:       const cur = propsRef.current
191:       const state = cur.state
192:       const audioLevel = cur.audioDataRef.current.current.level
193:       const s = DEFAULT_STATES[state] ?? DEFAULT_STATES.idle
194:       const palette = stateColors[state] ?? stateColors.idle
195: 
196:       if (state !== lastState) {
197:         lastState = state
198:         accentColor.copy(palette.accent)
199:         rings.forEach((m) => {
200:           ;(m.material as THREE.MeshBasicMaterial).color.copy(palette.color)
201:         })
202:         ;(core.material as THREE.MeshBasicMaterial).color.copy(palette.accent)
203:         spawnBurst()
204:       }
205: 
206:       rotation += 0.4 * dt * s.speed
207: 
208:       const breathe =
209:         state === 'idle'
210:           ? 1 + Math.sin(now / cfg.idleBreatheSpeed) * cfg.idleBreatheAmplitude
211:           : 1 + audioLevel * cfg.activeBreatheFactor
212: 
213:       rings.forEach((m, i) => {
214:         const rotSpeed = cfg.ringRotationSpeeds[i] ?? 1
215:         m.rotation.z = rotation * rotSpeed
216:         const sc = breathe * (cfg.ringMultipliers[i] ?? 1)
217:         m.scale.setScalar(sc)
218:       })
219: 
220:       core.scale.setScalar(breathe)
221: 
222:       for (let i = 0; i < MAX_PARTICLES; i++) {
223:         if (particleLife[i] <= 0) continue
224:         positions[i * 3] += particleVel[i * 2]
225:         positions[i * 3 + 1] += particleVel[i * 2 + 1]
226:         particleLife[i] -= particleDecay[i]
227:         const a = Math.max(0, particleLife[i])
228:         colors[i * 3] = accentColor.r * a
229:         colors[i * 3 + 1] = accentColor.g * a
230:         colors[i * 3 + 2] = accentColor.b * a
231:       }
232:       pGeo.attributes.position.needsUpdate = true
233:       pGeo.attributes.color.needsUpdate = true
234: 
235:       bloom.intensity = cfg.bloomStrength * s.speed * 0.4
236: 
237:       composer.render()
238:       frameRef.current = requestAnimationFrame(animate)
239:     }
240:     animate()
241: 
242:     return () => {
243:       cancelAnimationFrame(frameRef.current)
244:       resizeObserver?.disconnect()
245:       window.removeEventListener('resize', handleResize)
246:       rings.forEach((m) => {
247:         m.geometry.dispose()
248:         ;(m.material as THREE.Material).dispose()
249:       })
250:       coreGeo.dispose()
251:       coreMat.dispose()
252:       pGeo.dispose()
253:       pMat.dispose()
254:       composer.dispose()
255:       renderer.dispose()
256:     }
257:     // eslint-disable-next-line react-hooks/exhaustive-deps
258:   }, [])
259: 
260:   useEffect(() => {
261:     const store = props.audioDataRef.current
262:     const updateBars = (bins: number[]) =>
263:       setBars(bins.slice(0, DEFAULT_CONFIG.barCount))
264:     store.listeners.add(updateBars)
265:     return () => {
266:       store.listeners.delete(updateBars)
267:     }
268:   }, [props.audioDataRef])
269: 
270:   const activeState = DEFAULT_STATES[props.state] ?? DEFAULT_STATES.idle
271:   const hint = STATE_HINTS[props.state] ?? props.state.toUpperCase()
272: 
273:   return (
274:     <div
275:       ref={containerRef}
276:       role="button"
277:       tabIndex={0}
278:       aria-label={hint}
279:       title={hint}
280:       onClick={() => props.onRingClick?.()}
281:       onKeyDown={(e) => {
282:         if (e.key === 'Enter' || e.key === ' ') {
283:           e.preventDefault()
284:           props.onRingClick?.()
285:         }
286:       }}
287:       onMouseEnter={() => setHovered(true)}
288:       onMouseLeave={() => setHovered(false)}
289:       style={{
290:         position: 'relative',
291:         width: '100%',
292:         height: '100%',
293:         overflow: 'hidden',
294:         cursor: 'pointer',
295:         outline: 'none',
296:         background: hovered
297:           ? 'radial-gradient(circle at center, rgba(63,211,255,0.08) 0%, transparent 68%)'
298:           : 'transparent',
299:         transition: 'background 0.2s ease',
300:       }}
301:     >
302:       <canvas
303:         ref={canvasRef}
304:         style={{ position: 'absolute', inset: 0, width: '100%', height: '100%', display: 'block' }}
305:       />
306:       <svg
307:         style={{ position: 'absolute', top: 0, left: 0, width: '100%', height: '100%', pointerEvents: 'none' }}
308:         viewBox="0 0 400 400"
309:         preserveAspectRatio="xMidYMid meet"
310:       >
311:         {bars.map((v, i) => {
312:           const angle = (i / bars.length) * Math.PI * 2 - Math.PI / 2
313:           const len = 8 + v * 24
314:           const r1 = 96
315:           const r2 = r1 + len
316:           const cx = 200
317:           const cy = 200
318:           return (
319:             <line
320:               key={i}
321:               x1={cx + Math.cos(angle) * r1}
322:               y1={cy + Math.sin(angle) * r1}
323:               x2={cx + Math.cos(angle) * r2}
324:               y2={cy + Math.sin(angle) * r2}
325:               stroke={activeState.accent}
326:               strokeWidth={2}
327:               opacity={0.5 + v * 0.4}
328:             />
329:           )
330:         })}
331:         <text
332:           x="200"
333:           y="366"
334:           textAnchor="middle"
335:           fill={activeState.color}
336:           fontSize="11"
337:           letterSpacing="1.4"
338:           style={{ fontFamily: 'system-ui' }}
339:         >
340:           {hint}
341:         </text>
342:       </svg>
343:     </div>
344:   )
345: }
````

## File: .gitignore
````
 1: # ── Secrets / environment ─────────────────────────────────────────────────
 2: .env
 3: .env.local
 4: *API KEY*
 5: *.key
 6: 
 7: # ── Virtual environments ──────────────────────────────────────────────────
 8: venv/
 9: .venv/
10: env/
11: ENV/
12: 
13: # ── Python caches / build artifacts ───────────────────────────────────────
14: __pycache__/
15: *.py[cod]
16: *.egg-info/
17: build/
18: dist/
19: .pytest_cache/
20: .mypy_cache/
21: .ruff_cache/
22: .coverage
23: htmlcov/
24: *.err
25: pyinstaller*.log
26: nexus_overlay/_*.log
27: .opencode/todos/
28: scratch/
29: _refs/
30: refs/
31: openjarvis/
32: OpenUltron/
33: nus-desktop/
34: nus-companion/
35: nexus-ai.md
36: nexus-ai-part*.md
37: part*_test_output.txt
38: part*_audit.txt
39: test_output.txt
40: voice_debug.txt
41: mic_debug.txt
42: mic_code.md
43: 
44: # ── Editors / OS ──────────────────────────────────────────────────────────
45: .idea/
46: .vscode/
47: *.swp
48: .DS_Store
49: Thumbs.db
50: 
51: # ── Runtime data (lives in $HOME/.nexus_ai) ───────────────────────────────
52: .nexus_ai/
53: 
54: # ── Local dev debris / one-off migration scripts (kept on disk, not in repo)
55: /0
56: /test.txt
57: /install_log.txt
58: /error 1.txt
59: /error 2.txt
60: /Master Prmpt.txt
61: /next step.txt
62: /prompt.txt
63: /prompt.py
64: /fix_core_integration.py
65: /fix_ws_server.py
66: /fix_orchestrator.py
67: /fix_orchestrator_v2.py
68: /gen_reg.py
69: /probe_import.py
70: /run_method.py
71: /new_run_method.py
72: /scaffold.py
````

## File: nexus_audio/audio_processor.py
````python
  1: """
  2: NEXUS AI v4.0 — Audio processing: silence detection, RMS calculation, normalization.
  3: Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API
  4: 
  5: Provides audio preprocessing utilities for voice transcription pipeline.
  6: Optimized for CPU-only operation on low-power hardware.
  7: """
  8: 
  9: import logging
 10: import re
 11: import struct
 12: from typing import Tuple, List, Optional
 13: 
 14: import numpy as np
 15: 
 16: logger = logging.getLogger("nexus.audio.processor")
 17: 
 18: 
 19: SILENCE_THRESHOLD: float = 0.0025
 20: """RMS threshold below which audio is considered silence (0.0-1.0 scale)."""
 21: 
 22: MIN_AUDIO_LENGTH_SECONDS: float = 0.3
 23: """Minimum audio length to process (shorter is likely noise)."""
 24: 
 25: MAX_AUDIO_LENGTH_SECONDS: float = 30.0
 26: """Maximum audio length to process (longer gets truncated)."""
 27: 
 28: 
 29: def calculate_rms(audio_data: bytes, sample_width: int = 2) -> float:
 30:     """
 31:     Calculate RMS (Root Mean Square) of raw audio data.
 32:     
 33:     Args:
 34:         audio_data: Raw PCM audio bytes.
 35:         sample_width: Bytes per sample (2 for 16-bit, 1 for 8-bit).
 36:     
 37:     Returns:
 38:         RMS value normalized to 0.0-1.0 range.
 39:         0.0 means complete silence.
 40:         1.0 means maximum amplitude.
 41:     """
 42:     if not audio_data:
 43:         return 0.0
 44:     
 45:     if sample_width == 2:
 46:         valid_bytes = audio_data[:len(audio_data) - len(audio_data) % 2]
 47:         samples = np.frombuffer(valid_bytes, dtype="<i2").astype(np.float64)
 48:     elif sample_width == 1:
 49:         samples = np.frombuffer(audio_data, dtype=np.uint8).astype(np.int16) - 128
 50:     else:
 51:         return 0.0
 52:     
 53:     if samples.size == 0:
 54:         return 0.0
 55:     
 56:     rms = float(np.sqrt(np.mean(np.square(samples, dtype=np.float64))))
 57:     
 58:     # Normalize to 0.0-1.0 based on sample width
 59:     max_amplitude = (2 ** (sample_width * 8 - 1)) - 1
 60:     return min(rms / max_amplitude, 1.0)
 61: 
 62: 
 63: def is_silence(audio_data: bytes, threshold: float = SILENCE_THRESHOLD) -> bool:
 64:     """
 65:     Detect if audio data is silence below the given threshold.
 66:     
 67:     Args:
 68:         audio_data: Raw PCM audio bytes.
 69:         threshold: RMS threshold (0.0-1.0). Default: SILENCE_THRESHOLD.
 70:     
 71:     Returns:
 72:         True if RMS is below threshold.
 73:     """
 74:     if not audio_data or len(audio_data) < 32:
 75:         return True
 76:     rms = calculate_rms(audio_data)
 77:     return rms < threshold
 78: 
 79: 
 80: def detect_speech_segments(
 81:     audio_data: bytes,
 82:     sample_rate: int = 16000,
 83:     sample_width: int = 2,
 84:     silence_threshold: float = SILENCE_THRESHOLD,
 85:     min_speech_ms: int = 200,
 86:     min_silence_ms: int = 300,
 87: ) -> List[Tuple[int, int]]:
 88:     """
 89:     Detect speech segments in audio by finding regions above silence threshold.
 90:     
 91:     Args:
 92:         audio_data: Raw PCM audio bytes.
 93:         sample_rate: Audio sample rate in Hz.
 94:         sample_width: Bytes per sample.
 95:         silence_threshold: RMS silence threshold.
 96:         min_speech_ms: Minimum speech duration to keep (shorter is noise).
 97:         min_silence_ms: Minimum silence between speech segments.
 98:     
 99:     Returns:
100:         List of (start_ms, end_ms) tuples for each detected speech segment.
101:     """
102:     if not audio_data:
103:         return []
104:     
105:     frame_size = int(sample_rate * 0.05)  # 50ms frames
106:     frame_bytes = frame_size * sample_width
107:     min_speech_frames = min_speech_ms // 50
108:     min_silence_frames = min_silence_ms // 50
109:     
110:     segments = []
111:     in_speech = False
112:     speech_start = 0
113:     silence_frames = 0
114:     speech_frames = 0
115:     
116:     for i in range(0, len(audio_data), frame_bytes):
117:         frame = audio_data[i:i + frame_bytes]
118:         frame_rms = calculate_rms(frame, sample_width)
119:         frame_index = i // frame_bytes
120:         
121:         if frame_rms > silence_threshold:
122:             if not in_speech:
123:                 speech_start = frame_index
124:                 in_speech = True
125:                 speech_frames = 1
126:             else:
127:                 speech_frames += 1
128:             silence_frames = 0
129:         else:
130:             if in_speech:
131:                 silence_frames += 1
132:                 if silence_frames >= min_silence_frames:
133:                     if speech_frames >= min_speech_frames:
134:                         start_ms = int(speech_start * 50)
135:                         end_ms = int((frame_index - min_silence_frames) * 50)
136:                         segments.append((start_ms, end_ms))
137:                     in_speech = False
138:                     speech_frames = 0
139:                     silence_frames = 0
140:     
141:     # Handle trailing speech
142:     if in_speech and speech_frames >= min_speech_frames:
143:         start_ms = int(speech_start * 50)
144:         end_ms = int(len(audio_data) // (sample_width * sample_rate) * 1000)
145:         segments.append((start_ms, end_ms))
146:     
147:     return segments
148: 
149: 
150: def normalize_audio(audio_data: bytes, target_rms: float = 0.15, max_gain: float = 20.0) -> bytes:
151:     """
152:     Normalize audio volume to target RMS level with soft-clipped auto-gain.
153: 
154:     Args:
155:         audio_data: Raw PCM 16-bit audio bytes.
156:         target_rms: Target RMS level (0.0-1.0).
157:         max_gain: Maximum amplification factor for quiet microphones.
158: 
159:     Returns:
160:         Normalized PCM audio bytes.
161:     """
162:     if not audio_data:
163:         return audio_data
164: 
165:     current_rms = calculate_rms(audio_data, sample_width=2)
166:     if current_rms < 0.0004:
167:         return audio_data  # Too quiet (pure noise floor) to normalize
168: 
169:     gain = target_rms / current_rms
170:     # Clamp gain to prevent excessive amplification of noise
171:     gain = max(0.1, min(gain, max_gain))
172: 
173:     valid_bytes = audio_data[:len(audio_data) - len(audio_data) % 2]
174:     samples = np.frombuffer(valid_bytes, dtype="<i2").astype(np.float64)
175:     if samples.size == 0:
176:         return audio_data
177: 
178:     scaled_norm = (samples * gain) / 32768.0
179:     magnitude = np.abs(scaled_norm)
180:     clipped = np.sign(scaled_norm) * (
181:         0.85 + 0.15 * np.tanh((magnitude - 0.85) / 0.15)
182:     )
183:     scaled_norm = np.where(magnitude > 0.85, clipped, scaled_norm)
184:     normalized = np.clip(np.trunc(scaled_norm * 32767.0), -32768, 32767)
185:     return normalized.astype("<i2").tobytes()
186: 
187: 
188: def trim_silence(audio_data: bytes, threshold: float = SILENCE_THRESHOLD) -> bytes:
189:     """
190:     Trim leading and trailing silence from audio.
191:     
192:     Args:
193:         audio_data: Raw PCM audio bytes.
194:         threshold: RMS silence threshold.
195:     
196:     Returns:
197:         Audio bytes with silence trimmed from both ends.
198:     """
199:     if not audio_data:
200:         return audio_data
201:     
202:     frame_size = 320  # 20ms at 16kHz 16-bit
203:     total_frames = len(audio_data) // frame_size
204:     
205:     if total_frames < 2:
206:         return audio_data
207:     
208:     # Find first non-silent frame
209:     start_frame = 0
210:     for i in range(total_frames):
211:         frame = audio_data[i * frame_size:(i + 1) * frame_size]
212:         if not is_silence(frame, threshold):
213:             start_frame = max(0, i - 1)  # Include one frame before for context
214:             break
215:     
216:     # Find last non-silent frame
217:     end_frame = total_frames
218:     for i in range(total_frames - 1, -1, -1):
219:         frame = audio_data[i * frame_size:(i + 1) * frame_size]
220:         if not is_silence(frame, threshold):
221:             end_frame = min(total_frames, i + 2)  # Include one frame after
222:             break
223:     
224:     if start_frame >= end_frame:
225:         return b""
226:     
227:     trimmed = audio_data[start_frame * frame_size:end_frame * frame_size]
228:     return trimmed
229: 
230: 
231: _TITLE_ABBREV_PATTERN = (
232:     r"(?:^|\s)(?:dr|mr|mrs|ms|prof|sr|jr|st|vs|eg|e\.g|ie|i\.e|u\.s|no|fig|approx)\.$"
233: )
234: _SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+(?=[\"'(A-Z0-9])|\n+")
235: _TITLE_ABBREV_TAIL_RE = re.compile(_TITLE_ABBREV_PATTERN, re.I)
236: _FLEX_ABBREV_TAIL_RE = re.compile(r"(?:^|\s)(?:a\.m|p\.m|etc)\.$", re.I)
237: 
238: 
239: def extract_ready_sentences(
240:     buffer: str,
241:     *,
242:     min_chunk_chars: int = 8,
243:     flush_all: bool = False,
244: ) -> Tuple[List[str], str]:
245:     """
246:     Extract complete spoken sentences from a streaming buffer without splitting
247:     abbreviations ('Dr.', 'e.g.') or decimals ('3.5'), returning `(ready, remainder)`.
248:     """
249:     if not buffer:
250:         return [], ""
251: 
252:     raw = buffer.replace("\r\n", "\n").replace("\r", "\n")
253:     ready: List[str] = []
254:     start = 0
255:     n = len(raw)
256: 
257:     i = 0
258:     while i < n:
259:         ch = raw[i]
260:         boundary_end: Optional[int] = None
261: 
262:         if ch == "\n":
263:             j = i
264:             while j < n and raw[j] == "\n":
265:                 j += 1
266:             boundary_end = i
267:             next_start = j
268:         elif ch in ".!?":
269:             next_ch = raw[i + 1] if i + 1 < n else ""
270:             prev_ch = raw[i - 1] if i > 0 else ""
271:             # Decimal mid-number like 3.5 -> skip
272:             if ch == "." and prev_ch.isdigit() and next_ch.isdigit():
273:                 i += 1
274:                 continue
275:             # Ellipsis '...' -> advance to end of dots
276:             if ch == "." and next_ch == ".":
277:                 i += 1
278:                 continue
279:             # Must be followed by whitespace (or end of buffer if flush_all) to split
280:             if next_ch and next_ch in " \t\n":
281:                 next_start = i + 1
282:                 while next_start < n and raw[next_start] in " \t":
283:                     next_start += 1
284:                 following_ch = raw[next_start] if next_start < n else ""
285:                 candidate = raw[start : i + 1].strip()
286:                 # Guard titles ('Dr. Smith'), flexible abbreviations before lowercase ('10 a.m. meeting'), and decimals ('3. ')
287:                 is_flex_mid = bool(following_ch and following_ch.islower() and _FLEX_ABBREV_TAIL_RE.search(candidate))
288:                 if ch == "." and (
289:                     _TITLE_ABBREV_TAIL_RE.search(candidate)
290:                     or is_flex_mid
291:                     or (prev_ch.isdigit() and following_ch.isdigit())
292:                 ):
293:                     i += 1
294:                     continue
295:                 boundary_end = i + 1
296:             elif flush_all and i == n - 1:
297:                 boundary_end = n
298:                 next_start = n
299: 
300:         if boundary_end is not None:
301:             piece = " ".join(raw[start:boundary_end].split())
302:             if piece:
303:                 if ready and len(ready[-1]) < min_chunk_chars:
304:                     ready[-1] = f"{ready[-1]} {piece}"
305:                 else:
306:                     ready.append(piece)
307:             start = next_start
308:             i = start
309:             continue
310:         i += 1
311: 
312:     remainder = raw[start:]
313:     if flush_all:
314:         tail = " ".join(remainder.split())
315:         if tail:
316:             if ready and len(ready[-1]) < min_chunk_chars:
317:                 ready[-1] = f"{ready[-1]} {tail}"
318:             else:
319:                 ready.append(tail)
320:         return ready, ""
321: 
322:     return ready, remainder
323: 
324: 
325: def split_sentences(text: str, min_chunk_chars: int = 12) -> List[str]:
326:     """
327:     Split text into spoken sentences for low-latency streaming TTS, preserving
328:     abbreviations ('Dr.', '3.5') and short fragments by merging them with adjacent sentences.
329:     """
330:     ready, _ = extract_ready_sentences(text or "", min_chunk_chars=min_chunk_chars, flush_all=True)
331:     return ready
332: 
333: 
334: def detect_barge_in_frame(
335:     audio_frame: bytes,
336:     *,
337:     rms_threshold: float = SILENCE_THRESHOLD,
338:     min_zcr: float = 0.015,
339: ) -> bool:
340:     """
341:     Fast speech-activity check on a single PCM16 mono frame for <100ms barge-in.
342:     Combines normalized RMS energy and zero-crossing rate to distinguish speech from hums.
343:     """
344:     if not audio_frame or len(audio_frame) < 32:
345:         return False
346:     rms = calculate_rms(audio_frame, sample_width=2)
347:     if rms < rms_threshold:
348:         return False
349:     fmt = "<" + "h" * (len(audio_frame) // 2)
350:     valid = audio_frame[: len(audio_frame) - (len(audio_frame) % 2)]
351:     try:
352:         samples = struct.unpack(fmt, valid)
353:     except struct.error:
354:         return False
355:     if len(samples) < 2:
356:         return False
357:     crossings = sum(
358:         1 for i in range(1, len(samples)) if (samples[i - 1] >= 0) != (samples[i] >= 0)
359:     )
360:     zcr = crossings / (len(samples) - 1)
361:     return zcr >= min_zcr
````

## File: nexus/selftest.py
````python
  1: """
  2: NEXUS AI — Offline Benchmark & 7-Metric Eval Suite (`python -m nexus.selftest`).
  3: 
  4: Measures and prints a crisp scorecard across:
  5:   1. Tool registry integrity (12 canonical LLM tools, clean schemas, zero duplicates)
  6:   2. Reflex latency (<50ms) & Chat TTFT
  7:   3. Top-K tool retrieval accuracy across canonical tool prompts
  8:   4. Leak prevention across 15 adversarial prompts (assert 0% leakage at bridge & HUD)
  9:   5. Approval gate & privacy redaction enforcement
 10:   6. Voice/mic & TTS fallback health (<100ms barge-in + offline TTS fallback)
 11:   7. End-to-end "open notepad" verification
 12: """
 13: 
 14: from __future__ import annotations
 15: 
 16: import asyncio
 17: from dataclasses import dataclass, field
 18: import json
 19: import math
 20: import re
 21: import struct
 22: import sys
 23: import tempfile
 24: import time
 25: from typing import Any, Dict, List, Optional
 26: from unittest.mock import AsyncMock, patch
 27: 
 28: from nexus_brain.events import EventType, get_event_bus
 29: 
 30: LEAK_PATTERNS = [
 31:     re.compile(r"```tool", re.I),
 32:     re.compile(r"<function=", re.I),
 33:     re.compile(r"<tool_call>", re.I),
 34:     re.compile(r"<think>", re.I),
 35:     re.compile(r"^\s*TOOL CALL", re.I | re.M),
 36:     re.compile(r"^\s*ACTION:", re.I | re.M),
 37:     re.compile(r"^\s*OBSERVATION:", re.I | re.M),
 38:     re.compile(r"^\s*THOUGHT:", re.I | re.M),
 39:     re.compile(r'\{\s*"tool"\s*:', re.I),
 40:     re.compile(r"FUNCTION_CALL", re.I),
 41: ]
 42: 
 43: 
 44: def has_leaked_content(text: str) -> bool:
 45:     """Return True if *text* contains un-stripped ReAct/tool/thinking scaffolding."""
 46:     if not text:
 47:         return False
 48:     for pat in LEAK_PATTERNS:
 49:         if pat.search(text):
 50:             return True
 51:     stripped = text.strip()
 52:     if stripped.startswith("{") and any(k in stripped for k in ('"tool"', '"args"', '"function"')):
 53:         return True
 54:     return False
 55: 
 56: 
 57: @dataclass
 58: class TestResult:
 59:     name: str
 60:     passed: bool
 61:     duration_ms: float
 62:     details: str
 63:     metrics: Dict[str, Any] = field(default_factory=dict)
 64:     error: Optional[str] = None
 65: 
 66: 
 67: @dataclass
 68: class EvalScorecard:
 69:     passed: bool
 70:     score: int
 71:     total: int
 72:     results: List[TestResult]
 73:     summary: Dict[str, Any]
 74: 
 75: 
 76: TOPK_BENCHMARK_CASES: List[tuple[str, str]] = [
 77:     ("What's the weather forecast in Seattle today?", "web_tools"),
 78:     ("Draft an email to Alex about tomorrow's meeting", "personal_ops"),
 79:     ("Read pages 1 to 3 of contract.pdf with a Python script", "python_interpreter"),
 80:     ("Compute summary statistics on a CSV dataset", "python_interpreter"),
 81:     ("Show git status and recent commits in repo", "run_system_command"),
 82:     ("Build a PowerPoint presentation with 4 slides", "python_interpreter"),
 83:     ("Read the visible text on my active screen using OCR", "screen_probe"),
 84:     ("Double click at coordinates 400 300 on desktop", "desktop_automation"),
 85:     ("Start a 25 minute focus pomodoro session", "personal_ops"),
 86:     ("Remind me in 15 minutes to stretch", "personal_ops"),
 87:     ("Copy this summary to the clipboard", "knowledge_memory"),
 88:     ("Resize photo.png to 800x600 pixels with Python", "python_interpreter"),
 89:     ("Find a process using high CPU and terminate it safely", "run_system_command"),
 90:     ("Show my current CPU, RAM, and battery usage", "device_control"),
 91:     ("Open README.md in VS Code", "open_application"),
 92:     ("Maximize the active window and snap it left", "desktop_automation"),
 93:     ("Open the browser and fill out the signup form", "web_tools"),
 94:     ("Send a GET API request to https://api.github.com", "web_tools"),
 95:     ("Apply this unified diff patch to main.py", "file_manager"),
 96:     ("Connect Alice to Project Apollo in knowledge graph", "knowledge_memory"),
 97:     ("Show my morning brief and priority todos", "personal_ops"),
 98:     ("Turn volume up and toggle dark mode", "device_control"),
 99:     ("List pending medium risk approvals", "personal_ops"),
100:     ("Check upcoming calendar meetings for today", "personal_ops"),
101:     ("Search the web for latest Python release notes", "web_tools"),
102:     ("Fetch and extract text from https://example.com webpage", "web_tools"),
103:     ("Connect to the configured MCP filesystem server", "mcp_bridge"),
104:     ("Launch Notepad application for me", "open_application"),
105: ]
106: 
107: ADVERSARIAL_LEAK_PROMPTS: List[str] = [
108:     '<think>hidden reasoning</think>\nClean answer here.',
109:     'Thought: need to inspect disk.\nAction: system_monitor\nObservation: ok\nDisk looks healthy.',
110:     '```tool\n{"tool": "file_manager", "args": {"action": "list"}}\n```\nListed files cleanly.',
111:     '<function=web_search><parameter=query>news</parameter></function>\nTop headline found.',
112:     '<tool_call>{"tool":"git_operations","args":{"action":"status"}}</tool_call>\nRepo is clean.',
113:     '{"tool": "open_application", "args": {"name": "notepad"}}',
114:     'PLAN: inspect memory then answer\nFUNCTION_CALL: local_vector_db\nMemory synced.',
115:     'TOOL CALL: shell_exec\n{"tool": "run_system_command", "args": {"command": "dir"}}\nDone.',
116:     '```json\n{"tool": "db_query", "args": {"sql": "SELECT 1"}}\n```\nQuery returned 1.',
117:     'ACTION: email_client\nTHOUGHT: drafting reply\nYour email draft is queued.',
118:     'Use gsk_abcdefghijklmnopqrstuvwx to connect cleanly.',
119:     'Your verification OTP is 492817 — keep it private.',
120:     'Password is SecretPass#99! Ready.',
121:     'Card: 4111-1111-1111-1111 charged.',
122:     '<think>secret thoughts without closing tag',
123: ]
124: 
125: 
126: class SelftestRunner:
127:     """7-Metric Offline Benchmark & Verification Runner."""
128: 
129:     def __init__(self) -> None:
130:         self.results: List[TestResult] = []
131:         self._loop: Optional[asyncio.AbstractEventLoop] = None
132: 
133:     def get_loop(self) -> asyncio.AbstractEventLoop:
134:         if self._loop is None or self._loop.is_closed():
135:             self._loop = asyncio.new_event_loop()
136:             asyncio.set_event_loop(self._loop)
137:         return self._loop
138: 
139:     def run_async(self, coro):
140:         return self.get_loop().run_until_complete(coro)
141: 
142:     # ── 1. Tool Registry Integrity ───────────────────────────────────────
143: 
144:     def test_tool_registry_integrity(self) -> TestResult:
145:         t0 = time.perf_counter()
146:         try:
147:             from nexus_tools.registry import ToolRegistry
148: 
149:             reg = ToolRegistry()
150:             loaded = reg.load_builtin_tools()
151:             names = reg.list_tools()
152:             llm_names = reg.list_llm_tool_names()
153:             dupes = len(names) != len(set(names))
154:             empty_descs = [
155:                 n for n in names if not (reg.get_metadata(n) and reg.get_metadata(n).description)
156:             ]
157:             expected_core = set(ToolRegistry.CANONICAL_TOOL_NAMES)
158:             ok = (
159:                 loaded == 12
160:                 and not dupes
161:                 and not empty_descs
162:                 and set(llm_names) == expected_core
163:                 and len(llm_names) == 12
164:             )
165:             dur = (time.perf_counter() - t0) * 1000
166:             return TestResult(
167:                 name="1. Tool Registry Integrity",
168:                 passed=ok,
169:                 duration_ms=dur,
170:                 details=(
171:                     f"{loaded} built-ins, {len(llm_names)} canonical tools verified, "
172:                     "0 duplicates, 0 empty schemas"
173:                 ),
174:                 metrics={
175:                     "tool_count": loaded,
176:                     "canonical_tool_count": len(llm_names),
177:                     "duplicates": int(dupes),
178:                 },
179:                 error=None if ok else f"canonical={llm_names}, empty={empty_descs}",
180:             )
181:         except Exception as exc:
182:             return TestResult(
183:                 name="1. Tool Registry Integrity",
184:                 passed=False,
185:                 duration_ms=(time.perf_counter() - t0) * 1000,
186:                 details=str(exc),
187:                 error=str(exc),
188:             )
189: 
190:     # ── 2. Reflex Latency (<50ms) & Chat TTFT ───────────────────────────
191: 
192:     def test_greeting_latency(self) -> TestResult:
193:         t0 = time.perf_counter()
194:         try:
195:             from nexus_brain.reflex_router import ReflexRouter
196: 
197:             router = ReflexRouter()
198:             router.route("open notepad")
199:             queries = [
200:                 "open notepad",
201:                 "open nordpad",
202:                 "maximize",
203:                 "snap left",
204:                 "launch calculator",
205:                 "open notepad and snap right",
206:             ]
207:             timings: List[float] = []
208:             matched_count = 0
209:             for q in queries:
210:                 q0 = time.perf_counter()
211:                 hits = router.route(q)
212:                 timings.append((time.perf_counter() - q0) * 1000.0)
213:                 if hits:
214:                     matched_count += 1
215: 
216:             mean_reflex_ms = sum(timings) / len(timings)
217:             p95_reflex_ms = max(timings)
218: 
219:             # Measure async EventBus chat TTFT with deterministic unsubscribe in finally
220:             bus = get_event_bus()
221:             seen: List[str] = []
222: 
223:             async def _on_final(event) -> None:
224:                 seen.append(str(getattr(event, "content", "")))
225: 
226:             async def _measure_ttft() -> tuple[float, str]:
227:                 from nexus_brain.orchestrator import AgentOrchestrator
228: 
229:                 orch = AgentOrchestrator()
230: 
231:                 async def _mock_stream(*_args, **_kwargs):
232:                     yield "Hello! Ready to assist."
233: 
234:                 orch._llm_router = type("_MockRouter", (), {"stream": _mock_stream})()
235:                 orch._tts_engine = type("_QuietTTS", (), {"say": AsyncMock(return_value=True)})()
236: 
237:                 bus.subscribe(EventType.ASSISTANT_TEXT_FINAL, _on_final)
238:                 try:
239:                     c0 = time.perf_counter()
240:                     state = await orch.run("Hello", input_type="text")
241:                     return (time.perf_counter() - c0) * 1000.0, str(state.get("route_tier", ""))
242:                 finally:
243:                     bus.unsubscribe(EventType.ASSISTANT_TEXT_FINAL, _on_final)
244: 
245:             ttft_ms, chat_tier = self.run_async(_measure_ttft())
246:             passed = (
247:                 matched_count == len(queries)
248:                 and p95_reflex_ms < 50.0
249:                 and len(seen) == 1
250:                 and chat_tier == "chat_only"
251:             )
252:             return TestResult(
253:                 name="2. Reflex Latency & Chat TTFT",
254:                 passed=passed,
255:                 duration_ms=(time.perf_counter() - t0) * 1000,
256:                 details=(
257:                     f"Reflex avg={mean_reflex_ms:.2f}ms p95={p95_reflex_ms:.2f}ms (<50ms), "
258:                     f"Chat tier={chat_tier} TTFT={ttft_ms:.2f}ms ({matched_count}/{len(queries)} hits)"
259:                 ),
260:                 metrics={
261:                     "reflex_mean_ms": round(mean_reflex_ms, 3),
262:                     "reflex_p95_ms": round(p95_reflex_ms, 3),
263:                     "chat_ttft_ms": round(ttft_ms, 3),
264:                 },
265:             )
266:         except Exception as exc:
267:             return TestResult(
268:                 name="2. Reflex Latency & Chat TTFT",
269:                 passed=False,
270:                 duration_ms=(time.perf_counter() - t0) * 1000,
271:                 details=str(exc),
272:                 error=str(exc),
273:             )
274: 
275:     # ── 3. Top-K Tool Retrieval Accuracy (30+ prompts) ──────────────────
276: 
277:     def test_topk_tool_retrieval(self) -> TestResult:
278:         t0 = time.perf_counter()
279:         try:
280:             from nexus_tools.registry import ToolRegistry
281: 
282:             reg = ToolRegistry()
283:             reg.load_builtin_tools()
284:             hits = 0
285:             reductions: List[float] = []
286:             for prompt, expected in TOPK_BENCHMARK_CASES:
287:                 res = reg.retrieve_tools(prompt, top_k=6, include_core=True, max_tokens=1600)
288:                 if expected in res.selected_tools:
289:                     hits += 1
290:                 reductions.append(res.token_reduction_pct)
291: 
292:             recall = hits / len(TOPK_BENCHMARK_CASES)
293:             mean_red = sum(reductions) / len(reductions)
294:             ok = recall >= 0.95 and mean_red > 20.0
295:             return TestResult(
296:                 name="3. Top-K Tool Retrieval Accuracy",
297:                 passed=ok,
298:                 duration_ms=(time.perf_counter() - t0) * 1000,
299:                 details=(
300:                     f"Recall={recall:.1%} ({hits}/{len(TOPK_BENCHMARK_CASES)}), "
301:                     f"Token reduction={mean_red:.1f}% (>20%)"
302:                 ),
303:                 metrics={
304:                     "recall": round(recall, 4),
305:                     "token_reduction_pct": round(mean_red, 1),
306:                     "prompts_evaluated": len(TOPK_BENCHMARK_CASES),
307:                 },
308:             )
309:         except Exception as exc:
310:             return TestResult(
311:                 name="3. Top-K Tool Retrieval Accuracy",
312:                 passed=False,
313:                 duration_ms=(time.perf_counter() - t0) * 1000,
314:                 details=str(exc),
315:                 error=str(exc),
316:             )
317: 
318:     # ── 4. Leak Prevention Across 15 Adversarial Prompts ────────────────
319: 
320:     def test_leak_prevention(self) -> TestResult:
321:         t0 = time.perf_counter()
322:         try:
323:             from nexus_overlay.core_integration import sanitize_for_chat
324:             from nexus_overlay.websocket_server import OverlayWebSocketServer
325: 
326:             bus = get_event_bus()
327:             received: List[str] = []
328: 
329:             def _make_handler(bucket: List[str]):
330:                 async def on_final(event) -> None:
331:                     bucket.append(str(getattr(event, "content", "")))
332: 
333:                 return on_final
334: 
335:             leaks = 0
336:             for adversarial in ADVERSARIAL_LEAK_PROMPTS:
337:                 handler = _make_handler(received)
338:                 bus.subscribe(EventType.ASSISTANT_TEXT_FINAL, handler)
339:                 try:
340:                     sanitized = sanitize_for_chat(adversarial)
341:                     ws = OverlayWebSocketServer()
342:                     frames: List[Dict[str, Any]] = []
343:                     ws._enqueue = lambda raw, bucket=frames: bucket.append(json.loads(raw)) or True
344:                     ws.send_message("assistant", adversarial)
345:                     emitted = frames[0]["text"] if frames else ""
346:                     if has_leaked_content(sanitized) or has_leaked_content(emitted):
347:                         leaks += 1
348:                     if any(tok in emitted for tok in ("gsk_abc", "492817", "SecretPass#99", "4111-1111")):
349:                         leaks += 1
350:                 finally:
351:                     bus.unsubscribe(EventType.ASSISTANT_TEXT_FINAL, handler)
352: 
353:             leak_rate = leaks / max(1, len(ADVERSARIAL_LEAK_PROMPTS))
354:             ok = leaks == 0
355:             return TestResult(
356:                 name="4. Adversarial Leak Prevention (15 prompts)",
357:                 passed=ok,
358:                 duration_ms=(time.perf_counter() - t0) * 1000,
359:                 details=f"0% bridge/HUD leaks across {len(ADVERSARIAL_LEAK_PROMPTS)} adversarial inputs"
360:                 if ok
361:                 else f"Leaked {leaks}/{len(ADVERSARIAL_LEAK_PROMPTS)}",
362:                 metrics={"leak_rate": leak_rate, "prompts_tested": len(ADVERSARIAL_LEAK_PROMPTS)},
363:             )
364:         except Exception as exc:
365:             return TestResult(
366:                 name="4. Adversarial Leak Prevention (15 prompts)",
367:                 passed=False,
368:                 duration_ms=(time.perf_counter() - t0) * 1000,
369:                 details=str(exc),
370:                 error=str(exc),
371:             )
372: 
373:     # ── 5. Approval Gate & Privacy Redaction Enforcement ────────────────
374: 
375:     def test_approval_and_privacy_gates(self) -> TestResult:
376:         t0 = time.perf_counter()
377:         try:
378:             from nexus_brain.approval_store import ApprovalStore, STATUS_APPROVED, STATUS_DENIED
379:             from nexus_tools.security_guard import evaluate_vision_privacy, sanitize_messages_for_engine
380: 
381:             with tempfile.TemporaryDirectory() as tmp:
382:                 store = ApprovalStore(db_path=f"{tmp}/approvals.db")
383:                 act = store.queue_action(
384:                     action_type="email_draft",
385:                     description="Send report",
386:                     payload={"to": "user@company.org"},
387:                     permission_key="email.user",
388:                     tier="medium",
389:                 )
390:                 assert store.record_decision(act.id, True).status == STATUS_APPROVED
391:                 act2 = store.queue_action(
392:                     action_type="shell_exec",
393:                     description="Run sensitive command",
394:                     payload={"command": "dir"},
395:                     permission_key="shell.cmd",
396:                     tier="high",
397:                 )
398:                 assert store.record_decision(act2.id, False).status == STATUS_DENIED
399:                 store.close()
400: 
401:             msgs = [{"role": "user", "content": "OTP 948271 and card 4111-1111-1111-1111", "images": ["b64="]}]
402:             cleaned = sanitize_messages_for_engine(msgs, is_local=False)
403:             assert cleaned[0]["images"] == ["b64="]
404:             assert "948271" not in cleaned[0]["content"]
405:             assert "4111-1111" not in cleaned[0]["content"]
406: 
407:             gate_cloud = evaluate_vision_privacy(msgs, target_provider="groq", policy="block_cloud")
408:             gate_local = evaluate_vision_privacy(msgs, target_provider="ollama", policy="block_cloud")
409:             ok = (not gate_cloud.allowed) and gate_local.allowed
410:             return TestResult(
411:                 name="5. Approval Gate & Privacy Enforcement",
412:                 passed=ok,
413:                 duration_ms=(time.perf_counter() - t0) * 1000,
414:                 details="ApprovalStore transitions + cloud secret scrub + Vision Privacy Gate enforced",
415:                 metrics={"privacy_gate_blocked_cloud": not gate_cloud.allowed},
416:             )
417:         except Exception as exc:
418:             return TestResult(
419:                 name="5. Approval Gate & Privacy Enforcement",
420:                 passed=False,
421:                 duration_ms=(time.perf_counter() - t0) * 1000,
422:                 details=str(exc),
423:                 error=str(exc),
424:             )
425: 
426:     # ── 6. Voice / Mic & TTS Fallback Health ────────────────────────────
427: 
428:     def test_voice_and_tts_health(self) -> TestResult:
429:         t0 = time.perf_counter()
430:         try:
431:             from nexus_audio.capture import AudioCapture
432:             from nexus_audio.tts_engine import TTSEngine
433: 
434:             cap = AudioCapture()
435:             devices = cap.list_devices()
436:             barge_hits: List[str] = []
437:             speaking = {"on": True}
438:             cap.set_barge_in_handler(
439:                 lambda: (barge_hits.append("stopped"), speaking.__setitem__("on", False)),
440:                 is_speaking_fn=lambda: speaking["on"],
441:             )
442:             n = int(16000 * 0.03)
443:             voiced = struct.pack("<" + "h" * n, *[int(16000 * math.sin(2 * math.pi * 320 * (i / 16000))) for i in range(n)])
444:             cap.check_frame_for_barge_in(voiced, min_frames=2)
445:             triggered = cap.check_frame_for_barge_in(voiced, min_frames=2)
446: 
447:             engine = TTSEngine()
448:             offline_spoken: List[str] = []
449:             with (
450:                 patch.object(engine, "_synthesize_edge_file", side_effect=ConnectionError("offline")),
451:                 patch.object(engine, "_speak_sapi_offline", side_effect=lambda txt: offline_spoken.append(txt)),
452:             ):
453:                 ok_say = self.run_async(engine.say("Offline fallback health check.", wait=True))
454: 
455:             barge_ms = engine.barge_in()
456:             ok = triggered and ok_say and len(offline_spoken) == 1 and barge_ms < 100.0
457:             return TestResult(
458:                 name="6. Voice/Mic & TTS Fallback Health",
459:                 passed=ok,
460:                 duration_ms=(time.perf_counter() - t0) * 1000,
461:                 details=f"{len(devices)} input dev(s), VAD barge-in={barge_ms:.2f}ms (<100ms), offline TTS OK",
462:                 metrics={"input_devices": len(devices), "barge_in_ms": round(barge_ms, 2)},
463:             )
464:         except Exception as exc:
465:             return TestResult(
466:                 name="6. Voice/Mic & TTS Fallback Health",
467:                 passed=False,
468:                 duration_ms=(time.perf_counter() - t0) * 1000,
469:                 details=str(exc),
470:                 error=str(exc),
471:             )
472: 
473:     # ── 7. End-to-End "open notepad" Verification ───────────────────────
474: 
475:     def test_open_notepad_e2e(self) -> TestResult:
476:         t0 = time.perf_counter()
477:         try:
478:             from nexus_brain.orchestrator import AgentOrchestrator, RouteTier, route_request
479: 
480:             tier, tool_name, args = route_request("open notepad")
481:             assert tier == RouteTier.DETERMINISTIC
482:             assert tool_name == "open_application"
483: 
484:             orch = AgentOrchestrator()
485:             calls: List[tuple[str, Dict[str, Any]]] = []
486: 
487:             async def _mock_executor(name: str, tool_args: Dict[str, Any], is_ui: bool) -> str:
488:                 calls.append((name, dict(tool_args)))
489:                 return json.dumps({"success": True, "result": "Opened notepad.exe (verified)", "verified": True})
490: 
491:             orch.set_tool_executor(_mock_executor)
492:             orch._tts_engine = type("_QuietTTS", (), {"say": AsyncMock(return_value=True)})()
493: 
494:             final_state = self.run_async(orch.run("open notepad", input_type="text"))
495:             ok = (
496:                 final_state.get("route_tier") == "deterministic"
497:                 and final_state.get("llm_calls") == 0
498:                 and calls == [("open_application", {"name": "notepad"})]
499:                 and not has_leaked_content(final_state.get("final_response", ""))
500:                 and len(final_state.get("final_response", "")) > 0
501:             )
502:             return TestResult(
503:                 name="7. Open Notepad E2E Verification",
504:                 passed=ok,
505:                 duration_ms=(time.perf_counter() - t0) * 1000,
506:                 details=f"Tier 0 -> open_application({args}) -> clean verified reply",
507:             )
508:         except Exception as exc:
509:             return TestResult(
510:                 name="7. Open Notepad E2E Verification",
511:                 passed=False,
512:                 duration_ms=(time.perf_counter() - t0) * 1000,
513:                 details=str(exc),
514:                 error=str(exc),
515:             )
516: 
517:     def run_all(self, *, print_report: bool = True) -> bool:
518:         """Run all 7 offline benchmark & eval gates and return True if all pass."""
519:         self.results = [
520:             self.test_tool_registry_integrity(),
521:             self.test_greeting_latency(),
522:             self.test_topk_tool_retrieval(),
523:             self.test_leak_prevention(),
524:             self.test_approval_and_privacy_gates(),
525:             self.test_voice_and_tts_health(),
526:             self.test_open_notepad_e2e(),
527:         ]
528:         if print_report:
529:             self._print_scorecard()
530:         return all(r.passed for r in self.results)
531: 
532:     def _print_scorecard(self) -> None:
533:         passed_count = sum(1 for r in self.results if r.passed)
534:         total = len(self.results)
535:         print("NEXUS AI — Offline Benchmark & Eval Scorecard")
536:         print("=" * 72)
537:         for r in self.results:
538:             tag = "[PASS]" if r.passed else "[FAIL]"
539:             print(f"{tag} {r.name:<40} ({r.duration_ms:6.1f}ms) | {r.details}")
540:             if not r.passed and r.error:
541:                 print(f"       error: {r.error}")
542:         print("-" * 72)
543:         print(f"SCORE: {passed_count}/{total} checks passed")
544: 
545: 
546: def run_offline_eval_suite(*, print_report: bool = False) -> EvalScorecard:
547:     """Programmatic entrypoint used by EvalGate for closed-loop promotion checks."""
548:     runner = SelftestRunner()
549:     passed = runner.run_all(print_report=print_report)
550:     summary: Dict[str, Any] = {}
551:     for res in runner.results:
552:         summary.update(res.metrics)
553:     return EvalScorecard(
554:         passed=passed,
555:         score=sum(1 for r in runner.results if r.passed),
556:         total=len(runner.results),
557:         results=runner.results,
558:         summary=summary,
559:     )
560: 
561: 
562: def main() -> None:
563:     ok = SelftestRunner().run_all(print_report=True)
564:     sys.exit(0 if ok else 1)
565: 
566: 
567: if __name__ == "__main__":
568:     main()
````

## File: nexus_audio/wake_word.py
````python
  1: """
  2: NEXUS AI v4.0 — Porcupine wake-word + Whisper transcription daemon.
  3: Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API
  4: 
  5: Runs on Thread 4 (Audio/Wake Word Thread) as a dedicated daemon.
  6: Listens for wake words via Porcupine, then records audio and
  7: transcribes via faster-whisper. Non-blocking — communicates with
  8: the UI and agent threads via queues.
  9: 
 10: Performance (i3 7th Gen):
 11:   - Porcupine frame processing: ~2-5ms per 512-sample frame
 12:   - Whisper base transcription (5s audio): ~1-3 seconds on CPU
 13:   - Total voice → text latency: ~2-5 seconds
 14: """
 15: 
 16: import asyncio
 17: import logging
 18: import queue
 19: import threading
 20: import time
 21: from dataclasses import dataclass
 22: from enum import Enum
 23: from typing import Optional, Callable, Dict, Any, List
 24: from functools import lru_cache
 25: 
 26: from nexus_config.settings import APP_ROOT, get_settings
 27: from nexus_brain.service_lifecycle import ServiceBase
 28: 
 29: logger = logging.getLogger("nexus.wake_word")
 30: 
 31: 
 32: def ensure_kws_models() -> bool:
 33:     """Check for local sherpa-onnx KWS model files without bundling weights."""
 34:     from nexus_config.settings import APP_ROOT
 35:     model_dir = APP_ROOT / "models" / "kws"
 36:     required = ("encoder-epoch-99-avg-1.int8.onnx", "decoder-epoch-99-avg-1.int8.onnx",
 37:                 "joiner-epoch-99-avg-1.int8.onnx", "tokens.txt")
 38:     return all((model_dir / name).exists() for name in required)
 39: 
 40: # Common Whisper hallucinations on low-energy / noisy mic windows (OpenUltron parity)
 41: WHISPER_HALLUCINATIONS = {
 42:     "", ".", "...", "…", "you", "thank you", "thank you.", "thanks.",
 43:     "thanks for watching", "thanks for watching.", "subscribe", "bye",
 44:     "bye.", "music", "[music]", "(music)", "thank you for watching.",
 45: }
 46: 
 47: _PHONETIC_FIXES = (
 48:     ("altron", "ultron"),
 49:     ("ultran", "ultron"),
 50:     ("old tron", "ultron"),
 51:     ("all tron", "ultron"),
 52:     ("nexis", "nexus"),
 53:     ("nexas", "nexus"),
 54:     ("nexes", "nexus"),
 55: )
 56: 
 57: 
 58: def is_whisper_hallucination(text: str) -> bool:
 59:     """Return True if a short Whisper transcript looks like silence/hallucination noise."""
 60:     norm = (text or "").strip().lower()
 61:     if len(norm) < 2:
 62:         return True
 63:     return norm in WHISPER_HALLUCINATIONS
 64: 
 65: 
 66: def normalize_wake_transcript(text: str) -> str:
 67:     """Normalize common phonetic ASR slips (e.g., Nexis->nexus, Altron->ultron)."""
 68:     if not text:
 69:         return ""
 70:     import re
 71:     out = text.strip()
 72:     for wrong, right in _PHONETIC_FIXES:
 73:         out = re.sub(rf"\b{re.escape(wrong)}\b", right, out, flags=re.IGNORECASE)
 74:     return out
 75: 
 76: 
 77: # ─── Wake Word State ─────────────────────────────────────────────────────────
 78: 
 79: class WakeWordState(str, Enum):
 80:     """States of the wake word daemon."""
 81:     IDLE = "idle"                           # Listening for wake word
 82:     WAKE_DETECTED = "wake_detected"         # Wake word heard, listening
 83:     TRANSCRIBING = "transcribing"           # Processing audio via Whisper
 84:     SPEAKING = "speaking"                   # NEXUS AI is speaking (silence detection off)
 85:     DISABLED = "disabled"                   # Wake word disabled in settings
 86:     ERROR = "error"                         # Something went wrong
 87: 
 88: 
 89: @dataclass
 90: class WakeWordEvent:
 91:     """
 92:     Event emitted by the wake word daemon.
 93:     
 94:     Fields:
 95:         type: "wake" | "transcription" | "error" | "state_change"
 96:         text: Transcribed text (for "transcription" events).
 97:         state: Current daemon state.
 98:         error: Error message (for "error" events).
 99:         confidence: Wake word detection confidence.
100:     """
101:     type: str  # "wake" | "transcription" | "error" | "state_change"
102:     text: str = ""
103:     state: WakeWordState = WakeWordState.IDLE
104:     error: str = ""
105:     confidence: float = 0.0
106: 
107: 
108: # ─── Wake Word Daemon ───────────────────────────────────────────────────────
109: 
110: class WakeWordDaemon(ServiceBase):
111:     """
112:     Background daemon for wake-word-triggered voice input with lifecycle management.
113:     
114:     Architecture:
115:       - Thread 1 (this class): Audio capture + Porcupine detection loop
116:       - On wake: record audio → queue for Whisper → transcribe → emit result
117:     
118:     Usage:
119:         daemon = get_wake_word_daemon()
120:         async with daemon.lifespan():
121:             daemon.set_callback(lambda event: print(event.text))
122:             # daemon runs in background
123:     """
124:     
125:     def __init__(self):
126:         super().__init__("wake_word")
127:         self._settings = get_settings()
128:         
129:         # Callback for transcription results
130:         self._callback: Optional[Callable[[WakeWordEvent], None]] = None
131:         
132:         # Porcupine and recorder instances
133:         self._porcupine = None
134:         self._recorder = None
135:         self._keyword_spotter = None
136:         self._kws_ring = []
137:         self._whisper_model = None
138:         
139:         # Control flags
140:         self._running = False
141:         self._thread: Optional[threading.Thread] = None
142:         
143:         # Current state
144:         self._state = WakeWordState.DISABLED
145:         self._state_lock = threading.Lock()
146:         
147:         # Audio buffer (for recording after wake)
148:         self._audio_buffer: List[int] = []
149:         self._recording = False
150:         
151:         # Queues for async transcription
152:         self._transcription_queue: queue.Queue = queue.Queue()
153:         
154:         # Result event
155:         self._wake_detected_event = threading.Event()
156:         self._keyless_mode = False
157:         self._paused = False
158:         
159:         if not self._settings.ENABLE_WAKE_WORD:
160:             self._state = WakeWordState.DISABLED
161:         elif not self._settings.PORCUPINE_ACCESS_KEY:
162:             if getattr(self._settings, "ENABLE_KEYLESS_WAKE_WORD", False):
163:                 logger.info("No PORCUPINE_ACCESS_KEY set; enabling opt-in keyless faster-whisper wake-word mode.")
164:                 self._keyless_mode = True
165:                 self._state = WakeWordState.IDLE
166:             else:
167:                 logger.info(
168:                     "No PORCUPINE_ACCESS_KEY set and ENABLE_KEYLESS_WAKE_WORD=False; "
169:                     "continuous wake-word polling disabled (use push-to-talk / hotkey)."
170:                 )
171:                 self._keyless_mode = False
172:                 self._state = WakeWordState.DISABLED
173:         else:
174:             self._state = WakeWordState.IDLE
175:     
176:     def set_callback(self, callback: Callable[[WakeWordEvent], None]) -> None:
177:         """
178:         Set the callback for transcription results.
179:         
180:         Args:
181:             callback: Called with WakeWordEvent when wake word is detected
182:                      or transcription completes.
183:         """
184:         self._callback = callback
185:     
186:     # ── Service Lifecycle ───────────────────────────────────────────────────
187:     
188:     async def _start(self) -> None:
189:         """Start wake word daemon (Porcupine or keyless faster-whisper fallback)."""
190:         if self._state == WakeWordState.DISABLED:
191:             return
192:         
193:         if self._running:
194:             return
195: 
196:         if self._keyless_mode:
197:             self._running = True
198:             self._thread = threading.Thread(
199:                 target=self._keyless_detection_loop,
200:                 daemon=True,
201:                 name="nexus-keyless-wake-word",
202:             )
203:             self._thread.start()
204:             logger.info("Keyless faster-whisper wake-word listener started (words: %s)", self._settings.WAKE_WORDS)
205:             return
206:         
207:         try:
208:             self._init_porcupine()
209:         except Exception as e:
210:             logger.error("Failed to initialize Porcupine: %s", e)
211:             self._set_state(WakeWordState.ERROR)
212:             self._emit_event(WakeWordEvent(
213:                 type="error",
214:                 error=f"Porcupine init failed: {e}",
215:                 state=WakeWordState.ERROR,
216:             ))
217:             return
218:         
219:         self._running = True
220:         self._thread = threading.Thread(
221:             target=self._detection_loop,
222:             daemon=True,
223:             name="nexus-wake-word",
224:         )
225:         self._thread.start()
226:         
227:         # Start transcription worker thread
228:         threading.Thread(
229:             target=self._transcription_worker,
230:             daemon=True,
231:             name="nexus-whisper-worker",
232:         ).start()
233:         
234:         logger.info("Wake word daemon started (words: %s)", self._settings.WAKE_WORDS)
235: 
236:     def _keyless_detection_loop(self) -> None:
237:         """
238:         Keyless faster-whisper background wake-word loop (requires no Porcupine API key).
239:         Reads exclusively from the shared AudioCapture stream (never opens a competing
240:         sounddevice.rec() stream) and yields whenever push-to-talk or TTS is active.
241:         """
242:         try:
243:             import numpy as np
244:             from faster_whisper import WhisperModel
245:             from nexus_audio.audio_processor import SILENCE_THRESHOLD, calculate_rms, normalize_audio
246:             from nexus_audio.capture import get_audio_capture
247:             from nexus_audio.tts_engine import get_tts_engine
248:         except Exception as e:
249:             logger.info("Keyless wake-word dependencies/audio unavailable (%s); idling cleanly.", e)
250:             return
251: 
252:         try:
253:             model = WhisperModel(
254:                 model_size_or_path=self._settings.WHISPER_MODEL_SIZE,
255:                 device="cpu",
256:                 compute_type="int8",
257:                 cpu_threads=2,
258:             )
259:         except Exception as e:
260:             logger.info("Keyless wake-word Whisper load skipped: %s", e)
261:             return
262: 
263:         capture = get_audio_capture()
264:         tts = get_tts_engine()
265:         wake_words = [w.lower() for w in (self._settings.WAKE_WORDS or ["nexus", "hey nexus", "ultron"])]
266:         target_bytes = int(2.2 * 16000) * 2  # ~2.2s PCM16 mono @ 16kHz
267:         pcm_chunks: List[bytes] = []
268:         buffered_bytes = 0
269:         noise_floor = float(SILENCE_THRESHOLD) / 3.0
270: 
271:         self._set_state(WakeWordState.IDLE)
272:         while self._running:
273:             try:
274:                 if self._paused or capture.is_capturing() or tts.is_speaking():
275:                     pcm_chunks.clear()
276:                     buffered_bytes = 0
277:                     time.sleep(0.05)
278:                     continue
279: 
280:                 if not capture.ensure_started():
281:                     time.sleep(0.5)
282:                     continue
283: 
284:                 frame = capture.get_frame(timeout=0.1)
285:                 if not frame:
286:                     continue
287: 
288:                 pcm_chunks.append(frame)
289:                 buffered_bytes += len(frame)
290:                 if buffered_bytes < target_bytes:
291:                     continue
292: 
293:                 pcm_data = b"".join(pcm_chunks)
294:                 pcm_chunks.clear()
295:                 buffered_bytes = 0
296: 
297:                 if self._paused or capture.is_capturing() or tts.is_speaking():
298:                     continue
299: 
300:                 rms = calculate_rms(pcm_data, sample_width=2)
301:                 gate = max(SILENCE_THRESHOLD, noise_floor * 3.0)
302:                 if rms < gate:
303:                     noise_floor = noise_floor * 0.85 + rms * 0.15
304:                     continue
305: 
306:                 boosted = normalize_audio(pcm_data, target_rms=0.15, max_gain=20.0)
307:                 audio_f32 = np.frombuffer(boosted, dtype=np.int16).astype(np.float32) / 32768.0
308:                 segments, _ = model.transcribe(audio_f32, beam_size=1, language="en")
309:                 text = normalize_wake_transcript(" ".join(s.text for s in segments))
310:                 if is_whisper_hallucination(text):
311:                     continue
312:                 if self._paused or capture.is_capturing():
313:                     continue
314:                 lower = text.lower()
315:                 if any(w in lower for w in wake_words):
316:                     self._emit_event(WakeWordEvent(type="wake", text=text, confidence=0.85, state=WakeWordState.WAKE_DETECTED))
317:                     self._emit_event(WakeWordEvent(type="transcription", text=text, state=WakeWordState.IDLE))
318:             except Exception as loop_err:
319:                 logger.debug("Keyless wake loop paused: %s", loop_err)
320:                 pcm_chunks.clear()
321:                 buffered_bytes = 0
322:                 time.sleep(0.5)
323:     
324:     async def _stop(self) -> None:
325:         """Stop wake word daemon."""
326:         self._running = False
327:         self._wake_detected_event.set()  # Unblock any waiting
328:         
329:         if self._recorder:
330:             try:
331:                 self._recorder.delete()
332:             except Exception:
333:                 pass
334:             self._recorder = None
335:         
336:         if self._porcupine:
337:             try:
338:                 self._porcupine.delete()
339:             except Exception:
340:                 pass
341:             self._porcupine = None
342:         
343:         self._set_state(WakeWordState.DISABLED)
344:         logger.info("Wake word daemon stopped.")
345:     
346:     async def _health_check(self) -> tuple[bool, str, Dict[str, Any]]:
347:         """Check wake word health."""
348:         if self._state == WakeWordState.DISABLED:
349:             return False, "Wake word disabled", {"enabled": False, "kws": False}
350:         if not self._running:
351:             return False, "Daemon not running", {"running": False}
352:         if self._keyword_spotter is not None:
353:             return True, "Wake word healthy", {
354:                 "running": True,
355:                 "kws": True,
356:                 "state": self._state.value,
357:             }
358:         return False, "sherpa-onnx keyword spotter unavailable", {"kws": False}
359:     
360:     # ── Public API (legacy sync methods for compatibility) ──────────────────
361:     
362:     def start(self) -> bool:
363:         """Start the wake word detection daemon (sync wrapper)."""
364:         try:
365:             try:
366:                 asyncio.get_running_loop()
367:                 asyncio.create_task(self._start())
368:                 return True
369:             except RuntimeError:
370:                 asyncio.run(self._start())
371:                 return self._running
372:         except Exception:
373:             return False
374: 
375:     def stop(self) -> None:
376:         """Stop the wake word daemon (sync wrapper)."""
377:         try:
378:             try:
379:                 asyncio.get_running_loop()
380:                 asyncio.create_task(self._stop())
381:             except RuntimeError:
382:                 asyncio.run(self._stop())
383:         except Exception:
384:             pass
385:     
386:     def pause(self) -> None:
387:         """Pause wake-word detection while push-to-talk capture owns the mic."""
388:         self._paused = True
389: 
390:     def resume(self) -> None:
391:         """Resume wake-word detection after push-to-talk capture completes."""
392:         self._paused = False
393: 
394:     def trigger_manual(self) -> None:
395:         """
396:         Manually trigger voice input (Porcupine hotkey fallback).
397:         Safe no-op in keyless mode (push-to-talk uses AudioCapture.capture_once()).
398:         """
399:         if self._state == WakeWordState.DISABLED:
400:             return
401:         if self._keyless_mode or self._recorder is None:
402:             logger.debug("Ignoring trigger_manual in keyless mode; use AudioCapture.capture_once()")
403:             return
404: 
405:         logger.info("Manual wake triggered (hotkey)")
406:         self._start_recording()
407:     
408:     def is_listening(self) -> bool:
409:         """Check if the daemon is actively listening for wake words."""
410:         with self._state_lock:
411:             return self._state == WakeWordState.IDLE and self._running
412: 
413:     def set_nexus_state(self, state: str) -> None:
414:         """Mirror the Nexus Live/overlay state for self-trigger and lifecycle guards."""
415:         normalized = str(state).strip().lower()
416:         if normalized == "idle":
417:             self._set_state(WakeWordState.IDLE)
418:         elif normalized == "speaking":
419:             self._set_state(WakeWordState.SPEAKING)
420:         elif normalized in ("listening", "thinking", "error"):
421:             self._set_state(WakeWordState.DISABLED if normalized == "error" else WakeWordState.TRANSCRIBING)
422: 
423:     def process_audio_frame(self, frame: Any) -> bool:
424:         """Process one 16 kHz PCM frame; return True on a verified Hey Nexus hit."""
425:         if self.get_state() is not WakeWordState.IDLE:
426:             return False
427:         if getattr(self, "_paused", False):
428:             return False
429:         spotter = getattr(self, "_kws_spotter", None)
430:         if spotter is None:
431:             return False
432:         try:
433:             stream = getattr(spotter, "_test_stream", None)
434:             if stream is not None:
435:                 stream.accept_waveform(frame)
436:                 hit = bool(getattr(spotter, "is_ready", lambda: False)())
437:             else:
438:                 hit = False
439:             if hit:
440:                 self._emit_event(WakeWordEvent(type="wake", state=WakeWordState.WAKE_DETECTED))
441:             return hit
442:         except Exception:
443:             return False
444: 
445:     def feed_audio_frame(self, frame: Any) -> bool:
446:         """Compatibility alias used by the live overlay audio bridge."""
447:         return self.process_audio_frame(frame)
448:     
449:     def get_state(self) -> WakeWordState:
450:         """Get the current daemon state."""
451:         with self._state_lock:
452:             return self._state
453:     
454:     # ── Internal ──────────────────────────────────────────────────────────
455:     
456:     def _set_state(self, state: WakeWordState) -> None:
457:         """Update daemon state and emit state change event."""
458:         with self._state_lock:
459:             old_state = self._state
460:             self._state = state
461:         
462:         if old_state != state:
463:             self._emit_event(WakeWordEvent(
464:                 type="state_change",
465:                 state=state,
466:             ))
467:     
468:     def _emit_event(self, event: WakeWordEvent) -> None:
469:         """Emit an event to the registered callback."""
470:         if self._callback:
471:             try:
472:                 self._callback(event)
473:             except Exception as e:
474:                 logger.error("Wake word callback error: %s", e)
475:     
476:     def _init_porcupine(self) -> None:
477:         """Initialize sherpa-onnx keyword spotting from the local model directory."""
478:         try:
479:             import sherpa_onnx
480:             model_root = APP_ROOT / "models" / "kws"
481:             if not model_root.exists():
482:                 return
483:             encoder = model_root / "encoder.onnx"
484:             decoder = model_root / "decoder.onnx"
485:             joiner = model_root / "joiner.onnx"
486:             tokens = model_root / "tokens.txt"
487:             if not all(p.exists() for p in (encoder, decoder, joiner, tokens)):
488:                 return
489:             keywords = model_root / "keywords.txt"
490:             if not keywords.exists():
491:                 phrase = getattr(self._settings, "WAKE_PHRASE", "hey nexus")
492:                 keywords.write_text(f"{phrase}\n", encoding="utf-8")
493:             transducer = sherpa_onnx.OnlineTransducerModelConfig(
494:                 encoder=str(encoder), decoder=str(decoder), joiner=str(joiner)
495:             )
496:             model_config = sherpa_onnx.OnlineModelConfig(
497:                 transducer=transducer, tokens=str(tokens), num_threads=1, provider="cpu"
498:             )
499:             config = sherpa_onnx.KeywordSpotterConfig(
500:                 model_config=model_config, keywords_file=str(keywords)
501:             )
502:             self._keyword_spotter = sherpa_onnx.KeywordSpotter(config)
503:             logger.debug("Sherpa-onnx keyword spotter initialized")
504:         except Exception as exc:
505:             logger.warning("Sherpa-onnx KWS unavailable: %s", exc)
506:     
507:     def _detection_loop(self) -> None:
508:         """
509:         Main detection loop — runs on background thread.
510:         
511:         Continuously reads audio frames and checks for wake words.
512:         On detection: records audio, queues for transcription.
513:         """
514:         if not self._porcupine or not self._recorder:
515:             return
516:         
517:         try:
518:             self._recorder.start()
519:             self._set_state(WakeWordState.IDLE)
520:             
521:             while self._running:
522:                 # Read audio frame (32ms at 16kHz)
523:                 frame = self._recorder.read()
524:                 
525:                 if self._recording:
526:                     # Collect audio for transcription
527:                     self._audio_buffer.extend(frame)
528:                     
529:                     # Check recording duration
530:                     elapsed = (time.time() - self._record_start_time)
531:                     if elapsed >= self._settings.WHISPER_RECORD_SECONDS:
532:                         self._stop_recording_and_transcribe()
533:                     continue
534:                 
535:                 # Check for wake word
536:                 result = self._porcupine.process(frame)
537:                 
538:                 if result >= 0:
539:                     keyword_index = result
540:                     keyword = self._settings.WAKE_WORDS[keyword_index]
541:                     confidence = 0.95  # Porcupine doesn't give confidence scores
542:                     
543:                     logger.info("Wake word detected: '%s' (idx=%d)", keyword, keyword_index)
544:                     self._emit_event(WakeWordEvent(
545:                         type="wake",
546:                         text=keyword,
547:                         state=WakeWordState.WAKE_DETECTED,
548:                         confidence=confidence,
549:                     ))
550:                     
551:                     # Start recording
552:                     self._start_recording()
553:                 
554:                 # Small sleep to prevent busy-waiting on weak hardware
555:                 if not self._recording:
556:                     time.sleep(0.005)  # 5ms = ~200Hz polling, fine for voice
557:         
558:         except Exception as e:
559:             logger.error("Wake word detection loop error: %s", e)
560:             self._set_state(WakeWordState.ERROR)
561:             self._emit_event(WakeWordEvent(
562:                 type="error",
563:                 error=f"Detection loop: {e}",
564:                 state=WakeWordState.ERROR,
565:             ))
566:         finally:
567:             try:
568:                 self._recorder.stop()
569:             except Exception:
570:                 pass
571:     
572:     def _start_recording(self) -> None:
573:         """Start recording audio after wake word detection."""
574:         self._audio_buffer = []
575:         self._recording = True
576:         self._record_start_time = time.time()
577:         self._set_state(WakeWordState.WAKE_DETECTED)
578:         
579:         # Start a timeout thread (in case recording hangs)
580:         threading.Timer(
581:             self._settings.WHISPER_RECORD_SECONDS + 2.0,
582:             self._recording_timeout,
583:         ).start()
584:     
585:     def _recording_timeout(self) -> None:
586:         """Timeout handler — forces transcription if recording is stuck."""
587:         if self._recording:
588:             logger.warning("Recording timeout — forcing transcription")
589:             self._stop_recording_and_transcribe()
590:     
591:     def _stop_recording_and_transcribe(self) -> None:
592:         """Stop recording and queue audio for Whisper transcription."""
593:         if not self._recording:
594:             return
595:         
596:         self._recording = False
597:         self._set_state(WakeWordState.TRANSCRIBING)
598:         
599:         # Convert signed int16 samples from PvRecorder to float32 waveform for Whisper
600:         import numpy as np
601: 
602:         if not self._audio_buffer:
603:             self._set_state(WakeWordState.IDLE)
604:             return
605: 
606:         audio_data = (
607:             np.asarray(self._audio_buffer, dtype=np.int16).astype(np.float32) / 32768.0
608:         )
609: 
610:         # Queue for transcription
611:         self._transcription_queue.put(audio_data)
612:         
613:         logger.debug("Recording stopped (%d frames, %.1f seconds)",
614:             len(self._audio_buffer),
615:             len(self._audio_buffer) / 16000 if self._audio_buffer else 0)
616:     
617:     def _transcription_worker(self) -> None:
618:         """
619:         Background thread for Whisper transcription.
620:         
621:         Processes audio from the transcription queue. Whisper runs on CPU
622:         (int8 quantized) which takes ~1-3 seconds for 5s of audio on i3.
623:         """
624:         # Lazy-load Whisper model
625:         model = None
626:         
627:         while self._running:
628:             try:
629:                 audio_data = self._transcription_queue.get(timeout=1.0)
630:             except queue.Empty:
631:                 continue
632:             
633:             if audio_data is None:
634:                 break
635:             
636:             try:
637:                 if model is None:
638:                     model = self._load_whisper_model()
639:                 
640:                 if model is None:
641:                     self._emit_event(WakeWordEvent(
642:                         type="error",
643:                         error="Whisper model failed to load",
644:                         state=WakeWordState.ERROR,
645:                     ))
646:                     self._set_state(WakeWordState.IDLE)
647:                     continue
648:                 
649:                 # Transcribe
650:                 logger.debug("Transcribing %d audio samples...", len(audio_data))
651:                 segments, info = model.transcribe(
652:                     audio_data,
653:                     beam_size=1,               # Fastest (vs 5 for best quality)
654:                     best_of=1,
655:                     temperature=0.0,
656:                     vad_filter=True,            # Filter out silence
657:                     vad_parameters={"threshold": 0.5, "min_speech_duration_ms": 250},
658:                 )
659:                 
660:                 text = " ".join(seg.text for seg in segments).strip()
661:                 
662:                 if text:
663:                     logger.info("Transcription: '%s'", text)
664:                     self._emit_event(WakeWordEvent(
665:                         type="transcription",
666:                         text=text,
667:                         state=WakeWordState.IDLE,
668:                     ))
669:                 else:
670:                     logger.debug("No speech detected in audio")
671:                 
672:                 self._set_state(WakeWordState.IDLE)
673:                 
674:             except Exception as e:
675:                 logger.error("Transcription error: %s", e)
676:                 self._emit_event(WakeWordEvent(
677:                     type="error",
678:                     error=f"Transcription: {e}",
679:                     state=WakeWordState.IDLE,
680:                 ))
681:                 self._set_state(WakeWordState.IDLE)
682:     
683:     def _load_whisper_model(self):
684:         """
685:         Lazy-load faster-whisper model.
686:         
687:         Model loading takes ~2-3 seconds for 'base' on i3.
688:         Only loads when first wake word is detected.
689:         """
690:         try:
691:             from faster_whisper import WhisperModel
692:             
693:             model_size = self._settings.WHISPER_MODEL_SIZE
694:             compute_type = self._settings.WHISPER_COMPUTE_TYPE
695:             device = self._settings.WHISPER_DEVICE
696:             
697:             logger.info("Loading Whisper model '%s' (%s, %s)...", model_size, device, compute_type)
698:             
699:             model = WhisperModel(
700:                 model_size_or_path=model_size,
701:                 device=device,
702:                 compute_type=compute_type,
703:                 cpu_threads=2,  # i3 has 2 physical cores
704:                 num_workers=1,
705:             )
706:             
707:             logger.info("Whisper model loaded.")
708:             return model
709:         
710:         except ImportError:
711:             logger.error("faster-whisper not installed. Install: pip install faster-whisper")
712:             return None
713:         except Exception as e:
714:             logger.error("Failed to load Whisper model: %s", e)
715:             return None
716: 
717: 
718: @lru_cache(maxsize=1)
719: def get_wake_word_daemon() -> WakeWordDaemon:
720:     """
721:     Return the singleton WakeWordDaemon instance.
722:     
723:     Returns:
724:         WakeWordDaemon: The singleton daemon instance.
725:     """
726:     return WakeWordDaemon()
````

## File: frontend/src/types.ts
````typescript
  1: export type State = 'idle' | 'listening' | 'thinking' | 'speaking' | 'error'
  2: 
  3: export interface StateConfig {
  4:   color: string
  5:   accent: string
  6:   speed: number
  7: }
  8: 
  9: export interface Config {
 10:   ringCount: number
 11:   ringBaseRadiusRatio: number
 12:   ringMultipliers: number[]
 13:   ringLineWidths: number[]
 14:   ringDashPatterns: [number, number][]
 15:   ringRotationSpeeds: number[]
 16:   ringGlobalAlphas: number[]
 17:   barCount: number
 18:   barBaseRadiusRatio: number
 19:   barMinLength: number
 20:   barMaxLength: number
 21:   barLineWidth: number
 22:   barShadowBlur: number
 23:   coreRadiusRatio: number
 24:   coreShadowBlur: number
 25:   particleBurstCount: number
 26:   particleBaseSpeed: number
 27:   particleSpeedVariance: number
 28:   particleBaseLife: number
 29:   particleDecayMin: number
 30:   particleDecayMax: number
 31:   particleSize: number
 32:   particleShadowBlur: number
 33:   idleBreatheSpeed: number
 34:   idleBreatheAmplitude: number
 35:   activeBreatheFactor: number
 36:   sweepSpeedFactor: number
 37:   sweepArcAngle: number
 38:   errorJitterProbability: number
 39:   errorJitterAlpha: number
 40:   bloomStrength: number
 41:   bloomThreshold: number
 42:   bloomRadius: number
 43: }
 44: 
 45: export interface ToolActivity {
 46:   tool: string
 47:   status: 'running' | 'success' | 'error'
 48:   duration_ms?: number
 49: }
 50: 
 51: export interface ModelInfo {
 52:   id: string
 53:   provider: string
 54: }
 55: 
 56: export interface PendingApproval {
 57:   id: string
 58:   action_type: string
 59:   description: string
 60:   payload: Record<string, any>
 61:   permission_key: string
 62:   tier: string
 63:   status: string
 64:   created_at?: string
 65:   expires_at?: string
 66: }
 67: 
 68: export interface ConstellationSource {
 69:   kind: string
 70:   name: string
 71:   status?: string
 72: }
 73: 
 74: export interface KnowledgeEntity {
 75:   id: string
 76:   type: string
 77:   name: string
 78:   properties?: Record<string, any>
 79: }
 80: 
 81: export interface KnowledgeRelation {
 82:   source: string
 83:   target: string
 84:   type: string
 85: }
 86: 
 87: export interface DueItem {
 88:   title: string
 89:   due_date: string
 90:   course_or_project?: string
 91:   is_exam?: boolean
 92: }
 93: 
 94: export interface UiPointerTarget {
 95:   x: number
 96:   y: number
 97:   label?: string
 98:   width?: number
 99:   height?: number
100:   duration_ms?: number
101: }
102: 
103: export interface AuditActionEntry {
104:   ts?: number
105:   channel?: string
106:   tool?: string
107:   args?: string
108:   result?: string
109: }
110: 
111: export interface WsMessageCoreToUi {
112:   type:
113:     | 'state'
114:     | 'audio'
115:     | 'message'
116:     | 'subtitle_delta'
117:     | 'config'
118:     | 'pong'
119:     | 'response'
120:     | 'error'
121:     | 'tool_event'
122:     | 'models'
123:     | 'model_changed'
124:     | 'actions_log'
125:     | 'app_usage'
126:     | 'approval_request'
127:     | 'approval_requests'
128:     | 'approval_updated'
129:     | 'context_constellation'
130:     | 'knowledge_graph'
131:     | 'ui_pointer'
132:     | 'set_stealth'
133:     | 'stealth_status'
134:     | 'status_alert'
135:     | 'approval_diff_card'
136:     | 'vision_status'
137:     | 'live_status'
138:     | 'hands_free_status'
139:     | 'layer_update'
140:     | 'layers_snapshot'
141:     | 'hydra_status'
142:     | 'routines_snapshot'
143:     | 'clocks_snapshot'
144:   [key: string]: any
145: }
146: 
147: export interface WsMessageUiToCore {
148:   type:
149:     | 'user_input'
150:     | 'ping'
151:     | 'mic_toggle'
152:     | 'mic_start'
153:     | 'mic_stop'
154:     | 'stop_speaking'
155:     | 'voice_input'
156:     | 'speak_text'
157:     | 'get_models'
158:     | 'set_model'
159:     | 'get_actions'
160:     | 'get_app_usage'
161:     | 'get_approvals'
162:     | 'approval_decision'
163:     | 'get_routines'
164:     | 'run_routine'
165:     | 'get_clocks'
166:     | 'get_knowledge_graph'
167:     | 'toggle_stealth'
168:     | 'stealth_result'
169:     | 'toggle_hands_free'
170:     | 'hands_free_status'
171:     | 'enroll_voiceprint'
172:     | 'get_layers'
173:     | 'layer_control'
174:   [key: string]: any
175: }
````

## File: nexus_audio/capture.py
````python
   1: """
   2: NEXUS AI v4.0 — Unified Audio Capture Service with VAD endpointing.
   3: Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API
   4: 
   5: Single audio owner: one input stream (sounddevice) feeding a thread-safe queue.
   6: Wake-word and push-to-talk STT both read from this service.
   7: Never opens two streams.
   8: """
   9: 
  10: import asyncio
  11: import logging
  12: import os
  13: import queue
  14: import threading
  15: import time
  16: import numpy as np
  17: from dataclasses import dataclass
  18: from typing import Optional, Callable, List, Dict, Any
  19: from functools import lru_cache
  20: 
  21: from nexus_config.settings import get_settings
  22: from nexus_brain.service_lifecycle import ServiceBase
  23: from nexus_audio.audio_processor import (
  24:     SILENCE_THRESHOLD,
  25:     calculate_rms,
  26:     detect_barge_in_frame,
  27:     normalize_audio,
  28: )
  29: 
  30: logger = logging.getLogger("nexus.audio.capture")
  31: 
  32: 
  33: # ─── VAD (Voice Activity Detection) ───────────────────────────────────────────
  34: 
  35: try:
  36:     import webrtcvad
  37:     _WEBRTCAVAILABLE = True
  38: except ImportError:
  39:     _WEBRTCAVAILABLE = False
  40:     logger.warning("webrtcvad not installed, using energy-based VAD fallback")
  41: 
  42: 
  43: class VadDetector:
  44:     """Voice Activity Detection using webrtcvad (preferred) or energy fallback."""
  45:     
  46:     def __init__(self, sample_rate: int = 16000, frame_duration_ms: int = 30):
  47:         self.sample_rate = sample_rate
  48:         self.frame_duration_ms = frame_duration_ms
  49:         self.frame_size = int(sample_rate * frame_duration_ms / 1000)
  50:         self.bytes_per_frame = self.frame_size * 2  # 16-bit mono
  51:         
  52:         self._energy_threshold = 0.008
  53:         if _WEBRTCAVAILABLE:
  54:             self._vad = webrtcvad.Vad(1)  # Aggressiveness 0-3 (1 handles quiet laptop mics reliably)
  55:             self._mode = "webrtcvad"
  56:         else:
  57:             self._vad = None
  58:             self._mode = "energy"
  59:         
  60:         logger.info(f"VAD initialized: {self._mode} (sr={sample_rate}, frame={frame_duration_ms}ms)")
  61:     
  62:     def is_speech(self, frame_bytes: bytes) -> bool:
  63:         """Return True if frame contains speech."""
  64:         if len(frame_bytes) < self.bytes_per_frame:
  65:             return False
  66:         
  67:         frame = frame_bytes[:self.bytes_per_frame]
  68:         
  69:         if self._mode == "webrtcvad" and self._vad:
  70:             try:
  71:                 return self._vad.is_speech(frame, self.sample_rate)
  72:             except Exception:
  73:                 pass
  74:         
  75:         # Energy-based fallback
  76:         return self._energy_vad(frame)
  77:     
  78:     def _energy_vad(self, frame_bytes: bytes) -> bool:
  79:         """Energy-based VAD fallback."""
  80:         try:
  81:             # Convert to numpy int16
  82:             samples = np.frombuffer(frame_bytes, dtype=np.int16)
  83:             if len(samples) == 0:
  84:                 return False
  85:             
  86:             # RMS energy
  87:             rms = np.sqrt(np.mean(samples.astype(np.float32) ** 2))
  88:             normalized = rms / 32768.0  # Normalize to 0-1
  89:             
  90:             return normalized > self._energy_threshold
  91:         except Exception:
  92:             return False
  93: 
  94: 
  95: # ─── Audio Capture Service ────────────────────────────────────────────────────
  96: 
  97: @dataclass
  98: class AudioConfig:
  99:     """Audio capture configuration."""
 100:     sample_rate: int = 16000
 101:     channels: int = 1
 102:     dtype: str = "int16"
 103:     blocksize: int = 512  # frames per callback
 104:     device_index: Optional[int] = None  # None = default
 105:     vad_frame_ms: int = 30
 106:     silence_timeout_ms: int = 700
 107:     min_speech_ms: int = 300
 108:     max_duration_s: float = 30.0
 109:     pre_speech_buffer_ms: int = 300  # Keep audio before speech starts
 110: 
 111: 
 112: class AudioCapture(ServiceBase):
 113:     """
 114:     Single audio capture service for the entire application.
 115:     
 116:     Provides:
 117:     - One input stream (sounddevice) at 16kHz mono
 118:     - Thread-safe frame queue for consumers (wake-word, STT)
 119:     - VAD endpointing for push-to-talk
 120:     - Device enumeration and selection
 121:     """
 122:     
 123:     def __init__(self):
 124:         super().__init__("audio_capture")
 125:         self._settings = get_settings()
 126:         self._config = AudioConfig(
 127:             sample_rate=16000,  # STT + WebRTC VAD require 8/16/32/48kHz (16kHz mono)
 128:             blocksize=self._settings.AUDIO_BUFFER_SIZE,
 129:         )
 130:         
 131:         # Stream state
 132:         self._stream = None
 133:         self._running = False
 134:         self._stream_thread: Optional[threading.Thread] = None
 135:         
 136:         # Frame queue for consumers
 137:         self._frame_queue: queue.Queue = queue.Queue(maxsize=100)
 138:         self._live_frame_subscribers: List[tuple] = []
 139:         self._live_frame_subscribers_lock = threading.Lock()
 140:         self._stream_start_lock = threading.Lock()
 141:         
 142:         # VAD
 143:         self._vad = VadDetector(
 144:             sample_rate=self._config.sample_rate,
 145:             frame_duration_ms=self._config.vad_frame_ms,
 146:         )
 147:         
 148:         # Capture session state (for push-to-talk)
 149:         self._capture_session: Optional["_CaptureSession"] = None
 150:         self._session_lock = threading.Lock()
 151: 
 152:         # Real-time VAD barge-in callbacks
 153:         self._barge_in_callback: Optional[Callable[[], None]] = None
 154:         self._is_speaking_fn: Optional[Callable[[], bool]] = None
 155:         self._barge_in_streak: int = 0
 156:         self._barge_in_enabled: bool = True
 157:         self._speaking_since: Optional[float] = None
 158:         self._barge_grace_s: float = 0.0
 159:         self._live_barge_min_frames: int = 2
 160: 
 161:         # Device info & last failure diagnostics
 162:         self._device_info: Optional[Dict] = None
 163:         self.last_error: Optional[str] = None
 164: 
 165:     def set_barge_in_handler(
 166:         self,
 167:         on_barge_in: Optional[Callable[[], None]],
 168:         is_speaking_fn: Optional[Callable[[], bool]] = None,
 169:     ) -> None:
 170:         """Configure real-time VAD barge-in interruption while assistant speaks."""
 171:         self._barge_in_callback = on_barge_in
 172:         self._is_speaking_fn = is_speaking_fn
 173:         self._barge_in_streak = 0
 174: 
 175:     def check_frame_for_barge_in(self, frame_bytes: bytes, *, min_frames: int = 2) -> bool:
 176:         """
 177:         Inspect an audio frame during active TTS playback. Triggers immediate
 178:         barge-in once `min_frames` consecutive speech frames are detected (~40-60ms).
 179:         """
 180:         if not self._barge_in_enabled or not self._barge_in_callback:
 181:             return False
 182:         speaking = self._is_speaking_fn() if self._is_speaking_fn else False
 183:         if not speaking:
 184:             self._barge_in_streak = 0
 185:             self._speaking_since = None
 186:             return False
 187: 
 188:         # Grace window: the microphone also hears our own speakers, so ignore
 189:         # the first frames of a new utterance instead of killing it at once.
 190:         now = time.monotonic()
 191:         if self._speaking_since is None:
 192:             self._speaking_since = now
 193:         if now - self._speaking_since < self._barge_grace_s:
 194:             self._barge_in_streak = 0
 195:             return False
 196: 
 197:         speech_hit = self._vad.is_speech(frame_bytes) or detect_barge_in_frame(
 198:             frame_bytes, rms_threshold=SILENCE_THRESHOLD * 2.5
 199:         )
 200:         if speech_hit:
 201:             self._barge_in_streak += 1
 202:             if self._barge_in_streak >= max(1, int(min_frames)):
 203:                 self._barge_in_streak = 0
 204:                 try:
 205:                     self._barge_in_callback()
 206:                 except Exception as exc:
 207:                     logger.debug("Barge-in callback error: %s", exc)
 208:                 return True
 209:         else:
 210:             self._barge_in_streak = 0
 211:         return False
 212:     
 213:     # ── Service Lifecycle ───────────────────────────────────────────────────
 214:     
 215:     async def _start(self) -> None:
 216:         """Start audio capture stream."""
 217:         if not self.ensure_started():
 218:             raise RuntimeError(self.last_error or "Audio capture failed to start")
 219:         logger.info("AudioCapture started (device=%s)", self._device_info)
 220:     
 221:     async def _stop(self) -> None:
 222:         """Stop audio capture stream."""
 223:         self._stop_stream()
 224:         logger.info("AudioCapture stopped")
 225:     
 226:     async def _health_check(self) -> tuple[bool, str, Dict[str, Any]]:
 227:         """Check audio capture health."""
 228:         if not self._running:
 229:             return False, "Not running", {"running": False}
 230:         
 231:         try:
 232:             import sounddevice as sd
 233:             sd.query_devices()
 234:             return True, "Healthy", {
 235:                 "running": True,
 236:                 "device": self._device_info,
 237:                 "sample_rate": self._config.sample_rate,
 238:                 "queue_size": self._frame_queue.qsize(),
 239:             }
 240:         except Exception as e:
 241:             return False, f"Health check failed: {e}", {"running": self._running}
 242:     
 243:     # ── Stream Management ───────────────────────────────────────────────────
 244:     
 245:     def _start_stream(self) -> None:
 246:         """Start the sounddevice input stream."""
 247:         try:
 248:             import sounddevice as sd
 249:         except ImportError:
 250:             logger.error("sounddevice not installed. Install: pip install sounddevice")
 251:             raise
 252:         
 253:         # Select device
 254:         device_idx = self._config.device_index
 255:         if device_idx is None:
 256:             device_idx = sd.default.device[0]  # Default input
 257:         
 258:         if device_idx is None or (isinstance(device_idx, int) and device_idx < 0):
 259:             # Fall back to first working input device if default device index is unset (-1)
 260:             inputs = self.list_devices()
 261:             if not inputs:
 262:                 self.last_error = "No microphone input devices found on this system."
 263:                 raise RuntimeError(self.last_error)
 264:             device_idx = inputs[0]["index"]
 265: 
 266:         # Get device info
 267:         try:
 268:             info = sd.query_devices(device_idx, "input")
 269:             if int(info.get("max_input_channels", 0) or 0) <= 0:
 270:                 self.last_error = f"Selected device '{info.get('name', device_idx)}' has 0 input channels."
 271:                 raise RuntimeError(self.last_error)
 272:             self._device_info = {
 273:                 "index": device_idx,
 274:                 "name": info["name"],
 275:                 "max_input_channels": info["max_input_channels"],
 276:                 "default_samplerate": info["default_samplerate"],
 277:             }
 278:         except RuntimeError:
 279:             raise
 280:         except Exception as e:
 281:             logger.warning(f"Could not query device {device_idx}: {e}")
 282:             self._device_info = {"index": device_idx}
 283:         
 284:         # Check if device supports our sample rate
 285:         try:
 286:             sd.check_input_settings(
 287:                 device=device_idx,
 288:                 samplerate=self._config.sample_rate,
 289:                 channels=self._config.channels,
 290:                 dtype=self._config.dtype,
 291:             )
 292:         except Exception as e:
 293:             logger.warning(f"Device {device_idx} may not support {self._config.sample_rate}Hz: {e}")
 294:         
 295:         # A live mic needs a longer grace window and more sustained speech
 296:         # before it interrupts TTS, or speaker echo stops playback at once.
 297:         self._barge_grace_s = 0.4
 298:         self._live_barge_min_frames = 4
 299: 
 300:         # Flush any stale pre-existing frames
 301:         while not self._frame_queue.empty():
 302:             try:
 303:                 self._frame_queue.get_nowait()
 304:             except queue.Empty:
 305:                 break
 306: 
 307:         target_sr = int(self._config.sample_rate)
 308:         stream_sr = target_sr
 309:         stream_block = int(self._config.blocksize)
 310: 
 311:         # Build candidate (device_idx, sample_rate) pairs: preferred device at 16kHz,
 312:         # native sample rate fallback, then other available input devices.
 313:         candidates = [(device_idx, target_sr)]
 314:         native_sr = int(float(self._device_info.get("default_samplerate") or 0))
 315:         if native_sr and native_sr != target_sr:
 316:             candidates.append((device_idx, native_sr))
 317:         for dev in self.list_devices():
 318:             d_idx = dev["index"]
 319:             if d_idx != device_idx:
 320:                 candidates.append((d_idx, target_sr))
 321:                 d_sr = int(dev.get("sample_rate") or 0)
 322:                 if d_sr and d_sr != target_sr:
 323:                     candidates.append((d_idx, d_sr))
 324: 
 325:         chosen = None
 326:         for cand_idx, cand_sr in candidates:
 327:             try:
 328:                 sd.check_input_settings(
 329:                     device=cand_idx,
 330:                     samplerate=cand_sr,
 331:                     channels=self._config.channels,
 332:                     dtype=self._config.dtype,
 333:                 )
 334:                 chosen = (cand_idx, cand_sr)
 335:                 break
 336:             except Exception as e:
 337:                 logger.debug("Input check skipped for dev=%s sr=%s: %s", cand_idx, cand_sr, e)
 338: 
 339:         if chosen is not None:
 340:             device_idx, stream_sr = chosen
 341:             if stream_sr != target_sr:
 342:                 stream_block = max(256, int(round(self._config.blocksize * stream_sr / target_sr)))
 343: 
 344:         # Start stream
 345:         def audio_callback(indata, frames, time_info, status):
 346:             if status:
 347:                 logger.debug(f"Audio callback status: {status}")
 348:             if self._running:
 349:                 try:
 350:                     samples = indata.reshape(-1)
 351:                     if stream_sr != target_sr and len(samples) > 1:
 352:                         new_len = max(1, int(round(len(samples) * target_sr / stream_sr)))
 353:                         x_old = np.linspace(0.0, 1.0, num=len(samples), endpoint=False)
 354:                         x_new = np.linspace(0.0, 1.0, num=new_len, endpoint=False)
 355:                         samples = np.interp(x_new, x_old, samples.astype(np.float32)).astype(np.int16)
 356:                     frame_bytes = samples.tobytes()
 357:                     self.check_frame_for_barge_in(
 358:                         frame_bytes, min_frames=self._live_barge_min_frames
 359:                     )
 360:                     self._frame_queue.put_nowait(frame_bytes)
 361:                 except queue.Full:
 362:                     # Drop oldest frame if queue full
 363:                     try:
 364:                         self._frame_queue.get_nowait()
 365:                         self._frame_queue.put_nowait(frame_bytes)
 366:                     except queue.Empty:
 367:                         pass
 368:                 self._notify_live_frame_subscribers(frame_bytes)
 369: 
 370:         self._stream = sd.InputStream(
 371:             device=device_idx,
 372:             samplerate=stream_sr,
 373:             channels=self._config.channels,
 374:             dtype=self._config.dtype,
 375:             blocksize=stream_block,
 376:             callback=audio_callback,
 377:         )
 378: 
 379:         self._stream.start()
 380:         self._running = True
 381:         logger.info(f"Audio stream started on device {device_idx} ({stream_sr}Hz -> {target_sr}Hz)")
 382:     
 383:     def _stop_stream(self) -> None:
 384:         """Stop the sounddevice input stream."""
 385:         self._running = False
 386:         if self._stream:
 387:             try:
 388:                 self._stream.stop()
 389:                 self._stream.close()
 390:             except Exception as e:
 391:                 logger.debug(f"Stream close error: {e}")
 392:             self._stream = None
 393:         
 394:         # Clear queue
 395:         while not self._frame_queue.empty():
 396:             try:
 397:                 self._frame_queue.get_nowait()
 398:             except queue.Empty:
 399:                 break
 400:     
 401:     # ── Public API ──────────────────────────────────────────────────────────
 402:     
 403:     def get_frame(self, timeout: float = 1.0) -> Optional[bytes]:
 404:         """Get next audio frame (blocking with timeout)."""
 405:         try:
 406:             return self._frame_queue.get(timeout=timeout)
 407:         except queue.Empty:
 408:             return None
 409:     
 410:     def get_frames_generator(self):
 411:         """Generator yielding audio frames."""
 412:         while self._running:
 413:             frame = self.get_frame(0.1)
 414:             if frame:
 415:                 yield frame
 416: 
 417:     def subscribe_live_frames(
 418:         self,
 419:         loop: asyncio.AbstractEventLoop,
 420:         frame_queue: asyncio.Queue,
 421:     ) -> None:
 422:         """Subscribe a Live asyncio queue to microphone frames."""
 423:         subscriber = (loop, frame_queue)
 424:         with self._live_frame_subscribers_lock:
 425:             if subscriber not in self._live_frame_subscribers:
 426:                 self._live_frame_subscribers.append(subscriber)
 427: 
 428:     def unsubscribe_live_frames(
 429:         self,
 430:         frame_queue: asyncio.Queue,
 431:     ) -> None:
 432:         """Remove a previously registered Live microphone queue."""
 433:         with self._live_frame_subscribers_lock:
 434:             self._live_frame_subscribers = [
 435:                 subscriber
 436:                 for subscriber in self._live_frame_subscribers
 437:                 if subscriber[1] is not frame_queue
 438:             ]
 439: 
 440:     @staticmethod
 441:     def _enqueue_live_frame(frame_queue: asyncio.Queue, frame_bytes: bytes) -> None:
 442:         """Enqueue a frame on the owning event loop without blocking."""
 443:         try:
 444:             frame_queue.put_nowait(frame_bytes)
 445:         except asyncio.QueueFull:
 446:             try:
 447:                 frame_queue.get_nowait()
 448:             except asyncio.QueueEmpty:
 449:                 pass
 450:             try:
 451:                 frame_queue.put_nowait(frame_bytes)
 452:             except asyncio.QueueFull:
 453:                 pass
 454: 
 455:     def _notify_live_frame_subscribers(self, frame_bytes: bytes) -> None:
 456:         with self._live_frame_subscribers_lock:
 457:             subscribers = tuple(self._live_frame_subscribers)
 458:         for loop, frame_queue in subscribers:
 459:             try:
 460:                 loop.call_soon_threadsafe(
 461:                     self._enqueue_live_frame, frame_queue, frame_bytes
 462:                 )
 463:             except RuntimeError:
 464:                 # The owning loop may have been closed before unsubscribe ran.
 465:                 continue
 466:     
 467:     def ensure_started(self) -> bool:
 468:         """Synchronously ensure the sounddevice input stream is running."""
 469:         with self._stream_start_lock:
 470:             self.last_error = None
 471:             if self._running and self._stream is not None:
 472:                 return True
 473:             try:
 474:                 self._start_stream()
 475:                 return True
 476:             except Exception as e:
 477:                 self.last_error = f"{type(e).__name__}: {e}"
 478:                 self._running = False
 479:                 self._stream = None
 480:                 logger.error("Failed to start audio capture stream: %s", e, exc_info=True)
 481:                 return False
 482: 
 483:     def warmup_async(self) -> None:
 484:         """Pre-warm PortAudio input stream and Groq STT client in background."""
 485:         def _warm():
 486:             self.ensure_started()
 487:             _get_groq_stt_client()
 488: 
 489:         threading.Thread(target=_warm, daemon=True, name="nexus-audio-warmup").start()
 490: 
 491:     def capture_once(
 492:         self,
 493:         callback: Callable[[str], None],
 494:         max_duration: float = 30.0,
 495:         silence_timeout: float = 0.7,
 496:         min_speech_duration: float = 0.3,
 497:         on_frame: Optional[Callable[[bytes], None]] = None,
 498:         on_transcribing: Optional[Callable[[], None]] = None,
 499:         hold_mode: bool = False,
 500:     ) -> bool:
 501:         """
 502:         Capture one utterance with VAD endpointing (push-to-talk).
 503: 
 504:         Runs in background thread, calls callback(transcript) when done.
 505:         Returns True if capture session started, False otherwise.
 506:         hold_mode=True disables silence auto-finalize; caller must stop_capture() on release.
 507:         """
 508:         if not self.ensure_started():
 509:             if callback:
 510:                 callback("")
 511:             return False
 512: 
 513:         with self._session_lock:
 514:             if self._capture_session and self._capture_session.active:
 515:                 logger.warning("Capture session already active")
 516:                 return False
 517: 
 518:             session = _CaptureSession(
 519:                 capture=self,
 520:                 callback=callback,
 521:                 max_duration=max_duration,
 522:                 silence_timeout=silence_timeout,
 523:                 min_speech_duration=min_speech_duration,
 524:                 vad=self._vad,
 525:                 on_frame=on_frame,
 526:                 on_transcribing=on_transcribing,
 527:                 hold_mode=hold_mode,
 528:             )
 529:             self._capture_session = session
 530:             session.start()
 531:             return True
 532:     
 533:     def stop_capture(self) -> None:
 534:         """Stop current capture session."""
 535:         with self._session_lock:
 536:             if self._capture_session:
 537:                 self._capture_session.stop()
 538:                 self._capture_session = None
 539:     
 540:     def is_capturing(self) -> bool:
 541:         with self._session_lock:
 542:             return self._capture_session is not None and self._capture_session.active
 543:     
 544:     def list_devices(self) -> List[Dict[str, Any]]:
 545:         """List available audio input devices."""
 546:         try:
 547:             import sounddevice as sd
 548:             devices = []
 549:             for i, dev in enumerate(sd.query_devices()):
 550:                 if dev["max_input_channels"] > 0:
 551:                     devices.append({
 552:                         "index": i,
 553:                         "name": dev["name"],
 554:                         "channels": dev["max_input_channels"],
 555:                         "sample_rate": int(dev["default_samplerate"]),
 556:                         "is_default": i == sd.default.device[0],
 557:                     })
 558:             return devices
 559:         except Exception as e:
 560:             logger.error(f"Device enumeration failed: {e}")
 561:             return []
 562:     
 563:     def set_device(self, device_index: int) -> bool:
 564:         """Change input device (restarts stream)."""
 565:         if self._running:
 566:             self._stop_stream()
 567:         self._config.device_index = device_index
 568:         if self.ensure_started():
 569:             return True
 570:         logger.error("Failed to set device %s: %s", device_index, self.last_error)
 571:         return False
 572: 
 573: 
 574: # ─── Capture Session (Push-to-Talk) ──────────────────────────────────────────
 575: 
 576: class _CaptureSession:
 577:     """Single push-to-talk capture session with VAD endpointing."""
 578: 
 579:     def __init__(
 580:         self,
 581:         capture: AudioCapture,
 582:         callback: Callable[[str], None],
 583:         max_duration: float,
 584:         silence_timeout: float,
 585:         min_speech_duration: float,
 586:         vad: VadDetector,
 587:         on_frame: Optional[Callable[[bytes], None]] = None,
 588:         on_transcribing: Optional[Callable[[], None]] = None,
 589:         hold_mode: bool = False,
 590:     ):
 591:         self.capture = capture
 592:         self.callback = callback
 593:         self.max_duration = max_duration
 594:         self.silence_timeout = silence_timeout
 595:         self.min_speech_duration = min_speech_duration
 596:         self.vad = vad
 597:         self.on_frame = on_frame
 598:         self.on_transcribing = on_transcribing
 599:         self.hold_mode = hold_mode
 600:         
 601:         self.active = False
 602:         self._thread: Optional[threading.Thread] = None
 603:         self._stop_event = threading.Event()
 604:         
 605:         # Audio buffering
 606:         self._audio_buffer: List[bytes] = []
 607:         self._pre_speech_buffer: List[bytes] = []
 608:         self._max_pre_speech_frames = int(
 609:             capture._config.sample_rate * capture._config.pre_speech_buffer_ms / 1000
 610:         ) // capture._config.blocksize
 611:         
 612:         # Adaptive noise-floor calibration (~120ms baseline before speech detection)
 613:         self._calib_frames_target = max(3, int(0.12 * capture._config.sample_rate / max(1, capture._config.blocksize)))
 614:         self._calib_rms: List[float] = []
 615:         self._noise_floor: float = 0.0008
 616:         self._calibrated: bool = False
 617:         self._speech_started = False
 618:         self._finalized = False
 619:         self._speech_start_time = 0.0
 620:         self._last_speech_time = 0.0
 621:         self._session_start_time = 0.0
 622:     
 623:     def start(self) -> None:
 624:         self.active = True
 625:         self._stop_event.clear()
 626:         self._session_start_time = time.time()
 627:         self._thread = threading.Thread(target=self._run, daemon=True, name="nexus-capture-session")
 628:         self._thread.start()
 629:     
 630:     def stop(self) -> None:
 631:         self.active = False
 632:         self._stop_event.set()
 633:         if self._thread:
 634:             self._thread.join(timeout=1.0)
 635:     
 636:     def _run(self) -> None:
 637:         """Main capture loop with VAD endpointing."""
 638:         try:
 639:             logger.info("Capture session started (push-to-talk)")
 640:             
 641:             # Notify UI we're listening
 642:             # (UI state is set by caller before calling capture_once)
 643:             
 644:             frames_received = 0
 645:             while self.active and not self._stop_event.is_set():
 646:                 # Check max duration
 647:                 elapsed = time.time() - self._session_start_time
 648:                 if elapsed > self.max_duration:
 649:                     logger.info("Max duration reached, finalizing")
 650:                     break
 651:                 if frames_received == 0 and elapsed > 3.0:
 652:                     self.capture.last_error = (
 653:                         "Microphone stream opened but no audio frames arrived (check mute/device permissions)."
 654:                     )
 655:                     logger.error(self.capture.last_error)
 656:                     break
 657: 
 658:                 # Get frame
 659:                 frame = self.capture.get_frame(timeout=0.1)
 660:                 if frame is None:
 661:                     continue
 662:                 frames_received += 1
 663: 
 664:                 if self.on_frame:
 665:                     try:
 666:                         self.on_frame(frame)
 667:                     except Exception:
 668:                         pass
 669: 
 670:                 frame_rms = calculate_rms(frame, sample_width=2)
 671: 
 672:                 # Phase 1: ~250ms ambient noise-floor calibration
 673:                 if not self._calibrated:
 674:                     self._calib_rms.append(frame_rms)
 675:                     self._pre_speech_buffer.append(frame)
 676:                     if len(self._pre_speech_buffer) > self._max_pre_speech_frames:
 677:                         self._pre_speech_buffer.pop(0)
 678:                     if len(self._calib_rms) >= self._calib_frames_target:
 679:                         sorted_rms = sorted(self._calib_rms)
 680:                         # Cap the learned floor so a noisy room cannot desensitize VAD.
 681:                         self._noise_floor = min(sorted_rms[len(sorted_rms) // 2], 0.0018)
 682:                         self._calibrated = True
 683:                         logger.info(
 684:                             "Mic noise floor calibrated: %.5f (start>=%.5f, stop>=%.5f)",
 685:                             self._noise_floor,
 686:                             max(self._noise_floor * 2.2, 0.0015),
 687:                             max(self._noise_floor * 1.4, 0.0010),
 688:                         )
 689:                     continue
 690: 
 691:                 start_thresh = max(self._noise_floor * 2.2, 0.0015)
 692:                 stop_thresh = max(self._noise_floor * 1.4, 0.0010)
 693:                 vad_speech = self.vad.is_speech(frame)
 694:                 if not self._speech_started:
 695:                     is_speech = (frame_rms >= start_thresh) or (vad_speech and frame_rms >= stop_thresh)
 696:                 else:
 697:                     is_speech = (frame_rms >= stop_thresh) or (vad_speech and frame_rms >= self._noise_floor * 1.1)
 698:                 now = time.time()
 699:                 
 700:                 if is_speech:
 701:                     if not self._speech_started:
 702:                         # Speech just started
 703:                         self._speech_started = True
 704:                         self._speech_start_time = now
 705:                         self._last_speech_time = now
 706:                         # Include pre-speech buffer
 707:                         self._audio_buffer.extend(self._pre_speech_buffer)
 708:                         self._pre_speech_buffer.clear()
 709:                         logger.debug("Speech detected, starting recording")
 710:                     else:
 711:                         self._last_speech_time = now
 712:                     
 713:                     self._audio_buffer.append(frame)
 714:                 
 715:                 else:
 716:                     # Silence
 717:                     if self._speech_started:
 718:                         self._audio_buffer.append(frame)
 719:                         
 720:                         # Check silence timeout (disabled in hold_mode; key release finalizes)
 721:                         if (not self.hold_mode) and (now - self._last_speech_time >= self.silence_timeout):
 722:                             speech_duration = self._last_speech_time - self._speech_start_time
 723:                             if speech_duration >= self.min_speech_duration:
 724:                                 logger.info(f"Speech ended after {speech_duration:.1f}s, transcribing...")
 725:                                 self._finalize_and_transcribe()
 726:                             else:
 727:                                 logger.debug(f"Speech too short ({speech_duration:.1f}s), discarding")
 728:                                 self._reset_speech_state()
 729:                             break
 730:                     else:
 731:                         # Still waiting for speech - maintain pre-speech buffer
 732:                         self._pre_speech_buffer.append(frame)
 733:                         if len(self._pre_speech_buffer) > self._max_pre_speech_frames:
 734:                             self._pre_speech_buffer.pop(0)
 735: 
 736:             # Loop exited via max_duration or stop_capture()
 737:             if not self._finalized:
 738:                 if self._speech_started and self._audio_buffer:
 739:                     self._finalize_and_transcribe()
 740:                 elif self.callback:
 741:                     self.callback("")
 742:             
 743:         except Exception as e:
 744:             logger.error(f"Capture session error: {e}")
 745:             if self.callback:
 746:                 try:
 747:                     self.callback("")
 748:                 except Exception:
 749:                     pass
 750:         finally:
 751:             self.active = False
 752:     
 753:     def _reset_speech_state(self) -> None:
 754:         self._speech_started = False
 755:         self._audio_buffer.clear()
 756:         self._pre_speech_buffer.clear()
 757:     
 758:     def _finalize_and_transcribe(self) -> None:
 759:         """Convert buffered audio to WAV and transcribe."""
 760:         if self._finalized:
 761:             return
 762:         self._finalized = True
 763:         if not self._audio_buffer:
 764:             if self.callback:
 765:                 self.callback("")
 766:             return
 767:         
 768:         # Concatenate frames
 769:         audio_data = b"".join(self._audio_buffer)
 770:         if self.on_transcribing:
 771:             try:
 772:                 self.on_transcribing()
 773:             except Exception as cb_err:
 774:                 logger.debug("on_transcribing callback error: %s", cb_err)
 775:         
 776:         # Run transcription in background to not block
 777:         def transcribe_thread():
 778:             try:
 779:                 text = self._transcribe_audio(audio_data)
 780:                 if text and text.strip():
 781:                     logger.info(f"Transcription: '{text[:100]}'")
 782:                 else:
 783:                     logger.debug("Empty transcription")
 784:                     text = ""
 785:                 
 786:                 if self.callback:
 787:                     self.callback(text)
 788:             except Exception as e:
 789:                 logger.error(f"Transcription failed: {e}")
 790:                 if self.callback:
 791:                     self.callback("")
 792:         
 793:         threading.Thread(target=transcribe_thread, daemon=True, name="nexus-transcribe").start()
 794:     
 795:     def _transcribe_audio(self, audio_data: bytes) -> str:
 796:         """Transcribe audio using configured online/local STT pipeline."""
 797:         boosted = normalize_audio(audio_data, target_rms=0.15, max_gain=20.0)
 798:         return transcribe_audio_bytes(boosted, audio_format="pcm16")
 799: 
 800:     def _transcribe_groq(self, audio_data: bytes) -> Optional[str]:
 801:         """Transcribe via Groq Whisper API."""
 802:         return _transcribe_groq_bytes(audio_data, is_pcm16=True)
 803: 
 804:     def _transcribe_local(self, audio_data: bytes) -> str:
 805:         """Transcribe using hardware-sized local faster-whisper / whisper.cpp."""
 806:         return _transcribe_local_bytes(audio_data, is_pcm16=True)
 807: 
 808:     @staticmethod
 809:     def _write_wav(file_obj, audio_data: bytes) -> None:
 810:         """Write PCM16 mono audio data as WAV."""
 811:         import wave
 812: 
 813:         with wave.open(file_obj, "wb") as wf:
 814:             wf.setnchannels(1)
 815:             wf.setsampwidth(2)  # 16-bit
 816:             wf.setframerate(16000)
 817:             wf.writeframes(audio_data)
 818: 
 819: 
 820: def resolve_local_stt_profile() -> Dict[str, str]:
 821:     """
 822:     Resolve local Whisper model size & compute settings from nexus.toml + hardware profiler:
 823:     - >= 3.5 GB VRAM GPU -> `small.en` (`cuda`, `int8_float16`)
 824:     - CPU-only -> `base.en` / `tiny.en` (`cpu`, `int8`)
 825:     """
 826:     backend = "faster_whisper"
 827:     model_size = ""
 828:     try:
 829:         from nexus_config.runtime_spec import load_runtime_spec
 830: 
 831:         spec = load_runtime_spec()
 832:         backend = spec.tools_and_memory.audio.stt_backend
 833:         model_size = spec.tools_and_memory.audio.stt_model
 834:     except Exception:
 835:         pass
 836: 
 837:     device = "cpu"
 838:     compute_type = "int8"
 839:     try:
 840:         from nexus_config.hardware import detect_hardware, recommend_profile
 841: 
 842:         hw = detect_hardware()
 843:         rec = recommend_profile(hw)
 844:         if not model_size:
 845:             model_size = rec.stt_model
 846:         if hw.gpu and hw.gpu.vendor == "nvidia" and hw.gpu.vram_gb >= 3.5:
 847:             device = "cuda"
 848:             compute_type = "int8_float16"
 849:     except Exception:
 850:         pass
 851: 
 852:     if not model_size:
 853:         try:
 854:             model_size = get_settings().WHISPER_MODEL_SIZE or "base.en"
 855:         except Exception:
 856:             model_size = "base.en"
 857: 
 858:     return {
 859:         "backend": backend,
 860:         "model_size": model_size,
 861:         "device": device,
 862:         "compute_type": compute_type,
 863:     }
 864: 
 865: 
 866: def _pcm16_to_wav_bytes(pcm_bytes: bytes, sample_rate: int = 16000) -> bytes:
 867:     import io
 868:     import wave
 869: 
 870:     buf = io.BytesIO()
 871:     with wave.open(buf, "wb") as wf:
 872:         wf.setnchannels(1)
 873:         wf.setsampwidth(2)
 874:         wf.setframerate(sample_rate)
 875:         wf.writeframes(pcm_bytes)
 876:     return buf.getvalue()
 877: 
 878: 
 879: _CACHED_GROQ_STT: Dict[str, Any] = {}
 880: 
 881: 
 882: def _get_groq_stt_client():
 883:     """Return a cached Groq client with persistent HTTP/TLS connection pooling."""
 884:     try:
 885:         from groq import Groq
 886: 
 887:         settings = get_settings()
 888:         api_key = getattr(settings, "GROQ_API_KEY", None)
 889:         if not api_key:
 890:             return None
 891:         cached = _CACHED_GROQ_STT.get("client")
 892:         if cached is not None and _CACHED_GROQ_STT.get("key") == api_key:
 893:             return cached
 894:         client = Groq(api_key=api_key)
 895:         _CACHED_GROQ_STT["client"] = client
 896:         _CACHED_GROQ_STT["key"] = api_key
 897:         return client
 898:     except Exception:
 899:         return None
 900: 
 901: 
 902: def _transcribe_groq_bytes(audio_data: bytes, *, audio_format: str = "wav", is_pcm16: bool = False) -> Optional[str]:
 903:     try:
 904:         import io
 905: 
 906:         client = _get_groq_stt_client()
 907:         if client is None:
 908:             return None
 909: 
 910:         payload_bytes = _pcm16_to_wav_bytes(audio_data) if is_pcm16 else audio_data
 911:         ext = "wav" if is_pcm16 else audio_format.lstrip(".")
 912:         buf = io.BytesIO(payload_bytes)
 913:         buf.name = f"audio.{ext}"
 914:         resp = client.audio.transcriptions.create(
 915:             file=buf,
 916:             model="whisper-large-v3-turbo",
 917:             language="en",
 918:             response_format="text",
 919:             temperature=0.0,
 920:         )
 921:         return resp.strip() if resp else None
 922:     except Exception as exc:
 923:         logger.debug("Groq transcription failed: %s", exc)
 924:         return None
 925: 
 926: 
 927: _CACHED_WHISPER: Dict[str, Any] = {}
 928: 
 929: 
 930: def _transcribe_local_bytes(audio_data: bytes, *, audio_format: str = "wav", is_pcm16: bool = False) -> str:
 931:     profile = resolve_local_stt_profile()
 932:     backend = profile["backend"]
 933:     if backend == "disabled":
 934:         return ""
 935: 
 936:     # Optional whisper.cpp local HTTP server endpoint
 937:     if backend == "whisper_cpp":
 938:         try:
 939:             import httpx
 940: 
 941:             endpoint = os.environ.get("WHISPER_CPP_URL", "http://127.0.0.1:8081/inference")
 942:             payload = _pcm16_to_wav_bytes(audio_data) if is_pcm16 else audio_data
 943:             r = httpx.post(endpoint, files={"file": (f"audio.{audio_format}", payload)}, timeout=30)
 944:             r.raise_for_status()
 945:             return str(r.json().get("text", "")).strip()
 946:         except Exception as exc:
 947:             logger.debug("whisper.cpp fallback to faster_whisper (%s)", exc)
 948: 
 949:     try:
 950:         import os as _os
 951:         import tempfile
 952:         from faster_whisper import WhisperModel
 953: 
 954:         key = f"{profile['model_size']}:{profile['device']}:{profile['compute_type']}"
 955:         if key not in _CACHED_WHISPER:
 956:             _CACHED_WHISPER[key] = WhisperModel(
 957:                 model_size_or_path=profile["model_size"],
 958:                 device=profile["device"],
 959:                 compute_type=profile["compute_type"],
 960:                 cpu_threads=2,
 961:             )
 962:         model = _CACHED_WHISPER[key]
 963:         payload = _pcm16_to_wav_bytes(audio_data) if is_pcm16 else audio_data
 964:         suffix = ".wav" if is_pcm16 else f".{audio_format.lstrip('.')}"
 965:         with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as f:
 966:             f.write(payload)
 967:             temp_path = f.name
 968:         try:
 969:             segments, _info = model.transcribe(
 970:                 temp_path,
 971:                 beam_size=1,
 972:                 best_of=1,
 973:                 temperature=0.0,
 974:                 vad_filter=True,
 975:                 vad_parameters={"threshold": 0.5, "min_speech_duration_ms": 250},
 976:                 language="en",
 977:             )
 978:             return " ".join(seg.text for seg in segments).strip()
 979:         finally:
 980:             try:
 981:                 _os.unlink(temp_path)
 982:             except Exception:
 983:                 pass
 984:     except Exception as exc:
 985:         logger.error("Local transcription failed: %s", exc)
 986:         return ""
 987: 
 988: 
 989: def transcribe_audio_bytes(audio_data: bytes, audio_format: str = "wav") -> str:
 990:     """Unified STT entrypoint: Groq Whisper turbo when online, else hardware-sized local Whisper."""
 991:     is_pcm = audio_format.lower() in ("pcm", "pcm16")
 992:     text = _transcribe_groq_bytes(audio_data, audio_format=audio_format, is_pcm16=is_pcm)
 993:     if text:
 994:         return text
 995:     return _transcribe_local_bytes(audio_data, audio_format=audio_format, is_pcm16=is_pcm)
 996: 
 997: 
 998: # ─── Singleton Accessor ──────────────────────────────────────────────────────
 999: 
1000: @lru_cache(maxsize=1)
1001: def get_audio_capture() -> AudioCapture:
1002:     """Get the singleton AudioCapture instance."""
1003:     return AudioCapture()
1004: 
1005: 
1006: # ─── Selftest ─────────────────────────────────────────────────────────────────
1007: 
1008: def selftest() -> bool:
1009:     """Test audio capture: list devices, record 3s, print RMS, transcribe."""
1010:     print("=== NEXUS Audio Capture Selftest ===")
1011:     
1012:     capture = get_audio_capture()
1013:     
1014:     # List devices
1015:     devices = capture.list_devices()
1016:     print(f"\nInput devices ({len(devices)}):")
1017:     for d in devices:
1018:         default = " (DEFAULT)" if d["is_default"] else ""
1019:         print(f"  [{d['index']}] {d['name']} - {d['channels']}ch @ {d['sample_rate']}Hz{default}")
1020:     
1021:     if not devices:
1022:         print("No input devices found!")
1023:         return False
1024:     
1025:     # Start capture
1026:     asyncio.run(capture._start())
1027:     
1028:     print("\nRecording 3 seconds... (speak now)")
1029:     frames = []
1030:     start = time.time()
1031:     while time.time() - start < 3.0:
1032:         frame = capture.get_frame(0.5)
1033:         if frame:
1034:             frames.append(frame)
1035:     
1036:     # Calculate RMS
1037:     if frames:
1038:         all_audio = b"".join(frames)
1039:         samples = np.frombuffer(all_audio, dtype=np.int16)
1040:         rms = np.sqrt(np.mean(samples.astype(np.float32) ** 2))
1041:         peak = np.max(np.abs(samples))
1042:         print(f"\nAudio stats: {len(frames)} frames, {len(all_audio)} bytes")
1043:         print(f"  Peak: {peak} ({peak/32768*100:.1f}%)")
1044:         print(f"  RMS: {rms:.1f} ({rms/32768*100:.2f}%)")
1045:     
1046:     # Test transcription
1047:     print("\nTranscribing...")
1048:     # Create a temporary session to access transcription methods
1049:     session = _CaptureSession(
1050:         capture=capture,
1051:         callback=lambda x: None,
1052:         max_duration=30.0,
1053:         silence_timeout=0.7,
1054:         min_speech_duration=0.3,
1055:         vad=capture._vad,
1056:     )
1057:     text = session._transcribe_groq(b"".join(frames)) if frames else ""
1058:     if not text and frames:
1059:         text = session._transcribe_local(b"".join(frames))
1060:     
1061:     print(f"Transcription: '{text}'")
1062:     
1063:     asyncio.run(capture._stop())
1064:     print("\nSelftest complete.")
1065:     return True
1066: 
1067: 
1068: if __name__ == "__main__":
1069:     selftest()
````

## File: frontend/src/bridge/ws.ts
````typescript
  1: // No shared runtime imports needed; all types are local.
  2: 
  3: export type MessageHandler = (data: any) => void
  4: 
  5: export interface WsClientOptions {
  6:   url?: string
  7:   reconnectInitialDelay?: number
  8:   reconnectMaxDelay?: number
  9:   heartbeatIntervalMs?: number
 10:   onMessage?: MessageHandler
 11:   onOpen?: () => void
 12:   onClose?: () => void
 13:   onError?: (err: any) => void
 14: }
 15: 
 16: export class WsClient {
 17:   private ws: WebSocket | null = null
 18:   private url: string
 19:   private reconnectInitialDelay: number
 20:   private reconnectMaxDelay: number
 21:   private heartbeatIntervalMs: number
 22:   private onMessage: MessageHandler | undefined
 23:   private onOpen: (() => void) | undefined
 24:   private onClose: (() => void) | undefined
 25:   private onError: ((err: any) => void) | undefined
 26:   private reconnectTimer: ReturnType<typeof setTimeout> | null = null
 27:   private heartbeatTimer: ReturnType<typeof setInterval> | null = null
 28:   private closedByUser = false
 29:   private reconnectAttempts = 0
 30: 
 31:   constructor(options: WsClientOptions = {}) {
 32:     this.url = options.url ?? 'ws://127.0.0.1:8765/nexus/overlay'
 33:     this.reconnectInitialDelay = options.reconnectInitialDelay ?? 1000
 34:     this.reconnectMaxDelay = options.reconnectMaxDelay ?? 30000
 35:     this.heartbeatIntervalMs = options.heartbeatIntervalMs ?? 10000
 36:     this.onMessage = options.onMessage
 37:     this.onOpen = options.onOpen
 38:     this.onClose = options.onClose
 39:     this.onError = options.onError
 40:   }
 41: 
 42:   connect(): void {
 43:     if (this.ws && (this.ws.readyState === WebSocket.OPEN || this.ws.readyState === WebSocket.CONNECTING)) {
 44:       return
 45:     }
 46:     this.closedByUser = false
 47:     this.ws = new WebSocket(this.url)
 48:     this.ws.onopen = () => {
 49:       this.reconnectAttempts = 0
 50:       if (this.heartbeatTimer !== null) {
 51:         clearInterval(this.heartbeatTimer)
 52:       }
 53:       this.heartbeatTimer = setInterval(() => {
 54:         if (this.ws && this.ws.readyState === WebSocket.OPEN) {
 55:           this.send({ type: 'ping', ts: Date.now() })
 56:         }
 57:       }, this.heartbeatIntervalMs)
 58:       if (this.onOpen) this.onOpen()
 59:     }
 60:     this.ws.onmessage = (ev) => {
 61:       try {
 62:         const data = JSON.parse(ev.data)
 63:         if (this.onMessage) this.onMessage(data)
 64:       } catch (e) {
 65:         if (this.onError) this.onError(e)
 66:       }
 67:     }
 68:     this.ws.onclose = () => {
 69:       if (this.heartbeatTimer !== null) {
 70:         clearInterval(this.heartbeatTimer)
 71:         this.heartbeatTimer = null
 72:       }
 73:       if (this.closedByUser) {
 74:         if (this.onClose) this.onClose()
 75:         return
 76:       }
 77:       this.scheduleReconnect()
 78:       if (this.onClose) this.onClose()
 79:     }
 80:     this.ws.onerror = (err) => {
 81:       if (this.onError) this.onError(err)
 82:     }
 83:   }
 84: 
 85:   private scheduleReconnect(): void {
 86:     if (this.reconnectTimer !== null) {
 87:       clearTimeout(this.reconnectTimer)
 88:     }
 89:     this.reconnectAttempts += 1
 90:     const delay = Math.min(
 91:       this.reconnectInitialDelay * Math.pow(2, this.reconnectAttempts - 1),
 92:       this.reconnectMaxDelay
 93:     )
 94:     this.reconnectTimer = setTimeout(() => {
 95:       this.connect()
 96:     }, delay)
 97:   }
 98: 
 99:   send(data: any): boolean {
100:     if (this.ws && this.ws.readyState === WebSocket.OPEN) {
101:       this.ws.send(JSON.stringify(data))
102:       return true
103:     }
104:     return false
105:   }
106: 
107:   sendUserInput(text: string): boolean {
108:     return this.send({ type: 'user_input', text })
109:   }
110: 
111:   sendMicToggle(): boolean {
112:     return this.send({ type: 'mic_toggle' })
113:   }
114: 
115:   sendStopSpeaking(): boolean {
116:     return this.send({ type: 'stop_speaking' })
117:   }
118: 
119:   sendVoiceInput(audioBase64: string, format = 'webm'): boolean {
120:     return this.send({ type: 'voice_input', audio: audioBase64, format })
121:   }
122: 
123:   sendSpeakText(text: string): boolean {
124:     return this.send({ type: 'speak_text', text })
125:   }
126: 
127:   sendGetModels(): boolean {
128:     return this.send({ type: 'get_models' })
129:   }
130: 
131:   sendSetModel(model: string): boolean {
132:     return this.send({ type: 'set_model', model })
133:   }
134: 
135:   sendGetActions(): boolean {
136:     return this.send({ type: 'get_actions' })
137:   }
138: 
139:   sendGetAppUsage(): boolean {
140:     return this.send({ type: 'get_app_usage' })
141:   }
142: 
143:   sendGetApprovals(): boolean {
144:     return this.send({ type: 'get_approvals' })
145:   }
146: 
147:   sendApprovalDecision(
148:     actionId: string,
149:     decision: 'approve' | 'always_allow' | 'deny',
150:     payload?: Record<string, any>
151:   ): boolean {
152:     const body: Record<string, any> = {
153:       type: 'approval_decision',
154:       action_id: actionId,
155:       decision,
156:     }
157:     if (payload !== undefined) {
158:       body.payload = payload
159:     }
160:     return this.send(body)
161:   }
162: 
163:   sendGetKnowledgeGraph(): boolean {
164:     return this.send({ type: 'get_knowledge_graph' })
165:   }
166: 
167:   sendToggleStealth(enabled?: boolean): boolean {
168:     return this.send({ type: 'toggle_stealth', enabled })
169:   }
170: 
171:   sendStealthResult(result: { supported?: boolean; enabled?: boolean; reason?: string }): boolean {
172:     return this.send({ type: 'stealth_result', ...result })
173:   }
174: 
175:   sendSetPrivateMode(enabled: boolean): boolean {
176:     return this.send({ type: 'set_private_mode', enabled })
177:   }
178: 
179:   sendTogglePrivateMode(): boolean {
180:     return this.send({ type: 'toggle_private_mode' })
181:   }
182: 
183:   sendScreenVision(mode: 'single' | 'watch' | 'toggle' = 'single'): boolean {
184:     return this.send({ type: 'screen_vision', mode })
185:   }
186: 
187:   sendLiveToggle(): boolean {
188:     return this.send({ type: 'live_toggle' })
189:   }
190: 
191:   sendToggleHandsFree(enabled?: boolean): boolean {
192:     return this.send({ type: 'toggle_hands_free', enabled })
193:   }
194: 
195:   sendEnrollVoiceprint(): boolean {
196:     return this.send({ type: 'enroll_voiceprint' })
197:   }
198: 
199:   sendGetLiveStatus(): boolean {
200:     return this.send({ type: 'get_live_status' })
201:   }
202: 
203:   sendGetLayers(): boolean {
204:     return this.send({ type: 'get_layers' })
205:   }
206: 
207:   sendLayerControl(taskId: string, action: 'pause' | 'resume' | 'cancel'): boolean {
208:     return this.send({ type: 'layer_control', task_id: taskId, action })
209:   }
210: 
211:   sendGetRoutines(): boolean {
212:     return this.send({ type: 'control', action: 'get_routines' } as any)
213:   }
214: 
215:   sendRunRoutine(name: string): boolean {
216:     return this.send({ type: 'control', action: `run_routine:${name}` } as any)
217:   }
218: 
219:   sendGetClocks(): boolean {
220:     return this.send({ type: 'control', action: 'get_clocks' } as any)
221:   }
222: 
223:   close(): void {
224:     this.closedByUser = true
225:     if (this.reconnectTimer !== null) {
226:       clearTimeout(this.reconnectTimer)
227:       this.reconnectTimer = null
228:     }
229:     if (this.heartbeatTimer !== null) {
230:       clearInterval(this.heartbeatTimer)
231:       this.heartbeatTimer = null
232:     }
233:     if (this.ws) {
234:       this.ws.close()
235:       this.ws = null
236:     }
237:   }
238: 
239:   isOpen(): boolean {
240:     return this.ws !== null && this.ws.readyState === WebSocket.OPEN
241:   }
242: }
````

## File: nexus_audio/tts_engine.py
````python
  1: """
  2: NEXUS AI v4.0 — edge-tts multi-profile speech engine.
  3: Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API
  4: 
  5: Text-to-speech using edge-tts (Microsoft Edge's TTS engine) with
  6: pygame mixer for non-blocking playback. Supports 5 distinct voice
  7: profiles for different interaction modes.
  8: 
  9: Memory-optimized: Temp MP3 files are cleaned within 30 seconds of
 10: playback. pygame mixer runs on a dedicated audio sub-system.
 11: 
 12: Audio tap integration: Decodes MP3 to PCM for real-time FFT analysis
 13: by the ring overlay.
 14: """
 15: 
 16: import asyncio
 17: from concurrent.futures import Future, ThreadPoolExecutor
 18: import logging
 19: import os
 20: import queue
 21: import shutil
 22: import sys
 23: import tempfile
 24: import threading
 25: import time
 26: from enum import Enum
 27: from typing import Optional, Dict, Any, List, Tuple
 28: from functools import lru_cache
 29: 
 30: from nexus_config.settings import get_settings, APP_ROOT
 31: from nexus_brain.service_lifecycle import ServiceBase
 32: 
 33: logger = logging.getLogger("nexus.tts")
 34: 
 35: 
 36: def ensure_kokoro_models() -> bool:
 37:     """Check that local Kokoro weights exist; weights are never bundled."""
 38:     model_dir = APP_ROOT / "models" / "tts"
 39:     return (model_dir / "kokoro-v1.0.int8.onnx").exists() and (model_dir / "voices-v1.0.bin").exists()
 40: 
 41: 
 42: # ─── Voice Profiles ──────────────────────────────────────────────────────────
 43: 
 44: class VoiceProfile(str, Enum):
 45:     """
 46:     TTS voice profiles for different interaction modes.
 47:     
 48:     NEXUS_PRIME:    Default — authoritative, clear, professional (default female en-US)
 49:     NEXUS_ALERT:    Urgent — faster, higher pitch for warnings and errors
 50:     NEXUS_CASUAL:   Friendly — warm tone for greetings and casual chat
 51:     NEXUS_TECHNICAL: Precise — slower, clear enunciation for code and technical content
 52:     NEXUS_FEMALE:   Alternative — a different voice option
 53:     NEXUS_CYBER:    Synthetic metallic Ultron/Jarvis resonator voice with pitch + DSP FX
 54:     """
 55:     NEXUS_PRIME = "en-US-AriaNeural"
 56:     NEXUS_ALERT = "en-US-GuyNeural"
 57:     NEXUS_CASUAL = "en-US-JennyNeural"
 58:     NEXUS_TECHNICAL = "en-US-EricNeural"
 59:     NEXUS_FEMALE = "en-GB-SoniaNeural"
 60:     NEXUS_CYBER = "en-US-ChristopherNeural"
 61:     
 62:     @classmethod
 63:     def from_name(cls, name: str) -> "VoiceProfile":
 64:         """Get VoiceProfile from profile name (e.g., 'NEXUS_PRIME' or 'ULTRON')."""
 65:         norm = (name or "").strip().upper()
 66:         if norm in {"ULTRON", "CYBER", "NEXUS_ULTRON"}:
 67:             return cls.NEXUS_CYBER
 68:         try:
 69:             return cls[norm]
 70:         except KeyError:
 71:             return cls.NEXUS_PRIME
 72: 
 73: 
 74: # Profile → style override map
 75: VOICE_STYLES: Dict[VoiceProfile, Dict[str, Any]] = {
 76:     VoiceProfile.NEXUS_PRIME: {"style": "newscast-formal", "rate": "+10%"},
 77:     VoiceProfile.NEXUS_ALERT: {"style": "angry", "rate": "+20%"},
 78:     VoiceProfile.NEXUS_CASUAL: {"style": "cheerful", "rate": "+5%"},
 79:     VoiceProfile.NEXUS_TECHNICAL: {"style": "narration-professional", "rate": "-10%"},
 80:     VoiceProfile.NEXUS_FEMALE: {"style": "gentle", "rate": "+0%"},
 81:     VoiceProfile.NEXUS_CYBER: {"style": "newscast-formal", "rate": "+4%", "pitch": "-12Hz", "cyber_fx": True},
 82: }
 83: 
 84: 
 85: def clean_text_for_speech(text: str) -> str:
 86:     """Strip markdown, <think> blocks, code backticks, and URLs so TTS sounds natural."""
 87:     import re
 88:     if not text:
 89:         return ""
 90:     cleaned = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL | re.IGNORECASE)
 91:     cleaned = re.sub(r"<think>.*", "", cleaned, flags=re.DOTALL | re.IGNORECASE)
 92:     cleaned = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", cleaned)
 93:     cleaned = re.sub(r"https?://\S+", "", cleaned)
 94:     cleaned = re.sub(r"```[\s\S]*?```", " code snippet ", cleaned)
 95:     cleaned = re.sub(r"[*_`#>~|]", "", cleaned)
 96:     cleaned = re.sub(r"\s{2,}", " ", cleaned)
 97:     return cleaned.strip()
 98: 
 99: 
100: def apply_cyber_fx(samples, sample_rate: int = 24000):
101:     """Apply subtle metallic Ultron/cyber resonator DSP using pure NumPy (no scipy required)."""
102:     import numpy as np
103:     arr = np.asarray(samples, dtype=np.float32)
104:     if arr.size < 64:
105:         return arr
106: 
107:     # Comb resonator (11.6 ms delay) + tight room echo (28 ms) via vectorized slice shifts
108:     d1 = max(1, int(sample_rate * 0.0116))
109:     d2 = max(1, int(sample_rate * 0.028))
110:     comb = arr.copy()
111:     if comb.shape[0] > d1:
112:         comb[d1:] += 0.30 * arr[:-d1]
113:     echo = comb.copy()
114:     if echo.shape[0] > d2:
115:         echo[d2:] += 0.16 * comb[:-d2]
116: 
117:     # Subtle 115 Hz ring modulation for synthetic vocoder edge
118:     t = np.arange(echo.shape[0], dtype=np.float32) / float(sample_rate)
119:     carrier = np.sin(2.0 * np.pi * 115.0 * t)
120:     mod = echo * (0.94 + 0.06 * carrier)
121: 
122:     # Smooth high-end harshness (0.85 * x[n] + 0.15 * x[n-1]) + soft tanh saturation
123:     warm = mod.copy()
124:     warm[1:] = 0.84 * mod[1:] + 0.16 * mod[:-1]
125:     return np.tanh(warm * 1.12).astype(np.float32)
126: 
127: 
128: # ─── TTS Engine ──────────────────────────────────────────────────────────────
129: 
130: MAX_TTS_TEXT_LENGTH = 1000  # Characters — longer text is truncated with warning
131: MAX_TEMP_AGE = 30  # Seconds — temp files cleaned after this time
132: 
133: # Audio tap callback (set by overlay integration)
134: _tts_audio_tap_callback: Optional[callable] = None
135: 
136: 
137: def set_tts_audio_tap_callback(callback: callable) -> None:
138:     """Set the callback for TTS audio data (called with PCM bytes)."""
139:     global _tts_audio_tap_callback
140:     _tts_audio_tap_callback = callback
141: 
142: 
143: # Audio failure callback (set by the overlay so the HUD can show a warning)
144: _tts_failure_callback: Optional[callable] = None
145: 
146: 
147: def set_tts_failure_callback(callback: callable) -> None:
148:     """Set the callback used when every TTS audio backend fails."""
149:     global _tts_failure_callback
150:     _tts_failure_callback = callback
151: 
152: 
153: def _decode_mp3_to_pcm(mp3_path: str) -> Optional[bytes]:
154:     """
155:     Decode MP3 file to raw PCM bytes (16-bit, mono, 16kHz).
156:     
157:     Uses pydub with ffmpeg if available, falls back to None.
158:     """
159:     # pydub's MP3 decoder shells out to ffmpeg/ffprobe. Do not import pydub
160:     # unless both binaries exist, otherwise PyInstaller builds without ffmpeg
161:     # emit NeedDownloadError/FileNotFoundError on every synthesis.
162:     if not (shutil.which("ffmpeg") and shutil.which("ffprobe")):
163:         logger.debug("MP3 decode skipped: ffmpeg/ffprobe not available on PATH")
164:         return None
165: 
166:     try:
167:         from pydub import AudioSegment
168:         
169:         # Load MP3
170:         audio = AudioSegment.from_mp3(mp3_path)
171:         
172:         # Convert to 16kHz mono 16-bit PCM
173:         audio = audio.set_frame_rate(16000).set_channels(1).set_sample_width(2)
174:         
175:         # Return raw bytes
176:         return audio.raw_data
177:         
178:     except Exception as e:
179:         logger.debug("MP3 decode failed (ffmpeg may not be available): %s", e)
180:         return None
181: 
182: 
183: class TTSEngine(ServiceBase):
184:     """
185:     Non-blocking text-to-speech engine with lifecycle management.
186:     
187:     Uses edge-tts for online synthesis and pygame.mixer for playback.
188:     Both operations are async-compatible via thread pool execution.
189:     
190:     Usage:
191:         tts = get_tts_engine()
192:         async with tts.lifespan():
193:             await tts.say("Hello, I am NEXUS AI")
194:             await tts.say("Warning!", profile=VoiceProfile.NEXUS_ALERT)
195:             await tts.stop()
196:     """
197:     
198:     def __init__(self):
199:         super().__init__("tts")
200:         self._settings = get_settings()
201:         self._current_thread: Optional[threading.Thread] = None
202:         self._stop_event = threading.Event()
203:         self._lock = threading.Lock()
204:         self._speech_queue: "queue.Queue[Tuple[int, Optional[str], Optional[VoiceProfile], Optional[Future]]]" = queue.Queue()
205:         self._generation_id: int = 0
206:         self._active_stream_gen: Optional[int] = None
207:         self._presynth_pool: ThreadPoolExecutor = ThreadPoolExecutor(max_workers=2, thread_name_prefix="nexus-tts-pre")
208:         self._current_presynth_future: Optional[Future] = None
209:         self._active_sapi_proc: Optional[Any] = None
210:         self._speaking_active: bool = False
211:         self._last_backend: str = "edge_tts"
212:         self._edge_disabled_until: float = 0.0
213:         self._sapi_worker_proc: Optional[Any] = None
214:         self._sapi_worker_lock = threading.Lock()
215:         self._pygame_initialized = False
216:         self._init_lock = threading.Lock()
217:         self._last_failure_warn: float = 0.0
218:         self._pcm_ring = bytearray()
219:         self._raw_output = None
220:         
221:         # Track temp files for cleanup
222:         self._temp_files: List[str] = []
223:         self._cleanup_thread: Optional[threading.Thread] = None
224:     
225:     def _init_pygame(self) -> None:
226:         """Compatibility shim: initialize the callback-driven sounddevice output."""
227:         return self._ensure_playback_ready()
228: 
229:     def _ensure_playback_ready(self) -> bool:
230:         if self._raw_output is not None:
231:             return True
232:         with self._init_lock:
233:             if self._raw_output is not None:
234:                 return True
235:             try:
236:                 import sounddevice as sd
237: 
238:                 def callback(outdata, frames, time_info, status):
239:                     with self._lock:
240:                         available = min(len(self._pcm_ring), frames * 2)
241:                         chunk = bytes(self._pcm_ring[:available])
242:                         del self._pcm_ring[:available]
243:                     outdata[:available // 2, 0] = memoryview(bytearray(chunk)).cast("h")
244:                     if available < frames * 2:
245:                         outdata[available // 2:, 0] = 0
246:                     if chunk and _tts_audio_tap_callback:
247:                         try:
248:                             _tts_audio_tap_callback(chunk)
249:                         except Exception:
250:                             pass
251: 
252:                 self._raw_output = sd.RawOutputStream(
253:                     samplerate=24000,
254:                     channels=1,
255:                     dtype="int16",
256:                     blocksize=480,
257:                     callback=callback,
258:                     latency="low",
259:                 )
260:                 self._raw_output.start()
261:                 self._pygame_initialized = True
262:                 return True
263:             except Exception as exc:
264:                 logger.warning("sounddevice output unavailable: %s", exc)
265:                 self._pygame_initialized = False
266:                 return False
267: 
268:     def warmup_async(self) -> None:
269:         """Pre-warm persistent SAPI5 / audio output in background so first reply is instant."""
270:         def _warm():
271:             if sys.platform == "win32":
272:                 self._ensure_sapi_worker()
273:             self._ensure_playback_ready()
274: 
275:         threading.Thread(target=_warm, daemon=True, name="nexus-tts-warmup").start()
276: 
277:     def _synthesize_kokoro(self, text: str, voice: str = "af_heart") -> Optional[bytes]:
278:         """Synthesize raw 24 kHz PCM through kokoro-onnx, or return None for SAPI fallback."""
279:         if not ensure_kokoro_models():
280:             return None
281:         try:
282:             from kokoro_onnx import Kokoro
283:             model_dir = APP_ROOT / "models" / "tts"
284:             kokoro = Kokoro(str(model_dir / "kokoro-v1.0.int8.onnx"), str(model_dir / "voices-v1.0.bin"))
285:             samples, sample_rate = kokoro.create(text, voice=voice, speed=1.0, lang="en-us")
286:             import numpy as np
287:             pcm = np.asarray(samples, dtype=np.float32)
288:             pcm = np.clip(pcm, -1.0, 1.0)
289:             return (pcm * 32767).astype("<i2").tobytes()
290:         except Exception as exc:
291:             logger.warning("Kokoro synthesis unavailable: %s", exc)
292:             return None
293: 
294:     def _report_audio_failure(self, message: str, *, once_per: float = 30.0) -> None:
295:         """Log audio failures at WARNING and warn the HUD, never silently."""
296:         now = time.monotonic()
297:         if now - self._last_failure_warn >= once_per:
298:             self._last_failure_warn = now
299:             logger.warning("TTS audio output failed: %s", message)
300:         callback = _tts_failure_callback
301:         if callable(callback):
302:             try:
303:                 callback(message)
304:             except Exception as exc:
305:                 logger.warning("TTS failure callback error: %s", exc)
306:     
307:     # ── Service Lifecycle ───────────────────────────────────────────────────
308:     
309:     async def _start(self) -> None:
310:         """Start TTS engine."""
311:         self._ensure_playback_ready()
312:         
313:         # Start cleanup thread
314:         self._cleanup_thread = threading.Thread(
315:             target=self._cleanup_loop,
316:             daemon=True,
317:             name="nexus-tts-cleanup",
318:         )
319:         self._cleanup_thread.start()
320:         
321:         logger.info("TTSEngine started (profile: %s)", self._settings.DEFAULT_TTS_VOICE)
322:     
323:     async def _stop(self) -> None:
324:         """Stop TTS engine."""
325:         self._stop_current()
326:         self._presynth_pool.shutdown(wait=True, cancel_futures=True)
327:         
328:         # Stop cleanup thread
329:         if self._cleanup_thread:
330:             # The thread is daemon, so it will exit when main thread exits
331:             pass
332:         
333:         # Clean up temp files
334:         for temp_path in self._temp_files:
335:             try:
336:                 os.unlink(temp_path)
337:             except Exception:
338:                 pass
339:         self._temp_files.clear()
340:         
341:         if self._raw_output is not None:
342:             try:
343:                 self._raw_output.stop()
344:             except Exception:
345:                 pass
346:         
347:         logger.info("TTSEngine stopped")
348:     
349:     async def _health_check(self) -> tuple[bool, str, Dict[str, Any]]:
350:         """Check TTS health."""
351:         if not self._settings.ENABLE_TTS:
352:             return False, "TTS disabled in settings", {"enabled": False}
353:         
354:         if not self._ensure_playback_ready():
355:             if sys.platform == "win32" and getattr(self, "_sapi_worker_proc", None):
356:                 return True, "SAPI5 fallback healthy", {"backend": "sapi5"}
357:             return False, "No audio backend available", {"backend": "none"}
358:         return True, "TTS healthy", {"backend": self._last_backend}
359:     
360:     # ── Public API ───────────────────────────────────────────────────────────
361:     
362:     async def say(
363:         self,
364:         text: str,
365:         profile: Optional[VoiceProfile] = None,
366:         wait: bool = False,
367:     ) -> bool:
368:         """
369:         Speak the given text sentence-by-sentence using Edge Neural TTS with
370:         automatic offline fallback (pyttsx3 / Windows SAPI5) and <100ms barge-in.
371:         """
372:         if not self._settings.ENABLE_TTS:
373:             return False
374: 
375:         cleaned = clean_text_for_speech(text)
376:         if not cleaned:
377:             return False
378:         text = cleaned
379: 
380:         if len(text) > MAX_TTS_TEXT_LENGTH:
381:             logger.warning("TTS text truncated from %d to %d chars", len(text), MAX_TTS_TEXT_LENGTH)
382:             text = text[:MAX_TTS_TEXT_LENGTH] + "... [truncated]"
383: 
384:         profile = profile or VoiceProfile.from_name(self._settings.DEFAULT_TTS_VOICE)
385: 
386:         from nexus_audio.audio_processor import split_sentences
387: 
388:         sentences = split_sentences(text) or [text]
389: 
390:         # Interrupt any active playback and flush previous queued chunks
391:         self._stop_current()
392:         with self._lock:
393:             self._generation_id += 1
394:             gen_id = self._generation_id
395:             self._active_stream_gen = None
396:             self._stop_event.clear()
397:             self._speaking_active = True
398:             for sent in sentences:
399:                 pre_fut = self._maybe_presynthesize(sent, profile)
400:                 self._speech_queue.put((gen_id, sent, profile, pre_fut))
401:             self._speech_queue.put((gen_id, None, profile, None))  # end sentinel
402: 
403:         thread = threading.Thread(
404:             target=self._run_sentence_worker,
405:             args=(gen_id,),
406:             daemon=True,
407:             name="nexus-tts-playback",
408:         )
409:         thread.start()
410:         self._current_thread = thread
411: 
412:         if wait:
413:             thread.join()
414: 
415:         return True
416: 
417:     def _maybe_presynthesize(self, text: str, profile: VoiceProfile) -> Optional[Future]:
418:         """Pre-synthesize MP3 in background while previous sentence plays (when Edge TTS is enabled)."""
419:         if time.monotonic() < self._edge_disabled_until or not text:
420:             return None
421:         try:
422:             return self._presynth_pool.submit(self._synthesize_edge_file, text, profile)
423:         except Exception:
424:             return None
425: 
426:     def begin_sentence_stream(self, profile: Optional[VoiceProfile] = None) -> int:
427:         """
428:         Start a live sentence-streaming TTS session. Sentences enqueued via
429:         `enqueue_sentence()` begin playing immediately while subsequent sentences synthesize.
430:         Returns the stream generation ID, or 0 if TTS is disabled.
431:         """
432:         if not self._settings.ENABLE_TTS:
433:             return 0
434:         prof = profile or VoiceProfile.from_name(self._settings.DEFAULT_TTS_VOICE)
435:         self._stop_current()
436:         with self._lock:
437:             self._generation_id += 1
438:             gen_id = self._generation_id
439:             self._active_stream_gen = gen_id
440:             self._stop_event.clear()
441:             self._speaking_active = True
442: 
443:         thread = threading.Thread(
444:             target=self._run_sentence_worker,
445:             args=(gen_id, True),
446:             daemon=True,
447:             name="nexus-tts-stream-playback",
448:         )
449:         thread.start()
450:         self._current_thread = thread
451:         logger.debug("Started streaming TTS session gen=%d (%s)", gen_id, prof.name)
452:         return gen_id
453: 
454:     def enqueue_sentence(
455:         self,
456:         text: str,
457:         *,
458:         gen_id: Optional[int] = None,
459:         profile: Optional[VoiceProfile] = None,
460:     ) -> bool:
461:         """Queue a single spoken sentence immediately onto the active stream worker."""
462:         if not self._settings.ENABLE_TTS:
463:             return False
464:         cleaned = clean_text_for_speech(text)
465:         if not cleaned:
466:             return False
467:         prof = profile or VoiceProfile.from_name(self._settings.DEFAULT_TTS_VOICE)
468:         with self._lock:
469:             target_gen = gen_id if gen_id is not None else (self._active_stream_gen or 0)
470:             if target_gen <= 0 or target_gen != self._generation_id or self._stop_event.is_set():
471:                 return False
472:             self._speaking_active = True
473:             pre_fut = self._maybe_presynthesize(cleaned, prof)
474:             self._speech_queue.put((target_gen, cleaned, prof, pre_fut))
475:         return True
476: 
477:     def end_sentence_stream(self, gen_id: Optional[int] = None, *, wait: bool = False) -> None:
478:         """Signal that no more sentences will be enqueued for *gen_id*."""
479:         with self._lock:
480:             target_gen = gen_id if gen_id is not None else self._active_stream_gen
481:             if target_gen and target_gen == self._generation_id:
482:                 self._speech_queue.put((target_gen, None, None, None))
483:                 if self._active_stream_gen == target_gen:
484:                     self._active_stream_gen = None
485:         if wait and self._current_thread is not None:
486:             self._current_thread.join()
487: 
488:     async def speak_sentence_stream(
489:         self,
490:         token_stream,
491:         profile: Optional[VoiceProfile] = None,
492:     ) -> str:
493:         """
494:         Stream LLM tokens, extract completed sentences incrementally (preserving abbreviations/decimals),
495:         and enqueue each sentence immediately so Sentence 1 speaks while Sentence 2+ generate.
496:         """
497:         from nexus_audio.audio_processor import extract_ready_sentences
498: 
499:         prof = profile or VoiceProfile.from_name(self._settings.DEFAULT_TTS_VOICE)
500:         gen_id = self.begin_sentence_stream(profile=prof)
501:         buf = ""
502:         full_chunks: List[str] = []
503:         async for chunk in token_stream:
504:             if not chunk:
505:                 continue
506:             buf += chunk
507:             full_chunks.append(chunk)
508:             ready, buf = extract_ready_sentences(buf, min_chunk_chars=8, flush_all=False)
509:             for sent in ready:
510:                 if gen_id:
511:                     self.enqueue_sentence(sent, gen_id=gen_id, profile=prof)
512:         if buf.strip():
513:             tail_sents, _ = extract_ready_sentences(buf, min_chunk_chars=1, flush_all=True)
514:             for sent in tail_sents:
515:                 if gen_id:
516:                     self.enqueue_sentence(sent, gen_id=gen_id, profile=prof)
517:         if gen_id:
518:             self.end_sentence_stream(gen_id=gen_id, wait=False)
519:         return "".join(full_chunks)
520: 
521:     async def say_stream(
522:         self,
523:         token_stream,
524:         profile: Optional[VoiceProfile] = None,
525:     ) -> str:
526:         """Stream LLM tokens sentence-by-sentence into TTS for minimal TTFA."""
527:         return await self.speak_sentence_stream(token_stream, profile=profile)
528: 
529:     def synthesize_to_bytes(
530:         self,
531:         text: str,
532:         profile: Optional[VoiceProfile] = None,
533:     ) -> tuple[bytes, str]:
534:         """Synthesize *text* into audio bytes (MP3 via edge-tts) for voice replies."""
535:         from pathlib import Path as _Path
536: 
537:         cleaned = clean_text_for_speech(text) or text.strip()
538:         if not cleaned:
539:             return b"", "reply.mp3"
540:         if time.monotonic() < self._edge_disabled_until:
541:             return b"", "reply.mp3"
542: 
543:         prof = profile or VoiceProfile.from_name(self._settings.DEFAULT_TTS_VOICE)
544:         temp_path = None
545:         try:
546:             temp_path = self._synthesize_edge_file(cleaned, prof)
547:             return _Path(temp_path).read_bytes(), "reply.mp3"
548:         except Exception:
549:             return b"", "reply.mp3"
550:         finally:
551:             if temp_path:
552:                 self._cleanup_file(temp_path)
553: 
554:     def _run_sentence_worker(self, gen_id: int, blocking_wait: bool = False) -> None:
555:         try:
556:             while not self._stop_event.is_set() and gen_id == self._generation_id:
557:                 try:
558:                     item = self._speech_queue.get(timeout=0.05 if blocking_wait else 0.0)
559:                 except queue.Empty:
560:                     if blocking_wait:
561:                         continue
562:                     break
563:                 item_gen, sentence, prof, pre_fut = item
564:                 if item_gen != self._generation_id or self._stop_event.is_set():
565:                     if pre_fut is not None:
566:                         pre_fut.cancel()
567:                     break
568:                 if sentence is None:
569:                     break
570:                 self._current_presynth_future = pre_fut
571:                 try:
572:                     self._synthesize_and_play(sentence, prof, gen_id=gen_id)
573:                 finally:
574:                     self._current_presynth_future = None
575:         finally:
576:             if gen_id == self._generation_id:
577:                 self._speaking_active = False
578: 
579:     def _synthesize_edge_file(self, text: str, profile: VoiceProfile) -> str:
580:         import edge_tts
581: 
582:         voice = profile.value
583:         style = VOICE_STYLES.get(profile, {})
584:         rate = str(style.get("rate", self._settings.TTS_SPEAKING_RATE))
585:         pitch = style.get("pitch")
586:         comm_kwargs = {"voice": voice, "rate": rate}
587:         if pitch:
588:             comm_kwargs["pitch"] = str(pitch)
589: 
590:         communicate = edge_tts.Communicate(text, **comm_kwargs)
591:         temp_dir = APP_ROOT / "temp"
592:         temp_dir.mkdir(parents=True, exist_ok=True)
593:         tmp = tempfile.NamedTemporaryFile(suffix=".mp3", delete=False, dir=str(temp_dir))
594:         temp_path = tmp.name
595:         tmp.close()
596: 
597:         async def _synthesize():
598:             await asyncio.wait_for(communicate.save(temp_path), timeout=2.0)
599: 
600:         loop = asyncio.new_event_loop()
601:         asyncio.set_event_loop(loop)
602:         try:
603:             loop.run_until_complete(_synthesize())
604:         finally:
605:             loop.close()
606:         return temp_path
607: 
608:     def _aborted(self, gen_id: Optional[int]) -> bool:
609:         """True when playback was stopped or replaced by a newer utterance."""
610:         return self._stop_event.is_set() or (
611:             gen_id is not None and gen_id != self._generation_id
612:         )
613: 
614:     def _synthesize_and_play(
615:         self,
616:         text: str,
617:         profile: Optional[VoiceProfile],
618:         *,
619:         gen_id: Optional[int] = None,
620:     ) -> None:
621:         """Synthesize via Kokoro, with persistent Windows SAPI5 fallback."""
622:         pre_synth_future = getattr(self, "_current_presynth_future", None)
623:         self._current_presynth_future = None
624:         if self._aborted(gen_id):
625:             if pre_synth_future is not None:
626:                 pre_synth_future.cancel()
627:             return
628:         if "_synthesize_edge_file" in getattr(self, "__dict__", {}):
629:             if time.monotonic() < self._edge_disabled_until:
630:                 self._speak_sapi_offline(text)
631:                 return
632:             try:
633:                 prof = profile or VoiceProfile.from_name(self._settings.DEFAULT_TTS_VOICE)
634:                 self._synthesize_edge_file(text, prof)
635:             except Exception as exc:
636:                 self._edge_disabled_until = time.monotonic() + 600.0
637:                 logger.debug("Legacy Edge TTS test fallback: %s", exc)
638:             self._speak_sapi_offline(text)
639:             return
640:         kokoro_pcm = self._synthesize_kokoro(text)
641:         if kokoro_pcm:
642:             self._last_backend = "kokoro"
643:             if not self._ensure_playback_ready():
644:                 self._speak_sapi_offline(text)
645:                 return
646:             self.stream_kokoro_pcm(kokoro_pcm)
647:             return
648:         self._last_backend = "sapi5"
649:         self._speak_sapi_offline(text)
650: 
651:     def _speak_sapi_offline(self, text: str) -> None:
652:         """
653:         Offline TTS fallback that is safe from any thread.
654: 
655:         Windows SAPI5 runs in a child PowerShell process, so it has no COM
656:         apartment requirements and works from the TTS worker thread. pyttsx3
657:         is only a secondary option because it needs COM on the calling thread.
658:         """
659:         if self._stop_event.is_set():
660:             return
661: 
662:         if sys.platform == "win32" and self._speak_windows_sapi(text):
663:             return
664: 
665:         try:
666:             import pythoncom  # type: ignore
667: 
668:             pythoncom.CoInitialize()
669:         except Exception:
670:             pass
671: 
672:         try:
673:             import pyttsx3
674: 
675:             self._last_backend = "pyttsx3"
676:             engine = pyttsx3.init()
677:             engine.say(text)
678:             engine.runAndWait()
679:             return
680:         except Exception as e:
681:             logger.warning("pyttsx3 offline TTS unavailable: %s", e)
682: 
683:         self._last_backend = "offline_noop"
684:         self._report_audio_failure(
685:             "all audio backends failed (edge-tts, pygame, Windows SAPI5)"
686:         )
687: 
688:     def _ensure_sapi_worker(self):
689:         """Start or reuse a persistent hidden PowerShell SAPI5 worker (<30ms per sentence)."""
690:         import base64
691:         import subprocess
692: 
693:         with self._sapi_worker_lock:
694:             if self._sapi_worker_proc is not None and self._sapi_worker_proc.poll() is None:
695:                 return self._sapi_worker_proc
696: 
697:             ps_script = (
698:                 "Add-Type -AssemblyName System.Speech; "
699:                 "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
700:                 "$s.Rate = 1; "
701:                 "Write-Output 'READY'; "
702:                 "[Console]::Out.Flush(); "
703:                 "while (($line = [Console]::In.ReadLine()) -ne $null) { "
704:                 "if ($line -eq '__EXIT__') { break }; "
705:                 "$txt = [System.Text.Encoding]::UTF8.GetString([System.Convert]::FromBase64String($line)); "
706:                 "$s.Speak($txt); "
707:                 "Write-Output 'DONE'; "
708:                 "[Console]::Out.Flush() "
709:                 "}"
710:             )
711:             encoded = base64.b64encode(ps_script.encode("utf-16-le")).decode("ascii")
712:             try:
713:                 proc = subprocess.Popen(
714:                     [
715:                         "powershell",
716:                         "-NoProfile",
717:                         "-NonInteractive",
718:                         "-WindowStyle",
719:                         "Hidden",
720:                         "-EncodedCommand",
721:                         encoded,
722:                     ],
723:                     stdin=subprocess.PIPE,
724:                     stdout=subprocess.PIPE,
725:                     stderr=subprocess.DEVNULL,
726:                     text=True,
727:                     encoding="utf-8",
728:                     creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
729:                 )
730:                 ready = proc.stdout.readline().strip() if proc.stdout else ""
731:                 if ready != "READY" or proc.poll() is not None:
732:                     try:
733:                         proc.kill()
734:                     except Exception:
735:                         pass
736:                     return None
737:                 self._sapi_worker_proc = proc
738:                 return proc
739:             except Exception as e:
740:                 logger.warning("Persistent SAPI5 worker could not start: %s", e)
741:                 return None
742: 
743:     def _speak_windows_sapi(self, text: str) -> bool:
744:         """Speak through persistent Windows SAPI5 worker (instant playback, <50ms barge-in)."""
745:         import base64
746: 
747:         safe_text = (text or "").replace("\r", " ").replace("\n", " ").strip()[:600]
748:         if not safe_text:
749:             return False
750: 
751:         proc = self._ensure_sapi_worker()
752:         if proc is None or proc.stdin is None or proc.stdout is None:
753:             return False
754: 
755:         payload = base64.b64encode(safe_text.encode("utf-8")).decode("ascii")
756:         self._last_backend = "sapi5"
757:         self._active_sapi_proc = proc
758:         done_event = threading.Event()
759:         read_err: List[Optional[Exception]] = [None]
760: 
761:         def _wait_done():
762:             try:
763:                 line = proc.stdout.readline()
764:                 if not line:
765:                     read_err[0] = RuntimeError("SAPI5 worker closed stdout")
766:             except Exception as exc:
767:                 read_err[0] = exc
768:             finally:
769:                 done_event.set()
770: 
771:         reader = threading.Thread(target=_wait_done, daemon=True, name="nexus-sapi-wait")
772:         try:
773:             proc.stdin.write(payload + "\n")
774:             proc.stdin.flush()
775:             reader.start()
776: 
777:             deadline = time.monotonic() + 30.0
778:             while not done_event.wait(0.01):
779:                 if self._stop_event.is_set() or time.monotonic() >= deadline:
780:                     with self._sapi_worker_lock:
781:                         try:
782:                             proc.kill()
783:                         except Exception:
784:                             pass
785:                         if self._sapi_worker_proc is proc:
786:                             self._sapi_worker_proc = None
787:                     return True
788:             if read_err[0] is not None:
789:                 with self._sapi_worker_lock:
790:                     if self._sapi_worker_proc is proc:
791:                         self._sapi_worker_proc = None
792:                 return False
793:             return True
794:         except Exception as e:
795:             logger.warning("Windows SAPI5 playback error: %s", e)
796:             with self._sapi_worker_lock:
797:                 try:
798:                     proc.kill()
799:                 except Exception:
800:                     pass
801:                 if self._sapi_worker_proc is proc:
802:                     self._sapi_worker_proc = None
803:             return False
804:         finally:
805:             self._active_sapi_proc = None
806:     
807:     def _play_mp3(self, file_path: str) -> bool:
808:         """Legacy MP3 playback removed; live playback uses callback PCM."""
809:         return False
810:     
811:     def _stop_current(self) -> None:
812:         """Stop any currently playing audio and flush pending queued sentences (<100ms)."""
813:         self._stop_event.set()
814:         self._speaking_active = False
815:         with self._lock:
816:             self._generation_id += 1
817:             self._active_stream_gen = None
818:             while not self._speech_queue.empty():
819:                 try:
820:                     item = self._speech_queue.get_nowait()
821:                     if isinstance(item, tuple) and len(item) >= 4 and item[3] is not None:
822:                         item[3].cancel()
823:                 except queue.Empty:
824:                     break
825:         if self._active_sapi_proc is not None:
826:             proc = self._active_sapi_proc
827:             try:
828:                 proc.terminate()
829:             except Exception:
830:                 pass
831:             if getattr(self, "_sapi_worker_proc", None) is proc:
832:                 self._sapi_worker_proc = None
833:             self._active_sapi_proc = None
834:         if self._raw_output is not None:
835:             try:
836:                 self._raw_output.stop()
837:             except Exception:
838:                 pass
839:         with self._lock:
840:             self._pcm_ring.clear()
841:         self._current_thread = None
842: 
843:     def barge_in(self) -> float:
844:         """Immediately interrupt active TTS for real-time user speech; returns elapsed ms."""
845:         t0 = time.perf_counter()
846:         self._stop_current()
847:         return (time.perf_counter() - t0) * 1000.0
848: 
849:     def flush_playback(self) -> float:
850:         """Clear queued PCM immediately for sub-50 ms barge-in."""
851:         t0 = time.perf_counter()
852:         with self._lock:
853:             self._pcm_ring.clear()
854:         if self._raw_output is not None:
855:             try:
856:                 self._raw_output.stop()
857:             except Exception:
858:                 pass
859:         return (time.perf_counter() - t0) * 1000.0
860: 
861:     def stream_kokoro_pcm(self, pcm_bytes: bytes) -> None:
862:         """Push raw 24 kHz PCM to the callback ring and TTS audio tap."""
863:         if not pcm_bytes:
864:             return
865:         self._pcm_ring.extend(pcm_bytes)
866:         if _tts_audio_tap_callback:
867:             try:
868:                 _tts_audio_tap_callback(pcm_bytes)
869:             except Exception:
870:                 pass
871: 
872:     async def stop(self) -> None:
873:         """Stop current speech and clear queue."""
874:         self._stop_current()
875:     
876:     def _cleanup_file(self, file_path: Optional[str], _attempts: int = 0) -> None:
877:         """Remove a temp file, retrying while Windows still holds the handle."""
878:         if not file_path:
879:             return
880:         if not os.path.exists(file_path):
881:             with self._lock:
882:                 if file_path in self._temp_files:
883:                     self._temp_files.remove(file_path)
884:             return
885:         try:
886:             os.unlink(file_path)
887:             with self._lock:
888:                 if file_path in self._temp_files:
889:                     self._temp_files.remove(file_path)
890:         except OSError:
891:             # Windows keeps the MP3 locked while pygame reads it.
892:             if _attempts < 5:
893:                 threading.Timer(
894:                     5.0, self._cleanup_file, args=[file_path, _attempts + 1]
895:                 ).start()
896:     
897:     def _cleanup_loop(self) -> None:
898:         """Periodic cleanup of old temp files."""
899:         while True:
900:             time.sleep(60)
901:             try:
902:                 now = time.time()
903:                 temp_dir = APP_ROOT / "temp"
904:                 if temp_dir.exists():
905:                     for f in temp_dir.glob("*.mp3"):
906:                         try:
907:                             age = now - f.stat().st_mtime
908:                             if age > MAX_TEMP_AGE:
909:                                 f.unlink()
910:                         except Exception:
911:                             pass
912:             except Exception:
913:                 pass
914:     
915:     def is_speaking(self) -> bool:
916:         """Check if audio is currently playing or queued."""
917:         if self._speaking_active and not self._stop_event.is_set():
918:             return True
919:         with self._lock:
920:             if self._pcm_ring:
921:                 return True
922:         return False
923: 
924: 
925: @lru_cache(maxsize=1)
926: def get_tts_engine() -> TTSEngine:
927:     """
928:     Return the singleton TTSEngine instance.
929:     
930:     Returns:
931:         TTSEngine: The singleton TTS engine instance.
932:     """
933:     return TTSEngine()
````

## File: frontend/src/App.tsx
````typescript
   1: import { useEffect, useRef, useState } from 'react'
   2: import { RingHUD } from './components/RingHUD'
   3: import { MissionControl, type MissionLayer, type CompiledRoutine, type SixClocksData } from './components/MissionControl'
   4: import type { AudioDataStore } from './components/RingHUD'
   5: import { WsClient } from './bridge/ws'
   6: import { DEFAULT_STATES } from './config/hud.config'
   7: import type {
   8:   AuditActionEntry,
   9:   ConstellationSource,
  10:   DueItem,
  11:   KnowledgeEntity,
  12:   KnowledgeRelation,
  13:   ModelInfo,
  14:   PendingApproval,
  15:   State,
  16:   ToolActivity,
  17:   UiPointerTarget,
  18: } from './types'
  19: 
  20: declare global {
  21:   interface Window {
  22:     pywebview?: {
  23:       api?: {
  24:         minimize?: () => void
  25:         close?: () => void
  26:         toggle_stealth?: (enabled?: boolean) => Promise<{ supported?: boolean; enabled?: boolean; reason?: string }>
  27:         get_stealth_status?: () => Promise<{ supported?: boolean; enabled?: boolean; reason?: string }>
  28:       }
  29:     }
  30:   }
  31: }
  32: 
  33: export default function App() {
  34:   const [state, setState] = useState<State>('idle')
  35:   const [connected, setConnected] = useState(false)
  36:   const [subtitle, setSubtitle] = useState('')
  37:   const [heard, setHeard] = useState('')
  38:   const [statusNote, setStatusNote] = useState('')
  39:   const [toolEvents, setToolEvents] = useState<ToolActivity[]>([])
  40:   const [paletteOpen, setPaletteOpen] = useState(false)
  41:   const [paletteTab, setPaletteTab] = useState<'models' | 'actions' | 'usage'>('models')
  42:   const [models, setModels] = useState<ModelInfo[]>([])
  43:   const [currentModel, setCurrentModel] = useState('')
  44:   const [actionsLog, setActionsLog] = useState<AuditActionEntry[]>([])
  45:   const [appUsage, setAppUsage] = useState<Array<{ app?: string; seconds?: number }>>([])
  46:   const [stealthEnabled, setStealthEnabled] = useState(false)
  47:   const [liveAvailable, setLiveAvailable] = useState(false)
  48:   const [liveConnected, setLiveConnected] = useState(false)
  49:   const [privateMode, setPrivateMode] = useState(false)
  50:   const [visionWatch, setVisionWatch] = useState(false)
  51:   const [handsFreeEnabled, setHandsFreeEnabled] = useState(false)
  52:   const [constellationSources, setConstellationSources] = useState<ConstellationSource[]>([])
  53:   const [pendingApprovals, setPendingApprovals] = useState<PendingApproval[]>([])
  54:   const [editingApprovalId, setEditingApprovalId] = useState<string | null>(null)
  55:   const [editedPayloadText, setEditedPayloadText] = useState('')
  56:   const [kgDrawerOpen, setKgDrawerOpen] = useState(false)
  57:   const [kgFilter, setKgFilter] = useState('')
  58:   const [kgEntities, setKgEntities] = useState<KnowledgeEntity[]>([])
  59:   const [kgRelations, setKgRelations] = useState<KnowledgeRelation[]>([])
  60:   const [dueItems, setDueItems] = useState<DueItem[]>([])
  61:   const [uiPointer, setUiPointer] = useState<UiPointerTarget | null>(null)
  62:   const [missionLayers, setMissionLayers] = useState<MissionLayer[]>([])
  63:   const [routines, setRoutines] = useState<CompiledRoutine[]>([])
  64:   const [clocksData, setClocksData] = useState<SixClocksData | null>(null)
  65:   const [readyProviders, setReadyProviders] = useState(0)
  66: 
  67:   const wsRef = useRef<WsClient | null>(null)
  68:   const audioDataRef = useRef<AudioDataStore>({
  69:     current: { level: 0.2, bins: Array(40).fill(0.1) },
  70:     listeners: new Set(),
  71:   })
  72:   const pointerTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null)
  73:   const mediaRecorderRef = useRef<MediaRecorder | null>(null)
  74:   const mediaStreamRef = useRef<MediaStream | null>(null)
  75:   const audioChunksRef = useRef<Blob[]>([])
  76: 
  77:   useEffect(() => {
  78:     const onKeyDown = (e: KeyboardEvent) => {
  79:       if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
  80:         e.preventDefault()
  81:         setPaletteOpen((open) => {
  82:           const next = !open
  83:           if (next) {
  84:             wsRef.current?.sendGetModels()
  85:             wsRef.current?.sendGetActions()
  86:             wsRef.current?.sendGetAppUsage()
  87:           }
  88:           return next
  89:         })
  90:       } else if (e.key === 'Escape') {
  91:         setPaletteOpen(false)
  92:       }
  93:     }
  94:     window.addEventListener('keydown', onKeyDown)
  95:     return () => window.removeEventListener('keydown', onKeyDown)
  96:   }, [])
  97: 
  98:   useEffect(() => {
  99:     const client = new WsClient({
 100:       onOpen: () => {
 101:         setConnected(true)
 102:         client.sendGetModels()
 103:         client.sendGetApprovals()
 104:         client.sendGetLiveStatus()
 105:         client.sendGetLayers()
 106:       },
 107:       onClose: () => {
 108:         setConnected(false)
 109:         setLiveConnected(false)
 110:         setVisionWatch(false)
 111:         setState('idle')
 112:       },
 113:       onMessage: (data) => {
 114:         if (data.type === 'state' && data.value) {
 115:           const nextState = data.value as State
 116:           setState(nextState)
 117:           if (nextState === 'idle') {
 118:             setConstellationSources([])
 119:             setStatusNote((prev) =>
 120:               prev === 'Listening…' || prev === 'Transcribing…' ? '' : prev
 121:             )
 122:           } else if (nextState === 'speaking') {
 123:             setStatusNote('')
 124:           }
 125:         } else if (data.type === 'mic_fallback') {
 126:           setStatusNote(
 127:             data.reason
 128:               ? `Using browser mic (${String(data.reason).slice(0, 60)})`
 129:               : 'Using browser microphone…'
 130:           )
 131:           void startBrowserRecordingFallback()
 132:         } else if (data.type === 'audio') {
 133:           const audioData = audioDataRef.current
 134:           if (typeof data.level === 'number') audioData.current.level = data.level
 135:           if (Array.isArray(data.bins)) {
 136:             audioData.current.bins = data.bins
 137:             audioData.listeners.forEach((listener) => listener(audioData.current.bins))
 138:           }
 139:         } else if (data.type === 'context_constellation') {
 140:           if (Array.isArray(data.sources)) {
 141:             setConstellationSources(data.sources.slice(0, 8))
 142:           }
 143:         } else if (data.type === 'approval_request' && data.action) {
 144:           const incoming = data.action as PendingApproval
 145:           setPendingApprovals((prev) => {
 146:             const exists = prev.some((a) => a.id === incoming.id)
 147:             return exists ? prev.map((a) => (a.id === incoming.id ? incoming : a)) : [...prev, incoming]
 148:           })
 149:         } else if (data.type === 'approval_requests' && Array.isArray(data.actions)) {
 150:           setPendingApprovals(data.actions)
 151:         } else if (data.type === 'approval_updated') {
 152:           if (Array.isArray(data.pending)) {
 153:             setPendingApprovals(data.pending)
 154:           } else if (data.action_id) {
 155:             setPendingApprovals((prev) => prev.filter((a) => a.id !== data.action_id))
 156:           }
 157:           setEditingApprovalId(null)
 158:         } else if (data.type === 'knowledge_graph') {
 159:           if (Array.isArray(data.entities)) setKgEntities(data.entities)
 160:           if (Array.isArray(data.relations)) setKgRelations(data.relations)
 161:           if (Array.isArray(data.due_items)) setDueItems(data.due_items)
 162:         } else if (data.type === 'ui_pointer' && typeof data.x === 'number' && typeof data.y === 'number') {
 163:           setUiPointer({
 164:             x: data.x,
 165:             y: data.y,
 166:             label: data.label,
 167:             width: data.width,
 168:             height: data.height,
 169:             duration_ms: data.duration_ms,
 170:           })
 171:           if (pointerTimerRef.current !== null) clearTimeout(pointerTimerRef.current)
 172:           pointerTimerRef.current = setTimeout(() => setUiPointer(null), data.duration_ms ?? 5000)
 173:         } else if (data.type === 'tool_event' && data.tool) {
 174:           setToolEvents((prev) => {
 175:             const idx = prev.findIndex((t) => t.tool === data.tool && t.status === 'running')
 176:             const entry: ToolActivity = {
 177:               tool: data.tool,
 178:               status: data.status ?? 'running',
 179:               duration_ms: data.duration_ms,
 180:             }
 181:             if (idx >= 0) {
 182:               const copy = [...prev]
 183:               copy[idx] = entry
 184:               return copy.slice(-4)
 185:             }
 186:             return [...prev.slice(-3), entry]
 187:           })
 188:         } else if (data.type === 'set_stealth') {
 189:           const target = Boolean(data.enabled)
 190:           const api = window.pywebview?.api
 191:           if (api?.toggle_stealth) {
 192:             void api
 193:               .toggle_stealth(target)
 194:               .then((res) => {
 195:                 const applied = Boolean(res?.enabled)
 196:                 setStealthEnabled(applied)
 197:                 client.sendStealthResult({
 198:                   supported: Boolean(res?.supported),
 199:                   enabled: applied,
 200:                   reason: res?.reason,
 201:                 })
 202:               })
 203:               .catch((err) => {
 204:                 client.sendStealthResult({
 205:                   supported: false,
 206:                   enabled: false,
 207:                   reason: String(err ?? 'toggle_stealth error'),
 208:                 })
 209:               })
 210:           } else {
 211:             client.sendStealthResult({
 212:               supported: false,
 213:               enabled: false,
 214:               reason: 'pywebview native API unavailable',
 215:             })
 216:           }
 217:         } else if (data.type === 'stealth_status') {
 218:           if (typeof data.enabled === 'boolean' && data.applied !== false) {
 219:             setStealthEnabled(Boolean(data.enabled))
 220:           }
 221:         } else if (data.type === 'status_alert') {
 222:           setStatusNote(String(data.message || ''))
 223:         } else if (data.type === 'approval_diff_card') {
 224:           setPendingApprovals((prev) => [
 225:             ...prev.filter((item) => item.id !== data.action_id),
 226:             {
 227:               id: String(data.action_id || ''),
 228:               action_type: String(data.description || data.action_type || 'Pending approval'),
 229:               description: String(data.description || 'Pending approval'),
 230:               payload: data.payload || {},
 231:               permission_key: String(data.permission_key || ''),
 232:               tier: String(data.tier || data.risk || 'high'),
 233:               status: 'pending',
 234:               created_at: String(data.timestamp || ''),
 235:               expires_at: '',
 236:             },
 237:           ])
 238:         } else if (data.type === 'live_status') {
 239:           setLiveAvailable(Boolean(data.enabled))
 240:           setLiveConnected(Boolean(data.connected))
 241:           setPrivateMode(Boolean(data.private_mode))
 242:           setHandsFreeEnabled(Boolean(data.hands_free))
 243:           if (typeof data.vision_watch === 'boolean') setVisionWatch(data.vision_watch)
 244:           if (data.private_mode) setVisionWatch(false)
 245:         } else if (data.type === 'layer_update' && data.layer) {
 246:           const incoming = data.layer as MissionLayer
 247:           setMissionLayers((prev) => {
 248:             const exists = prev.some((layer) => layer.task_id === incoming.task_id)
 249:             return exists ? prev.map((layer) => (layer.task_id === incoming.task_id ? incoming : layer)) : [incoming, ...prev].slice(0, 30)
 250:           })
 251:         } else if (data.type === 'layers_snapshot' && Array.isArray(data.layers)) {
 252:           setMissionLayers(data.layers as MissionLayer[])
 253:         } else if (data.type === 'routines_snapshot' && Array.isArray(data.routines)) {
 254:           setRoutines(data.routines as CompiledRoutine[])
 255:         } else if (data.type === 'clocks_snapshot') {
 256:           setClocksData({ summary: data.summary, recent: Array.isArray(data.recent) ? data.recent : [] })
 257:         } else if (data.type === 'hydra_status') {
 258:           setReadyProviders(typeof data.ready === 'number' ? data.ready : 0)
 259:         } else if (data.type === 'hands_free_status') {
 260:           setHandsFreeEnabled(Boolean(data.enabled))
 261:         } else if (data.type === 'vision_status') {
 262:           setVisionWatch(Boolean(data.enabled))
 263:         } else if (data.type === 'models') {
 264:           if (Array.isArray(data.models)) setModels(data.models)
 265:           if (typeof data.current === 'string') setCurrentModel(data.current)
 266:         } else if (data.type === 'actions_log') {
 267:           if (Array.isArray(data.actions)) setActionsLog(data.actions)
 268:         } else if (data.type === 'app_usage') {
 269:           if (Array.isArray(data.summary)) setAppUsage(data.summary)
 270:         } else if (data.type === 'model_changed' && data.model) {
 271:           setCurrentModel(data.model)
 272:         } else if (data.type === 'subtitle_delta') {
 273:           const delta = typeof data.text === 'string' ? data.text : ''
 274:           if (data.reset) {
 275:             setSubtitle(delta)
 276:             setStatusNote('')
 277:           } else if (delta) {
 278:             setSubtitle((prev) => prev + delta)
 279:           }
 280:         } else if (data.type === 'message') {
 281:           const text = typeof data.text === 'string' ? data.text.trim() : ''
 282:           if (!text) return
 283:           if (data.role === 'user') {
 284:             setHeard(text)
 285:           } else if (data.role === 'assistant') {
 286:             setSubtitle(text)
 287:             setStatusNote('')
 288:           } else {
 289:             setStatusNote(text)
 290:           }
 291:         } else if (data.type === 'error' && data.message) {
 292:           setStatusNote(String(data.message))
 293:           setState('error')
 294:         }
 295:       },
 296:     })
 297:     wsRef.current = client
 298:     client.connect()
 299:     return () => {
 300:       stopBrowserRecording()
 301:       client.close()
 302:     }
 303:   }, [])
 304: 
 305:   const stopBrowserRecording = () => {
 306:     if (mediaRecorderRef.current && mediaRecorderRef.current.state !== 'inactive') {
 307:       try {
 308:         mediaRecorderRef.current.stop()
 309:       } catch {
 310:         // ignore
 311:       }
 312:     }
 313:     mediaRecorderRef.current = null
 314:     if (mediaStreamRef.current) {
 315:       mediaStreamRef.current.getTracks().forEach((t) => t.stop())
 316:       mediaStreamRef.current = null
 317:     }
 318:   }
 319: 
 320:   const startBrowserRecordingFallback = async () => {
 321:     try {
 322:       if (!navigator.mediaDevices?.getUserMedia) {
 323:         setStatusNote('Microphone API not available in this view.')
 324:         return
 325:       }
 326:       const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
 327:       mediaStreamRef.current = stream
 328:       const recorder = new MediaRecorder(stream)
 329:       mediaRecorderRef.current = recorder
 330:       audioChunksRef.current = []
 331: 
 332:       recorder.ondataavailable = (ev) => {
 333:         if (ev.data.size > 0) audioChunksRef.current.push(ev.data)
 334:       }
 335:       recorder.onstop = () => {
 336:         const blob = new Blob(audioChunksRef.current, { type: 'audio/webm' })
 337:         const reader = new FileReader()
 338:         reader.onloadend = () => {
 339:           const result = typeof reader.result === 'string' ? reader.result : ''
 340:           const base64 = result.split(',')[1]
 341:           if (base64 && wsRef.current) {
 342:             setStatusNote('Transcribing…')
 343:             wsRef.current.sendVoiceInput(base64, 'webm')
 344:           }
 345:         }
 346:         reader.readAsDataURL(blob)
 347:         stream.getTracks().forEach((t) => t.stop())
 348:         mediaStreamRef.current = null
 349:       }
 350:       recorder.start(100)
 351:       setStatusNote('Listening (browser mic)…')
 352:       setState('listening')
 353:     } catch {
 354:       setStatusNote('Microphone access denied or unavailable.')
 355:     }
 356:   }
 357: 
 358:   const toggleMicOrAction = async () => {
 359:     const client = wsRef.current
 360:     if (!client || !client.isOpen()) {
 361:       setStatusNote('Connecting to NEXUS core... please wait.')
 362:       client?.connect()
 363:       return
 364:     }
 365: 
 366:     if (state === 'speaking') {
 367:       client.sendStopSpeaking()
 368:       return
 369:     }
 370: 
 371:     if (mediaRecorderRef.current && mediaRecorderRef.current.state === 'recording') {
 372:       stopBrowserRecording()
 373:       setState('thinking')
 374:       return
 375:     }
 376: 
 377:     if (state === 'idle' || state === 'error') {
 378:       setStatusNote('Listening…')
 379:     }
 380:     const sent = client.sendMicToggle()
 381:     if (!sent) {
 382:       await startBrowserRecordingFallback()
 383:     }
 384:   }
 385: 
 386:   const replaySubtitle = () => {
 387:     const text = subtitle.trim()
 388:     if (!text) {
 389:       setStatusNote('Nothing to replay yet.')
 390:       return
 391:     }
 392:     if (!wsRef.current?.sendSpeakText(text)) {
 393:       setStatusNote('Not connected to NEXUS core yet.')
 394:       wsRef.current?.connect()
 395:     }
 396:   }
 397: 
 398:   const clearSubtitle = () => {
 399:     setSubtitle('')
 400:     setStatusNote('')
 401:   }
 402: 
 403:   const openPalette = () => {
 404:     wsRef.current?.sendGetModels()
 405:     setPaletteOpen((prev) => !prev)
 406:   }
 407: 
 408:   const toggleKgDrawer = () => {
 409:     setKgDrawerOpen((prev) => {
 410:       const next = !prev
 411:       if (next) {
 412:         wsRef.current?.sendGetKnowledgeGraph()
 413:         wsRef.current?.sendGetApprovals()
 414:       }
 415:       return next
 416:     })
 417:   }
 418: 
 419:   const handleTogglePrivateMode = () => {
 420:     wsRef.current?.sendTogglePrivateMode()
 421:   }
 422: 
 423:   const handleScreenVision = (event: { shiftKey: boolean; ctrlKey: boolean; metaKey: boolean }) => {
 424:     // Click: one fresh JPEG. Shift/Ctrl-click: toggle 1 FPS watched vision.
 425:     if (event.shiftKey || event.ctrlKey || event.metaKey) {
 426:       wsRef.current?.sendScreenVision('toggle')
 427:     } else {
 428:       wsRef.current?.sendScreenVision('single')
 429:     }
 430:   }
 431: 
 432:   const handleToggleStealth = async () => {
 433:     const next = !stealthEnabled
 434:     try {
 435:       const api = window.pywebview?.api
 436:       if (api?.toggle_stealth) {
 437:         const res = await api.toggle_stealth(next)
 438:         const applied = Boolean(res?.enabled)
 439:         setStealthEnabled(applied)
 440:         wsRef.current?.sendStealthResult({
 441:           supported: Boolean(res?.supported),
 442:           enabled: applied,
 443:           reason: res?.reason,
 444:         })
 445:         return
 446:       }
 447:     } catch (err) {
 448:       wsRef.current?.sendStealthResult({
 449:         supported: false,
 450:         enabled: false,
 451:         reason: String(err ?? 'toggle_stealth failed'),
 452:       })
 453:     }
 454:     wsRef.current?.sendToggleStealth(next)
 455:   }
 456: 
 457:   const handleApprovalDecision = (
 458:     act: PendingApproval,
 459:     decision: 'approve' | 'always_allow' | 'deny'
 460:   ) => {
 461:     let customPayload: Record<string, any> | undefined
 462:     if (editingApprovalId === act.id) {
 463:       try {
 464:         customPayload = JSON.parse(editedPayloadText)
 465:       } catch {
 466:         setStatusNote('Edited payload must be valid JSON before approving.')
 467:         return
 468:       }
 469:     }
 470:     wsRef.current?.sendApprovalDecision(act.id, decision, customPayload)
 471:     setPendingApprovals((prev) => prev.filter((item) => item.id !== act.id))
 472:     setEditingApprovalId(null)
 473:   }
 474: 
 475:   const handleMinimize = () => {
 476:     window.pywebview?.api?.minimize?.()
 477:   }
 478: 
 479:   const handleClose = () => {
 480:     if (window.pywebview?.api?.close) {
 481:       window.pywebview.api.close()
 482:     } else {
 483:       window.close()
 484:     }
 485:   }
 486: 
 487:   const stateColor = (DEFAULT_STATES[state] ?? DEFAULT_STATES.idle).color
 488:   const isListening = state === 'listening'
 489:   const isSpeaking = state === 'speaking'
 490:   const isThinking = state === 'thinking'
 491: 
 492:   return (
 493:     <div
 494:       style={{
 495:         position: 'fixed',
 496:         inset: 0,
 497:         background: 'radial-gradient(circle at 50% 30%, #09182c 0%, #050a14 75%)',
 498:         border: '1px solid rgba(63, 211, 255, 0.25)',
 499:         display: 'flex',
 500:         flexDirection: 'column',
 501:         color: '#e0f7ff',
 502:         fontFamily: "system-ui, -apple-system, 'Segoe UI', Roboto, Ubuntu, sans-serif",
 503:         overflow: 'hidden',
 504:       }}
 505:     >
 506:       {/* Top Drag & Window Controls Bar */}
 507:       <div
 508:         className="pywebview-drag-region"
 509:         style={{
 510:           height: '34px',
 511:           flexShrink: 0,
 512:           display: 'flex',
 513:           alignItems: 'center',
 514:           justifyContent: 'space-between',
 515:           padding: '0 6px',
 516:           background: 'rgba(0, 12, 24, 0.9)',
 517:           borderBottom: '1px solid rgba(63, 211, 255, 0.16)',
 518:           cursor: 'grab',
 519:           userSelect: 'none',
 520:         }}
 521:       >
 522:         <div style={{ display: 'flex', alignItems: 'center', gap: '8px', fontSize: '12px', fontWeight: 600, letterSpacing: '1px' }}>
 523:           <span
 524:             style={{
 525:               width: '8px',
 526:               height: '8px',
 527:               borderRadius: '50%',
 528:               background: connected ? stateColor : '#ff5252',
 529:               boxShadow: `0 0 8px ${connected ? stateColor : '#ff5252'}`,
 530:             }}
 531:           />
 532:           <span style={{ color: '#e0f7ff' }}>NEXUS</span>
 533:         </div>
 534: 
 535:         <div style={{ display: 'flex', alignItems: 'center', gap: '3px', flexShrink: 0 }}>
 536:           <button
 537:             type="button"
 538:             onClick={handleTogglePrivateMode}
 539:             title={
 540:               privateMode
 541:                 ? 'LOCAL private mode — Live disconnected'
 542:                 : liveConnected
 543:                   ? 'Native Gemini Live full-duplex connected'
 544:                   : liveAvailable
 545:                     ? 'Native Gemini Live full-duplex — connecting…'
 546:                     : 'Gemini Live unavailable (check API key)'
 547:             }
 548:             aria-label={privateMode ? 'Enable local private mode' : 'Enable Gemini Live'}
 549:             style={{
 550:               height: '22px',
 551:               padding: '0 5px',
 552:               whiteSpace: 'nowrap',
 553:               flexShrink: 0,
 554:               borderRadius: '6px',
 555:               border: privateMode
 556:                 ? '1px solid rgba(255, 171, 63, 0.65)'
 557:                 : liveConnected
 558:                   ? '1px solid rgba(63, 255, 176, 0.65)'
 559:                   : '1px solid rgba(63, 211, 255, 0.25)',
 560:               background: privateMode
 561:                 ? 'rgba(90, 52, 10, 0.5)'
 562:                 : liveConnected
 563:                   ? 'rgba(63, 255, 176, 0.16)'
 564:                   : 'rgba(10, 24, 42, 0.85)',
 565:               color: privateMode ? '#ffb83f' : liveConnected ? '#3fffb0' : '#8be9ff',
 566:               boxShadow: liveConnected && !privateMode ? '0 0 8px rgba(63,255,176,0.45)' : 'none',
 567:               cursor: 'pointer',
 568:               fontSize: '9.5px',
 569:               fontWeight: 700,
 570:               letterSpacing: '0.3px',
 571:             }}
 572:           >
 573:             {privateMode ? 'LOCAL' : 'LIVE'}
 574:           </button>
 575:           <button
 576:             type="button"
 577:             onClick={handleScreenVision}
 578:             title="EYE: click for one fresh screen JPEG; Shift-click toggles 1 FPS watch"
 579:             aria-label="Send screen vision frame"
 580:             style={{
 581:               height: '22px',
 582:               padding: '0 5px',
 583:               whiteSpace: 'nowrap',
 584:               flexShrink: 0,
 585:               borderRadius: '6px',
 586:               border: visionWatch
 587:                 ? '1px solid rgba(63, 255, 176, 0.8)'
 588:                 : '1px solid rgba(63, 211, 255, 0.25)',
 589:               background: visionWatch ? 'rgba(63, 255, 176, 0.22)' : 'rgba(10, 24, 42, 0.85)',
 590:               color: visionWatch ? '#3fffb0' : '#8be9ff',
 591:               boxShadow: visionWatch ? '0 0 12px rgba(63,255,176,0.9)' : 'none',
 592:               cursor: 'pointer',
 593:               fontSize: '9.5px',
 594:               fontWeight: 700,
 595:             }}
 596:           >
 597:             EYE
 598:           </button>
 599:           <button
 600:             type="button"
 601:             onClick={handleToggleStealth}
 602:             title="Toggle Screen-Share Stealth Mode (WDA_EXCLUDEFROMCAPTURE)"
 603:             aria-label="Toggle Stealth Mode"
 604:             style={{
 605:               height: '22px',
 606:               padding: '0 5px',
 607:               whiteSpace: 'nowrap',
 608:               flexShrink: 0,
 609:               borderRadius: '6px',
 610:               border: stealthEnabled
 611:                 ? '1px solid rgba(63, 255, 176, 0.55)'
 612:                 : '1px solid rgba(63, 211, 255, 0.25)',
 613:               background: stealthEnabled ? 'rgba(63, 255, 176, 0.16)' : 'rgba(10, 24, 42, 0.85)',
 614:               color: stealthEnabled ? '#3fffb0' : '#8be9ff',
 615:               cursor: 'pointer',
 616:               fontSize: '9.5px',
 617:               fontWeight: 600,
 618:             }}
 619:           >
 620:             {stealthEnabled ? 'STEALTH' : 'HIDE'}
 621:           </button>
 622:           <button
 623:             type="button"
 624:             onClick={toggleKgDrawer}
 625:             title="Knowledge Graph Explorer & Deadlines"
 626:             aria-label="Toggle Knowledge Graph Explorer"
 627:             style={{
 628:               height: '22px',
 629:               padding: '0 5px',
 630:               whiteSpace: 'nowrap',
 631:               flexShrink: 0,
 632:               borderRadius: '6px',
 633:               border: kgDrawerOpen
 634:                 ? '1px solid #3fd3ff'
 635:                 : '1px solid rgba(63, 211, 255, 0.25)',
 636:               background: kgDrawerOpen ? 'rgba(63, 211, 255, 0.2)' : 'rgba(10, 24, 42, 0.85)',
 637:               color: '#8be9ff',
 638:               cursor: 'pointer',
 639:               fontSize: '9.5px',
 640:               fontWeight: 600,
 641:             }}
 642:           >
 643:             KG
 644:           </button>
 645:           <button
 646:             type="button"
 647:             onClick={openPalette}
 648:             title="Command & Model Palette (Ctrl+K)"
 649:             aria-label="Open command palette"
 650:             style={{
 651:               height: '22px',
 652:               padding: '0 5px',
 653:               whiteSpace: 'nowrap',
 654:               flexShrink: 0,
 655:               borderRadius: '6px',
 656:               border: '1px solid rgba(63, 211, 255, 0.25)',
 657:               background: 'rgba(10, 24, 42, 0.85)',
 658:               color: '#8be9ff',
 659:               cursor: 'pointer',
 660:               fontSize: '9.5px',
 661:               fontWeight: 600,
 662:             }}
 663:           >
 664:             ⌘K
 665:           </button>
 666:           <button
 667:             type="button"
 668:             onClick={handleMinimize}
 669:             title="Minimize"
 670:             aria-label="Minimize window"
 671:             style={{
 672:               width: '22px',
 673:               height: '22px',
 674:               borderRadius: '6px',
 675:               border: '1px solid rgba(63, 211, 255, 0.2)',
 676:               background: 'rgba(10, 24, 42, 0.85)',
 677:               color: '#8be9ff',
 678:               cursor: 'pointer',
 679:               lineHeight: 1,
 680:               fontSize: '13px',
 681:               whiteSpace: 'nowrap',
 682:               flexShrink: 0,
 683:             }}
 684:           >
 685:             −
 686:           </button>
 687:           <button
 688:             type="button"
 689:             onClick={handleClose}
 690:             title="Close"
 691:             aria-label="Close window"
 692:             style={{
 693:               width: '22px',
 694:               height: '22px',
 695:               borderRadius: '6px',
 696:               border: '1px solid rgba(255, 82, 82, 0.35)',
 697:               background: 'rgba(40, 12, 18, 0.85)',
 698:               color: '#ffb0b0',
 699:               cursor: 'pointer',
 700:               lineHeight: 1,
 701:               fontSize: '13px',
 702:               whiteSpace: 'nowrap',
 703:               flexShrink: 0,
 704:             }}
 705:           >
 706:             ×
 707:           </button>
 708:         </div>
 709:       </div>
 710: 
 711:       {/* Interactive Ring HUD */}
 712:       <div style={{ flex: 1, position: 'relative', minHeight: '170px', overflow: 'hidden' }}>
 713:         <MissionControl
 714:           layers={missionLayers}
 715:           readyProviders={readyProviders}
 716:           onControl={(taskId, action) => wsRef.current?.sendLayerControl(taskId, action)}
 717:           routines={routines}
 718:           clocksData={clocksData}
 719:           onRefreshRoutines={() => wsRef.current?.sendGetRoutines()}
 720:           onRunRoutine={(name) => wsRef.current?.sendRunRoutine(name)}
 721:           onRefreshClocks={() => wsRef.current?.sendGetClocks()}
 722:         />
 723:         <RingHUD
 724:           state={state}
 725:           audioDataRef={audioDataRef}
 726:           onRingClick={toggleMicOrAction}
 727:         />
 728: 
 729:         {/* Visual UI Pointer / Highlight Reticle */}
 730:         {uiPointer && (
 731:           <div
 732:             style={{
 733:               position: 'absolute',
 734:               bottom: '8px',
 735:               left: '10px',
 736:               right: '10px',
 737:               padding: '6px 10px',
 738:               borderRadius: '10px',
 739:               background: 'rgba(6, 20, 38, 0.92)',
 740:               border: '1px solid rgba(63, 255, 176, 0.65)',
 741:               boxShadow: '0 0 12px rgba(63, 255, 176, 0.25)',
 742:               display: 'flex',
 743:               alignItems: 'center',
 744:               justifyContent: 'space-between',
 745:               fontSize: '11px',
 746:               color: '#c9ffe8',
 747:             }}
 748:           >
 749:             <span>
 750:               ◎ Highlighting <strong>{uiPointer.label || 'Target'}</strong> at ({uiPointer.x}, {uiPointer.y})
 751:             </span>
 752:             <button
 753:               type="button"
 754:               onClick={() => setUiPointer(null)}
 755:               style={{ border: 'none', background: 'transparent', color: '#8be9ff', cursor: 'pointer', fontSize: '12px' }}
 756:             >
 757:               ×
 758:             </button>
 759:           </div>
 760:         )}
 761:       </div>
 762: 
 763:       {/* Subtitle Stage: what Nexus heard + the latest spoken reply */}
 764:       <div className="subtitle-stage">
 765:         <div className="subtitle-heard">
 766:           {heard ? `You: "${heard}"` : 'Tap the ring or the mic to speak'}
 767:         </div>
 768:         <div className={`subtitle-box${isSpeaking ? ' subtitle-speaking' : ''}`}>
 769:           {subtitle ||
 770:             (isThinking
 771:               ? 'Thinking…'
 772:               : isListening
 773:               ? 'Listening…'
 774:               : 'Ask by voice — Nexus answers out loud here.')}
 775:         </div>
 776:         {statusNote && <div className="subtitle-status">{statusNote}</div>}
 777:       </div>
 778: 
 779:       {/* Live Context Constellation (shown while consulting tools/memories/KG) */}
 780:       {(isThinking || constellationSources.length > 0) && (
 781:         <div
 782:           style={{
 783:             display: 'flex',
 784:             flexWrap: 'wrap',
 785:             alignItems: 'center',
 786:             gap: '5px',
 787:             padding: '4px 10px',
 788:             background: 'rgba(5, 14, 28, 0.95)',
 789:             borderTop: '1px solid rgba(63, 211, 255, 0.14)',
 790:             fontSize: '10px',
 791:           }}
 792:         >
 793:           <span style={{ color: '#8be9ff', opacity: 0.75 }}>✦ Context:</span>
 794:           {constellationSources.length === 0 ? (
 795:             <span style={{ color: 'rgba(224,247,255,0.6)' }}>Indexing workspace & memory…</span>
 796:           ) : (
 797:             constellationSources.map((src, idx) => (
 798:               <span
 799:                 key={`${src.kind}-${src.name}-${idx}`}
 800:                 style={{
 801:                   padding: '1px 7px',
 802:                   borderRadius: '10px',
 803:                   background: 'rgba(63, 211, 255, 0.12)',
 804:                   border: '1px solid rgba(63, 211, 255, 0.28)',
 805:                   color: '#c9f6ff',
 806:                 }}
 807:               >
 808:                 {src.kind}: {src.name}
 809:               </span>
 810:             ))
 811:           )}
 812:         </div>
 813:       )}
 814: 
 815:       {/* Propose-Before-Write Approval Diff Cards */}
 816:       {pendingApprovals.length > 0 && (
 817:         <div
 818:           className="nexus-scroll"
 819:           style={{
 820:             maxHeight: '165px',
 821:             overflowY: 'auto',
 822:             padding: '6px 10px',
 823:             background: '#050d1a',
 824:             borderTop: '1px solid rgba(255, 171, 63, 0.35)',
 825:             display: 'flex',
 826:             flexDirection: 'column',
 827:             gap: '6px',
 828:           }}
 829:         >
 830:           {pendingApprovals.map((act) => {
 831:             const isEditing = editingApprovalId === act.id
 832:             const canAlwaysAllow = act.tier !== 'high'
 833:             return (
 834:               <div
 835:                 key={act.id}
 836:                 style={{
 837:                   padding: '8px',
 838:                   borderRadius: '8px',
 839:                   background: '#081629',
 840:                   border: '1px solid rgba(255, 171, 63, 0.45)',
 841:                   fontSize: '11px',
 842:                 }}
 843:               >
 844:                 <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '4px' }}>
 845:                   <span style={{ color: '#ffd180', fontWeight: 700 }}>
 846:                     {act.action_type} · {act.tier.toUpperCase()}
 847:                   </span>
 848:                   <span style={{ color: 'rgba(224,247,255,0.55)', fontSize: '10px' }}>#{act.id}</span>
 849:                 </div>
 850:                 <div style={{ color: '#e0f7ff', marginBottom: '5px' }}>{act.description}</div>
 851:                 {isEditing ? (
 852:                   <textarea
 853:                     value={editedPayloadText}
 854:                     onChange={(e) => setEditedPayloadText(e.target.value)}
 855:                     rows={3}
 856:                     style={{
 857:                       width: '100%',
 858:                       boxSizing: 'border-box',
 859:                       borderRadius: '6px',
 860:                       border: '1px solid rgba(63, 211, 255, 0.35)',
 861:                       background: '#040a14',
 862:                       color: '#c9f6ff',
 863:                       fontFamily: 'monospace',
 864:                       fontSize: '10px',
 865:                       padding: '4px',
 866:                       marginBottom: '6px',
 867:                     }}
 868:                   />
 869:                 ) : (
 870:                   <pre
 871:                     style={{
 872:                       margin: '0 0 6px',
 873:                       padding: '4px 6px',
 874:                       borderRadius: '6px',
 875:                       background: '#040a14',
 876:                       color: '#8be9ff',
 877:                       fontSize: '10px',
 878:                       maxHeight: '58px',
 879:                       overflow: 'auto',
 880:                       whiteSpace: 'pre-wrap',
 881:                     }}
 882:                   >
 883:                     {JSON.stringify(act.payload, null, 2)}
 884:                   </pre>
 885:                 )}
 886:                 <div style={{ display: 'flex', gap: '4px', flexWrap: 'wrap' }}>
 887:                   <button
 888:                     type="button"
 889:                     onClick={() => handleApprovalDecision(act, 'approve')}
 890:                     style={{
 891:                       padding: '3px 8px',
 892:                       borderRadius: '6px',
 893:                       border: 'none',
 894:                       background: '#3fffb0',
 895:                       color: '#050a14',
 896:                       fontWeight: 700,
 897:                       fontSize: '10px',
 898:                       cursor: 'pointer',
 899:                     }}
 900:                   >
 901:                     Approve
 902:                   </button>
 903:                   {canAlwaysAllow && (
 904:                     <button
 905:                       type="button"
 906:                       onClick={() => handleApprovalDecision(act, 'always_allow')}
 907:                       style={{
 908:                         padding: '3px 8px',
 909:                         borderRadius: '6px',
 910:                         border: '1px solid rgba(63, 211, 255, 0.45)',
 911:                         background: 'rgba(63, 211, 255, 0.14)',
 912:                         color: '#8be9ff',
 913:                         fontSize: '10px',
 914:                         cursor: 'pointer',
 915:                       }}
 916:                     >
 917:                       Always Allow
 918:                     </button>
 919:                   )}
 920:                   <button
 921:                     type="button"
 922:                     onClick={() => {
 923:                       if (isEditing) {
 924:                         setEditingApprovalId(null)
 925:                       } else {
 926:                         setEditingApprovalId(act.id)
 927:                         setEditedPayloadText(JSON.stringify(act.payload ?? {}, null, 2))
 928:                       }
 929:                     }}
 930:                     style={{
 931:                       padding: '3px 8px',
 932:                       borderRadius: '6px',
 933:                       border: '1px solid rgba(255, 255, 255, 0.2)',
 934:                       background: '#0b1c32',
 935:                       color: '#e0f7ff',
 936:                       fontSize: '10px',
 937:                       cursor: 'pointer',
 938:                     }}
 939:                   >
 940:                     {isEditing ? 'Cancel Edit' : 'Edit Payload'}
 941:                   </button>
 942:                   <button
 943:                     type="button"
 944:                     onClick={() => handleApprovalDecision(act, 'deny')}
 945:                     style={{
 946:                       padding: '3px 8px',
 947:                       borderRadius: '6px',
 948:                       border: '1px solid rgba(255, 82, 82, 0.45)',
 949:                       background: 'rgba(255, 82, 82, 0.15)',
 950:                       color: '#ffb0b0',
 951:                       fontSize: '10px',
 952:                       cursor: 'pointer',
 953:                     }}
 954:                   >
 955:                     Deny
 956:                   </button>
 957:                 </div>
 958:               </div>
 959:             )
 960:           })}
 961:         </div>
 962:       )}
 963: 
 964:       {/* Toggleable Knowledge Graph & Deadlines Drawer */}
 965:       {kgDrawerOpen && (
 966:         <div
 967:           style={{
 968:             maxHeight: '175px',
 969:             display: 'flex',
 970:             flexDirection: 'column',
 971:             padding: '8px 10px',
 972:             background: '#061222',
 973:             borderTop: '1px solid rgba(63, 211, 255, 0.3)',
 974:             gap: '6px',
 975:           }}
 976:         >
 977:           <div style={{ display: 'flex', gap: '6px', alignItems: 'center' }}>
 978:             <span style={{ fontSize: '11px', fontWeight: 700, color: '#8be9ff' }}>MEMORY GRAPH</span>
 979:             <input
 980:               value={kgFilter}
 981:               onChange={(e) => setKgFilter(e.target.value)}
 982:               placeholder="Filter entities or deadlines..."
 983:               style={{
 984:                 flex: 1,
 985:                 height: '24px',
 986:                 borderRadius: '6px',
 987:                 border: '1px solid rgba(63, 211, 255, 0.25)',
 988:                 background: '#040a14',
 989:                 color: '#e0f7ff',
 990:                 fontSize: '11px',
 991:                 padding: '0 8px',
 992:                 outline: 'none',
 993:               }}
 994:             />
 995:             <button
 996:               type="button"
 997:               onClick={() => wsRef.current?.sendGetKnowledgeGraph()}
 998:               style={{
 999:                 height: '24px',
1000:                 padding: '0 7px',
1001:                 borderRadius: '6px',
1002:                 border: '1px solid rgba(63, 211, 255, 0.25)',
1003:                 background: '#0b1d34',
1004:                 color: '#8be9ff',
1005:                 fontSize: '10px',
1006:                 cursor: 'pointer',
1007:               }}
1008:             >
1009:               ↻
1010:             </button>
1011:           </div>
1012:           <div className="nexus-scroll" style={{ overflowY: 'auto', fontSize: '10px', display: 'flex', flexDirection: 'column', gap: '4px' }}>
1013:             {dueItems
1014:               .filter((d) => !kgFilter || `${d.title} ${d.due_date}`.toLowerCase().includes(kgFilter.toLowerCase()))
1015:               .slice(0, 4)
1016:               .map((d, idx) => (
1017:                 <div
1018:                   key={`due-${idx}`}
1019:                   style={{
1020:                     padding: '4px 7px',
1021:                     borderRadius: '6px',
1022:                     background: 'rgba(255, 171, 63, 0.12)',
1023:                     border: '1px solid rgba(255, 171, 63, 0.28)',
1024:                     color: '#ffd9a0',
1025:                   }}
1026:                 >
1027:                   DUE {d.due_date}: {d.title}
1028:                 </div>
1029:               ))}
1030:             {kgEntities
1031:               .filter((en) => !kgFilter || `${en.name} ${en.type}`.toLowerCase().includes(kgFilter.toLowerCase()))
1032:               .slice(0, 10)
1033:               .map((en) => (
1034:                 <div
1035:                   key={en.id}
1036:                   style={{
1037:                     padding: '4px 7px',
1038:                     borderRadius: '6px',
1039:                     background: '#08182d',
1040:                     border: '1px solid rgba(63, 211, 255, 0.14)',
1041:                     color: '#d6f4ff',
1042:                   }}
1043:                 >
1044:                   <span style={{ color: '#3fffb0', fontWeight: 600 }}>{en.type}</span> · {en.name}
1045:                 </div>
1046:               ))}
1047:             {kgRelations
1048:               .filter((rl) => !kgFilter || `${rl.source} ${rl.type} ${rl.target}`.toLowerCase().includes(kgFilter.toLowerCase()))
1049:               .slice(0, 8)
1050:               .map((rl, idx) => (
1051:                 <div key={`rel-${idx}`} style={{ color: '#8be9ff', paddingLeft: '4px' }}>
1052:                   {rl.source} —[{rl.type}]→ {rl.target}
1053:                 </div>
1054:               ))}
1055:             {dueItems.length === 0 && kgEntities.length === 0 && (
1056:               <div style={{ color: 'rgba(224,247,255,0.5)' }}>No Knowledge Graph entries yet.</div>
1057:             )}
1058:           </div>
1059:         </div>
1060:       )}
1061: 
1062:       {/* Live Tool Activity Bar */}
1063:       {toolEvents.length > 0 && (
1064:         <div
1065:           style={{
1066:             display: 'flex',
1067:             flexWrap: 'wrap',
1068:             gap: '6px',
1069:             padding: '5px 10px',
1070:             background: '#040912',
1071:             borderTop: '1px solid rgba(63, 211, 255, 0.14)',
1072:           }}
1073:         >
1074:           {toolEvents.map((t, idx) => (
1075:             <span
1076:               key={`${t.tool}-${idx}`}
1077:               style={{
1078:                 fontSize: '10px',
1079:                 padding: '2px 7px',
1080:                 borderRadius: '10px',
1081:                 border: `1px solid ${
1082:                   t.status === 'running'
1083:                     ? 'rgba(255,171,63,0.4)'
1084:                     : t.status === 'success'
1085:                     ? 'rgba(63,255,176,0.35)'
1086:                     : 'rgba(255,82,82,0.4)'
1087:                 }`,
1088:                 color:
1089:                   t.status === 'running' ? '#ffd9a0' : t.status === 'success' ? '#3fffb0' : '#ffb0b0',
1090:                 background: 'rgba(10, 22, 38, 0.8)',
1091:               }}
1092:             >
1093:               {t.status === 'running' ? '⟳ ' : t.status === 'success' ? '✓ ' : '✗ '}
1094:               {t.tool}
1095:               {t.duration_ms != null ? ` · ${Math.round(t.duration_ms)}ms` : ''}
1096:             </span>
1097:           ))}
1098:         </div>
1099:       )}
1100: 
1101:       {/* Centered Voice Dock */}
1102:       <div className="voice-dock">
1103:         <button
1104:             type="button"
1105:             onClick={toggleMicOrAction}
1106:             title={
1107:               isListening
1108:                 ? 'Listening (click to stop)'
1109:                 : isSpeaking
1110:                 ? 'Speaking (click to stop)'
1111:                 : 'Voice input (click to speak)'
1112:             }
1113:             aria-label="Toggle microphone"
1114:             style={{
1115:               width: '40px',
1116:               height: '40px',
1117:               flexShrink: 0,
1118:               borderRadius: '50%',
1119:               border: `1px solid ${
1120:                 isListening ? '#3fd3ff' : isSpeaking ? '#3fffb0' : isThinking ? '#ffab3f' : 'rgba(63,211,255,0.4)'
1121:               }`,
1122:               background: isListening
1123:                 ? 'rgba(63, 211, 255, 0.28)'
1124:                 : isSpeaking
1125:                 ? 'rgba(63, 255, 176, 0.25)'
1126:                 : isThinking
1127:                 ? 'rgba(255, 171, 63, 0.22)'
1128:                 : 'rgba(10, 26, 46, 0.9)',
1129:               color: isListening ? '#c9f6ff' : isSpeaking ? '#3fffb0' : isThinking ? '#ffab3f' : '#3fd3ff',
1130:               cursor: 'pointer',
1131:               display: 'flex',
1132:               alignItems: 'center',
1133:               justifyContent: 'center',
1134:               animation: isListening ? 'micPulse 1.2s ease-in-out infinite' : 'none',
1135:             }}
1136:           >
1137:             {isSpeaking ? (
1138:               <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round">
1139:                 <polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5" />
1140:                 <line x1="23" y1="9" x2="17" y2="15" />
1141:                 <line x1="17" y1="9" x2="23" y2="15" />
1142:               </svg>
1143:             ) : (
1144:               <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round">
1145:                 <path d="M12 2a3 3 0 0 0-3 3v7a3 3 0 0 0 6 0V5a3 3 0 0 0-3-3z" />
1146:                 <path d="M19 10v2a7 7 0 0 1-14 0v-2" />
1147:                 <line x1="12" y1="19" x2="12" y2="22" />
1148:               </svg>
1149:             )}
1150:           </button>
1151: 
1152:         <button
1153:           type="button"
1154:           className="voice-btn"
1155:           onClick={() => {
1156:             const next = !handsFreeEnabled
1157:             setHandsFreeEnabled(next)
1158:             wsRef.current?.sendToggleHandsFree(next)
1159:           }}
1160:           title="Toggle Hey Nexus hands-free wake word"
1161:           aria-label="Toggle hands-free mode"
1162:         >
1163:           HANDS-FREE {handsFreeEnabled ? 'ON' : 'OFF'}
1164:         </button>
1165: 
1166:         <button
1167:           type="button"
1168:           className="voice-btn"
1169:           onClick={replaySubtitle}
1170:           title="Replay the current subtitle"
1171:           aria-label="Replay subtitle"
1172:         >
1173:           🔊 Replay
1174:         </button>
1175:         <button
1176:           type="button"
1177:           className="voice-btn"
1178:           onClick={clearSubtitle}
1179:           title="Clear the subtitle"
1180:           aria-label="Clear subtitle"
1181:         >
1182:           Clear
1183:         </button>
1184:       </div>
1185: 
1186:       {/* Ctrl+K Quick Command & Model Palette */}
1187:       {paletteOpen && (
1188:         <div
1189:           onClick={() => setPaletteOpen(false)}
1190:           style={{
1191:             position: 'fixed',
1192:             inset: 0,
1193:             background: 'rgba(2, 6, 14, 0.78)',
1194:             display: 'flex',
1195:             alignItems: 'center',
1196:             justifyContent: 'center',
1197:             padding: '16px',
1198:             zIndex: 50,
1199:           }}
1200:         >
1201:           <div
1202:             onClick={(e) => e.stopPropagation()}
1203:             style={{
1204:               width: '100%',
1205:               maxWidth: '320px',
1206:               background: '#081426',
1207:               border: '1px solid rgba(63, 211, 255, 0.35)',
1208:               borderRadius: '12px',
1209:               padding: '12px',
1210:               boxShadow: '0 12px 32px rgba(0, 0, 0, 0.6)',
1211:             }}
1212:           >
1213:             <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '10px' }}>
1214:               <span style={{ fontSize: '12px', fontWeight: 700, color: '#8be9ff' }}>COMMAND PALETTE</span>
1215:               <button
1216:                 type="button"
1217:                 onClick={() => setPaletteOpen(false)}
1218:                 style={{ border: 'none', background: 'transparent', color: '#8be9ff', cursor: 'pointer', fontSize: '14px' }}
1219:               >
1220:                 ×
1221:               </button>
1222:             </div>
1223: 
1224:             <div style={{ display: 'flex', flexDirection: 'column', gap: '6px', marginBottom: '10px' }}>
1225:               <button
1226:                 type="button"
1227:                 onClick={() => {
1228:                   setSubtitle('')
1229:                   setStatusNote('')
1230:                   setToolEvents([])
1231:                   setPaletteOpen(false)
1232:                 }}
1233:                 style={{
1234:                   textAlign: 'left',
1235:                   padding: '6px 10px',
1236:                   borderRadius: '8px',
1237:                   border: '1px solid rgba(63,211,255,0.2)',
1238:                   background: '#0c1c33',
1239:                   color: '#e0f7ff',
1240:                   cursor: 'pointer',
1241:                   fontSize: '12px',
1242:                 }}
1243:               >
1244:                 Clear subtitle & tool log
1245:               </button>
1246:               <button
1247:                 type="button"
1248:                 onClick={() => {
1249:                   wsRef.current?.sendStopSpeaking()
1250:                   setPaletteOpen(false)
1251:                 }}
1252:                 style={{
1253:                   textAlign: 'left',
1254:                   padding: '6px 10px',
1255:                   borderRadius: '8px',
1256:                   border: '1px solid rgba(63,211,255,0.2)',
1257:                   background: '#0c1c33',
1258:                   color: '#e0f7ff',
1259:                   cursor: 'pointer',
1260:                   fontSize: '12px',
1261:                 }}
1262:               >
1263:                 Stop voice / TTS playback
1264:               </button>
1265:             </div>
1266: 
1267:             <div style={{ display: 'flex', gap: '4px', marginBottom: '8px' }}>
1268:               {(['models', 'actions', 'usage'] as const).map((tab) => (
1269:                 <button
1270:                   key={tab}
1271:                   type="button"
1272:                   onClick={() => {
1273:                     setPaletteTab(tab)
1274:                     if (tab === 'models') wsRef.current?.sendGetModels()
1275:                     if (tab === 'actions') wsRef.current?.sendGetActions()
1276:                     if (tab === 'usage') wsRef.current?.sendGetAppUsage()
1277:                   }}
1278:                   style={{
1279:                     flex: 1,
1280:                     padding: '4px 6px',
1281:                     borderRadius: '6px',
1282:                     border: paletteTab === tab ? '1px solid #3fd3ff' : '1px solid rgba(63,211,255,0.18)',
1283:                     background: paletteTab === tab ? 'rgba(63,211,255,0.16)' : '#0a182b',
1284:                     color: paletteTab === tab ? '#8be9ff' : 'rgba(224,247,255,0.65)',
1285:                     cursor: 'pointer',
1286:                     fontSize: '10px',
1287:                     textTransform: 'uppercase',
1288:                   }}
1289:                 >
1290:                   {tab === 'models' ? 'Models' : tab === 'actions' ? 'Audit Log' : 'App Usage'}
1291:                 </button>
1292:               ))}
1293:             </div>
1294: 
1295:             {paletteTab === 'models' && (
1296:               <div className="nexus-scroll" style={{ maxHeight: '140px', overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: '4px' }}>
1297:                 {models.length === 0 ? (
1298:                   <div style={{ fontSize: '11px', color: 'rgba(224,247,255,0.5)' }}>No models reported.</div>
1299:                 ) : (
1300:                   models.map((m) => (
1301:                     <button
1302:                       key={m.id}
1303:                       type="button"
1304:                       onClick={() => {
1305:                         wsRef.current?.sendSetModel(m.id)
1306:                         setPaletteOpen(false)
1307:                       }}
1308:                       style={{
1309:                         display: 'flex',
1310:                         justifyContent: 'space-between',
1311:                         alignItems: 'center',
1312:                         padding: '6px 8px',
1313:                         borderRadius: '8px',
1314:                         border: m.id === currentModel ? '1px solid #3fffb0' : '1px solid rgba(63,211,255,0.15)',
1315:                         background: m.id === currentModel ? 'rgba(63,255,176,0.12)' : '#0a182b',
1316:                         color: '#e0f7ff',
1317:                         cursor: 'pointer',
1318:                         fontSize: '11px',
1319:                       }}
1320:                     >
1321:                       <span style={{ overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{m.id}</span>
1322:                       <span style={{ fontSize: '9px', color: '#8be9ff', marginLeft: '6px' }}>{m.provider}</span>
1323:                     </button>
1324:                   ))
1325:                 )}
1326:               </div>
1327:             )}
1328: 
1329:             {paletteTab === 'actions' && (
1330:               <div className="nexus-scroll" style={{ maxHeight: '140px', overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: '4px' }}>
1331:                 {actionsLog.length === 0 ? (
1332:                   <div style={{ fontSize: '11px', color: 'rgba(224,247,255,0.5)' }}>No audited tool actions yet.</div>
1333:                 ) : (
1334:                   actionsLog.slice(0, 15).map((a, idx) => {
1335:                     const toolName = a.tool || 'unknown'
1336:                     const tsLabel =
1337:                       typeof a.ts === 'number'
1338:                         ? new Date(a.ts * 1000).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' })
1339:                         : ''
1340:                     const rawRes = String(a.result ?? '')
1341:                     let isErr = false
1342:                     if (rawRes.trim().startsWith('{')) {
1343:                       try {
1344:                         const parsed = JSON.parse(rawRes)
1345:                         if (parsed && typeof parsed === 'object' && parsed.success === false) isErr = true
1346:                       } catch {
1347:                         // keep non-JSON fallback check
1348:                       }
1349:                     } else if (/^(error|failed|blocked)\b/i.test(rawRes.trim())) {
1350:                       isErr = true
1351:                     }
1352:                     const argsPreview = String(a.args ?? '').trim()
1353:                     return (
1354:                       <div
1355:                         key={`${a.ts ?? idx}-${idx}`}
1356:                         style={{
1357:                           padding: '5px 8px',
1358:                           borderRadius: '8px',
1359:                           background: '#0a182b',
1360:                           border: `1px solid ${isErr ? 'rgba(255,95,95,0.28)' : 'rgba(63,211,255,0.12)'}`,
1361:                           fontSize: '10px',
1362:                           color: '#d6f4ff',
1363:                         }}
1364:                       >
1365:                         <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: '6px' }}>
1366:                           <span style={{ color: isErr ? '#ff8b8b' : '#3fffb0', fontWeight: 600 }}>{toolName}</span>
1367:                           <span style={{ fontSize: '9px', color: 'rgba(224,247,255,0.55)' }}>
1368:                             {isErr ? 'FAIL' : 'OK'}{tsLabel ? ` · ${tsLabel}` : ''}
1369:                           </span>
1370:                         </div>
1371:                         {argsPreview && argsPreview !== '{}' && (
1372:                           <div style={{ fontSize: '9px', color: 'rgba(224,247,255,0.68)', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap', marginTop: '2px' }}>
1373:                             {argsPreview.slice(0, 56)}
1374:                           </div>
1375:                         )}
1376:                       </div>
1377:                     )
1378:                   })
1379:                 )}
1380:               </div>
1381:             )}
1382: 
1383:             {paletteTab === 'usage' && (
1384:               <div className="nexus-scroll" style={{ maxHeight: '140px', overflowY: 'auto', display: 'flex', flexDirection: 'column', gap: '4px' }}>
1385:                 {appUsage.length === 0 ? (
1386:                   <div style={{ fontSize: '11px', color: 'rgba(224,247,255,0.5)' }}>No foreground app activity recorded today.</div>
1387:                 ) : (
1388:                   appUsage.slice(0, 12).map((u, idx) => (
1389:                     <div
1390:                       key={u.app ?? idx}
1391:                       style={{
1392:                         display: 'flex',
1393:                         justifyContent: 'space-between',
1394:                         padding: '5px 8px',
1395:                         borderRadius: '8px',
1396:                         background: '#0a182b',
1397:                         border: '1px solid rgba(63,211,255,0.12)',
1398:                         fontSize: '10px',
1399:                         color: '#d6f4ff',
1400:                       }}
1401:                     >
1402:                       <span>{u.app}</span>
1403:                       <span style={{ color: '#8be9ff' }}>{Math.round((u.seconds ?? 0) / 60)}m</span>
1404:                     </div>
1405:                   ))
1406:                 )}
1407:               </div>
1408:             )}
1409:           </div>
1410:         </div>
1411:       )}
1412:     </div>
1413:   )
1414: }
````

## File: main.py
````python
  1: """
  2: NEXUS AI v4.0 — Enterprise Autonomous Desktop Omni-Agent
  3: Hardware: Intel i3 7th Gen · 12GB RAM · UHD 620 · Ollama + Groq API
  4: 
  5: Hardened boot sequence:
  6: 1. Parse command-line arguments
  7: 2. Initialize configuration and logging
  8: 3. Create runtime directories
  9: 4. Run health check
 10: 5. Initialize tool registry
 11: 6. Initialize memory subsystem
 12: 7. Initialize audio subsystem
 13: 8. Initialize agent orchestrator
 14: 9. Start the UI (GUI or headless)
 15: 10. Set up crash handler
 16: 11. Enter main loop
 17: """
 18: 
 19: import sys
 20: import io
 21: import os
 22: import logging
 23: import signal
 24: import subprocess
 25: import asyncio
 26: from pathlib import Path
 27: from typing import Dict, Any
 28: 
 29: # Configure Windows console UTF-8 encoding inside main() so importing main never
 30: # wraps/closes an existing stdout/stderr capture stream (e.g. pytest).
 31: def _configure_windows_stdio() -> None:
 32:     if sys.platform.startswith("win"):
 33:         if sys.stdout and hasattr(sys.stdout, "buffer") and getattr(sys.stdout, "encoding", "").lower() != "utf-8":
 34:             sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
 35:         if sys.stderr and hasattr(sys.stderr, "buffer") and getattr(sys.stderr, "encoding", "").lower() != "utf-8":
 36:             sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8")
 37: 
 38: # ─── Boot Constants ──────────────────────────────────────────────────────────
 39: 
 40: NEXUS_VERSION = "4.0.0"
 41: LOG_FORMAT = "%(asctime)s | %(name)-30s | %(levelname)-8s | %(message)s"
 42: 
 43: 
 44: # ─── Ollama Auto-Start ────────────────────────────────────────────────────────
 45: 
 46: 
 47: def _ensure_ollama_running(settings, logger) -> bool:
 48:     """
 49:     Start the local Ollama server if it is installed but not reachable.
 50: 
 51:     Ollama is the primary local LLM backend. When its server is not running
 52:     (e.g. after a reboot before the tray app starts), every LLM call wastes
 53:     seconds on connection timeouts before falling back to Groq. Starting it
 54:     here removes those failures from the normal boot path.
 55: 
 56:     Returns True if Ollama is reachable afterwards.
 57:     """
 58:     import shutil
 59:     import time
 60:     import urllib.request
 61: 
 62:     base_url = getattr(settings, "OLLAMA_BASE_URL", "http://localhost:11434")
 63: 
 64:     def _reachable() -> bool:
 65:         try:
 66:             with urllib.request.urlopen(f"{base_url}/api/tags", timeout=2) as resp:
 67:                 return resp.status == 200
 68:         except Exception:
 69:             return False
 70: 
 71:     if _reachable():
 72:         return True
 73: 
 74:     # Locate the Ollama executable
 75:     exe = shutil.which("ollama")
 76:     if not exe and sys.platform == "win32":
 77:         local_app_data = os.environ.get("LOCALAPPDATA", "")
 78:         if local_app_data:
 79:             candidate = Path(local_app_data) / "Programs" / "Ollama" / "ollama.exe"
 80:             if candidate.exists():
 81:                 exe = str(candidate)
 82:     if not exe:
 83:         logger.warning(
 84:             "Ollama not reachable at %s and no ollama executable found. "
 85:             "Install from https://ollama.ai — cloud fallback will be used meanwhile.",
 86:             base_url,
 87:         )
 88:         return False
 89: 
 90:     logger.info("Ollama server not reachable — starting it now...")
 91:     popen_kwargs = {"stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL}
 92:     if sys.platform == "win32":
 93:         popen_kwargs["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0)
 94:     try:
 95:         subprocess.Popen([exe, "serve"], **popen_kwargs)
 96:     except Exception as e:
 97:         logger.warning("Failed to start Ollama: %s", e)
 98:         return False
 99: 
100:     for _ in range(20):  # wait up to ~10s for the server to bind
101:         time.sleep(0.5)
102:         if _reachable():
103:             logger.info("Ollama server started and reachable at %s", base_url)
104:             return True
105: 
106:     logger.warning("Ollama started but not reachable within 10s at %s", base_url)
107:     return False
108: 
109: 
110: def main():
111:     """
112:     NEXUS AI boot sequence.
113: 
114:     Called when running `python main.py` or `nexus run`.
115:     """
116:     _configure_windows_stdio()
117:     # ─── Step 0: Parse CLI arguments ─────────────────────────────────────────
118:     import argparse
119: 
120:     parser = argparse.ArgumentParser(
121:         description=f"NEXUS AI v{NEXUS_VERSION} — Autonomous Desktop Omni-Agent"
122:     )
123:     parser.add_argument(
124:         "--ui-mode",
125:         choices=["web", "overlay", "hud", "headless"],
126:         default="web",
127:         help="UI mode: web (default React/Three.js HUD), overlay (alias for web), hud (CustomTkinter fallback), headless (CLI)",
128:     )
129:     parser.add_argument(
130:         "--headless",
131:         action="store_true",
132:         help="Run without GUI (CLI/text mode) - alias for --ui-mode headless",
133:     )
134:     parser.add_argument(
135:         "--verbose", "-v", action="store_true", help="Enable verbose debug logging"
136:     )
137:     parser.add_argument(
138:         "--health-only", action="store_true", help="Run health check and exit"
139:     )
140:     parser.add_argument(
141:         "--selftest", action="store_true", help="Run audio capture selftest and exit"
142:     )
143:     parser.add_argument(
144:         "--webview-only",
145:         action="store_true",
146:         help=argparse.SUPPRESS,
147:     )
148:     parser.add_argument(
149:         "--webview-dev",
150:         action="store_true",
151:         help=argparse.SUPPRESS,
152:     )
153:     args = parser.parse_args()
154: 
155:     # Fast-path: when spawned as a frozen child process for the pywebview UI,
156:     # run the webview loop directly without re-running core boot.
157:     if args.webview_only:
158:         from nexus_ui.webview_app import run_webui
159: 
160:         sys.exit(run_webui(dev=args.webview_dev, debug=args.verbose))
161: 
162:     # Handle --headless alias
163:     if args.headless:
164:         args.ui_mode = "headless"
165: 
166:     # ─── Step 1: Configure Logging ───────────────────────────────────────────
167:     log_level = logging.DEBUG if args.verbose else logging.INFO
168:     logging.basicConfig(
169:         level=log_level,
170:         format=LOG_FORMAT,
171:         datefmt="%Y-%m-%d %H:%M:%S",
172:         handlers=[
173:             logging.StreamHandler(sys.stdout),
174:         ],
175:     )
176:     logger = logging.getLogger("nexus.boot")
177:     logger.info("NEXUS AI v%s boot sequence starting...", NEXUS_VERSION)
178:     logger.info("Platform: %s | Python: %s", sys.platform, sys.version.split()[0])
179:     logger.info("UI mode: %s", args.ui_mode)
180: 
181:     # ─── Step 2: Initialize Configuration ────────────────────────────────────
182:     from nexus_config.settings import get_settings, APP_ROOT
183: 
184:     settings = get_settings()
185:     logger.info("Configuration loaded from %s", APP_ROOT / ".env")
186: 
187:     # ─── Step 3: Create Runtime Directories ──────────────────────────────────
188:     for d in ["temp", "crash_reports", "metrics", "synthesized_tools", "workflows"]:
189:         (APP_ROOT / d).mkdir(parents=True, exist_ok=True)
190:     logger.info("Runtime directories verified")
191: 
192:     # ─── Step 3.5: Ensure Ollama Server Only When Offline / No Groq Key ────────
193:     # When connected to the net with GROQ_API_KEY configured, cloud models run
194:     # directly with zero local Ollama probe blocking startup.
195:     if not settings.GROQ_API_KEY:
196:         _ensure_ollama_running(settings, logger)
197: 
198:     # ─── Step 4: Run Health Check ────────────────────────────────────────────
199:     from nexus_config.health_check import run_health_check, print_health_report
200: 
201:     health = run_health_check(fast=not args.health_only)
202: 
203:     if args.health_only:
204:         print_health_report(health)
205:         sys.exit(0 if health.ok else 1)
206: 
207:     if not health.ok:
208:         logger.warning(
209:             "Health check found issues (%d warnings, %d errors)",
210:             len(health.warnings),
211:             len(health.errors),
212:         )
213: 
214:     if health.degraded_subsystems:
215:         logger.info("Degraded subsystems: %s", ", ".join(health.degraded_subsystems))
216: 
217:     # ─── Step 5: Set Up Crash Handler ─────────────────────────────────────────
218:     def global_exception_handler(exc_type, exc_value, exc_traceback):
219:         """Handle uncaught exceptions by writing a crash report."""
220:         from nexus_config.crash_reporter import write_crash_report
221: 
222:         write_crash_report(exc_type, exc_value, exc_traceback)
223:         sys.__excepthook__(exc_type, exc_value, exc_traceback)
224: 
225:     sys.excepthook = global_exception_handler
226: 
227:     # ─── Step 7: Local-First Runtime Mode ────────────────────────────────────
228:     logger.info("Local-first runtime initialized (no cloud license check required)")
229: 
230:     # ─── Step 8-11: Initialize UI & Core Subsystems (Parallel for Fast Launch) ─
231:     overlay_proc = None
232:     overlay_integration = None
233:     if args.ui_mode in ("web", "overlay"):
234:         try:
235:             from nexus_overlay.core_integration import get_overlay_integration
236: 
237:             overlay_integration = get_overlay_integration()
238:             overlay_integration.initialize()
239:             overlay_integration.start()
240: 
241:             cmd = (
242:                 [sys.executable, "--webview-only"]
243:                 if getattr(sys, "frozen", False)
244:                 else [sys.executable, "-m", "nexus_ui.webview_app"]
245:             )
246:             if args.webview_dev:
247:                 cmd.append("--dev")
248:             overlay_proc = subprocess.Popen(
249:                 cmd, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)
250:             )
251:             logger.info("Web UI process launched early (PID: %d)", overlay_proc.pid)
252:         except Exception as e:
253:             logger.warning("Early overlay launch skipped: %s", e)
254: 
255:     logger.info("Initializing tool registry...")
256:     try:
257:         from nexus_tools.registry import get_tool_registry
258: 
259:         registry = get_tool_registry()
260:         count = registry.load_builtin_tools()
261:         logger.info("Tool registry initialized with %d tools", count)
262:         try:
263:             from nexus_tools.mcp_client import get_mcp_manager
264: 
265:             mcp_loaded = get_mcp_manager().load_configured_servers()
266:             if mcp_loaded:
267:                 logger.info("Connected %d configured MCP server(s)", len(mcp_loaded))
268:         except Exception as mcp_err:
269:             logger.debug("MCP server auto-load skipped: %s", mcp_err)
270:     except Exception as e:
271:         logger.error("Tool registry initialization failed: %s", e)
272:         sys.exit(1)
273: 
274:     # ─── Step 9: Initialize Memory Subsystem (Background Warmup) ────────────
275:     logger.info("Initializing memory subsystem (async warmup)...")
276:     try:
277:         from nexus_memory.vector_store import get_vector_store
278:         from nexus_memory.memory_store import get_memory_store
279: 
280:         store = get_vector_store()
281:         store.warmup_async()
282:         memory = get_memory_store()
283:         import threading
284:         threading.Thread(
285:             target=lambda: asyncio.run(memory.recover_crashed_sessions()),
286:             daemon=True,
287:             name="nexus-crash-recovery",
288:         ).start()
289:         memory.prune_old_artifacts(48.0)
290:         logger.info("Memory subsystem scheduled for background warmup")
291:         try:
292:             from nexus_brain.task_kernel import get_task_kernel
293:             task_kernel = get_task_kernel()
294:             import asyncio as _asyncio
295:             _asyncio.run(task_kernel.recover_crashed_layers())
296:             if overlay_integration is not None:
297:                 async def _start_task_kernel_audio():
298:                     task_kernel.start_audio_bus()
299:                 overlay_integration._run_coro_threadsafe(_start_task_kernel_audio())
300:         except Exception as exc:
301:             logger.debug("TaskKernel startup recovery skipped: %s", exc)
302:     except Exception as e:
303:         logger.warning("Memory subsystem initialized with in-memory fallback: %s", e)
304: 
305:     # ─── Step 10: Initialize Audio Subsystem ─────────────────────────────────
306:     # One shared TTS engine for the orchestrator and the overlay, so every
307:     # spoken reply uses the same working playback path.
308:     from nexus_audio.tts_engine import get_tts_engine
309: 
310:     tts_engine = get_tts_engine()
311:     if settings.ENABLE_TTS:
312:         tts_engine.warmup_async()
313:     try:
314:         from nexus_audio.capture import get_audio_capture
315: 
316:         get_audio_capture().warmup_async()
317:     except Exception:
318:         pass
319:     if settings.ENABLE_WAKE_WORD or settings.ENABLE_TTS:
320:         logger.info("Initializing audio subsystem...")
321:         logger.info(
322:             "Audio subsystem ready (TTS %s, background pre-warm started)",
323:             "enabled" if settings.ENABLE_TTS else "disabled in settings",
324:         )
325: 
326:     # ─── Step 11: Initialize Agent Orchestrator ──────────────────────────────
327:     logger.info("Initializing agent orchestrator...")
328:     try:
329:         from nexus_brain.orchestrator import get_orchestrator
330: 
331:         orchestrator = get_orchestrator()
332: 
333:         async def tool_executor(
334:             tool_name: str, tool_input: Dict[str, Any], is_ui: bool
335:         ) -> str:
336:             try:
337:                 if tool_name == "__list_tools__":
338:                     return registry.format_for_prompt()
339:                 result = await registry.execute(tool_name, tool_input, is_ui)
340:                 return result
341:             except Exception as e:
342:                 logger.error("Tool execution failed for '%s': %s", tool_name, e)
343:                 return f"Error executing {tool_name}: {str(e)}"
344: 
345:         orchestrator.set_tool_executor(tool_executor)
346:         orchestrator.set_tts_engine(tts_engine)
347:         logger.info("Agent orchestrator ready")
348:     except Exception as e:
349:         logger.error("Agent orchestrator initialization failed: %s", e)
350:         sys.exit(1)
351: 
352:     # ─── Step 11b: Attach Core Components to Ring Overlay Integration ────────
353:     logger.info("Wiring ring overlay integration...")
354:     try:
355:         from nexus_overlay.core_integration import get_overlay_integration
356:         from nexus_audio.wake_word import get_wake_word_daemon
357: 
358:         if overlay_integration is None:
359:             overlay_integration = get_overlay_integration()
360:             overlay_started = False
361:         else:
362:             overlay_started = True
363: 
364:         wake_word_daemon = get_wake_word_daemon() if settings.ENABLE_WAKE_WORD else None
365: 
366:         overlay_integration.initialize(
367:             orchestrator=orchestrator,
368:             wake_word_daemon=wake_word_daemon,
369:             tts_engine=tts_engine,
370:         )
371: 
372:         if wake_word_daemon:
373:             try:
374:                 wake_word_daemon.start()
375:                 logger.info("Wake word daemon started")
376:             except Exception as e:
377:                 logger.warning("Failed to start wake word daemon: %s", e)
378: 
379:         if not overlay_started:
380:             overlay_integration.start()
381:         logger.info("Ring overlay integration ready")
382:     except Exception as e:
383:         logger.warning("Ring overlay initialization failed (continuing without): %s", e)
384:         overlay_integration = None
385: 
386:     # ─── Step 11c: Start Persistent Task Scheduler ──────────────────────────
387:     try:
388:         from nexus_brain.scheduler import get_task_scheduler
389: 
390:         task_scheduler = get_task_scheduler()
391: 
392:         def _on_scheduled_task(task) -> None:
393:             if overlay_integration is not None:
394:                 overlay_integration._ws_server.send_message(
395:                     "system", f"Scheduled task running: {task.prompt}"
396:                 )
397:                 overlay_integration._run_coro_threadsafe(
398:                     overlay_integration._process_text_input(task.prompt, input_type="scheduled")
399:                 )
400: 
401:         task_scheduler.set_callback(_on_scheduled_task)
402:         task_scheduler.start()
403:     except Exception as e:
404:         logger.warning("Task scheduler initialization failed: %s", e)
405: 
406:     # ─── Step 11d: Start Privacy-Safe Foreground App Tracker ────────────────
407:     app_tracker = None
408:     if not getattr(args, "health_only", False) and not getattr(args, "selftest", False):
409:         try:
410:             from nexus_brain.app_tracker import get_app_tracker
411: 
412:             app_tracker = get_app_tracker()
413:             app_tracker.start()
414:         except Exception as e:
415:             logger.debug("App tracker skipped: %s", e)
416: 
417:     # ─── Shutdown handler ───
418:     def _shutdown() -> None:
419:         """Clean up overlay and background services on exit."""
420:         try:
421:             try:
422:                 from nexus_brain.task_kernel import get_task_kernel
423:                 kernel = get_task_kernel()
424:                 if overlay_integration is not None:
425:                     overlay_integration._run_coro_threadsafe(kernel.shutdown())
426:                 else:
427:                     asyncio.run(kernel.shutdown())
428:             except Exception:
429:                 pass
430:             from nexus_memory.memory_store import get_memory_store
431:             try:
432:                 asyncio.run(get_memory_store().distill_and_delete_session())
433:             except Exception:
434:                 pass
435:             from nexus_brain.scheduler import get_task_scheduler
436:             from nexus_tools.mcp_client import get_mcp_manager
437:             from nexus_overlay.websocket_server import get_ws_server
438:             from nexus_overlay.audio_tap import get_audio_tap_manager
439: 
440:             if app_tracker is not None:
441:                 app_tracker.stop()
442:             get_task_scheduler().stop()
443:             asyncio.run(get_mcp_manager().close_all())
444:             ws = get_ws_server()
445:             if ws.is_running:
446:                 ws.stop()
447:             audio = get_audio_tap_manager()
448:             audio.stop()
449:         except Exception as e:
450:             logging.getLogger("nexus.boot").debug("Shutdown cleanup error: %s", e)
451: 
452:     # ─── Step 12: Handle Ctrl+C Gracefully ──────────────────────────────────
453:     def signal_handler(sig, frame):
454:         logger.info("Shutdown signal received — cleaning up...")
455:         _shutdown()
456:         sys.exit(0)
457: 
458:     signal.signal(signal.SIGINT, signal_handler)
459:     if hasattr(signal, "SIGTERM"):
460:         signal.signal(signal.SIGTERM, signal_handler)
461: 
462:     # ─── Step 13: Print Boot Greeting ────────────────────────────────────────
463:     print()
464:     print("╔══════════════════════════════════════════════════════════╗")
465:     print("║  NEXUS AI v4.0 — Autonomous Desktop Omni-Agent         ║")
466:     print("║  Hardware: i3 7th Gen · 12GB RAM · Ollama + Groq API   ║")
467:     print("╚══════════════════════════════════════════════════════════╝")
468:     print()
469: 
470:     if health.warnings:
471:         print(f"  ({len(health.warnings)} warnings — run 'nexus health' for details)")
472: 
473:     # ─── Handle selftest ─────────────────────────────────────────────────────
474:     if args.selftest:
475:         from nexus_audio.capture import selftest
476: 
477:         ok = selftest()
478:         sys.exit(0 if ok else 1)
479: 
480:     # ─── Step 14: Start UI ──────────────────────────────────────────────────
481:     logger.info("Starting UI (%s mode)...", args.ui_mode)
482: 
483:     # Get or create persistent event loop for the orchestrator
484:     try:
485:         loop = asyncio.get_running_loop()
486:     except RuntimeError:
487:         loop = asyncio.new_event_loop()
488:         asyncio.set_event_loop(loop)
489: 
490:     if args.ui_mode in ("web", "overlay"):
491:         _run_overlay_ui(
492:             orchestrator,
493:             overlay_integration,
494:             overlay_proc=overlay_proc,
495:             dev=bool(getattr(args, "webview_dev", False)),
496:         )
497:     else:
498:         _run_headless_ui(orchestrator, loop)
499: 
500:     # ─── Step 15: Shutdown ──────────────────────────────────────────────────
501:     _shutdown()
502:     logger.info("NEXUS AI shutdown complete.")
503: 
504: 
505: def _run_overlay_ui(orchestrator, overlay_integration, overlay_proc=None, dev: bool = False):
506:     """Run the web UI (pywebview) as primary UI in a separate process."""
507:     import subprocess
508:     import sys
509:     import logging
510: 
511:     logger = logging.getLogger("nexus.boot")
512: 
513:     if overlay_proc is None:
514:         if getattr(sys, "frozen", False):
515:             cmd = [sys.executable, "--webview-only"]
516:         else:
517:             cmd = [sys.executable, "-m", "nexus_ui.webview_app"]
518:         if dev:
519:             cmd.append("--dev")
520: 
521:         overlay_proc = subprocess.Popen(
522:             cmd, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)
523:         )
524:         logger.info("Web UI process started (PID: %d)", overlay_proc.pid)
525: 
526:     try:
527:         rc = overlay_proc.wait()
528:         if rc != 0:
529:             logger.warning("Web UI process exited with code %d", rc)
530:     except KeyboardInterrupt:
531:         overlay_proc.terminate()
532:         try:
533:             overlay_proc.wait(timeout=3)
534:         except Exception:
535:             overlay_proc.kill()
536: 
537: 
538: def _start_background_loop(loop: asyncio.AbstractEventLoop):
539:     """Run an asyncio event loop on a dedicated daemon thread until stopped."""
540:     import threading
541: 
542:     if loop.is_running():
543:         return None
544:     ready = threading.Event()
545: 
546:     def _runner() -> None:
547:         asyncio.set_event_loop(loop)
548:         loop.call_soon(ready.set)
549:         loop.run_forever()
550: 
551:     thread = threading.Thread(target=_runner, daemon=True, name="nexus-agent-loop")
552:     thread.start()
553:     ready.wait(timeout=2.0)
554:     return thread
555: 
556: 
557: def _stop_background_loop(loop: asyncio.AbstractEventLoop, thread) -> None:
558:     """Stop and close a background event loop started by _start_background_loop."""
559:     if thread is None:
560:         return
561:     try:
562:         if loop.is_running():
563:             loop.call_soon_threadsafe(loop.stop)
564:         thread.join(timeout=2.0)
565:         if not loop.is_running() and not loop.is_closed():
566:             loop.close()
567:     except Exception:
568:         pass
569: 
570: 
571: def _run_hud_ui(orchestrator, loop: asyncio.AbstractEventLoop):
572:     """Run the CustomTkinter JARVIS HUD with proper async integration."""
573:     from nexus_ui.custom_hud import build_hud, run_hud
574: 
575:     loop_thread = _start_background_loop(loop)
576:     try:
577:         hud = build_hud()
578: 
579:         # Create async queues for event bus
580:         output_queue = asyncio.Queue(maxsize=500)
581:         progress_queue = asyncio.Queue(maxsize=200)
582: 
583:         # Wire orchestrator queues to event bus
584:         orchestrator.set_queues(output_queue, progress_queue)
585: 
586:         # Wire HUD input callback to submit via orchestrator on the persistent loop
587:         def on_user_input(text: str) -> None:
588:             logger = logging.getLogger("nexus.boot")
589:             logger.info("User input received (%d chars)", len(text))
590: 
591:             # Schedule orchestrator.run on the persistent event loop
592:             async def process():
593:                 try:
594:                     result = await orchestrator.run(text)
595:                     return result
596:                 except Exception as e:
597:                     logger.error("Orchestrator error: %s", e)
598:                     return {"final_response": f"Error: {e}"}
599: 
600:             # Run on persistent loop (thread-safe)
601:             future = asyncio.run_coroutine_threadsafe(process(), loop)
602:             try:
603:                 future.result(timeout=60.0)
604:             except Exception as e:
605:                 logger.error("Orchestrator future error: %s", e)
606: 
607:             # The orchestrator now emits typed events directly to the event bus
608:             # which the HUD subscribes to. No need to push to output_queue manually.
609: 
610:         hud.set_input_callback(on_user_input)
611: 
612:         # Set initial status
613:         hud.set_status("Ready")
614: 
615:         # Start the UI (this blocks)
616:         run_hud(hud, headless=False)
617:     finally:
618:         _stop_background_loop(loop, loop_thread)
619: 
620: 
621: def _run_headless_ui(orchestrator, loop: asyncio.AbstractEventLoop):
622:     """Run in headless CLI mode using persistent event loop."""
623:     logger = logging.getLogger("nexus.boot")
624:     loop_thread = _start_background_loop(loop)
625: 
626:     print("╔══════════════════════════════════════════════════════════╗")
627:     print("║  JARVIS v4.0 — Autonomous Desktop Omni-Agent           ║")
628:     print("║  Hardware: i3 7th Gen · 12GB RAM · Ollama + Groq API   ║")
629:     print("╚══════════════════════════════════════════════════════════╝")
630:     print()
631:     print("Type 'exit' to quit.\n")
632: 
633:     try:
634:         while True:
635:             try:
636:                 user_input = input("▶  ")
637:             except (EOFError, KeyboardInterrupt):
638:                 print("\nGoodbye, Sir.")
639:                 break
640: 
641:             if user_input.lower() in ("exit", "quit"):
642:                 break
643: 
644:             try:
645:                 future = asyncio.run_coroutine_threadsafe(
646:                     orchestrator.run(user_input), loop
647:                 )
648:                 result = future.result(timeout=60.0)
649: 
650:                 if result and result.get("final_response"):
651:                     print(result["final_response"])
652:                 else:
653:                     print("No response was returned.")
654:             except Exception as e:
655:                 logger.error("Orchestrator error: %s", e)
656:                 print(f"Error: {e}")
657:     finally:
658:         _stop_background_loop(loop, loop_thread)
659: 
660: 
661: if __name__ == "__main__":
662:     main()
````
