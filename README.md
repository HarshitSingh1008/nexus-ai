# NEXUS AI — Local-First Autonomous Desktop AI OS

NEXUS AI is a fast, local-first, leak-free desktop AI assistant organized around **5 clean runtime primitives** (`Intelligence`, `Engine`, `Agents`, `Tools & Memory`, `Learning`) with a hardware-adaptive `nexus.toml` spec, React + Three.js stealth HUD, streaming voice pipeline with real-time VAD barge-in, and closed-loop eval-gated learning.

---

## Architecture (5 Primitives + Privacy Boundaries)

```
┌────────────────────────────────────────────────────────────────────────────┐
│                        UI & CHANNELS (Localhost Only)                      │
│  React 19 + Vite + Three.js HUD (pywebview) │ CustomTkinter Fallback HUD   │
│  WebSocket Bridge (127.0.0.1:8765)          │ Locked Single-User Telegram  │
│  Stealth Mode (WDA_EXCLUDEFROMCAPTURE)      │ OpenAI HTTP Endpoint (:8787) │
└───────────────────────────────▲───────────────────────▲────────────────────┘
                                │ (Bridge Sanitizer)    │ (Privacy & Approval Gates)
┌───────────────────────────────┴───────────────────────┴────────────────────┐
│  1. INTELLIGENCE        nexus_brain/llm_router.py + complexity.py          │
│     • Fast/Live lane vs Deep/Reasoning lane + complexity token budgets     │
│     • Resilient failover: Groq -> NIM / OpenRouter :free -> Ollama ->      │
│       llama.cpp (auto secret scrubbing + Vision Privacy Gate)              │
│                                                                            │
│  2. ENGINE              nexus_config/runtime_spec.py + hardware.py         │
│     • Declarative nexus.toml validated with Pydantic                       │
│     • `nexus doctor` & `nexus init` auto-size Q4 quantizations & Whisper   │
│                                                                            │
│  3. AGENTS              nexus_brain/orchestrator.py + task_planner.py      │
│     • Tier 0: ReflexRouter (<50ms deterministic + phonetic STT + clauses)  │
│     • Serialized `UI_AUTOMATION_LOCK` DAG execution + retry backoff        │
│     • Propose-before-write ApprovalStore (Approve / Always Allow / Edit)   │
│                                                                            │
│  4. TOOLS & MEMORY      nexus_tools/tool_retriever.py + nexus_memory/      │
│     • Hybrid BM25 + Semantic RRF Top-K tool retrieval (>70% token savings) │
│     • KnowledgeGraphMemory + ChiefOfStaff + ChromaDB local vector store    │
│     • Sub-100ms VAD barge-in, Edge Neural TTS + Windows SAPI5 fallback     │
│                                                                            │
│  5. LEARNING            nexus_brain/skill_engine.py + learning_gate.py     │
│     • Unified agentskills.io `SKILL.md` engine (skills/workflows/playbooks)│
│     • Closed-loop EvalGate blocking non-verified or regressive promotions  │
└────────────────────────────────────────────────────────────────────────────┘
```

---

## Quickstart

### 1. Setup & Hardware Profiling

```powershell
# Inspect CPU, RAM, GPU/VRAM, Ollama backends, mic/speakers, and model fit
python -m nexus_cli.cli doctor

# Generate a hardware-tuned nexus.toml
python -m nexus_cli.cli init --force
```

### 2. Frontend Build & Dev UI

```powershell
cd frontend
npm install
npm run build   # builds into frontend/dist/ for production pywebview
npm run dev     # optional hot-reload Vite server on http://localhost:5173
```

### 3. Launch NEXUS AI

```powershell
# Default React/Three.js WebView HUD (--ui-mode web)
python main.py

# Or silent background launcher on Windows (no flashing console window)
.\start-nexus.bat

# Fallback CustomTkinter HUD or headless CLI
python main.py --ui-mode hud
python main.py --ui-mode headless

# Optional local OpenAI-compatible HTTP server on 127.0.0.1:8787
python -m nexus_cli.cli serve
```

### 4. Offline Benchmark & Test Suite

