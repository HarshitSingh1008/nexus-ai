# TODO

## Context
- Working dir: E:\Codes\nexus-ai
- User wants: rebuild UI as TypeScript+React+Vite with pywebview, integrate three.js ring HUD, fix tool-call leakage at bridge (not frontend), extend existing WS bridge (ws://127.0.0.1:8765/nexus/overlay). Existing overlay=pywebview+Canvas2D default; CTk HUD separate.
- Leak confirmed at orchestrator.py:562-586 (stream_mode="values", non-`{`-prefixed content forwarded as deltas).
- Bridge needs to emit `{"type":"message","role":"user"|"assistant","text":"..."}` (final only) and accept `{"type":"user_input","text":"..."}`; keep `state`/`audio`.
- Ring HUD target: three.js r160+ + EffectComposer + RenderPass + UnrealBloomPass + OutputPass. 2D SVG overlay for bars+status. Choreography mirrors overlay.html.
- Restrictions: UI only scope; don't fix latency/Notepad/mic; don't touch unrelated git changes; ask before large refactors; test-and-verify before done.

## Detailed Plan
- [x] Create `frontend/` Vite+React+TS project; add deps (three@0.170, postprocessing@6.37, react/react-dom, vite/@vitejs/plugin-react, typescript). Fixed TS/build issues.
- [x] Implement `frontend/src/bridge/ws.ts` (message types, reconnect, heartbeat, sendUserInput).
- [x] Implement `frontend/src/components/RingHUD.tsx` (three.js scene + bloom + particles + 2D bars/status).
- [x] Implement `frontend/src/App.tsx` (chat panel, input, draggable region CSS; renders only `message` events). 
- [ ] Python bridge: extend `nexus_overlay/websocket_server.py` to accept `user_input` (and `input` compat), add `send_message(role, text)`, extend `OverlayMessage` to support `message` type. 
- [ ] `nexus_overlay/core_integration.py`: subscribe to EventBus `ASSISTANT_TEXT_FINAL` and `USER_MESSAGE` (broadcast via WS `message`), publish `UserMessage` on overlay input. Filter assistant text at bridge? For FINAL events, sanitize using `custom_hud._LEAK_PATTERNS` style (reject if starts with `{`, matches tool markers, ```tool```, Thought:/Action:/Observation:, function call JSON). Only forward FINAL clean text. 
- [ ] Sanitize function: add `_sanitize_for_chat` in core_integration (or websocket_server) and apply to assistant final before sending.
- [ ] Add `nexus_ui/webview_app.py` (pywebview entry) that serves Vite build in prod or dev server in dev (http://localhost:5173). Add optional `--dev` flag.
- [ ] Update `main.py`: add `--ui-mode web` (or repurpose `overlay` to use webview_app) to spawn webview_app; keep `--ui-mode hud` intact. Make web the default? User chose: new TS default, keep CTk hud intact, delete old overlay files. So set `web` as default (or change `overlay` mode to use webview_app).
- [ ] Delete old overlay files: `nexus_overlay/assets/overlay.html`, `nexus_overlay/overlay_process.py` (legacy Canvas2D pywebview host). 
- [ ] Update README to document frontend dev/build, bridge schema, deviations.
- [ ] Test & verify: `cd frontend && npm run build && npx tsc --noEmit`; relevant Python tests; ruff check; quick smoke.

## Key changes (from subagent analysis)
- WS server: add `send_message` (broadcast), accept `user_input` in `_handle_incoming_message`. Extend `OverlayMessage.to_json` for `message`.
- Core integration: subscribe to EventBus on init; on `ASSISTANT_TEXT_FINAL` sanitize and `send_message("assistant", ...)`; on `USER_MESSAGE` `send_message("user", ...)`; in `_process_text_input` publish `UserMessage` before running.
- Filtering (leak): apply sanitization to assistant FINAL only at bridge (not frontend). Reuse regex patterns similar to `custom_hud._LEAK_PATTERNS`. Reject empty after cleaning. Also avoid forwarding if text looks like tool JSON.

## Questions answered
1. UI direction: New TS default, keep CTk hud intact, delete old overlay files.
2. Bridge: Extend existing (nexus_overlay/websocket_server.py + core_integration.py).
