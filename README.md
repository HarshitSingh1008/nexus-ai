# NEXUS AI `v6.9.0` — Local-First Autonomous Windows Desktop Agent

NEXUS AI is a fast, local-first, leak-free Windows desktop agent organized around **deterministic 0-LLM fast-paths, native Windows CPU perception, lazy MCP tool execution, SQLite memory & routine compilation, and a 6-lane / 7-key free-tier failover engine** (`nexus.toml`), with a React + Vite Sovereign Cockpit (`pywebview`) and fullscreen GDI+ overlay.

---

## Architecture

```
┌────────────────────────────────────────────────────────────────────────────┐
│                        UI & CHANNELS (Localhost Only)                      │
│  React 19 + Vite Sovereign Cockpit (pywebview) │ GDI+ Fullscreen Overlay   │
│  WebSocket Bridge (127.0.0.1:8765)             │ Locked Single-User Telegram│
│  Stealth Mode (WDA_EXCLUDEFROMCAPTURE)         │ OpenAI HTTP Endpoint (:8787)│
└───────────────────────────────▲───────────────────────▲────────────────────┘
                                │ (Bridge Sanitizer)    │ (Privacy & Approval Gates)
┌───────────────────────────────┴───────────────────────┴────────────────────┐
│  1. INTELLIGENCE        nexus_brain/provider_failover.py + nexus.toml      │
│     • 6-lane / 7-key failover: Gemini (Slot 1 & 2) -> NVIDIA NIM ->        │
│       OpenRouter -> Groq -> SambaNova (+ Cloudflare Workers AI utility)    │
│     • Vision Privacy Gate + automatic secret scrubbing                     │
│                                                                            │
│  2. ENGINE              nexus_config/runtime_spec.py + model_registry.py   │
│     • Declarative nexus.toml validated with Pydantic                       │
│     • `nexus doctor` & `nexus init` hardware & runtime diagnostics         │
│                                                                            │
│  3. AGENTS              nexus_brain/fast_path_router.py + task_kernel.py   │
│     • 0-LLM OS Fast-Path Router (<50ms local Win32) + Compound Guard       │
│     • Serialized `UI_AUTOMATION_LOCK` + Postcondition Verifier (`action_verifier.py`) │
│     • Propose-before-write DELETE GATE & SafetyDiffCard                    │
│                                                                            │
│  4. TOOLS & MEMORY      nexus_tools/mcp_hub.py + nexus_memory/             │
│     • Lazy-loaded MCP Hub (90s idle eviction) + Env Isolation & trust_tier │
│     • SQLite MemoryStore + KnowledgeGraphMemory + FTS5 + LayoutCache       │
│     • Native Windows WinRT OCR (`Windows.Media.Ocr`) + 3x Zoom Grounder    │
│                                                                            │
│  5. LEARNING            nexus_brain/routine_observer.py + skill_engine.py  │
│     • RoutineObserver auto-compiles repeated workflows into 0-LLM routines │
│     • Unified `SKILL.md` engine + closed-loop verification                 │
└────────────────────────────────────────────────────────────────────────────┘
```

---

## What Works 100% Offline
- **0-LLM OS Fast-Paths:** Volume, mute, app launch, window snap/focus, clipboard read/write, bookmarks, and local file lookup (`Everything` / bounded `scandir`).
- **Native Windows CPU Perception:** UI Automation (`UIAWorker`), `Windows.Media.Ocr` (`winrt_ocr`), Hybrid SoM, `3x` Zoom Grounder, and SQLite `LayoutCache` — zero PyTorch, zero YOLO, zero local Whisper weights.
- **Deterministic Postcondition Verifier:** `compute_action_diff()` (blinking-caret rejection via `changed_pixel_pct >= 1.5%`) and `verify_postcondition()` (`file_exists`, `file_contains`, `clipboard_contains`, `window_title_contains`, `uia_value_contains`).
- **Local Memory & Routines:** SQLite `MemoryStore`, `KnowledgeGraphMemory`, `FTS5` fallback search, and `RoutineObserver` 0-LLM replay.
- **30-Task Executable Windows Benchmark:** `python -m nexus.task_bench` runs 30 non-mocked local Windows tasks with `0` cloud API spend.

---

## 1-Line Paid Escalation (`nexus.toml`)
Every model ID and lane order is declarative in `nexus.toml`. To enable paid escalation when all free-tier slots are exhausted, set:

```toml
paid_escalation = "gemini-4-neon"
```

---

## MCP Trust-Tier Security Boundary
- **Subprocess Env Isolation (`build_safe_mcp_env`):** Stdio MCP child processes receive ONLY a minimal OS allowlist (`PATH`, `SYSTEMROOT`, `TEMP`, `USERPROFILE`, etc.) plus explicit server-scoped `env` vars—never `GEMINI_API_KEY*`, `GROQ_API_KEY`, `NVIDIA_API_KEY`, `OPENROUTER_API_KEY`, `SAMBANOVA_API_KEY`, or `CLOUDFLARE_*`.
- **Fail-Closed `trust_tier` Gate:** Builtin catalog servers are tagged `builtin_readonly` or `builtin_local`; custom `register_server()` entries default to `external_untrusted` and fail closed (`requires_approval=True`) before any subprocess is spawned when `approved=False`.
- **Expanded Destructive Gate:** Tools matching `delete|drop|remove|force_push|destroy|truncate|write_file|exec|shell|run_command|eval|kill` require explicit approval.

---

## Quickstart & Verification

```powershell
# Launch React/Vite Sovereign Cockpit (--ui-mode web)
python main.py

# Run 30-Task Real Windows Benchmark
python -m nexus.task_bench

# Run Seam & Modularity Tests + Linter
ruff check .
pytest -m seam -v
pytest tests/test_architecture_modularity.py tests/test_v6_9_final_hardening.py -v
```