```powershell
# Run the 7-metric offline scorecard (registry, reflex <50ms, Top-K recall, leaks, approvals, TTS, E2E)
python -m nexus.selftest

# Run unit + integration tests & linter
ruff check .
pytest --ignore=tests/test_5000_complex_workflows.py --ignore=tests/test_ultra_complex_5000.py --ignore=tests/test_exhaustive_stress.py
```

---

## WebSocket Bridge Protocol (`ws://127.0.0.1:8765/nexus/overlay`)

### Core -> UI Events
- `{"type": "state", "value": "idle" | "listening" | "thinking" | "speaking" | "error"}`
- `{"type": "audio", "source": "mic" | "tts", "level": float, "bins": float[]}`
- `{"type": "message", "role": "user" | "assistant" | "system", "text": "..."}` — sanitized at bridge (`sanitize_for_chat()`)
- `{"type": "tool_event", "tool": "...", "status": "running" | "success" | "error", "duration_ms": float}`
- `{"type": "approval_request", "action": {id, action_type, description, payload, tier, permission_key, status}}`
- `{"type": "approval_requests", "actions": [...]}` / `{"type": "approval_updated", ...}`
- `{"type": "context_constellation", "sources": [{kind, name, status}], "query": "..."}`
- `{"type": "knowledge_graph", "entities": [...], "relations": [...], "due_items": [...]}`
- `{"type": "ui_pointer", "x": int, "y": int, "label": "...", "duration_ms": int}`

### UI -> Core Commands
- `{"type": "user_input", "text": "..."}` (also accepts `"input"` for backward compatibility)
- `{"type": "approval_decision", "action_id": "...", "decision": "approve" | "always_allow" | "deny", "payload": {...}}`
- `{"type": "get_approvals"}` / `{"type": "get_knowledge_graph"}` / `{"type": "get_models"}` / `{"type": "set_model", "model": "..."}`
- `{"type": "mic_toggle"}` / `{"type": "stop_speaking"}` / `{"type": "voice_input", "audio": "<b64>", "format": "webm"}`
- `{"type": "toggle_stealth", "enabled": true | false}`

---

## Privacy & Security Guarantees
- **Local-First Runtime:** Cloud SaaS components are quarantined to optional `extras/cloud_saas/` and excluded from desktop PyInstaller builds.
- **Secret Scrubbing:** `nexus_tools/security_guard.py` strips API keys, JWTs, private keys, OTPs, labelled secrets, and Luhn-validated cards before any payload hits non-local endpoints while preserving attached local vision images.
- **Vision Privacy Gate:** `screen_probe` and `LLMRouter` enforce `vision_privacy_gate` (`block_cloud` by default) so screenshots never leave `localhost` unapproved.
- **Stealth Screen-Share Mode:** On Windows, toggling Stealth Mode calls `SetWindowDisplayAffinity(hwnd, WDA_EXCLUDEFROMCAPTURE)` to conceal the HUD from OBS, Zoom, Teams, and Meet captures (graceful no-op on non-Windows).
- **Locked Telegram Bridge:** Fails closed when no `TELEGRAM_ALLOWED_USER_ID` / `TELEGRAM_ALLOWED_CHAT_IDS` is set, validates both sender user ID and chat ID, and applies the same approval and redaction gates to voice notes.
- **Zero-OAuth Email Draft Fallback:** `email_client(action="gmail_draft")` builds and opens a pre-filled Gmail compose URL even without SMTP or OAuth tokens configured.

---

## Optional Environment Variables
Create `~/.nexus_ai/.env` (optional—local Ollama works offline with zero keys):
- `GROQ_API_KEY`, `NVIDIA_API_KEY`, `OPENROUTER_API_KEY` — optional cloud acceleration/fallback
- `GMAIL_ADDRESS`, `GMAIL_APP_PASSWORD` — optional SMTP/IMAP (not required for `gmail_draft` URL fallback)
- `TELEGRAM_BOT_TOKEN`, `TELEGRAM_ALLOWED_USER_ID` — optional locked Telegram voice/text bridge
