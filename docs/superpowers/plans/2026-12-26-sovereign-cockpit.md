# Nexus AI Sovereign Cockpit Implementation Plan

> **For agentic workers:** Work task-by-task with focused verification. Preserve all pre-existing worktree changes; do not package the executable.

**Goal:** Replace the compact HUD with a DPI-safe, full-screen holographic cockpit powered by live Nexus telemetry, while preserving the native capture-excluded subtitle/cursor overlay and current automation behavior.

**Architecture:** Extend the existing `ws://127.0.0.1:8765/nexus/overlay` protocol and lazy MCP catalog rather than starting a second service. Render the cockpit with React, SVG, Canvas 2D, and CSS; keep Win32 subtitle rendering in the existing Pillow/agent-cursor pipeline. Use existing control callbacks for supported actions and add only minimal window bridge operations needed for fullscreen/drop/recall.

**Tech Stack:** Python 3.12, asyncio/WebSockets, Pillow, React 19, TypeScript 6, Vite, SVG, Canvas 2D, CSS.

**Spec:** User-provided “NEXUS AI v5.5.1 — FULL-SCREEN ‘SOVEREIGN COCKPIT’ HUD & LIVE SKYDIVE SUBTITLE OVERLAY” requirements in the current task.

## Global Constraints

- Use `E:\Codes\nexus-ai\venv\Scripts\python.exe` for Python commands.
- Do not modify `nexus_tools/win_driver/uia_actions.py`; keep `nexus_brain/live_session.py` at or below 740 lines.
- Preserve `live_audio_output.py`, `cursor_controller.py`, and core automation-driver behavior.
- Use only SVG, Canvas 2D, HTML, and CSS for cockpit graphics; do not add WebGL/Three.js.
- Never render native `<select>` elements or expose raw API-key values to the UI/WebSocket.
- The full-screen interface must fit `100vw × 100vh` at 1536×864 and 1920×1080 without page overflow.
- Run the requested frontend build, Ruff, and focused pytest suite; start Vite afterward and stop before executable packaging.

## Review Focus

- MCP catalog inspection must not spawn processes or disclose resolved credentials; test an empty and populated lazy catalog.
- A disconnected WebSocket must show clearly marked preview-only telemetry, then replace it with live data after reconnect.
- Subtitle text must be secret-redacted, bounded to two lines, expire after 2.5 seconds, and remain visible when the cockpit drops away.
- Persisted/invalid theme values and undersized viewports must not create invalid CSS or overflow.
- UI automation actions and Alt+D/Escape behavior must not disable the existing Skydive cursor or capture exclusion.

---

### Task 1: MCP Catalog and Live Telemetry

**Files:**
- Modify: `nexus_overlay/control_handlers.py`
- Modify: `nexus_overlay/websocket_server.py`
- Modify: `nexus_overlay/core_integration.py`
- Test: focused `tests/` coverage for catalog response, connection bootstrap, and telemetry fields

**Interfaces:**
- Produces a read-only catalog payload with `ready_count`, `total_count`, and servers containing `id`, `name`, `status`, and `transport`.
- Produces `system_telemetry` with brain/engine state, key-slot counts (slot numbers only), tool counts/recent events, runtime details, and normalized audio RMS.

- [ ] Test `MCPHub.list_catalog()` use does not connect or spawn a server and normalizes all eight default catalog entries.
- [ ] Test connection bootstrap and `request_status` return catalog metadata plus telemetry without leaking API keys.
- [ ] Implement cached/minimal sampling and broadcast telemetry at approximately 1 Hz while clients are connected; refresh on connect and explicit status requests.

### Task 2: Native Live Subtitle Pill

**Files:**
- Modify: `nexus_overlay/websocket_server.py`
- Modify: `nexus_overlay/core_integration.py`
- Modify: `nexus_ui/agent_cursor.py`
- Modify: `nexus_ui/overlay_renderer.py`
- Test: focused subtitle renderer/protocol tests under `tests/`

**Interfaces:**
- `send_subtitle_update(speaker, text, action_badge, is_final)` broadcasts redacted user/Nexus speech to the cockpit and updates the agent-cursor subtitle state.
- `render_fullscreen_overlay_bgra(..., subtitle=...)` draws a bottom-centered, two-line maximum subtitle pill with the active accent and 2.5-second final fade.

- [ ] Test subtitle bounds, speaker badge, escaping/redaction, and expiry/fade behavior.
- [ ] Route user transcripts, Gemini Live assistant deltas/finals, and ThinkingExecutor spoken summaries through the shared subtitle path.
- [ ] Keep the native overlay visible independently of the webview and preserve its existing cursor/annotation drawing.

### Task 3: Full-Screen Cockpit Frontend

**Files:**
- Modify: `frontend/src/App.tsx`
- Modify: `frontend/src/types.ts`
- Modify: `frontend/src/bridge/ws.ts`
- Modify: `frontend/src/index.css`
- Modify or create focused components under `frontend/src/components/`
- Test: frontend TypeScript/build and existing project UI tests, if present

**Interfaces:**
- Consume typed `system_telemetry`, MCP catalog, and subtitle messages; show preview-only fallback only while disconnected.
- Persist and display Cyber Cobalt, Crimson Sovereign, and Stealth Obsidian themes.
- Expose the requested header, three-column telemetry panels, radial rings, audio waveform, MCP LED strips, execution feed, radar, floating command dock, approvals, and existing real controls.

- [ ] Replace native dropdowns with accessible custom popovers or segmented buttons; verify no `<select>` exists under `frontend/src`.
- [ ] Implement the responsive `100vw × 100vh` cockpit using CSS/SVG/Canvas 2D only, retaining audio controls, approvals, command submission, and existing live actions.
- [ ] Verify type safety, offline preview, live replacement, theme persistence, and no overflow at both specified viewport sizes.

### Task 4: Full-Screen Launcher and Desktop Drop

**Files:**
- Modify: `nexus_ui/webview_app.py`
- Modify: `frontend/src/App.tsx`
- Modify: existing launcher/window bridge only where required
- Test: focused pywebview window configuration and bridge tests under `tests/`

**Interfaces:**
- Start the frameless webview maximized/full-screen with a dark background and no initial cramped pane.
- Provide minimize/drop and recall controls; preserve the independent native subtitle/cursor overlay and existing WDA exclusion.

- [ ] Test startup window options and bridge calls without altering unrelated cache behavior.
- [ ] Drop the cockpit on supported desktop/browser execution events and on explicit minimize; wire Alt+D recall and Escape behavior without intercepting focused text input.

### Task 5: Verification and Preview Handoff

**Files:**
- No further implementation files unless a focused verification reveals a task-related defect.

- [ ] Run `frontend`: `npm run build`.
- [ ] Run from repository root: `E:\Codes\nexus-ai\venv\Scripts\python.exe -m ruff check .`.
- [ ] Run focused tests: `E:\Codes\nexus-ai\venv\Scripts\python.exe -m pytest tests/test_architecture_modularity.py tests/test_live_audio_output.py tests/test_cursor_behavior.py -v`.
- [ ] Start `npm run dev` from `frontend/`, verify the Vite URL responds, and leave it available for visual review.
- [ ] Do not rebuild or package `dist\NexusAI\NexusAI.exe`.
