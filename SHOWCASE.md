# NEXUS AI `v6.9.0` — Zero-Cost, Zero-GPU Windows Desktop Agent

> **Built and benchmarked on a 7th-Gen Dual-Core Intel i3 · 12 GB RAM · Intel UHD 620 (No GPU) · $0/month API spend.**

NEXUS AI is a local-first Windows automation agent engineered around **deterministic fast-paths, native Windows CPU perception, lazy MCP tool execution, and a 6-lane / 7-key free-tier failover engine**—reserving cloud LLM calls strictly for reasoning and grounding instead of burning tokens or local GPU memory on routine OS tasks.

---

## Measured Hardware & Performance Receipts (`v6.9.0`, 2026-12-30)

| Metric | Measured Result | Engineering Note |
| :--- | :--- | :--- |
| **Target Hardware** | **Intel i3 (7th Gen) / 12 GB RAM / 0 GPU** | Zero PyTorch, zero YOLO, zero local Whisper weights |
| **Frozen Smoke RAM (`RSS_MB`, 16s)** | **`92.51 MB`** *(headless frozen exe; `245.9 MB` full runtime)* | `ALIVE_16S=True`, `LEFTOVER_PIDS=[]` |
| **Frozen Executable (`NexusAI.exe`)** | **`19.62 MB`** *(total `dist\NexusAI\` folder: **`284.98 MB`**)* | PyInstaller one-dir build, passes Gates 1-6 & 16s live smoke |
| **30-Task Executable Windows Bench** | **`30/30 (100.0%)`** *(`p50=25.29 ms`, `p95=841.01 ms`)* | `python -m nexus.task_bench` (0 cloud spend, isolated temp dir) |
| **0-LLM OS Fast-Path Latency** | **`3.16 ms`** *(0.113 ms dispatch)* | Volume, apps, windows, clipboard, bookmarks, local file search |
| **Post-Action Visual & Focus Diff** | **`1.54 ms`** *(`128x128` mss patch + HWND)* | Blinking-caret rejection (`changed_pixel_pct >= 1.5%`) + deterministic postconditions |
| **Native Windows WinRT OCR (CPU)** | **`16.93 ms`** | `Windows.Media.Ocr` native Win32 wheels (~0 MB model weights) |
| **Automated Test Coverage** | **`42` real `@pytest.mark.seam` (`40 passed, 2 skipped`) · `480 passed, 2 skipped` headless (Gate 3)** | Non-mocked OS/audio/OCR/MCP/API seam gate + full Gate 1-6 suite |
| **Monthly Operating Cost** | **`$0 / month`** | 7-key multi-provider routing across 6 free API tiers |

---

## System Architecture

```mermaid
flowchart TD
    IN["Input Layer<br/>Right-Alt PTT / Corner Companion / Cockpit / CLI"] --> FP{"0-LLM Fast-Path Router<br/>(<50ms local Win32)"}
    FP -->|"Single-intent OS / Saved Routine"| OS["Direct OS Execution<br/>Volume, Apps, Window Snap, Clipboard, File Lookup<br/>(3.16 ms · 0 tokens)"]
    FP -->|"Compound / Multimodal"| VOICE["Live Spine & Mid-Turn Steering<br/>gemini-live-1 (default) / gemini-live-duplex-1 (opt-in)<br/>Right-Alt VoiceSteeringController"]

    VOICE --> EXEC["ThinkingExecutor + Parallel TaskKernel<br/>Headless Workers || Serialized GUI Lock"]
    EXEC --> TOOLS["Structured Tools & Lazy MCP Hub (90s Eviction)<br/>file_manager · chrome-devtools-mcp --autoConnect · Windows odr.exe"]
    EXEC --> GUI["Zero-GPU GUI Grounding Pipeline<br/>UIA + WinRT OCR (16.93ms) + Edge Contours<br/>Active-Window Crop -> 3x Zoom-and-Crop -> SQLite Layout Cache"]

    GUI --> VERIFY["1.54 ms Post-Action Visual Diff<br/>450ms Focus-Settle Poll + Cache Auto-Invalidation"]
    VERIFY -->|"verified_change=False"| GUI
    EXEC --> SAFE["DELETE GATE<br/>Cursor-Anchored Safety Diff Cards + Secret Redaction"]
    EXEC --> OBS["RoutineObserver (SQLite)<br/>Auto-compiles repeated 3+ step workflows into 0-LLM routines"]

    EXEC --> ROUTER["6-Lane, 7-Key Multi-Provider Failover<br/>Gemini Slots 1 & 2 (Tier 1 & 1.5) -> NVIDIA NIM -> OpenRouter -> Groq -> SambaNova"]
    EXEC --> CF["Cloudflare Workers AI Utility Lane<br/>@cf/baai/bge-m3 + bge-reranker-base -> SQLite FTS5 Fallback"]
```

---

## 6-Lane, 7-Key Quota-Protection Engine (`nexus.toml`)

Every model ID, capability flag, and failover order lives in `nexus.toml` (`nexus_config/model_registry.py`)—upgrading any provider to a 2027 model is a **1-line config edit** with zero code changes.

### Configured Models

| Provider | Role | Configured Model ID |
| :--- | :--- | :--- |
| `gemini` | `planner` | `gemini-helium` |
| `gemini` | `fast` | `gemini-3.5-flash-lite` |
| `gemini` | `live` | `gemini-live-1` |
| `gemini` | `live_fallback` | `gemini-4-live` |
| `gemini` | `duplex` | `gemini-live-duplex-1` |
| `gemini` | `paid_escalation` | `gemini-4-neon` |
| `nvidia` | `base_url` | `https://integrate.api.nvidia.com/v1` |
| `nvidia` | `vision_agent` | `nvidia/nemotron-3.5-super-vl-120b-a12b` |
| `nvidia` | `coding_vlm` | `qwen/qwen4-35b-a3b` |
| `nvidia` | `deep_coding` | `moonshotai/kimi-k3.1-pro` |
| `openrouter` | `base_url` | `https://openrouter.ai/api/v1` |
| `openrouter` | `auto_free` | `openrouter/free` |
| `groq` | `base_url` | `https://api.groq.com/openai/v1` |
| `groq` | `fast_text` | `qwen/qwen3.8-27b` |
| `groq` | `fast_small` | `openai/gpt-oss-20b` |
| `groq` | `heavy_text` | `openai/gpt-oss-120b` |
| `groq` | `stt` | `whisper-large-v3-turbo` |
| `sambanova` | `base_url` | `https://api.sambanova.ai/v1` |
| `sambanova` | `vision_reserve` | `gemma-4-31B-it` |
| `sambanova` | `text_reserve` | `gpt-oss-120b` |
| `cloudflare` | `base_url` | `https://api.cloudflare.com/client/v4` |
| `cloudflare` | `embeddings` | `@cf/baai/bge-m3` |
| `cloudflare` | `reranker` | `@cf/baai/bge-reranker-base` |
| `cloudflare` | `stt` | `@cf/openai/whisper` |

### Workload Routing & Strict Gemini-First Failover

| Workload Lane | Ordered Failover Cascade |
| :--- | :--- |
| `gui_planning` | `gemini:slot1` -> `gemini:slot2` -> `gemini:fast` -> `nvidia:vision_agent` -> `openrouter:auto_free` -> `sambanova:vision_reserve` |
| `background_subagent` | `nvidia:vision_agent` -> `nvidia:coding_vlm` -> `gemini:slot1` -> `gemini:slot2` -> `groq:heavy_text` -> `openrouter:auto_free` |
| `fast_triage` | `groq:fast_text` -> `nvidia:coding_vlm` -> `gemini:fast` -> `sambanova:text_reserve` |
| `web_search` | `gemini:slot1` -> `gemini:slot2` |
| `stt_backup` | `groq:stt` -> `cloudflare:stt` |
| `memory_utility` | `cloudflare:embeddings` -> `cloudflare:reranker` |

### Live 7-Key Probe Verification (`scripts/probe_v6_models.py`, v6.7.1)

| Provider | Model / Role | Status | Latency |
| :--- | :--- | :---: | :---: |
| **Gemini (2 Slots)** | `gemini-3.5-flash-lite` / `gemini-live-1` / `gemini-4-live` | `OK` | `2,204 - 6,468 ms` |
| **Groq** | `qwen/qwen3.8-27b` (`fast_text`) | `HTTP 200` | `833 ms` |
| **NVIDIA NIM** | `nvidia/nemotron-3.5-super-vl-120b-a12b` (`vision_agent`) | `HTTP 200` | `1,419 ms` |
| **OpenRouter** | `openrouter/free` (`auto_free`) | `HTTP 200` | `1,962 ms` |
| **SambaNova** | `gemma-4-31B-it` (`vision_reserve`) | `HTTP 200` | `2,508 ms` |
| **Cloudflare Workers AI** | `@cf/baai/bge-m3` (`embeddings`) | `HTTP 200` | `2,676 ms` |

---

## Real Engineering Receipts (Bugs Killed by Non-Mocked Seams)

Mocked unit tests lie on Windows desktops. Expanding the non-mocked `@pytest.mark.seam` suite to **`42` tests** directly caught and fixed real production defects:

1. **Re-Entrant Overlay Paint Deadlock (`agent_cursor.py`):** Seam rendering tests caught `_paint_overlay()` calling `get_rolling_captions()` while holding a non-re-entrant `threading.Lock`; resolved by lifting reads outside the lock and upgrading to `threading.RLock()`.
2. **Win32 Error 1400 Vanished-Window Race (`t10_window_manager.py`, `fast_path_os_actions.py`):** Closing toast/tooltip HWNDs mid-enumeration crashed `pygetwindow`; resolved with per-handle `EnumWindows` + `IsWindow` guards.
3. **35% Backend RAM Reduction (Phase 5 De-Bloat):** Uninstalled `faster-whisper`, `ctranslate2`, `av`, `huggingface_hub`, and `tokenizers`, removed dead local-Whisper fallbacks, and locked PyInstaller `excludes`—dropping core idle backend RAM from `377.6 MB` to `245.9 MB` on an Intel i3.
4. **Post-Hotkey Focus Race (`action_verifier.py`):** Added a `450 ms` editable-focus settle poll (`75 ms` steps) so `Ctrl+S` dialogs settle before typing instead of refusing on `Pane: Desktop 1`.
5. **Quota Exhaustion Resilience (`provider_failover.py`):** Proven live during the frozen `v6.7.0` smoke probe—when `gemini-live-1` Slot 1 hit `429 RESOURCE_EXHAUSTED`, Nexus booted smoothly onto `gemini-4-live` while `gemini-3.5-flash-lite`, NVIDIA NIM, OpenRouter, Groq, SambaNova, and Cloudflare stayed `HTTP 200`.

### Offline Capabilities, 1-Line Paid Floor & MCP Subprocess Isolation (`v6.9.0`)

- **Offline Capabilities (`30/30` in `nexus.task_bench`):** 0-LLM OS fast-paths, `file_manager` / `apply_patch` / `python_interpreter`, `Windows.Media.Ocr`, `3x` zoom grounder, SQLite `LayoutCache` / `MemoryStore` / `KnowledgeGraphMemory` / `RoutineObserver`, and `action_verifier` deterministic postconditions all run 100% locally with zero cloud API spend.
- **1-Line Paid Floor (`nexus.toml`):** Set `paid_escalation = "gemini-4-neon"` in `nexus.toml` to enable paid escalation when all free-tier slots are exhausted.
- **MCP Subprocess Isolation (`mcp_hub.py` + `mcp_catalog.py`):** `build_safe_mcp_env()` strips host API secrets (`GEMINI_API_KEY*`, `GROQ_API_KEY`, `NVIDIA_API_KEY`, `OPENROUTER_API_KEY`, `SAMBANOVA_API_KEY`, `CLOUDFLARE_*`, `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`) from stdio MCP child processes, while `trust_tier` (`builtin_readonly` | `builtin_local` | `external_untrusted`) fails closed before spawning unapproved external servers.

---

## Honest Comparison (Late 2026)

| Dimension | NEXUS AI `v6.9.0` | OpenAI Skydive (Windows) | Claude Cowork |
| :--- | :--- | :--- | :--- |
| **Monthly Cost** | **$0 / month** (free-tier APIs) | **$100 - $500 / month** (Pro / Business Premium) | **$20 - $200 / month** (Pro / Max / Ultra; no free tier) |
| **Routine OS Tasks** | **`3.16 ms`** (0-LLM fast paths & compiled routines) | Metered live-video credits (even while listening) | Multi-step cloud/desktop agent turns |
| **Browser & Local Tools** | Real signed-in Chrome (`--autoConnect`), lazy MCP, `odr.exe` | Primarily GUI pixel actions | Built-in folders, connectors, cloud/desktop execution |
| **Unfamiliar GUI Clicking** | **Strong (`~8.0/10`)** — WinRT OCR + 3x Zoom + 1.54ms Diff | **Best-in-class (`9.5/10`)** — custom 5 FPS live video | Solid computer use, slower screenshot loop |
| **Hardware & Ownership** | Runs on **7th-Gen i3 / 0 GPU**, 100% owned & inspectable | Closed proprietary client & weekly hour caps | Closed client; cloud-first execution on Pro/Max |

---

## Codebase Blueprint & Enforced Modularity

### Package Overview

| Package | Files | Lines of Code | Responsibility |
| :--- | :---: | :---: | :--- |
| `main.py` | 1 | 928 | Entrypoint, boot banner, `--selftest` & `--headless` CLI |
| `nexus_brain/` | 45 | 15,030 | Planning, 6-lane failover router, duplex/live sessions, fast-paths, TaskKernel, routines |
| `nexus_tools/` | 59 | 19,013 | WinRT OCR, hybrid SoM, 3x zoom-grounder, visual diff, UIA driver, OS/web/file tools |
| `nexus_overlay/` | 12 | 4,384 | WebSocket bridge, turn router, Right-Alt mid-turn steering, unified event bridge |
| `nexus_ui/` | 9 | 2,780 | Fullscreen BGRA overlay renderer, agent cursor, rolling dual-speaker captions, safety cards |
| `nexus_mcp/` | 2 | 67 | Lazy stdio MCP hub (90s eviction), real-Chrome --autoConnect, Windows 11 odr.exe discovery |
| `nexus_memory/` | 8 | 1,645 | SQLite FTS5 + Cloudflare bge-m3/reranker vector store & relative window layout cache |
| `nexus_config/` | 8 | 1,944 | Typed runtime spec & 1-line drop-in nexus.toml model registry |
| `nexus_audio/` | 6 | 2,955 | WASAPI/DirectSound output, capture, optional Porcupine wake-word (zero local Whisper) |
| `frontend/src/` | 9 | 1,957 | React/TypeScript Sovereign Cockpit UI (WebView2) |
| `scripts/` | 3 | 922 | Release Gates 1-6 pipeline, 7-key live probe & build tooling |
| **Total (Runtime + UI + Scripts)** | **162** | **51,625** | **Modular, ceiling-enforced codebase** |

### Monolith Slimming (`tests/test_architecture_modularity.py` Enforced)

| Monolith Facade | v6.0 Baseline | Current (`v6.9.0`) | Enforced Ceiling | Headroom |
| :--- | :---: | :---: | :---: | :---: |
| `nexus_tools/win_driver/uia_actions.py` | 997 | **555** | `<= 650` | 95 lines |
| `nexus_overlay/core_integration.py` | 844 | **584** | `<= 600` | 16 lines |
| `nexus_brain/live_session.py` | 737 | **485** | `<= 550` | 65 lines |
| `nexus_tools/tools/t06_desktop_automation.py` | 316 | **154** | `<= 240` | 86 lines |

### Runtime Module Index

<details>
<summary>Expand full Python runtime module index (142 modules)</summary>

| Module | Lines | Summary |
| :--- | :---: | :--- |
| `nexus_audio/audio_processor.py` | 361 | NEXUS AI v4.0 — Audio processing: silence detection, RMS calculation, normalization. |
| `nexus_audio/capture.py` | 1101 | NEXUS AI v4.0 — Unified Audio Capture Service with VAD endpointing. |
| `nexus_audio/tts_engine.py` | 964 | NEXUS AI v4.0 — edge-tts multi-profile speech engine. |
| `nexus_audio/voiceprint.py` | 91 | Lightweight local voiceprint enrollment and verification. |
| `nexus_audio/wake_word.py` | 415 | NEXUS AI v6.5 — Optional Porcupine wake-word daemon (no local Whisper bloat). |
| `nexus_brain/action_policy.py` | 783 | NEXUS AI v4.0 — Action Risk Classifier & Undo Journal |
| `nexus_brain/api_key_pool.py` | 187 | Shared thread-safe Gemini API key failover pool (zero secret logging). |
| `nexus_brain/app_tracker.py` | 264 | NEXUS AI v4.0 — Privacy-Preserving Windows App Usage Tracker |
| `nexus_brain/approval_store.py` | 326 | NEXUS AI v4.0 — SQLite Proactive Action Approval Store & Permission Memory |
| `nexus_brain/cf_utility_client.py` | 99 | Lightweight Cloudflare Workers AI utility client (bge-m3, reranker, whisper). |
| `nexus_brain/checkpoint_worker.py` | 169 | Stateless Disk-Backed Checkpoint Worker for long multi-step builds. |
| `nexus_brain/chief_of_staff.py` | 256 | NEXUS AI v4.0 — Personal Chief of Staff & Growth Engine |
| `nexus_brain/completion_verifier.py` | 218 | Ultra-Fast Flash Completion Verifier ("Reflector Gate") for compound multi-step turns. |
| `nexus_brain/complexity.py` | 178 | NEXUS AI v4.0 — Query Complexity Analyzer & Model Capabilities |
| `nexus_brain/computer_use.py` | 162 | Tier-3 Gemini Computer Use fallback with safety approval & SoM vision backup. |
| `nexus_brain/conversation_summarizer.py` | 142 | Sliding window context management & progressive compression. |
| `nexus_brain/duplex_session.py` | 102 | NEXUS AI v6.3 — Opt-In Full-Duplex Peer Mode (gemini-live-duplex-1 over v1beta Interactions). |
| `nexus_brain/dxgi_capture.py` | 326 | 60 FPS local DXGI / BitBlt ring buffer and event-driven cloud vision feeder. |
| `nexus_brain/events.py` | 416 | NEXUS AI v4.0 — Typed event bus for backend↔UI communication. |
| `nexus_brain/fast_path_os_actions.py` | 246 | NEXUS AI v6.1 — Pure local (<50ms / <100ms) OS fast-path actions (zero LLM, private WinDLL). |
| `nexus_brain/fast_path_router.py` | 252 | NEXUS AI v6.0-M3 — <50ms Deterministic 0-LLM OS Fast-Path Router. |
| `nexus_brain/focus_guard.py` | 225 | NEXUS AI v4.0 — Focus Guard & Proctored Exam Detector |
| `nexus_brain/hydra_pool.py` | 437 | NEXUS AI v4.0 — Hydra multi-provider slot pool, key rotation & SSE streaming. |
| `nexus_brain/live_audio.py` | 506 | NEXUS AI v4.0 — Gemini Live microphone pump, VAD auto-stop, and 24 kHz PCM playback. |
| `nexus_brain/live_audio_output.py` | 294 | NEXUS AI v5.5 — Dedicated jitter-free live audio output & smart device router. |
| `nexus_brain/live_config.py` | 557 | NEXUS AI v4.0 — Gemini Live configuration, schemas, and setup frame builders. |
| `nexus_brain/live_rollover.py` | 264 | Inbound Gemini Live stream, disconnect/rollover, message handling, and memory mixin. |
| `nexus_brain/live_session.py` | 485 | NEXUS AI v4.0 — Native full-duplex Gemini Live audio/vision spine. |
| `nexus_brain/live_vision.py` | 199 | NEXUS AI v4.0 — Gemini Live private mode, screen JPEG capture, diffing & rollover. |
| `nexus_brain/llm_providers.py` | 719 | NEXUS AI v4.0 — LLM provider transports (Groq, Ollama, llama.cpp, extra cloud httpx). |
| `nexus_brain/llm_router.py` | 693 | NEXUS AI v4.0 — Local-first LLM router with Ollama (primary) and Groq (optional fallback). |
| `nexus_brain/loop_guard.py` | 171 | NEXUS AI v4.0 — Agent Loop Guard |
| `nexus_brain/orchestrator.py` | 1419 | NEXUS AI v4.0 — Three-Tier ReAct Orchestrator. |
| `nexus_brain/persona.py` | 343 | NEXUS AI — Living Spoken Personality Engine. |
| `nexus_brain/precision_grounder.py` | 254 | Dual-brain RegionFocus 2-stage coarse-to-fine precision visual grounder. |
| `nexus_brain/provider_failover.py` | 183 | 6-lane multi-provider workload router with strict Gemini-first failover and cooldowns. |
| `nexus_brain/reflex_router.py` | 501 | NEXUS AI v4.0 — Zero-LLM Reflex Router, Phonetic Matcher & 'Did You Mean?' |
| `nexus_brain/routine_compiler.py` | 472 | Self-Healing Routine Compiler & 0-LLM Runner. |
| `nexus_brain/routine_observer.py` | 163 | NEXUS AI v6.4 — Auto-Prompted Learn-Once Routine Observer. |
| `nexus_brain/scheduler.py` | 265 | NEXUS AI v4.0 — Persistent Background Task Scheduler |
| `nexus_brain/service_lifecycle.py` | 345 | NEXUS AI v4.0 — Service lifecycle management with async context managers. |
| `nexus_brain/six_clocks.py` | 150 | Six Clocks Action Telemetry & Replay (observation, transport, inference, dispatch, app_respo... |
| `nexus_brain/superhuman_controller.py` | 388 | Minimal 3-Role Superhuman Controller with streaming line-by-line execution. |
| `nexus_brain/task_kernel.py` | 320 | Persistent, parallel TaskKernel layers for long-running local work. |
| `nexus_brain/thinking_executor.py` | 462 | Dual-Brain Thinking Executor (gemini-helium + adaptive thinking_level) for compound tasks. |
| `nexus_brain/timing.py` | 188 | NEXUS AI v4.0 — High-precision timing tracer for request pipeline. |
| `nexus_brain/token_counter.py` | 268 | NEXUS AI v4.0 — Accurate token counting using tiktoken. |
| `nexus_brain/video_learner.py` | 126 | Agentic video learning via Gemini video understanding (YouTube URLs & local .mp4/.webm). |
| `nexus_brain/watchers.py` | 458 | Pure-Python async event watchers. These primitives make no LLM/API calls. |
| `nexus_config/audit_logger.py` | 217 | NEXUS AI v4.0 — Enterprise Audit Logger (JSON-lines rotating log with @audited decorator). |
| `nexus_config/crash_reporter.py` | 109 | NEXUS AI v4.0 — Crash report generation and optional anonymous submission. |
| `nexus_config/hardware.py` | 504 | NEXUS AI — Hardware Auto-Profiler & Diagnostics (OpenJarvis pattern). |
| `nexus_config/health_check.py` | 231 | NEXUS AI v4.0 — Health check: validates all subsystems in < 5 seconds. |
| `nexus_config/model_registry.py` | 155 | Single-source-of-truth model & routing registry backed by nexus.toml. |
| `nexus_config/runtime_spec.py` | 324 | NEXUS AI — Declarative Runtime Spec organized around OpenJarvis's 5 Primitives: |
| `nexus_config/settings.py` | 368 | Runtime module |
| `nexus_mcp/odr_discovery.py` | 66 | Non-blocking Windows 11 native MCP registry (odr.exe) auto-discovery. |
| `nexus_memory/bm25_index.py` | 153 | NEXUS AI v4.0 — Pure-Python BM25 Keyword Index & Hybrid Rank Fusion |
| `nexus_memory/fact_extractor.py` | 160 | NEXUS AI v4.0 — Defensive Durable Fact Extractor |
| `nexus_memory/knowledge_graph.py` | 353 | NEXUS AI v4.0 — SQLite Entity-Relation Knowledge Graph Memory |
| `nexus_memory/layout_cache.py` | 161 | NEXUS AI v6.2 — SQLite Relative Layout Cache for Zero-LLM Repeat Grounding. |
| `nexus_memory/memory_store.py` | 491 | SQLite-backed permanent memory and ephemeral session scratchpad. |
| `nexus_memory/user_profile.py` | 146 | NEXUS AI v4.0 — Persistent User Profile (USER.md) & Quick Fact Store |
| `nexus_memory/vector_store.py` | 180 | SQLite FTS5 drop-in compatibility wrapper for the former vector store. |
| `nexus_overlay/audio_tap.py` | 284 | NEXUS AI v4.0 — Ring Overlay Audio Tap Manager |
| `nexus_overlay/cockpit_mixin.py` | 181 | Live telemetry and subtitle callbacks for the sovereign cockpit. |
| `nexus_overlay/config.py` | 221 | NEXUS AI v4.0 — Ring Overlay Configuration |
| `nexus_overlay/control_handlers.py` | 706 | NEXUS AI v4.0 — Modular overlay control-plane handlers (OverlayControlMixin). |
| `nexus_overlay/core_integration.py` | 584 | NEXUS AI v4.0 — Ring Overlay Core Integration |
| `nexus_overlay/event_bridge.py` | 110 | Unified overlay event bridge for captions, tool spectrum events, and final replies. |
| `nexus_overlay/phone_remote.py` | 189 | Opt-in PIN-protected LAN Phone Remote for NEXUS AI v5.0 (default OFF). |
| `nexus_overlay/turn_router.py` | 279 | Turn routing, orchestrator event handlers, and keep-alive monitor mixin for OverlayIntegration. |
| `nexus_overlay/voice_input.py` | 609 | NEXUS AI v4.0 — Overlay voice input, hold-to-talk hotkey, and fallback STT. |
| `nexus_overlay/voice_steering.py` | 75 | NEXUS AI v6.3 — Thread-Safe Right-Alt Mid-Turn Voice Steering Controller. |
| `nexus_overlay/websocket_server.py` | 1107 | NEXUS AI v4.0 - Ring Overlay WebSocket Server |
| `nexus_tools/automation_guard.py` | 386 | NEXUS AI v4.0 — Automation Guard (Double-Escape Kill Switch + Mouse Always Wins) |
| `nexus_tools/brain_steer.py` | 30 | Thread-safe mid-flight steering interrupt signal for batch/draw_path execution. |
| `nexus_tools/browser_cdp.py` | 578 | Native Chromium CDP Controller over stdlib + websockets (zero Playwright/Selenium). |
| `nexus_tools/browser_cdp_js.py` | 492 | JavaScript evaluation payloads for Native Chromium CDP controller. |
| `nexus_tools/live_sandbox.py` | 198 | Lightweight 127.0.0.1 live-reloading HTML/Three.js visual code sandbox. |
| `nexus_tools/loop_guard.py` | 110 | Duplicate-Failure Loop Breaker for NEXUS AI tool execution. |
| `nexus_tools/mcp_catalog.py` | 242 | 8-Server Lazy-Loaded MCP Catalog with `trust_tier` classification. |
| `nexus_tools/mcp_client.py` | 548 | Official MCP Python SDK client integration for NEXUS AI. |
| `nexus_tools/mcp_hub.py` | 375 | Lazy-Loaded Multi-Transport MCP Hub with Env Isolation & `trust_tier` Gate. |
| `nexus_tools/observation_diff.py` | 80 | State-diff observation compression for multi-step UI/DOM loops. |
| `nexus_tools/registry.py` | 1570 | NEXUS AI v4.0 — Tool registry + plugin loader + watchdog. |
| `nexus_tools/screen_probe.py` | 695 | NEXUS AI v4.0 — Windows UI Automation Screen Probe & Sensitive-Field Guard |
| `nexus_tools/secure_sandbox.py` | 122 | NEXUS AI v4.0 — 3-Layer Secure Python Sandbox. |
| `nexus_tools/security_guard.py` | 794 | NEXUS AI v4.0 — Security Guardrails, Data-Leak Redaction, Injection Scanner & Taint Tracking |
| `nexus_tools/tool_retriever.py` | 294 | NEXUS AI — Dynamic Top-K Tool Retriever (Hybrid BM25 + Semantic RRF). |
| `nexus_tools/tools/t01_system_command.py` | 441 | NEXUS AI v4.0 — Tool 01: Whitelisted system command execution. |
| `nexus_tools/tools/t02_file_manager.py` | 594 | NEXUS AI v4.0 — Tool 02: Unified file I/O. |
| `nexus_tools/tools/t03_web_search.py` | 289 | NEXUS AI v4.0 — Tool 03: Multi-Engine Web Search & Free Live Weather |
| `nexus_tools/tools/t04_web_fetch.py` | 317 | NEXUS AI v4.0 — Tool 04: Web content extraction. |
| `nexus_tools/tools/t05_browser_ghost.py` | 748 | NEXUS AI v4.0 — Tool 05: Playwright browser automation with Opera GX support. |
| `nexus_tools/tools/t06_desktop_automation.py` | 154 | NEXUS AI v4.0 — Tool 06: Desktop automation thin dispatcher via win_driver & UIA. |
| `nexus_tools/tools/t07_python_interpreter.py` | 187 | NEXUS AI v4.0 — Tool 07: Sandboxed Python execution. |
| `nexus_tools/tools/t10_window_manager.py` | 881 | NEXUS AI v4.0 — Tool 10: Cross-platform window management. |
| `nexus_tools/tools/t11_clipboard_manager.py` | 109 | NEXUS AI v4.0 — Tool 11: Advanced clipboard management. |
| `nexus_tools/tools/t12_local_vector_db.py` | 141 | NEXUS AI v4.0 — Tool 12: Agent-facing ChromaDB memory interface. |
| `nexus_tools/tools/t13_system_monitor.py` | 294 | NEXUS AI v4.0 — Tool 13: System monitoring via psutil. |
| `nexus_tools/tools/t15_email_client.py` | 353 | NEXUS AI v4.0 — Tool 15: Email client (SMTP send + IMAP read). |
| `nexus_tools/tools/t21_calendar_manager.py` | 431 | NEXUS AI v4.0 — Tool 21: Calendar management (iCal + Google Calendar). |
| `nexus_tools/tools/t23_open_application.py` | 1050 | NEXUS AI v4.0 — Tool 23: Robust application launcher for Windows. |
| `nexus_tools/tools/t26_scheduler.py` | 64 | NEXUS AI v4.0 — Tool 26: Persistent Task & Reminder Scheduler |
| `nexus_tools/tools/t27_mcp_bridge.py` | 120 | NEXUS AI tool for connecting to and using external MCP servers. |
| `nexus_tools/tools/t28_http_request.py` | 104 | NEXUS AI v4.0 — Tool 28: SSRF-Protected HTTP Request Tool |
| `nexus_tools/tools/t29_apply_patch.py` | 135 | NEXUS AI v4.0 — Tool 29: Unified Diff Patcher |
| `nexus_tools/tools/t32_screen_probe.py` | 140 | NEXUS AI v4.0 — Tool 32: Screen Probe (Windows UI Automation) |
| `nexus_tools/tools/t34_focus_guard.py` | 49 | NEXUS AI v4.0 — Tool 34: Focus Guard & Exam Lockdown Check |
| `nexus_tools/tools/t35_chief_of_staff.py` | 57 | NEXUS AI v4.0 — Tool 35: Personal Chief of Staff |
| `nexus_tools/tools/t38_knowledge_graph.py` | 156 | NEXUS AI v4.0 — Tool 38: Knowledge Graph, Fact Memory & User Profile (USER.md) |
| `nexus_tools/tools/t39_device_control.py` | 299 | NEXUS AI v4.0 — Tool 39: Windows Device & Personal Utilities Control |
| `nexus_tools/tools/t40_approval_guard.py` | 136 | NEXUS AI v4.0 — Tool 40: Approval Guard, Permission Memory & Live Morning Brief |
| `nexus_tools/tools/t41_core_spine.py` | 303 | Canonical action routers for consolidated web and personal operations. |
| `nexus_tools/tools/t42_task_runner.py` | 271 | Tool 12: persistent parallel TaskKernel runner. |
| `nexus_tools/uia_worker.py` | 1011 | NEXUS AI v4.0 — Persistent COM STA UIA Worker Thread |
| `nexus_tools/win_driver/action_verifier.py` | 283 | NEXUS AI v6.9.0 — Postcondition verifier, blinking-caret filter & separated timings. |
| `nexus_tools/win_driver/clipboard.py` | 115 | Safe Windows clipboard primitives with CF_UNICODETEXT guard and UndoJournal snapshots. |
| `nexus_tools/win_driver/creative_actions.py` | 493 | Creative drawing (draw_path), sustained key_hold, Ink annotate, overlay style & pipelined ba... |
| `nexus_tools/win_driver/desktop_dispatch.py` | 295 | Action dispatch body extracted from t06_desktop_automation. |
| `nexus_tools/win_driver/errors.py` | 227 | Shared error types and DPI-aware virtual screen coordinate helpers. |
| `nexus_tools/win_driver/hybrid_som.py` | 162 | NEXUS AI v6.2 — Hybrid 3-Layer Set-of-Marks (UIA -> WinRT OCR -> CPU Icon Contours). |
| `nexus_tools/win_driver/keyboard.py` | 240 | Win32 keyboard primitives (SendInput Unicode typing, hotkeys, key press/hold/release). |
| `nexus_tools/win_driver/mouse.py` | 192 | Win32 mouse primitives (click, drag, move, scroll) with UIPI & AutomationGuard support. |
| `nexus_tools/win_driver/uia_actions.py` | 555 | UIA and grounded element action handlers extracted from desktop_automation. |
| `nexus_tools/win_driver/uia_queries.py` | 315 | UIA target resolution, post-action state collection, and evidence helpers. |
| `nexus_tools/win_driver/uia_window_ops.py` | 171 | Scroll, dry-run, browser hotkey safety, and window dispatch helpers. |
| `nexus_tools/win_driver/vision.py` | 431 | Set-of-Mark, grounding, and privacy-masking helpers extracted from screen_probe. |
| `nexus_tools/win_driver/winrt_ocr.py` | 114 | NEXUS AI v6.2 — Zero-GPU Native Windows WinRT OCR Engine. |
| `nexus_tools/win_driver/zoom_grounder.py` | 134 | NEXUS AI v6.2 — Active-Window Cropping & 2-Step Zoom-and-Crop CPU Grounder (<25ms). |
| `nexus_ui/agent_cursor.py` | 804 | Unified single-window non-blocking, capture-excluded Win32 Skydive overlay. |
| `nexus_ui/canvas_overlay.py` | 105 | Full-screen click-through annotation & interactive canvas overlay controller. |
| `nexus_ui/corner_companion.py` | 419 | Borderless per-pixel alpha floating living corner companion widget (Win32 layered). |
| `nexus_ui/cursor_controller.py` | 245 | Pure headless Skydive-exact cursor physics, lifecycle state machine & hit-testing. |
| `nexus_ui/overlay_renderer.py` | 363 | Pure-Pillow premultiplied BGRA renderer for the unified Skydive overlay. |
| `nexus_ui/safety_card.py` | 75 | NEXUS AI v6.4 — Action-Anchored Safety Diff Cards with Secret Redaction & Clamping. |
| `nexus_ui/tray_launcher.py` | 88 | NEXUS AI — Silent Background & System Tray Launcher (`pythonw`). |
| `nexus_ui/webview_app.py` | 675 | NEXUS AI v4.0 - Web UI (pywebview) entry |
| `scripts/generate_showcase.py` | 385 | Runtime module |
| `scripts/probe_v6_models.py` | 235 | NEXUS AI v6.0-M0 — Read-only Gemini API capability probe. |
| `scripts/release_gate.py` | 302 | Single-command production release gate for NEXUS AI v4.0.0. |

</details>

---

## Quickstart & Verification

```powershell
# Run live desktop agent (fast dev loop)
E:\Codes\nexus-ai\venv\Scripts\python.exe main.py

# Probe all 7 API keys / 6 providers (zero secrets printed)
E:\Codes\nexus-ai\venv\Scripts\python.exe scripts/probe_v6_models.py

# Run all non-mocked OS, OCR, audio, WebSocket & failover seam tests
E:\Codes\nexus-ai\venv\Scripts\python.exe -m pytest -m seam -v

# Run full 6-gate release & frozen binary verification
E:\Codes\nexus-ai\venv\Scripts\python.exe scripts/release_gate.py
```
