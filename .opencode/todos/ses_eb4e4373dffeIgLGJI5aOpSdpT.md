# Nexus AI — Fix .exe crash, MCPs, tests (session todo)

## 1. Fix .exe launch crash
- [x] Identify crash cause: `ModuleNotFoundError: No module named 'onnxruntime'` (chromadb default embedding fn inside bundled exe)
- [x] Update NexusAI.spec: removed `onnxruntime` from excludes, added hiddenimports
- [x] Rebuild with `-y` (pyinstaller_onnx2) — Build complete
- [x] Verify onnxruntime present in `dist/NexusAI/_internal`
- [x] Launch exe with `--health-only` — boots clean, Overall: PASS
- [ ] Full launch test (default overlay UI mode) — verify no crash after health check
- [ ] Refresh Desktop/Start Menu copies with fixed build

## 2. Fix failing MCP servers
- [x] Diagnose from opencode.log: memory + sequential-thinking timed out at session start (cold npx); sentry needs_auth; mcp-autoload plugin "Plugin is not defined" (old version, now loads OK)
- [x] Warmed npx cache for @modelcontextprotocol/server-memory and server-sequential-thinking
- [x] memory MCP now connected (tools available); sequential-thinking MCP now connected
- [x] Deactivated sentry at runtime (requires OAuth login — run `opencode mcp login` if wanted)
- [ ] Verify no new MCP connect failures in log after fixes

## 3. Run test cases
- [ ] Run `tests/` suite with venv pytest
- [ ] Report pass/fail; fix regressions from my changes
- [ ] Smoke-test app `--ui-mode headless`

## 4. Keep this list updated
- [x] Write todo file to `.opencode/todos/<session>.md` for sidebar
- [ ] Check off items immediately as they complete
