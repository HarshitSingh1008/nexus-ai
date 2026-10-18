## NEXUS AI v4.0 - Frontend Web UI (TypeScript + React + Vite + pywebview)

This repo includes a new TypeScript frontend that replaces the legacy Canvas2D overlay with a React + three.js HUD rendered by pywebview.

### Frontend (standalone dev)

1. Install dependencies (from repo root):
   ```bash
   cd frontend
   npm install
   ```

2. Run dev server:
   ```bash
   npm run dev
   ```
   Vite runs on http://localhost:5173. Use pywebview dev mode to load it.

3. Build:
   ```bash
   npm run build
   ```
   Produces `frontend/dist/`.

### Run with NEXUS

- Web UI (new, default): uses `nexus_ui/webview_app.py` loaded via pywebview. The WS bridge on Python side runs at `ws://127.0.0.1:8765/nexus/overlay`.
- Keep existing `--ui-mode hud` (CustomTkinter) intact if needed.

### Bridge schema (core <-> overlay)

Core -> UI:
- `{"type":"state","value":"idle"|"listening"|"thinking"|"speaking"|"error"}`
- `{"type":"audio","source":"mic"|"tts","level":number,"bins":[number,...]}`
- `{"type":"message","role":"user"|"assistant","text":"..."}` (clean, final only)

UI -> Core:
- `{"type":"user_input","text":"..."}` (also accepts legacy `{"type":"input","text":"..."}` at bridge)
- `{"type":"ping","ts":number}` -> `{"type":"pong","ts":number}`

Filtering (leak prevention): assistant messages are emitted from `ASSISTANT_TEXT_FINAL` and sanitized at bridge (strip tool markers/JSON scaffolding). No tool-call JSON is forwarded to UI chat.

### Deviations from brief
- Kept CustomTkinter `hud` mode intact (not removed). New TS UI is the overlay replacement (default path via webview_app). 
- Postprocessing v6.37.0 (compatible with three@0.170.0); some deprecated props adjusted. 
- Bridge-side filtering added (per scope: "belongs on backend side of bridge").

### Notes
- No streaming in UI (final-only messages). 
- Audio FFT precomputed by `nexus_overlay/audio_tap.py`; UI maps bins only.
- Window: frameless/transparent/on-top handled by pywebview; draggable region via CSS `-webkit-app-region: drag`.
