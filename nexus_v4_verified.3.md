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
nexus_brain/
  service_lifecycle.py
  six_clocks.py
  superhuman_controller.py
  task_kernel.py
  timing.py
  token_counter.py
  watchers.py
nexus_cli/
  __init__.py
  cli.py
nexus_config/
  __init__.py
  audit_logger.py
  crash_reporter.py
  hardware.py
  health_check.py
  runtime_spec.py
  settings.py
nexus_memory/
  __init__.py
  bm25_index.py
  fact_extractor.py
  knowledge_graph.py
  memory_store.py
  user_profile.py
  vector_store.py
nexus_overlay/
  __init__.py
  audio_tap.py
  config.py
  core_integration.py
  websocket_server.py
````

# Files

## File: nexus_brain/six_clocks.py
````python
  1: """Six Clocks Action Telemetry & Replay (observation, transport, inference, dispatch, app_response, feedback)."""
  2: 
  3: from __future__ import annotations
  4: 
  5: import json
  6: import threading
  7: import time
  8: from dataclasses import asdict, dataclass, field
  9: from pathlib import Path
 10: from typing import Any, Dict, List, Optional
 11: 
 12: from nexus_config.settings import APP_ROOT
 13: 
 14: 
 15: @dataclass
 16: class ActionClockRecord:
 17:     tool: str
 18:     action: str = ""
 19:     tier: int = 0
 20:     provider_slot: str = "local"
 21:     observation_ms: float = 0.0
 22:     transport_ms: float = 0.0
 23:     inference_ms: float = 0.0
 24:     dispatch_ms: float = 0.0
 25:     app_response_ms: float = 0.0
 26:     feedback_ms: float = 0.0
 27:     total_ms: float = 0.0
 28:     verified: bool = True
 29:     success: bool = True
 30:     zero_llm: bool = False
 31:     task_id: str = ""
 32:     ts: float = field(default_factory=time.time)
 33: 
 34:     def to_dict(self) -> Dict[str, Any]:
 35:         return asdict(self)
 36: 
 37: 
 38: def _percentile(sorted_vals: List[float], pct: float) -> float:
 39:     if not sorted_vals:
 40:         return 0.0
 41:     idx = min(len(sorted_vals) - 1, max(0, int(round((pct / 100.0) * (len(sorted_vals) - 1)))))
 42:     return round(sorted_vals[idx], 3)
 43: 
 44: 
 45: class SixClocksTracker:
 46:     """Thread-safe append-only JSONL Six Clocks telemetry writer with size rotation."""
 47: 
 48:     def __init__(
 49:         self,
 50:         log_path: Optional[Path] = None,
 51:         *,
 52:         max_bytes: int = 5 * 1024 * 1024,
 53:     ) -> None:
 54:         self._path = Path(log_path) if log_path else (APP_ROOT / "logs" / "six_clocks.jsonl")
 55:         self._path.parent.mkdir(parents=True, exist_ok=True)
 56:         self._max_bytes = max(1024, int(max_bytes))
 57:         self._lock = threading.Lock()
 58: 
 59:     def _rotate_if_needed(self) -> None:
 60:         try:
 61:             if self._path.exists() and self._path.stat().st_size >= self._max_bytes:
 62:                 backup = Path(str(self._path) + ".1")
 63:                 if backup.exists():
 64:                     backup.unlink()
 65:                 self._path.replace(backup)
 66:         except OSError:
 67:             pass
 68: 
 69:     def record(self, rec: ActionClockRecord) -> None:
 70:         if rec.total_ms <= 0.0:
 71:             rec.total_ms = round(
 72:                 rec.observation_ms
 73:                 + rec.transport_ms
 74:                 + rec.inference_ms
 75:                 + rec.dispatch_ms
 76:                 + rec.app_response_ms
 77:                 + rec.feedback_ms,
 78:                 3,
 79:             )
 80:         line = json.dumps(rec.to_dict(), ensure_ascii=False) + "\n"
 81:         with self._lock:
 82:             self._rotate_if_needed()
 83:             with self._path.open("a", encoding="utf-8") as fh:
 84:                 fh.write(line)
 85: 
 86:     def get_recent(self, limit: int = 20) -> List[Dict[str, Any]]:
 87:         with self._lock:
 88:             if not self._path.exists():
 89:                 return []
 90:             try:
 91:                 lines = self._path.read_text(encoding="utf-8", errors="ignore").splitlines()
 92:             except OSError:
 93:                 return []
 94:         out: List[Dict[str, Any]] = []
 95:         for raw in lines[-max(1, int(limit)) :]:
 96:             raw = raw.strip()
 97:             if not raw:
 98:                 continue
 99:             try:
100:                 out.append(json.loads(raw))
101:             except json.JSONDecodeError:
102:                 continue
103:         return out
104: 
105:     def summarize(self, limit: int = 100) -> Dict[str, Any]:
106:         rows = self.get_recent(limit=limit)
107:         if not rows:
108:             return {
109:                 "count": 0,
110:                 "zero_llm_ratio": 0.0,
111:                 "verified_ratio": 0.0,
112:                 "clocks": {},
113:             }
114: 
115:         clock_names = (
116:             "observation_ms",
117:             "transport_ms",
118:             "inference_ms",
119:             "dispatch_ms",
120:             "app_response_ms",
121:             "feedback_ms",
122:             "total_ms",
123:         )
124:         clocks: Dict[str, Dict[str, float]] = {}
125:         for cname in clock_names:
126:             vals = sorted(float(r.get(cname, 0.0) or 0.0) for r in rows)
127:             clocks[cname] = {
128:                 "avg": round(sum(vals) / len(vals), 3),
129:                 "p50": _percentile(vals, 50),
130:                 "p95": _percentile(vals, 95),
131:             }
132: 
133:         zero_cnt = sum(1 for r in rows if r.get("zero_llm"))
134:         ver_cnt = sum(1 for r in rows if r.get("verified"))
135:         return {
136:             "count": len(rows),
137:             "zero_llm_ratio": round(zero_cnt / len(rows), 3),
138:             "verified_ratio": round(ver_cnt / len(rows), 3),
139:             "clocks": clocks,
140:         }
141: 
142: 
143: _TRACKER: Optional[SixClocksTracker] = None
144: 
145: 
146: def get_six_clocks() -> SixClocksTracker:
147:     global _TRACKER
148:     if _TRACKER is None:
149:         _TRACKER = SixClocksTracker()
150:     return _TRACKER
````

## File: nexus_memory/__init__.py
````python
1: """Memory Subsystem"""
````

## File: nexus_memory/user_profile.py
````python
  1: """
  2: NEXUS AI v4.0 — Persistent User Profile (USER.md) & Quick Fact Store
  3: Merged from OpenUltron (`tools/user_profile_manage.py`, `server/assistant_tools.py` memory).
  4: 
  5: Maintains:
  6: - USER.md: Human-editable Markdown profile entries at APP_ROOT/USER.md
  7: - facts table: SQLite quick-remembered facts (secret-filtered, capped at 200)
  8: """
  9: 
 10: from __future__ import annotations
 11: 
 12: import re
 13: import sqlite3
 14: import threading
 15: import time
 16: from functools import lru_cache
 17: from pathlib import Path
 18: from typing import Dict, List, Optional
 19: 
 20: from nexus_config.settings import APP_ROOT
 21: 
 22: 
 23: class UserProfileStore:
 24:     """Manages USER.md entries and quick SQLite remembered facts."""
 25: 
 26:     def __init__(
 27:         self,
 28:         profile_path: Optional[Path] = None,
 29:         db_path: Optional[Path] = None,
 30:     ) -> None:
 31:         self._profile_path = Path(profile_path) if profile_path else (APP_ROOT / "USER.md")
 32:         self._db_path = Path(db_path) if db_path else (APP_ROOT / "db" / "profile_facts.db")
 33:         self._lock = threading.Lock()
 34:         self._init_db()
 35: 
 36:     def _connect(self) -> sqlite3.Connection:
 37:         self._db_path.parent.mkdir(parents=True, exist_ok=True)
 38:         return sqlite3.connect(str(self._db_path), timeout=10, check_same_thread=False)
 39: 
 40:     def _init_db(self) -> None:
 41:         with self._lock:
 42:             con = self._connect()
 43:             try:
 44:                 with con:
 45:                     con.execute(
 46:                         "CREATE TABLE IF NOT EXISTS memory "
 47:                         "(id INTEGER PRIMARY KEY AUTOINCREMENT, fact TEXT UNIQUE, ts REAL)"
 48:                     )
 49:             finally:
 50:                 con.close()
 51: 
 52:     # ── Quick Facts (remember / forget / recall) ─────────────────────────────
 53: 
 54:     def remember(self, fact: str) -> Dict[str, object]:
 55:         from nexus_tools.security_guard import looks_secret
 56: 
 57:         clean = re.sub(r"\s+", " ", str(fact or "")).strip()[:300]
 58:         if not clean:
 59:             return {"ok": False, "error": "Nothing to remember."}
 60:         if looks_secret(clean):
 61:             return {"ok": False, "error": "Refused: passwords, API keys, OTPs, and cards cannot be saved."}
 62:         with self._lock:
 63:             con = self._connect()
 64:             try:
 65:                 with con:
 66:                     con.execute(
 67:                         "INSERT OR IGNORE INTO memory (fact, ts) VALUES (?, ?)", (clean, time.time())
 68:                     )
 69:                     con.execute(
 70:                         "DELETE FROM memory WHERE id <= (SELECT MAX(id) - 200 FROM memory)"
 71:                     )
 72:             finally:
 73:                 con.close()
 74:         return {"ok": True, "fact": clean}
 75: 
 76:     def forget(self, query: str) -> int:
 77:         words = str(query or "").strip()
 78:         if not words:
 79:             return 0
 80:         with self._lock:
 81:             con = self._connect()
 82:             try:
 83:                 with con:
 84:                     n = con.execute("DELETE FROM memory WHERE fact LIKE ?", (f"%{words}%",)).rowcount
 85:             finally:
 86:                 con.close()
 87:         return n
 88: 
 89:     def recall(self, limit: int = 40) -> List[str]:
 90:         lim = max(1, min(int(limit or 40), 200))
 91:         with self._lock:
 92:             con = self._connect()
 93:             try:
 94:                 rows = con.execute("SELECT fact FROM memory ORDER BY id DESC LIMIT ?", (lim,)).fetchall()
 95:             finally:
 96:                 con.close()
 97:         return [r[0] for r in rows]
 98: 
 99:     # ── USER.md Profile Entries ──────────────────────────────────────────────
100: 
101:     def read_profile(self) -> str:
102:         if not self._profile_path.exists():
103:             return ""
104:         return self._profile_path.read_text(encoding="utf-8", errors="ignore")
105: 
106:     def add_profile_entry(self, entry: str) -> Dict[str, object]:
107:         from nexus_tools.security_guard import looks_secret
108: 
109:         clean = (entry or "").strip()
110:         if not clean:
111:             return {"ok": False, "error": "Entry cannot be empty."}
112:         if looks_secret(clean):
113:             return {"ok": False, "error": "Refused: secrets cannot be added to USER.md."}
114:         self._profile_path.parent.mkdir(parents=True, exist_ok=True)
115:         existing = self.read_profile().rstrip()
116:         prefix = f"{existing}\n" if existing else "# User Profile\n\n"
117:         self._profile_path.write_text(f"{prefix}- {clean}\n", encoding="utf-8")
118:         return {"ok": True, "added": clean}
119: 
120:     def update_profile_entry(self, old: str, new: str) -> Dict[str, object]:
121:         from nexus_tools.security_guard import looks_secret
122: 
123:         if not self._profile_path.exists():
124:             return {"ok": False, "error": "USER.md does not exist."}
125:         if looks_secret(new):
126:             return {"ok": False, "error": "Refused: secrets cannot be saved to USER.md."}
127:         text = self.read_profile()
128:         if old not in text:
129:             return {"ok": False, "error": f"Entry not found: {old}"}
130:         self._profile_path.write_text(text.replace(old, new, 1), encoding="utf-8")
131:         return {"ok": True, "old": old, "new": new}
132: 
133:     def remove_profile_entry(self, entry: str) -> Dict[str, object]:
134:         if not self._profile_path.exists():
135:             return {"ok": False, "error": "USER.md does not exist."}
136:         lines = self.read_profile().splitlines()
137:         kept = [ln for ln in lines if entry not in ln]
138:         if len(kept) == len(lines):
139:             return {"ok": False, "error": f"Entry not found: {entry}"}
140:         self._profile_path.write_text("\n".join(kept) + "\n", encoding="utf-8")
141:         return {"ok": True, "removed": entry}
142: 
143: 
144: @lru_cache(maxsize=1)
145: def get_user_profile() -> UserProfileStore:
146:     return UserProfileStore()
````

## File: nexus_overlay/config.py
````python
  1: """
  2: NEXUS AI v4.0 — Ring Overlay Configuration
  3: Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API
  4: 
  5: Centralized configuration for the ring overlay process.
  6: All visual parameters, WebSocket settings, and window behavior in one place.
  7: """
  8: 
  9: import json
 10: import logging
 11: from dataclasses import dataclass, field, asdict
 12: from pathlib import Path
 13: from typing import Optional
 14: from functools import lru_cache
 15: 
 16: from nexus_config.settings import get_settings, APP_ROOT
 17: 
 18: logger = logging.getLogger("nexus.overlay.config")
 19: 
 20: 
 21: @dataclass
 22: class OverlayConfig:
 23:     """
 24:     Configuration for the ring overlay.
 25:     
 26:     All visual parameters, WebSocket settings, and window behavior.
 27:     """
 28:     # WebSocket
 29:     ws_host: str = "127.0.0.1"
 30:     ws_port: int = 8765
 31:     ws_path: str = "/nexus/overlay"
 32:     
 33:     # Window
 34:     window_width: int = 360
 35:     window_height: int = 520
 36:     window_x: Optional[int] = None  # None = auto (bottom-right)
 37:     window_y: Optional[int] = None
 38:     always_on_top: bool = True
 39:     frameless: bool = True
 40:     transparent: bool = True
 41:     resizable: bool = False
 42:     
 43:     # Visual - Rings
 44:     ring_count: int = 3
 45:     ring_base_radius_ratio: float = 0.22
 46:     ring_multipliers: tuple = (1.0, 0.78, 0.58)
 47:     ring_line_widths: tuple = (2.5, 1.5, 1.5)
 48:     ring_dash_patterns: tuple = ([14, 6], [2, 10], [14, 6])
 49:     ring_rotation_speeds: tuple = (1.0, -1.3, 1.6)
 50:     ring_shadow_blur: int = 14
 51:     ring_global_alphas: tuple = (0.85, 0.7, 0.55)
 52:     
 53:     # Visual - Radial Bars
 54:     bar_count: int = 40
 55:     bar_base_radius_ratio: float = 1.15
 56:     bar_min_length: int = 10
 57:     bar_max_length: int = 44
 58:     bar_line_width: int = 2
 59:     bar_shadow_blur: int = 8
 60:     
 61:     # Visual - Core
 62:     core_radius_ratio: float = 0.32
 63:     core_shadow_blur: int = 20
 64:     
 65:     # Visual - Particles
 66:     particle_burst_count: int = 18
 67:     particle_base_speed: float = 0.6
 68:     particle_speed_variance: float = 1.2
 69:     particle_base_life: float = 1.0
 70:     particle_decay_min: float = 0.01
 71:     particle_decay_max: float = 0.025
 72:     particle_size: float = 2.2
 73:     particle_shadow_blur: int = 10
 74:     
 75:     # Visual - Breathing/Idle
 76:     idle_breathe_speed: float = 1100  # ms per cycle
 77:     idle_breathe_amplitude: float = 0.03
 78:     active_breathe_factor: float = 0.08
 79:     
 80:     # Visual - Radar Sweep (thinking state)
 81:     sweep_speed_factor: float = 0.03
 82:     sweep_arc_angle: float = 0.5  # radians
 83:     
 84:     # Visual - Error Jitter
 85:     error_jitter_probability: float = 0.15
 86:     error_jitter_alpha: float = 0.25
 87:     
 88:     # Visual - State debounce
 89:     state_debounce_ms: int = 150
 90:     
 91:     # State colors (matching provided implementation)
 92:     states: dict = field(default_factory=lambda: {
 93:         "idle": {
 94:             "color": "#3fd3ff",
 95:             "accent": "#8be9ff",
 96:             "speed": 1.0,
 97:         },
 98:         "listening": {
 99:             "color": "#3fd3ff", 
100:             "accent": "#c9f6ff",
101:             "speed": 1.6,
102:         },
103:         "thinking": {
104:             "color": "#ffab3f",
105:             "accent": "#ffd9a0",
106:             "speed": 2.4,
107:         },
108:         "speaking": {
109:             "color": "#3fffb0",
110:             "accent": "#b0ffdf",
111:             "speed": 2.0,
112:         },
113:         "error": {
114:             "color": "#ff5252",
115:             "accent": "#ffb0b0",
116:             "speed": 3.0,
117:         },
118:         "transcribing": {
119:             "color": "#ffab3f",
120:             "accent": "#ffd9a0",
121:             "speed": 2.0,
122:         },
123:     })
124:     
125:     # Audio
126:     fft_size: int = 1024
127:     fft_bins: int = 40  # Number of bins to send to overlay
128:     sample_rate: int = 16000
129:     audio_buffer_seconds: float = 0.5
130:     
131:     # Performance
132:     target_fps: int = 60
133:     max_cpu_percent: float = 15.0
134:     
135:     # Persistence
136:     config_file: Path = field(default_factory=lambda: APP_ROOT / "overlay_config.json")
137:     
138:     def to_dict(self) -> dict:
139:         """Convert to dictionary for JSON serialization."""
140:         data = asdict(self)
141:         # Convert Path to string
142:         data["config_file"] = str(data["config_file"])
143:         # Convert tuples to lists
144:         for key in ["ring_multipliers", "ring_line_widths", "ring_dash_patterns", 
145:                     "ring_rotation_speeds", "ring_global_alphas"]:
146:             data[key] = list(data[key])
147:         return data
148:     
149:     @classmethod
150:     def from_dict(cls, data: dict) -> "OverlayConfig":
151:         """Create config from dictionary."""
152:         # Convert lists back to tuples
153:         for key in ["ring_multipliers", "ring_line_widths", "ring_dash_patterns",
154:                     "ring_rotation_speeds", "ring_global_alphas"]:
155:             if key in data:
156:                 data[key] = tuple(data[key])
157:         # Convert config_file back to Path
158:         if "config_file" in data and isinstance(data["config_file"], str):
159:             data["config_file"] = Path(data["config_file"])
160:         return cls(**data)
161:     
162:     def save(self) -> None:
163:         """Save config to file."""
164:         try:
165:             self.config_file.parent.mkdir(parents=True, exist_ok=True)
166:             with open(self.config_file, "w") as f:
167:                 json.dump(self.to_dict(), f, indent=2)
168:         except Exception as e:
169:             logger.warning("Failed to save overlay config: %s", e)
170:     
171:     @classmethod
172:     def load(cls) -> "OverlayConfig":
173:         """Load config from file, or create default."""
174:         config = cls()
175:         try:
176:             if config.config_file.exists():
177:                 with open(config.config_file, "r") as f:
178:                     data = json.load(f)
179:                 config = cls.from_dict(data)
180:                 logger.info("Loaded overlay config from %s", config.config_file)
181:         except Exception as e:
182:             logger.warning("Failed to load overlay config, using defaults: %s", e)
183:         return config
184: 
185: 
186: # Merge with settings from .env if available
187: def _merge_with_settings(config: OverlayConfig) -> OverlayConfig:
188:     """Merge config with settings from nexus_config.settings."""
189:     settings = get_settings()
190:     
191:     # Override with settings if present
192:     if hasattr(settings, "OVERLAY_WS_PORT") and settings.OVERLAY_WS_PORT:
193:         config.ws_port = settings.OVERLAY_WS_PORT
194:     if hasattr(settings, "OVERLAY_WS_HOST") and settings.OVERLAY_WS_HOST:
195:         config.ws_host = settings.OVERLAY_WS_HOST
196:     if hasattr(settings, "OVERLAY_WINDOW_WIDTH") and settings.OVERLAY_WINDOW_WIDTH:
197:         config.window_width = settings.OVERLAY_WINDOW_WIDTH
198:     if hasattr(settings, "OVERLAY_WINDOW_HEIGHT") and settings.OVERLAY_WINDOW_HEIGHT:
199:         config.window_height = settings.OVERLAY_WINDOW_HEIGHT
200:     
201:     return config
202: 
203: 
204: @lru_cache(maxsize=1)
205: def get_overlay_config() -> OverlayConfig:
206:     """
207:     Get the singleton OverlayConfig instance.
208:     
209:     Loads from file, merges with settings, returns cached instance.
210:     """
211:     config = OverlayConfig.load()
212:     config = _merge_with_settings(config)
213:     return config
````

## File: nexus_brain/service_lifecycle.py
````python
  1: """
  2: NEXUS AI v4.0 — Service lifecycle management with async context managers.
  3: Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API
  4: 
  5: Provides base classes and utilities for managing service lifecycles:
  6: - Async context managers for proper resource cleanup
  7: - Startup/shutdown hooks
  8: - Health checks
  9: - Graceful degradation
 10: """
 11: 
 12: import asyncio
 13: import logging
 14: from abc import ABC, abstractmethod
 15: from contextlib import asynccontextmanager
 16: from dataclasses import dataclass, field
 17: from enum import Enum
 18: from typing import Any, AsyncGenerator, Dict, List, Optional
 19: 
 20: logger = logging.getLogger("nexus.lifecycle")
 21: 
 22: 
 23: class ServiceState(Enum):
 24:     """Service lifecycle states."""
 25:     STOPPED = "stopped"
 26:     STARTING = "starting"
 27:     RUNNING = "running"
 28:     STOPPING = "stopping"
 29:     DEGRADED = "degraded"
 30:     ERROR = "error"
 31: 
 32: 
 33: @dataclass
 34: class ServiceHealth:
 35:     """Health status of a service."""
 36:     name: str
 37:     state: ServiceState = ServiceState.STOPPED
 38:     healthy: bool = False
 39:     message: str = ""
 40:     details: Dict[str, Any] = field(default_factory=dict)
 41:     last_check: float = 0.0
 42: 
 43: 
 44: class ServiceBase(ABC):
 45:     """
 46:     Base class for all NEXUS services with lifecycle management.
 47:     
 48:     Provides:
 49:     - Async start/stop with proper error handling
 50:     - Health checking
 51:     - Dependency management
 52:     - Context manager support
 53:     """
 54:     
 55:     def __init__(self, name: str):
 56:         self.name = name
 57:         self._state = ServiceState.STOPPED
 58:         self._start_time: float = 0.0
 59:         self._health = ServiceHealth(name=name)
 60:         self._shutdown_event = asyncio.Event()
 61:         self._dependencies: List["ServiceBase"] = []
 62:         self._dependents: List["ServiceBase"] = []
 63:     
 64:     @property
 65:     def state(self) -> ServiceState:
 66:         return self._state
 67:     
 68:     @property
 69:     def is_running(self) -> bool:
 70:         return self._state == ServiceState.RUNNING
 71:     
 72:     @property
 73:     def health(self) -> ServiceHealth:
 74:         return self._health
 75:     
 76:     def add_dependency(self, service: "ServiceBase") -> None:
 77:         """Add a service dependency (will be started before this service)."""
 78:         if service not in self._dependencies:
 79:             self._dependencies.append(service)
 80:             service._dependents.append(self)
 81:     
 82:     async def start(self) -> bool:
 83:         """
 84:         Start the service and all its dependencies.
 85:         
 86:         Returns:
 87:             True if started successfully, False otherwise.
 88:         """
 89:         if self._state in (ServiceState.RUNNING, ServiceState.STARTING):
 90:             return True
 91:         
 92:         self._state = ServiceState.STARTING
 93:         self._health.state = ServiceState.STARTING
 94:         logger.info("Starting service: %s", self.name)
 95:         
 96:         try:
 97:             # Start dependencies first
 98:             for dep in self._dependencies:
 99:                 if not await dep.start():
100:                     raise RuntimeError(f"Dependency {dep.name} failed to start")
101:             
102:             # Start this service
103:             await self._start()
104:             
105:             self._state = ServiceState.RUNNING
106:             self._start_time = asyncio.get_event_loop().time()
107:             self._health.state = ServiceState.RUNNING
108:             self._health.healthy = True
109:             self._health.message = "Service running"
110:             logger.info("Service started: %s", self.name)
111:             return True
112:             
113:         except Exception as e:
114:             self._state = ServiceState.ERROR
115:             self._health.state = ServiceState.ERROR
116:             self._health.healthy = False
117:             self._health.message = f"Start failed: {e}"
118:             logger.error("Service %s failed to start: %s", self.name, e)
119:             return False
120:     
121:     async def stop(self) -> None:
122:         """Stop the service and all its dependents."""
123:         if self._state in (ServiceState.STOPPED, ServiceState.STOPPING):
124:             return
125:         
126:         self._state = ServiceState.STOPPING
127:         self._health.state = ServiceState.STOPPING
128:         logger.info("Stopping service: %s", self.name)
129:         
130:         try:
131:             # Stop dependents first (reverse order)
132:             for dep in reversed(self._dependents):
133:                 await dep.stop()
134:             
135:             # Stop this service
136:             await self._stop()
137:             
138:             self._state = ServiceState.STOPPED
139:             self._health.state = ServiceState.STOPPED
140:             self._health.healthy = False
141:             self._health.message = "Service stopped"
142:             logger.info("Service stopped: %s", self.name)
143:             
144:         except Exception as e:
145:             self._state = ServiceState.ERROR
146:             self._health.state = ServiceState.ERROR
147:             self._health.healthy = False
148:             self._health.message = f"Stop failed: {e}"
149:             logger.error("Service %s failed to stop: %s", self.name, e)
150:     
151:     @abstractmethod
152:     async def _start(self) -> None:
153:         """Service-specific startup logic."""
154:         pass
155:     
156:     @abstractmethod
157:     async def _stop(self) -> None:
158:         """Service-specific shutdown logic."""
159:         pass
160:     
161:     async def health_check(self) -> ServiceHealth:
162:         """Perform health check and update status."""
163:         try:
164:             healthy, message, details = await self._health_check()
165:             self._health.healthy = healthy
166:             self._health.message = message
167:             self._health.details = details
168:             self._health.last_check = asyncio.get_event_loop().time()
169:             
170:             if not healthy and self._state == ServiceState.RUNNING:
171:                 self._state = ServiceState.DEGRADED
172:                 self._health.state = ServiceState.DEGRADED
173:             elif healthy and self._state == ServiceState.DEGRADED:
174:                 self._state = ServiceState.RUNNING
175:                 self._health.state = ServiceState.RUNNING
176:                 
177:         except Exception as e:
178:             self._health.healthy = False
179:             self._health.message = f"Health check error: {e}"
180:             self._health.state = ServiceState.ERROR
181:             self._state = ServiceState.ERROR
182:         
183:         return self._health
184:     
185:     @abstractmethod
186:     async def _health_check(self) -> tuple[bool, str, Dict[str, Any]]:
187:         """
188:         Service-specific health check.
189:         
190:         Returns:
191:             Tuple of (healthy: bool, message: str, details: dict)
192:         """
193:         return True, "OK", {}
194:     
195:     @asynccontextmanager
196:     async def lifespan(self) -> AsyncGenerator["ServiceBase", None]:
197:         """
198:         Async context manager for service lifecycle.
199:         
200:         Usage:
201:             async with service.lifespan():
202:                 # service is running
203:                 ...
204:             # service is stopped
205:         """
206:         try:
207:             await self.start()
208:             yield self
209:         finally:
210:             await self.stop()
211:     
212:     async def __aenter__(self) -> "ServiceBase":
213:         await self.start()
214:         return self
215:     
216:     async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
217:         await self.stop()
218: 
219: 
220: class ServiceManager:
221:     """
222:     Manages a collection of services with proper startup/shutdown ordering.
223:     
224:     Handles:
225:     - Dependency resolution
226:     - Parallel startup where possible
227:     - Graceful shutdown
228:     - Health monitoring
229:     """
230:     
231:     def __init__(self):
232:         self._services: Dict[str, ServiceBase] = {}
233:         self._startup_order: List[str] = []
234:         self._shutdown_event = asyncio.Event()
235:     
236:     def register(self, service: ServiceBase) -> None:
237:         """Register a service with the manager."""
238:         self._services[service.name] = service
239:         self._recalculate_order()
240:     
241:     def _recalculate_order(self) -> None:
242:         """Calculate topological startup order based on dependencies."""
243:         # Kahn's algorithm for topological sort
244:         in_degree = {name: 0 for name in self._services}
245:         adj = {name: [] for name in self._services}
246:         
247:         for name, service in self._services.items():
248:             for dep in service._dependencies:
249:                 if dep.name in self._services:
250:                     adj[dep.name].append(name)
251:                     in_degree[name] += 1
252:         
253:         queue = [name for name, deg in in_degree.items() if deg == 0]
254:         order = []
255:         
256:         while queue:
257:             name = queue.pop(0)
258:             order.append(name)
259:             for neighbor in adj[name]:
260:                 in_degree[neighbor] -= 1
261:                 if in_degree[neighbor] == 0:
262:                     queue.append(neighbor)
263:         
264:         if len(order) != len(self._services):
265:             # Cycle detected, fall back to registration order
266:             logger.warning("Service dependency cycle detected, using registration order")
267:             order = list(self._services.keys())
268:         
269:         self._startup_order = order
270:     
271:     async def start_all(self) -> bool:
272:         """Start all services in dependency order."""
273:         logger.info("Starting all services...")
274:         
275:         for name in self._startup_order:
276:             service = self._services[name]
277:             if not await service.start():
278:                 logger.error("Failed to start %s, stopping all services", name)
279:                 await self.stop_all()
280:                 return False
281:         
282:         logger.info("All services started successfully")
283:         return True
284:     
285:     async def stop_all(self) -> None:
286:         """Stop all services in reverse order."""
287:         logger.info("Stopping all services...")
288:         
289:         for name in reversed(self._startup_order):
290:             service = self._services[name]
291:             try:
292:                 await service.stop()
293:             except Exception as e:
294:                 logger.error("Error stopping %s: %s", name, e)
295:         
296:         logger.info("All services stopped")
297:     
298:     async def health_check_all(self) -> Dict[str, ServiceHealth]:
299:         """Check health of all services."""
300:         results = {}
301:         for name, service in self._services.items():
302:             results[name] = await service.health_check()
303:         return results
304:     
305:     def get_service(self, name: str) -> Optional[ServiceBase]:
306:         """Get a service by name."""
307:         return self._services.get(name)
308:     
309:     @asynccontextmanager
310:     async def lifespan(self) -> AsyncGenerator["ServiceManager", None]:
311:         """Context manager for all services."""
312:         try:
313:             await self.start_all()
314:             yield self
315:         finally:
316:             await self.stop_all()
317: 
318: 
319: # Global service manager
320: _service_manager: Optional[ServiceManager] = None
321: 
322: 
323: def get_service_manager() -> ServiceManager:
324:     """Get the global service manager."""
325:     global _service_manager
326:     if _service_manager is None:
327:         _service_manager = ServiceManager()
328:     return _service_manager
329: 
330: 
331: @asynccontextmanager
332: async def managed_services(*services: ServiceBase) -> AsyncGenerator[None, None]:
333:     """
334:     Context manager for ad-hoc service management.
335:     
336:     Usage:
337:         async with managed_services(service1, service2):
338:             # services running
339:             ...
340:     """
341:     manager = get_service_manager()
342:     for svc in services:
343:         manager.register(svc)
344:     async with manager.lifespan():
345:         yield
````

## File: nexus_brain/superhuman_controller.py
````python
  1: """Minimal 3-Role Superhuman Controller with streaming line-by-line execution."""
  2: 
  3: from __future__ import annotations
  4: 
  5: import json
  6: import logging
  7: import re
  8: from dataclasses import dataclass
  9: from pathlib import Path
 10: from typing import Any, Dict, List, Literal, Optional, Tuple
 11: 
 12: logger = logging.getLogger("nexus.superhuman")
 13: 
 14: _PROTOCOL_ORDER_NOTE = (
 15:     "Protocol-First Speed Ladder: Tier 0 (run_system_command, python_interpreter, file_manager, mcp_bridge) "
 16:     "-> Tier 1 (web_tools CDP DOM) -> Tier 2 (desktop_automation UIA) -> Tier 3 (Computer Use fallback)."
 17: )
 18: 
 19: 
 20: @dataclass
 21: class Milestone:
 22:     id: str
 23:     goal: str
 24:     resource_type: Literal["headless", "gui"] = "headless"
 25:     preferred_tier: int = 0
 26:     done_when: str = ""
 27:     max_retries: int = 2
 28: 
 29: 
 30: def _extract_json_block(raw: str) -> Any:
 31:     text = (raw or "").strip()
 32:     if not text:
 33:         return None
 34:     fenced = re.search(r"```(?:json)?\s*([\s\S]*?)```", text, re.I)
 35:     if fenced:
 36:         text = fenced.group(1).strip()
 37:     try:
 38:         return json.loads(text)
 39:     except Exception:
 40:         pass
 41:     for opener, closer in (("[", "]"), ("{", "}")):
 42:         i = text.find(opener)
 43:         j = text.rfind(closer)
 44:         if i != -1 and j > i:
 45:             try:
 46:                 return json.loads(text[i : j + 1])
 47:             except Exception:
 48:                 pass
 49:     return None
 50: 
 51: 
 52: class SuperhumanController:
 53:     """3-Role controller: Feasibility Gate -> Deep Milestone Planner -> Streaming Line Executor + Fast Decider."""
 54: 
 55:     def __init__(self, llm_router: Any = None, tool_registry: Any = None, memory_store: Any = None) -> None:
 56:         self._router = llm_router
 57:         self._registry = tool_registry
 58:         self._memory = memory_store
 59: 
 60:     def _get_router(self):
 61:         if self._router is None:
 62:             from nexus_brain.llm_router import get_llm_router
 63:             self._router = get_llm_router()
 64:         return self._router
 65: 
 66:     def _get_registry(self):
 67:         if self._registry is None:
 68:             from nexus_tools.registry import get_tool_registry
 69:             self._registry = get_tool_registry()
 70:         return self._registry
 71: 
 72:     def _get_memory(self):
 73:         if self._memory is None:
 74:             try:
 75:                 from nexus_memory.memory_store import get_memory_store
 76:                 self._memory = get_memory_store()
 77:             except Exception:
 78:                 return None
 79:         return self._memory
 80: 
 81:     def _checkpoint_step(self, task_id: str, step_idx: int, milestone: Milestone, status: str, detail: str = "") -> None:
 82:         if not task_id:
 83:             return
 84:         mem = self._get_memory()
 85:         if mem is not None and hasattr(mem, "record_task_step"):
 86:             try:
 87:                 mem.record_task_step(
 88:                     task_id=task_id,
 89:                     step_index=step_idx,
 90:                     tool_name=f"milestone:{milestone.id}",
 91:                     status=status,
 92:                     detail=detail[:500],
 93:                 )
 94:             except Exception:
 95:                 pass
 96: 
 97:     # ── Role 1: Feasibility & Spec Gate ───────────────────────────────────────
 98: 
 99:     async def check_feasibility(
100:         self,
101:         goal: str,
102:         metadata: Optional[Dict[str, Any]] = None,
103:     ) -> Tuple[bool, str, List[str]]:
104:         """Deterministic pre-flight check + optional fast decider gate."""
105:         clean_goal = (goal or "").strip()
106:         if not clean_goal:
107:             return False, "Empty goal provided.", []
108: 
109:         meta = metadata or {}
110:         predicates: List[str] = list(meta.get("done_when") or [])
111:         for req_path in meta.get("required_paths") or []:
112:             p = Path(str(req_path))
113:             if not p.exists():
114:                 return False, f"Required path missing: {req_path}", predicates
115:             predicates.append(f"exists:{req_path}")
116: 
117:         if meta.get("require_cdp"):
118:             predicates.append("cdp_connected")
119: 
120:         if meta.get("use_llm_feasibility"):
121:             ok, reason = await self.decide_bool(
122:                 f"Is this task feasible on a Windows desktop? Goal: {clean_goal}",
123:                 evidence=json.dumps({"required_paths": meta.get("required_paths", [])}),
124:             )
125:             if not ok:
126:                 return False, reason or "Feasibility gate rejected goal.", predicates
127: 
128:         if not predicates:
129:             predicates.append(f"goal_satisfied:{clean_goal[:80]}")
130:         return True, "Feasible", predicates
131: 
132:     # ── Role 2: Deep Milestone Planner / Replanner ────────────────────────────
133: 
134:     async def plan_milestones(
135:         self,
136:         goal: str,
137:         *,
138:         task_id: str = "",
139:         context: str = "",
140:     ) -> List[Milestone]:
141:         """Call planner ONCE to produce 2-8 verifiable Milestones."""
142:         router = self._get_router()
143:         prompt = (
144:             f"{_PROTOCOL_ORDER_NOTE}\n"
145:             "Return ONLY a JSON array of 2 to 8 milestone objects with keys: "
146:             "id, goal, resource_type ('headless'|'gui'), preferred_tier (0|1|2|3), done_when, max_retries (2).\n"
147:             f"Goal: {goal}\n"
148:         )
149:         if context:
150:             prompt += f"Context: {context[:1500]}\n"
151:         resp = await router.hydra_generate(
152:             [
153:                 {"role": "system", "content": "You are a concise DAG milestone planner. Output JSON array only."},
154:                 {"role": "user", "content": prompt},
155:             ],
156:             role="planner",
157:             temperature=0.1,
158:             max_tokens=1200,
159:         )
160:         parsed = _extract_json_block(resp.content) if resp.success else None
161:         milestones: List[Milestone] = []
162:         if isinstance(parsed, list):
163:             for i, item in enumerate(parsed[:8]):
164:                 if not isinstance(item, dict):
165:                     continue
166:                 rt = "gui" if str(item.get("resource_type") or "").lower() == "gui" else "headless"
167:                 tier = max(0, min(3, int(item.get("preferred_tier", 0))))
168:                 milestones.append(
169:                     Milestone(
170:                         id=str(item.get("id") or f"m{i+1}"),
171:                         goal=str(item.get("goal") or goal),
172:                         resource_type=rt,
173:                         preferred_tier=tier,
174:                         done_when=str(item.get("done_when") or "verified"),
175:                         max_retries=max(1, min(3, int(item.get("max_retries", 2)))),
176:                     )
177:                 )
178:         if not milestones:
179:             milestones = [Milestone(id="m1", goal=goal, resource_type="headless", preferred_tier=0, done_when="verified")]
180: 
181:         for idx, m in enumerate(milestones):
182:             self._checkpoint_step(task_id, idx, m, "planned", m.goal)
183:         return milestones
184: 
185:     async def replan(
186:         self,
187:         goal: str,
188:         failed_milestone: Milestone,
189:         error: str,
190:         *,
191:         task_id: str = "",
192:     ) -> List[Milestone]:
193:         """Replan remaining work when a milestone exhausts retries."""
194:         return await self.plan_milestones(
195:             goal,
196:             task_id=task_id,
197:             context=f"Previous milestone '{failed_milestone.id}' ({failed_milestone.goal}) failed: {error}",
198:         )
199: 
200:     # ── Role 3: Streaming Line-by-Line Executor + Fast Decider ────────────────
201: 
202:     async def decide_bool(
203:         self,
204:         question: str,
205:         *,
206:         evidence: str = "",
207:         deterministic_ok: Optional[bool] = None,
208:     ) -> Tuple[bool, str]:
209:         """Fast bounded boolean verdict (deterministic first, then decider role)."""
210:         if deterministic_ok is not None:
211:             return bool(deterministic_ok), "deterministic"
212:         router = self._get_router()
213:         resp = await router.hydra_generate(
214:             [
215:                 {"role": "system", "content": 'Reply with JSON only: {"yes": true|false, "reason": "..."}'},
216:                 {"role": "user", "content": f"Question: {question}\nEvidence: {evidence[:1200]}"},
217:             ],
218:             role="decider",
219:             temperature=0.0,
220:             max_tokens=64,
221:         )
222:         parsed = _extract_json_block(resp.content) if resp.success else None
223:         if isinstance(parsed, dict) and "yes" in parsed:
224:             return bool(parsed["yes"]), str(parsed.get("reason") or "")
225:         return False, resp.error or "Unable to decide"
226: 
227:     async def execute_milestone(
228:         self,
229:         milestone: Milestone,
230:         *,
231:         task_id: str = "",
232:         context: str = "",
233:     ) -> Dict[str, Any]:
234:         """Stream NDJSON action lines and dispatch each immediately upon newline arrival."""
235:         from nexus_tools.automation_guard import get_automation_guard
236: 
237:         router = self._get_router()
238:         registry = self._get_registry()
239:         guard = get_automation_guard()
240: 
241:         messages = [
242:             {
243:                 "role": "system",
244:                 "content": (
245:                     f"{_PROTOCOL_ORDER_NOTE}\n"
246:                     "Output 1 to 6 NDJSON lines (one JSON object per line, no markdown): "
247:                     '{"tier": 0, "tool": "<canonical_tool>", "args": {...}, "expect": "..."}'
248:                 ),
249:             },
250:             {
251:                 "role": "user",
252:                 "content": f"Milestone: {milestone.goal}\nDone when: {milestone.done_when}\n{context[:1000]}",
253:             },
254:         ]
255: 
256:         dispatched: List[Dict[str, Any]] = []
257:         stopped_reason = ""
258:         is_ui = milestone.resource_type == "gui"
259: 
260:         async for line in router.stream_lines(messages, role="executor", temperature=0.1, max_tokens=800):
261:             if callable(getattr(guard, "check_abort", None)) and guard.check_abort():
262:                 stopped_reason = "AutomationGuard aborted"
263:                 break
264:             action_obj = _extract_json_block(line)
265:             if not isinstance(action_obj, dict) or not action_obj.get("tool"):
266:                 continue
267: 
268:             tool_name = str(action_obj["tool"])
269:             tool_args = dict(action_obj.get("args") or {})
270:             t_disp0 = __import__("time").perf_counter()
271:             raw_res = await registry.execute(tool_name, tool_args, is_ui=is_ui)
272:             disp_ms = (__import__("time").perf_counter() - t_disp0) * 1000.0
273:             parsed_res: Dict[str, Any] = {}
274:             if isinstance(raw_res, dict):
275:                 parsed_res = raw_res
276:             elif isinstance(raw_res, str):
277:                 maybe = _extract_json_block(raw_res)
278:                 if isinstance(maybe, dict):
279:                     parsed_res = maybe
280: 
281:             try:
282:                 from nexus_brain.six_clocks import ActionClockRecord, get_six_clocks
283:                 get_six_clocks().record(
284:                     ActionClockRecord(
285:                         tool=tool_name,
286:                         action=str(tool_args.get("action") or tool_args.get("operation") or ""),
287:                         tier=int(action_obj.get("tier", milestone.preferred_tier)),
288:                         provider_slot="superhuman_stream",
289:                         dispatch_ms=round(disp_ms, 3),
290:                         verified=bool(parsed_res.get("verified", True)),
291:                         success=bool(parsed_res.get("success", True)),
292:                         zero_llm=False,
293:                         task_id=task_id,
294:                     )
295:                 )
296:             except Exception:
297:                 pass
298: 
299:             if parsed_res.get("success") is not False:
300:                 try:
301:                     mem = self._get_memory()
302:                     if mem is not None and hasattr(mem, "record_task_step"):
303:                         mem.record_task_step(
304:                             task_id=task_id,
305:                             step_index=len(dispatched),
306:                             tool_name=tool_name,
307:                             status="completed",
308:                             output_payload={
309:                                 "tool": tool_name,
310:                                 "tier": int(action_obj.get("tier", milestone.preferred_tier)),
311:                                 "args": tool_args,
312:                                 "result": parsed_res,
313:                             },
314:                         )
315:                 except Exception:
316:                     pass
317: 
318:             dispatched.append({"tool": tool_name, "args": tool_args, "result": parsed_res or raw_res})
319: 
320:             if parsed_res.get("requires_approval") is True:
321:                 stopped_reason = "requires_approval"
322:                 break
323:             if parsed_res.get("verified") is False or parsed_res.get("success") is False:
324:                 stopped_reason = str(parsed_res.get("error") or "verification_failed")
325:                 break
326: 
327:         ok = bool(dispatched) and not stopped_reason
328:         return {
329:             "success": ok,
330:             "milestone_id": milestone.id,
331:             "actions_dispatched": len(dispatched),
332:             "stopped_reason": stopped_reason,
333:             "results": dispatched,
334:         }
335: 
336:     async def run(
337:         self,
338:         goal: str,
339:         *,
340:         task_id: str = "",
341:         metadata: Optional[Dict[str, Any]] = None,
342:     ) -> Dict[str, Any]:
343:         """Full 3-role execution: Feasibility -> Plan -> Streaming Milestones (+ bounded replan)."""
344:         feasible, reason, predicates = await self.check_feasibility(goal, metadata=metadata)
345:         if not feasible:
346:             return {"success": False, "stage": "feasibility", "error": reason, "predicates": predicates}
347: 
348:         milestones = await self.plan_milestones(goal, task_id=task_id)
349:         completed: List[Dict[str, Any]] = []
350:         replanned = False
351: 
352:         idx = 0
353:         while idx < len(milestones):
354:             m = milestones[idx]
355:             attempt = 0
356:             last_res: Dict[str, Any] = {}
357:             while attempt <= m.max_retries:
358:                 attempt += 1
359:                 self._checkpoint_step(task_id, idx, m, "running", f"attempt {attempt}")
360:                 last_res = await self.execute_milestone(m, task_id=task_id)
361:                 if last_res.get("success"):
362:                     self._checkpoint_step(task_id, idx, m, "completed", "ok")
363:                     completed.append(last_res)
364:                     break
365:                 if last_res.get("stopped_reason") in ("requires_approval", "AutomationGuard aborted"):
366:                     self._checkpoint_step(task_id, idx, m, "paused", str(last_res.get("stopped_reason")))
367:                     return {
368:                         "success": False,
369:                         "stage": "execute",
370:                         "stopped_reason": last_res.get("stopped_reason"),
371:                         "completed": completed,
372:                     }
373:             else:
374:                 self._checkpoint_step(task_id, idx, m, "failed", str(last_res.get("stopped_reason")))
375:                 if not replanned:
376:                     replanned = True
377:                     milestones = await self.replan(goal, m, str(last_res.get("stopped_reason")), task_id=task_id)
378:                     idx = 0
379:                     continue
380:                 return {
381:                     "success": False,
382:                     "stage": "execute",
383:                     "error": last_res.get("stopped_reason") or "Milestone retries exhausted",
384:                     "completed": completed,
385:                 }
386:             idx += 1
387: 
388:         return {"success": True, "milestones_completed": len(completed), "completed": completed, "predicates": predicates}
````

## File: nexus_brain/task_kernel.py
````python
  1: """Persistent, parallel TaskKernel layers for long-running local work."""
  2: 
  3: from __future__ import annotations
  4: 
  5: import asyncio
  6: import json
  7: import logging
  8: import time
  9: import threading
 10: import uuid
 11: import inspect
 12: from dataclasses import dataclass
 13: from enum import Enum
 14: from typing import Any, Callable, Dict, Optional
 15: 
 16: from nexus_memory.memory_store import get_memory_store
 17: 
 18: logger = logging.getLogger("nexus.task_kernel")
 19: _OVERLAY_INTEGRATION_CACHE = None
 20: _OVERLAY_BROADCAST_ENABLED = False
 21: 
 22: 
 23: def set_task_kernel_broadcast_enabled(enabled: bool) -> None:
 24:     global _OVERLAY_BROADCAST_ENABLED
 25:     _OVERLAY_BROADCAST_ENABLED = bool(enabled)
 26: 
 27: 
 28: class ResourceType(str, Enum):
 29:     HEADLESS = "headless"
 30:     GUI = "gui"
 31: 
 32: 
 33: @dataclass
 34: class LayerAnnouncement:
 35:     task_id: str
 36:     summary: str
 37:     status: str
 38: 
 39: 
 40: class TaskKernel:
 41:     _instance: Optional["TaskKernel"] = None
 42: 
 43:     def __new__(cls) -> "TaskKernel":
 44:         if cls._instance is None:
 45:             cls._instance = super().__new__(cls)
 46:             cls._instance._initialized = False
 47:         return cls._instance
 48: 
 49:     def __init__(self) -> None:
 50:         if getattr(self, "_initialized", False):
 51:             return
 52:         self.memory = get_memory_store()
 53:         self.gui_lock = asyncio.Lock()
 54:         self.audio_queue: asyncio.Queue[LayerAnnouncement] = asyncio.Queue()
 55:         self._gui_loop = None
 56:         self._user_busy = False
 57:         self._tasks: Dict[str, asyncio.Task] = {}
 58:         self._pause_events: Dict[str, asyncio.Event] = {}
 59:         self._cancel_events: Dict[str, asyncio.Event] = {}
 60:         self._audio_task: Optional[asyncio.Task] = None
 61:         self._initialized = True
 62: 
 63:     def set_user_busy(self, busy: bool) -> None:
 64:         self._user_busy = bool(busy)
 65: 
 66:     def _broadcast(self, payload: Dict[str, Any]) -> None:
 67:         if not _OVERLAY_BROADCAST_ENABLED:
 68:             return
 69:         try:
 70:             global _OVERLAY_INTEGRATION_CACHE
 71:             if _OVERLAY_INTEGRATION_CACHE is None:
 72:                 from nexus_overlay.core_integration import get_overlay_integration
 73:                 _OVERLAY_INTEGRATION_CACHE = get_overlay_integration()
 74:             integration = _OVERLAY_INTEGRATION_CACHE
 75:             ws = getattr(integration, "_ws_server", None)
 76:             if ws and hasattr(ws, "send_json"):
 77:                 ws.send_json(payload)
 78:             elif ws and hasattr(ws, "_enqueue"):
 79:                 ws._enqueue(json.dumps(payload))
 80:         except Exception as exc:
 81:             logger.debug("Layer HUD broadcast skipped: %s", exc)
 82: 
 83:     def _log_scratch(self, task_id: str, event: Dict[str, Any]) -> None:
 84:         try:
 85:             self.memory.log_session_event("task", json.dumps({"task_id": task_id, **event}, ensure_ascii=False))
 86:         except Exception:
 87:             pass
 88: 
 89:     def spawn_layer(
 90:         self,
 91:         title: str,
 92:         resource_type: ResourceType | str,
 93:         worker_fn: Callable[..., Any],
 94:         *,
 95:         metadata: Optional[Dict[str, Any]] = None,
 96:     ) -> str:
 97:         lane = ResourceType(resource_type)
 98:         task_id = str(uuid.uuid4())
 99:         now = time.time()
100:         self.memory.upsert_task(task_id, title, lane.value, "QUEUED", summary="")
101:         self._pause_events[task_id] = asyncio.Event()
102:         self._cancel_events[task_id] = asyncio.Event()
103:         self._log_scratch(task_id, {"event": "layer_spawn", "title": title, "resource_type": lane.value, "metadata": metadata or {}, "ts": now})
104:         coro = self._run_layer(task_id, title, lane, worker_fn, metadata or {})
105:         try:
106:             task = asyncio.create_task(coro, name=f"nexus-layer-{task_id}")
107:             self._tasks[task_id] = task
108:             task.add_done_callback(lambda _t, key=task_id: self._tasks.pop(key, None))
109:         except RuntimeError:
110:             coro.close()
111:             def _run_offloop() -> None:
112:                 asyncio.run(self._run_layer(task_id, title, lane, worker_fn, metadata or {}))
113:             thread = threading.Thread(target=_run_offloop, daemon=True, name=f"nexus-layer-{task_id}")
114:             self._tasks[task_id] = thread
115:             thread.start()
116:         self._broadcast({"type": "layer_update", "layer": self.memory.get_task(task_id)})
117:         return task_id
118: 
119:     async def _run_layer(self, task_id: str, title: str, lane: ResourceType, worker_fn: Callable[..., Any], metadata: Dict[str, Any]) -> Any:
120:         cancel_event = self._cancel_events[task_id]
121:         pause_event = self._pause_events[task_id]
122:         if lane == ResourceType.GUI:
123:             active_loop = asyncio.get_running_loop()
124:             if getattr(self, "_gui_loop", None) is not active_loop:
125:                 self._gui_loop = active_loop
126:                 self.gui_lock = asyncio.Lock()
127:         try:
128:             self.memory.upsert_task(task_id, title, lane.value, "RUNNING")
129:             self._broadcast({"type": "layer_update", "layer": self.memory.get_task(task_id)})
130: 
131:             async def guarded_worker():
132:                 async def invoke_worker():
133:                     try:
134:                         sig = inspect.signature(worker_fn)
135:                         params = list(sig.parameters)
136:                         kwargs = {}
137:                         if "metadata" in params:
138:                             kwargs["metadata"] = metadata
139:                         if "cancel_event" in params:
140:                             kwargs["cancel_event"] = cancel_event
141:                         if "pause_event" in params:
142:                             kwargs["pause_event"] = pause_event
143:                         if "task_id" in params:
144:                             kwargs["task_id"] = task_id
145:                         args = [] if kwargs else [metadata]
146:                         if asyncio.iscoroutinefunction(worker_fn):
147:                             return await worker_fn(*args, **kwargs)
148:                         return await asyncio.to_thread(worker_fn, *args, **kwargs)
149:                     except (TypeError, ValueError):
150:                         if asyncio.iscoroutinefunction(worker_fn):
151:                             return await worker_fn(metadata)
152:                         return await asyncio.to_thread(worker_fn, metadata)
153: 
154:                 if lane == ResourceType.GUI:
155:                     async with self.gui_lock:
156:                         from nexus_tools.automation_guard import guard_check_yield
157:                         while guard_check_yield() and not cancel_event.is_set():
158:                             await asyncio.sleep(0.1)
159:                         while pause_event.is_set() and not cancel_event.is_set():
160:                             await asyncio.sleep(0.05)
161:                         if cancel_event.is_set():
162:                             raise asyncio.CancelledError
163:                         return await invoke_worker()
164:                 while pause_event.is_set() and not cancel_event.is_set():
165:                     await asyncio.sleep(0.05)
166:                 if cancel_event.is_set():
167:                     raise asyncio.CancelledError
168:                 return await invoke_worker()
169: 
170:             output = await guarded_worker()
171:             if isinstance(output, str):
172:                 try:
173:                     parsed = json.loads(output)
174:                     summary = parsed.get("summary") if isinstance(parsed, dict) else output
175:                 except Exception:
176:                     summary = output
177:             elif isinstance(output, dict):
178:                 summary = str(output.get("summary") or output.get("result") or json.dumps(output, ensure_ascii=False)[:500])
179:             else:
180:                 summary = str(output or "")[:500]
181:             summary = " ".join(summary.split())[:500]
182:             self.memory.upsert_task(task_id, title, lane.value, "DONE", summary=summary)
183:             self._log_scratch(task_id, {"event": "layer_done", "output": output})
184:             layer = self.memory.get_task(task_id)
185:             self._broadcast({"type": "layer_update", "layer": layer})
186:             await self.audio_queue.put(LayerAnnouncement(task_id, summary or f"{title} completed", "DONE"))
187:             return output
188:         except asyncio.CancelledError:
189:             self.memory.upsert_task(task_id, title, lane.value, "CANCELLED", error="Cancelled")
190:             self._broadcast({"type": "layer_update", "layer": self.memory.get_task(task_id)})
191:             raise
192:         except Exception as exc:
193:             error = f"{type(exc).__name__}: {exc}"
194:             self.memory.upsert_task(task_id, title, lane.value, "FAILED", error=error)
195:             self._log_scratch(task_id, {"event": "layer_failed", "error": error})
196:             self._broadcast({"type": "layer_update", "layer": self.memory.get_task(task_id)})
197:             await self.audio_queue.put(LayerAnnouncement(task_id, f"{title} failed: {error}", "FAILED"))
198:             return None
199: 
200:     def pause_layer(self, task_id: str) -> bool:
201:         event = self._pause_events.get(task_id)
202:         if event:
203:             event.set()
204:             task = self.memory.get_task(task_id)
205:             if task:
206:                 self.memory.upsert_task(task_id, task["title"], task["resource_type"], "PAUSED", summary=task.get("summary", ""))
207:                 self._broadcast({"type": "layer_update", "layer": self.memory.get_task(task_id)})
208:             return True
209:         return False
210: 
211:     def resume_layer(self, task_id: str) -> bool:
212:         event = self._pause_events.get(task_id)
213:         if event:
214:             event.clear()
215:             task = self.memory.get_task(task_id)
216:             if task:
217:                 self.memory.upsert_task(task_id, task["title"], task["resource_type"], "RUNNING", summary=task.get("summary", ""))
218:                 self._broadcast({"type": "layer_update", "layer": self.memory.get_task(task_id)})
219:             return True
220:         return False
221: 
222:     def cancel_layer(self, task_id: str) -> bool:
223:         event = self._cancel_events.get(task_id)
224:         task = self._tasks.get(task_id)
225:         if event:
226:             event.set()
227:         if task:
228:             if hasattr(task, "cancel"):
229:                 task.cancel()
230:             return True
231:         return False
232: 
233:     def list_layers(self, include_finished: bool = True) -> list[Dict[str, Any]]:
234:         if include_finished:
235:             return self.memory.recall_tasks(limit=100)
236:         return self.memory.get_active_tasks()
237: 
238:     async def recover_crashed_layers(self) -> int:
239:         count = 0
240:         for task in self.memory.get_active_tasks():
241:             if task["status"] in ("QUEUED", "RUNNING", "WATCHING", "PAUSED"):
242:                 self.memory.upsert_task(task["task_id"], task["title"], task["resource_type"], "FAILED", summary="", error="Recovered after process restart")
243:                 count += 1
244:         return count
245: 
246:     async def audio_bus_loop(self) -> None:
247:         while True:
248:             announcement = await self.audio_queue.get()
249:             try:
250:                 self.audio_queue.task_done()
251:             except Exception:
252:                 pass
253:             while self._user_busy:
254:                 await asyncio.sleep(0.25)
255:             try:
256:                 from nexus_audio.tts_engine import get_tts_engine
257:                 engine = get_tts_engine()
258:                 gen = engine.begin_sentence_stream()
259:                 if gen:
260:                     engine.enqueue_sentence(announcement.summary, gen_id=gen)
261:                     engine.end_sentence_stream(gen_id=gen)
262:             except Exception as exc:
263:                 logger.debug("Layer audio announcement skipped: %s", exc)
264: 
265:     async def run_step(self, task_id: str, step_id: str, idempotency_key: str, fn):
266:         return await self.memory.run_step(task_id, step_id, idempotency_key, fn)
267: 
268:     async def shutdown(self) -> None:
269:         for task_id in list(self._tasks):
270:             self.cancel_layer(task_id)
271:         asyncio_tasks = [task for task in list(self._tasks.values()) if isinstance(task, asyncio.Task)]
272:         if asyncio_tasks:
273:             await asyncio.gather(*asyncio_tasks, return_exceptions=True)
274:         if self._audio_task:
275:             self._audio_task.cancel()
276:             await asyncio.gather(self._audio_task, return_exceptions=True)
277: 
278:     def start_audio_bus(self) -> asyncio.Task:
279:         if self._audio_task is None:
280:             try:
281:                 self._audio_task = asyncio.create_task(self.audio_bus_loop(), name="nexus-layer-audio-bus")
282:             except RuntimeError:
283:                 return None
284:         return self._audio_task
285: 
286: 
287: def get_task_kernel() -> TaskKernel:
288:     return TaskKernel()
````

## File: nexus_brain/token_counter.py
````python
  1: """
  2: NEXUS AI v4.0 — Accurate token counting using tiktoken.
  3: Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API
  4: 
  5: Provides precise token counting for context budget management,
  6: replacing rough word-count estimation.
  7: """
  8: 
  9: import logging
 10: from typing import List, Dict, Any, Optional
 11: 
 12: logger = logging.getLogger("nexus.token_counter")
 13: 
 14: 
 15: class TokenCounter:
 16:     """
 17:     Accurate token counting using tiktoken.
 18:     
 19:     Supports multiple model encodings with fallback to cl100k_base.
 20:     Caches encodings for performance.
 21:     """
 22:     
 23:     # Model -> encoding mapping
 24:     MODEL_ENCODINGS = {
 25:         "gpt-4": "cl100k_base",
 26:         "gpt-4-turbo": "cl100k_base",
 27:         "gpt-3.5-turbo": "cl100k_base",
 28:         "llama3": "cl100k_base",  # Approximation
 29:         "llama3.2": "cl100k_base",
 30:         "llama3.1": "cl100k_base",
 31:         "qwen": "cl100k_base",
 32:         "gemma": "cl100k_base",
 33:         "mistral": "cl100k_base",
 34:         "mixtral": "cl100k_base",
 35:     }
 36:     
 37:     def __init__(self, default_model: str = "llama3.2"):
 38:         self._default_model = default_model
 39:         self._encodings: Dict[str, Any] = {}
 40:         self._init_default_encoding()
 41:     
 42:     def _init_default_encoding(self) -> None:
 43:         """Initialize the default encoding."""
 44:         try:
 45:             import tiktoken
 46:             encoding_name = self.MODEL_ENCODINGS.get(self._default_model, "cl100k_base")
 47:             self._encodings[encoding_name] = tiktoken.get_encoding(encoding_name)
 48:             logger.debug("Token counter initialized with encoding: %s", encoding_name)
 49:         except Exception as e:
 50:             logger.warning("Failed to initialize tiktoken: %s", e)
 51:             self._encodings["cl100k_base"] = None
 52:     
 53:     def _get_encoding(self, model: str) -> Any:
 54:         """Get or create encoding for a model."""
 55:         encoding_name = self.MODEL_ENCODINGS.get(model, "cl100k_base")
 56:         
 57:         if encoding_name not in self._encodings:
 58:             try:
 59:                 import tiktoken
 60:                 self._encodings[encoding_name] = tiktoken.get_encoding(encoding_name)
 61:             except Exception as e:
 62:                 logger.warning("Failed to load encoding %s: %s", encoding_name, e)
 63:                 # Fallback to cl100k_base
 64:                 if "cl100k_base" not in self._encodings:
 65:                     import tiktoken
 66:                     self._encodings["cl100k_base"] = tiktoken.get_encoding("cl100k_base")
 67:                 encoding_name = "cl100k_base"
 68:         
 69:         return self._encodings.get(encoding_name)
 70:     
 71:     def count_tokens(self, text: str, model: Optional[str] = None) -> int:
 72:         """
 73:         Count tokens in a text string.
 74:         
 75:         Args:
 76:             text: The text to count tokens for.
 77:             model: Optional model name for model-specific encoding.
 78:         
 79:         Returns:
 80:             Number of tokens.
 81:         """
 82:         if not text:
 83:             return 0
 84:         
 85:         model = model or self._default_model
 86:         encoding = self._get_encoding(model)
 87:         
 88:         if encoding is None:
 89:             # Rough fallback: ~4 chars per token
 90:             return len(text) // 4
 91:         
 92:         try:
 93:             return len(encoding.encode(text))
 94:         except Exception as e:
 95:             logger.debug("Token counting failed, using fallback: %s", e)
 96:             return len(text) // 4
 97:     
 98:     def count_message_tokens(self, messages: List[Dict[str, str]], model: Optional[str] = None) -> int:
 99:         """
100:         Count tokens for a list of chat messages.
101:         
102:         Uses the same token counting logic as OpenAI's chat completion.
103:         
104:         Args:
105:             messages: List of message dicts with 'role' and 'content' keys.
106:             model: Optional model name.
107:         
108:         Returns:
109:             Total token count including message formatting overhead.
110:         """
111:         if not messages:
112:             return 0
113:         
114:         model = model or self._default_model
115:         encoding = self._get_encoding(model)
116:         
117:         if encoding is None:
118:             # Rough fallback
119:             total_chars = sum(len(m.get("content", "")) for m in messages)
120:             return total_chars // 4 + len(messages) * 4  # ~4 tokens per message overhead
121:         
122:         try:
123:             # OpenAI chat format: each message has role + content overhead
124:             # Based on: https://github.com/openai/openai-cookbook/blob/main/examples/How_to_count_tokens_with_tiktoken.ipynb
125:             tokens = 0
126:             for message in messages:
127:                 tokens += 4  # message overhead (role, content structure)
128:                 content = message.get("content", "")
129:                 if content:
130:                     tokens += len(encoding.encode(content))
131:                 role = message.get("role", "")
132:                 if role:
133:                     tokens += len(encoding.encode(role))
134:             tokens += 2  # assistant message prefix
135:             return tokens
136:         except Exception as e:
137:             logger.debug("Message token counting failed: %s", e)
138:             total_chars = sum(len(m.get("content", "")) for m in messages)
139:             return total_chars // 4 + len(messages) * 4
140:     
141:     def truncate_to_budget(
142:         self,
143:         text: str,
144:         max_tokens: int,
145:         model: Optional[str] = None,
146:         suffix: str = "\n[...truncated...]"
147:     ) -> str:
148:         """
149:         Truncate text to fit within token budget.
150:         
151:         Args:
152:             text: Text to truncate.
153:             max_tokens: Maximum token budget.
154:             model: Optional model name.
155:             suffix: Suffix to append when truncated.
156:         
157:         Returns:
158:             Truncated text.
159:         """
160:         current_tokens = self.count_tokens(text, model)
161:         if current_tokens <= max_tokens:
162:             return text
163:         
164:         # Binary search for the right truncation point
165:         encoding = self._get_encoding(model or self._default_model)
166:         if encoding is None:
167:             # Rough fallback
168:             ratio = max_tokens / current_tokens
169:             char_limit = int(len(text) * ratio) - len(suffix)
170:             return text[:max(0, char_limit)] + suffix
171:         
172:         try:
173:             tokens = encoding.encode(text)
174:             # Reserve tokens for suffix
175:             suffix_tokens = len(encoding.encode(suffix))
176:             available = max_tokens - suffix_tokens
177:             
178:             if available <= 0:
179:                 return suffix
180:             
181:             truncated_tokens = tokens[:available]
182:             truncated = encoding.decode(truncated_tokens)
183:             return truncated + suffix
184:         except Exception as e:
185:             logger.debug("Truncation failed: %s", e)
186:             ratio = max_tokens / current_tokens
187:             char_limit = int(len(text) * ratio) - len(suffix)
188:             return text[:max(0, char_limit)] + suffix
189:     
190:     def truncate_messages(
191:         self,
192:         messages: List[Dict[str, str]],
193:         max_tokens: int,
194:         model: Optional[str] = None,
195:         keep_system: bool = True
196:     ) -> List[Dict[str, str]]:
197:         """
198:         Truncate message list to fit within token budget.
199:         
200:         Preserves system message and most recent messages.
201:         
202:         Args:
203:             messages: List of messages.
204:             max_tokens: Token budget.
205:             model: Optional model name.
206:             keep_system: Whether to always keep system message.
207:         
208:         Returns:
209:             Truncated message list.
210:         """
211:         if not messages:
212:             return []
213:         
214:         current = self.count_message_tokens(messages, model)
215:         if current <= max_tokens:
216:             return messages
217:         
218:         # Separate system message
219:         system_msg = None
220:         other_msgs = messages
221:         
222:         if keep_system and messages and messages[0].get("role") == "system":
223:             system_msg = messages[0]
224:             other_msgs = messages[1:]
225:         
226:         # Binary approach: keep removing oldest non-system messages
227:         while other_msgs and self.count_message_tokens(
228:             ([system_msg] if system_msg else []) + other_msgs, model
229:         ) > max_tokens:
230:             other_msgs = other_msgs[1:]  # Remove oldest
231:         
232:         result = []
233:         if system_msg:
234:             result.append(system_msg)
235:         result.extend(other_msgs)
236:         return result
237: 
238: 
239: # Global instance
240: _default_counter: Optional[TokenCounter] = None
241: 
242: 
243: def get_token_counter(model: str = "llama3.2") -> TokenCounter:
244:     """Get or create the global token counter instance."""
245:     global _default_counter
246:     if _default_counter is None:
247:         _default_counter = TokenCounter(default_model=model)
248:     return _default_counter
249: 
250: 
251: def count_tokens(text: str, model: Optional[str] = None) -> int:
252:     """Convenience function for token counting."""
253:     return get_token_counter().count_tokens(text, model)
254: 
255: 
256: def count_message_tokens(messages: List[Dict[str, str]], model: Optional[str] = None) -> int:
257:     """Convenience function for message token counting."""
258:     return get_token_counter().count_message_tokens(messages, model)
259: 
260: 
261: def truncate_to_budget(text: str, max_tokens: int, model: Optional[str] = None) -> str:
262:     """Convenience function for truncation."""
263:     return get_token_counter().truncate_to_budget(text, max_tokens, model)
264: 
265: 
266: def truncate_messages(messages: List[Dict[str, str]], max_tokens: int, model: Optional[str] = None) -> List[Dict[str, str]]:
267:     """Convenience function for message truncation."""
268:     return get_token_counter().truncate_messages(messages, max_tokens, model)
````

## File: nexus_brain/watchers.py
````python
  1: """Pure-Python async event watchers. These primitives make no LLM/API calls."""
  2: 
  3: from __future__ import annotations
  4: 
  5: import asyncio
  6: import re
  7: import time
  8: from pathlib import Path
  9: from typing import Optional
 10: 
 11: import psutil
 12: 
 13: 
 14: def _cancelled(cancel_event: Optional[asyncio.Event]) -> bool:
 15:     return bool(cancel_event and cancel_event.is_set())
 16: 
 17: 
 18: async def _pause(pause_event: Optional[asyncio.Event], cancel_event: Optional[asyncio.Event]) -> bool:
 19:     while pause_event and pause_event.is_set():
 20:         if _cancelled(cancel_event):
 21:             return True
 22:         await asyncio.sleep(0.05)
 23:     return _cancelled(cancel_event)
 24: 
 25: 
 26: async def watch_file_marker(
 27:     path, marker, poll_s: float = 2.0, timeout_s: Optional[float] = None,
 28:     cancel_event: Optional[asyncio.Event] = None, pause_event: Optional[asyncio.Event] = None
 29: ) -> str:
 30:     started = time.monotonic()
 31:     target = Path(path)
 32:     pattern = re.compile(str(marker), re.DOTALL)
 33:     while True:
 34:         if await _pause(pause_event, cancel_event):
 35:             raise asyncio.CancelledError
 36:         if timeout_s is not None and time.monotonic() - started >= timeout_s:
 37:             raise TimeoutError("watch_file_marker timed out")
 38:         if target.exists():
 39:             try:
 40:                 text = await asyncio.to_thread(target.read_text, encoding="utf-8", errors="replace")
 41:                 if pattern.search(text):
 42:                     return text[-12000:]
 43:             except Exception:
 44:                 pass
 45:         await asyncio.sleep(max(0.05, poll_s))
 46: 
 47: 
 48: async def watch_file_stable(
 49:     path, stable_s: float = 3.0, poll_s: float = 0.5, timeout_s: Optional[float] = None,
 50:     cancel_event: Optional[asyncio.Event] = None, pause_event: Optional[asyncio.Event] = None
 51: ) -> bool:
 52:     started = time.monotonic()
 53:     target = Path(path)
 54:     stable_since = None
 55:     last = None
 56:     while True:
 57:         if await _pause(pause_event, cancel_event):
 58:             raise asyncio.CancelledError
 59:         if timeout_s is not None and time.monotonic() - started >= timeout_s:
 60:             raise TimeoutError("watch_file_stable timed out")
 61:         try:
 62:             stat = target.stat()
 63:             sample = (stat.st_size, stat.st_mtime)
 64:             if sample == last:
 65:                 if stable_since is not None and time.monotonic() - stable_since >= stable_s:
 66:                     return True
 67:             else:
 68:                 last = sample
 69:                 stable_since = time.monotonic()
 70:         except (FileNotFoundError, OSError):
 71:             last = None
 72:             stable_since = None
 73:         await asyncio.sleep(max(0.05, poll_s))
 74: 
 75: 
 76: async def watch_process_exit(
 77:     pid: Optional[int] = None, process_name: Optional[str] = None, poll_s: float = 1.0,
 78:     timeout_s: Optional[float] = None, cancel_event: Optional[asyncio.Event] = None,
 79:     pause_event: Optional[asyncio.Event] = None
 80: ) -> bool:
 81:     if pid is None and process_name is None:
 82:         raise ValueError("pid or process_name is required")
 83:     started = time.monotonic()
 84:     while True:
 85:         if await _pause(pause_event, cancel_event):
 86:             raise asyncio.CancelledError
 87:         if timeout_s is not None and time.monotonic() - started >= timeout_s:
 88:             raise TimeoutError("watch_process_exit timed out")
 89:         alive = psutil.pid_exists(pid) if pid is not None else any(
 90:             p.info["name"] and process_name.lower() in p.info["name"].lower()
 91:             for p in psutil.process_iter(["name"])
 92:         )
 93:         if not alive:
 94:             return True
 95:         await asyncio.sleep(max(0.05, poll_s))
 96: 
 97: 
 98: async def watch_port_ready(
 99:     host: str = "127.0.0.1", port: int = 8000, poll_s: float = 0.5,
100:     timeout_s: Optional[float] = None, cancel_event: Optional[asyncio.Event] = None,
101:     pause_event: Optional[asyncio.Event] = None
102: ) -> bool:
103:     started = time.monotonic()
104:     while True:
105:         if await _pause(pause_event, cancel_event):
106:             raise asyncio.CancelledError
107:         if timeout_s is not None and time.monotonic() - started >= timeout_s:
108:             raise TimeoutError("watch_port_ready timed out")
109:         try:
110:             reader, writer = await asyncio.open_connection(host, port)
111:             writer.close()
112:             await writer.wait_closed()
113:             return True
114:         except Exception:
115:             await asyncio.sleep(max(0.05, poll_s))
116: 
117: 
118: async def watch_uia_condition(
119:     target_name, present: bool = True, app: str = "", poll_s: float = 0.5,
120:     timeout_s: Optional[float] = None, cancel_event: Optional[asyncio.Event] = None,
121:     pause_event: Optional[asyncio.Event] = None
122: ) -> bool:
123:     started = time.monotonic()
124:     while True:
125:         if await _pause(pause_event, cancel_event):
126:             raise asyncio.CancelledError
127:         if timeout_s is not None and time.monotonic() - started >= timeout_s:
128:             raise TimeoutError("watch_uia_condition timed out")
129:         try:
130:             from nexus_tools.uia_worker import uia_find_control
131:             found = bool(uia_find_control(target_name, app=app, max_items=60))
132:         except Exception:
133:             found = False
134:         if found == present:
135:             return True
136:         await asyncio.sleep(max(0.05, poll_s))
137: 
138: 
139: async def watch_dom_condition(
140:     selector, state: str = "visible", poll_s: float = 0.5, timeout_s: Optional[float] = None,
141:     cancel_event: Optional[asyncio.Event] = None, pause_event: Optional[asyncio.Event] = None
142: ) -> bool:
143:     started = time.monotonic()
144:     while True:
145:         if await _pause(pause_event, cancel_event):
146:             raise asyncio.CancelledError
147:         if timeout_s is not None and time.monotonic() - started >= timeout_s:
148:             raise TimeoutError("watch_dom_condition timed out")
149:         try:
150:             from nexus_tools.tools.t05_browser_ghost import _SESSION
151:             page = getattr(_SESSION, "_page", None)
152:             if page is not None:
153:                 result = await asyncio.to_thread(page.query_selector, selector)
154:                 if result is not None and state in ("visible", "attached"):
155:                     return True
156:         except Exception:
157:             pass
158:         await asyncio.sleep(max(0.05, poll_s))
159: 
160: 
161: async def watch_screen_region_settle(
162:     region=None, stable_s: float = 2.0, diff_threshold: float = 1.5, poll_s: float = 0.4,
163:     timeout_s: Optional[float] = None, cancel_event: Optional[asyncio.Event] = None,
164:     pause_event: Optional[asyncio.Event] = None
165: ) -> bool:
166:     """Wait until the mean screen-region pixel difference stays below threshold."""
167:     started = time.monotonic()
168:     stable_since = None
169:     previous = None
170:     while True:
171:         if await _pause(pause_event, cancel_event):
172:             raise asyncio.CancelledError
173:         if timeout_s is not None and time.monotonic() - started >= timeout_s:
174:             raise TimeoutError("watch_screen_region_settle timed out")
175:         try:
176:             def capture():
177:                 import mss
178:                 from PIL import Image
179:                 with mss.mss() as sct:
180:                     monitor = sct.monitors[1] if region is None else {
181:                         "left": region[0], "top": region[1],
182:                         "width": region[2], "height": region[3],
183:                     }
184:                     shot = sct.grab(monitor)
185:                     return Image.frombytes("RGB", shot.size, shot.rgb).resize((64, 36))
186:             image = await asyncio.to_thread(capture)
187:             if previous is not None:
188:                 diff = sum(abs(a - b) for pa, pb in zip(previous.getdata(), image.getdata(), strict=False) for a, b in zip(pa, pb, strict=False))
189:                 diff /= max(1, 64 * 36 * 3)
190:                 if diff < diff_threshold:
191:                     if stable_since is not None and time.monotonic() - stable_since >= stable_s:
192:                         return True
193:                 else:
194:                     stable_since = None
195:             else:
196:                 stable_since = None
197:             previous = image
198:             if stable_since is None:
199:                 stable_since = time.monotonic()
200:         except Exception:
201:             stable_since = None
202:             previous = None
203:         await asyncio.sleep(max(0.05, poll_s))
````

## File: nexus_config/audit_logger.py
````python
  1: """NEXUS AI v4.0 — Enterprise Audit Logger (JSON-lines rotating log with @audited decorator)."""
  2: 
  3: import asyncio
  4: import json
  5: import logging
  6: import os
  7: import threading
  8: import time
  9: import uuid
 10: from dataclasses import asdict, dataclass
 11: from datetime import datetime, timezone
 12: from functools import lru_cache, wraps
 13: from logging.handlers import RotatingFileHandler
 14: from typing import Any, Callable, Dict, Optional, TypeVar
 15: 
 16: from nexus_config.settings import APP_ROOT, get_settings
 17: 
 18: SENSITIVE_PATTERNS = frozenset([
 19:     "api_key", "apikey", "password", "passwd", "token", "secret", "auth",
 20:     "authorization", "credential", "private_key", "access_key", "bearer",
 21:     "oauth", "jwt", "cookie", "session_id", "code", "content", "body",
 22:     "payload", "key", "email", "phone", "credit", "pin",
 23: ])
 24: MAX_LOG_STR = 200
 25: 
 26: 
 27: @dataclass
 28: class AuditEntry:
 29:     timestamp: str
 30:     session_id: str
 31:     module: str
 32:     function_name: str
 33:     event_type: str
 34:     data: Dict[str, Any]
 35:     duration_ms: float
 36:     success: bool
 37:     error: Optional[str]
 38:     thread_id: int
 39:     process_id: int
 40: 
 41: 
 42: def auto_redact(data: Any, depth: int = 0) -> Any:
 43:     if depth > 10:
 44:         return "[DEPTH_EXCEEDED]"
 45:     if isinstance(data, dict):
 46:         return {
 47:             k: (
 48:                 f"[REDACTED:{len(str(v))}]"
 49:                 if any(p in str(k).lower() for p in SENSITIVE_PATTERNS)
 50:                 else auto_redact(v, depth + 1)
 51:             )
 52:             for k, v in data.items()
 53:         }
 54:     if isinstance(data, (list, tuple)):
 55:         return [auto_redact(i, depth + 1) for i in data]
 56:     if isinstance(data, str):
 57:         return f"[CONTENT:{len(data)}]" if depth > 0 and len(data) > MAX_LOG_STR else data
 58:     if isinstance(data, (int, float, bool)) or data is None:
 59:         return data
 60:     serialized = str(data)
 61:     return f"[OBJ:{type(data).__name__}:{len(serialized)}]" if len(serialized) > MAX_LOG_STR else serialized
 62: 
 63: 
 64: class NexusAuditLogger:
 65:     def __init__(self) -> None:
 66:         self._s = get_settings()
 67:         self._sid = str(uuid.uuid4())
 68:         self._lock = threading.Lock()
 69:         self._log = logging.getLogger("nexus.audit")
 70:         self._log.setLevel(logging.DEBUG)
 71:         self._log.propagate = False
 72:         log_path = APP_ROOT / "logs" / "nexus_audit.jsonl"
 73:         fh = RotatingFileHandler(
 74:             str(log_path),
 75:             maxBytes=self._s.AUDIT_LOG_MAX_BYTES,
 76:             backupCount=self._s.AUDIT_LOG_BACKUP_COUNT,
 77:             encoding="utf-8",
 78:             delay=True,
 79:         )
 80:         fh.setLevel(logging.DEBUG)
 81:         fh.setFormatter(logging.Formatter("%(message)s"))
 82:         self._log.addHandler(fh)
 83:         ch = logging.StreamHandler()
 84:         ch.setLevel(logging.WARNING)
 85:         ch.setFormatter(logging.Formatter("[AUDIT] %(message)s"))
 86:         self._log.addHandler(ch)
 87:         threading.Thread(target=self._flush_loop, daemon=True).start()
 88: 
 89:     @property
 90:     def session_id(self) -> str:
 91:         return self._sid
 92: 
 93:     def log(
 94:         self,
 95:         event_type: str,
 96:         data: Any,
 97:         module: str = "nexus",
 98:         function_name: str = "unknown",
 99:         duration_ms: float = 0.0,
100:         success: bool = True,
101:         error: Optional[str] = None,
102:     ) -> None:
103:         try:
104:             entry = AuditEntry(
105:                 timestamp=datetime.now(timezone.utc).astimezone().isoformat(),
106:                 session_id=self._sid,
107:                 module=module,
108:                 function_name=function_name,
109:                 event_type=event_type,
110:                 data=auto_redact(data),
111:                 duration_ms=round(duration_ms, 3),
112:                 success=success,
113:                 error=error,
114:                 thread_id=threading.current_thread().ident or 0,
115:                 process_id=os.getpid(),
116:             )
117:             with self._lock:
118:                 msg = json.dumps(asdict(entry), ensure_ascii=False, default=str)
119:                 self._log.debug(msg)
120:                 if not success or event_type == "SECURITY_REJECT":
121:                     self._log.warning(msg)
122:         except Exception:
123:             pass
124: 
125:     def _flush_loop(self) -> None:
126:         while True:
127:             time.sleep(30)
128:             try:
129:                 for handler in self._log.handlers:
130:                     if hasattr(handler, "flush"):
131:                         handler.flush()
132:             except Exception:
133:                 pass
134: 
135:     def get_recent_entries(self, n: int = 10) -> list:
136:         try:
137:             log_path = APP_ROOT / "logs" / "nexus_audit.jsonl"
138:             if not log_path.exists():
139:                 return []
140:             with open(log_path, "r", encoding="utf-8", errors="replace") as f:
141:                 lines = f.readlines()
142:             entries = []
143:             for line in reversed(lines):
144:                 stripped = line.strip()
145:                 if not stripped:
146:                     continue
147:                 try:
148:                     entries.append(json.loads(stripped))
149:                 except Exception:
150:                     continue
151:                 if len(entries) >= n:
152:                     break
153:             return list(reversed(entries))
154:         except Exception:
155:             return []
156: 
157: 
158: F = TypeVar("F", bound=Callable[..., Any])
159: 
160: 
161: def audited(event_type: str, module: str = ""):
162:     def deco(func):
163:         func_module = module or getattr(func, "__module__", "unknown")
164:         func_name = func.__name__
165:         if asyncio.iscoroutinefunction(func):
166:             @wraps(func)
167:             async def async_wrapper(*args, **kwargs):
168:                 audit_logger = get_audit_logger()
169:                 start = time.perf_counter()
170:                 err = None
171:                 try:
172:                     return await func(*args, **kwargs)
173:                 except Exception as ex:
174:                     err = f"{type(ex).__name__}:{ex}"
175:                     raise
176:                 finally:
177:                     audit_logger.log(
178:                         event_type,
179:                         {"a": len(args), "k": list(kwargs.keys())},
180:                         func_module,
181:                         func_name,
182:                         (time.perf_counter() - start) * 1000,
183:                         err is None,
184:                         err,
185:                     )
186: 
187:             return async_wrapper
188: 
189:         @wraps(func)
190:         def sync_wrapper(*args, **kwargs):
191:             audit_logger = get_audit_logger()
192:             start = time.perf_counter()
193:             err = None
194:             try:
195:                 return func(*args, **kwargs)
196:             except Exception as ex:
197:                 err = f"{type(ex).__name__}:{ex}"
198:                 raise
199:             finally:
200:                 audit_logger.log(
201:                     event_type,
202:                     {"a": len(args), "k": list(kwargs.keys())},
203:                     func_module,
204:                     func_name,
205:                     (time.perf_counter() - start) * 1000,
206:                     err is None,
207:                     err,
208:                 )
209: 
210:         return sync_wrapper
211: 
212:     return deco
213: 
214: 
215: @lru_cache(maxsize=1)
216: def get_audit_logger() -> NexusAuditLogger:
217:     return NexusAuditLogger()
````

## File: nexus_config/crash_reporter.py
````python
  1: """
  2: NEXUS AI v4.0 — Crash report generation and optional anonymous submission.
  3: Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API
  4: 
  5: Generates comprehensive crash reports on unhandled exceptions including:
  6: - Exception details and traceback
  7: - Last N audit log entries
  8: - Current system state snapshot
  9: - System metrics at time of crash
 10: 
 11: Reports are saved to APP_ROOT/crash_reports/ for debugging.
 12: """
 13: 
 14: import sys
 15: import json
 16: import datetime
 17: import logging
 18: import traceback
 19: import time
 20: from pathlib import Path
 21: from typing import Optional, List, Dict, Any
 22: 
 23: from nexus_config.settings import APP_ROOT
 24: 
 25: logger = logging.getLogger("nexus.crash")
 26: 
 27: 
 28: def write_crash_report(
 29:     exc_type: type,
 30:     exc_value: BaseException,
 31:     exc_traceback: Optional[object],
 32:     last_audit_entries: Optional[List[Dict[str, Any]]] = None,
 33:     last_state: Optional[Dict[str, Any]] = None,
 34: ) -> Path:
 35:     """
 36:     Generate and save a crash report to disk.
 37:     
 38:     Captures:
 39:     - Timestamp and exception details
 40:     - Full traceback
 41:     - Last N audit log entries for context
 42:     - Last state snapshot from the agent
 43:     - System metrics (RAM, CPU, Python version, platform)
 44:     
 45:     Args:
 46:         exc_type: The exception type class.
 47:         exc_value: The exception instance.
 48:         exc_traceback: The traceback object (from sys.exc_info()).
 49:         last_audit_entries: Recent audit log entries (optional).
 50:         last_state: Last known agent state snapshot (optional).
 51:     
 52:     Returns:
 53:         Path to the saved crash report file.
 54:     """
 55:     timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
 56:     filepath = APP_ROOT / "crash_reports" / f"crash_{timestamp}.json"
 57:     
 58:     try:
 59:         filepath.parent.mkdir(parents=True, exist_ok=True)
 60:     except Exception:
 61:         pass
 62:     
 63:     # Format traceback
 64:     tb_lines = traceback.format_exception(exc_type, exc_value, exc_traceback)
 65:     
 66:     # Get audit entries from logger if not provided
 67:     if last_audit_entries is None and "nexus_config.audit_logger" in sys.modules:
 68:         try:
 69:             from nexus_config.audit_logger import get_audit_logger
 70:             last_audit_entries = get_audit_logger().get_recent_entries(10)
 71:         except Exception:
 72:             last_audit_entries = []
 73:     
 74:     report: Dict[str, Any] = {
 75:         "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
 76:         "exception_type": exc_type.__name__ if hasattr(exc_type, "__name__") else str(exc_type),
 77:         "exception_message": str(exc_value),
 78:         "traceback": tb_lines,
 79:         "last_audit_entries": last_audit_entries or [],
 80:         "last_state_snapshot": last_state or {},
 81:         "system_metrics": {
 82:             "python_version": sys.version,
 83:             "platform": sys.platform,
 84:             "nexus_version": "4.0.0",
 85:             "timestamp": time.time(),
 86:         },
 87:     }
 88:     
 89:     # Try to enrich with psutil metrics
 90:     try:
 91:         import psutil
 92:         process = psutil.Process()
 93:         report["system_metrics"]["ram_used_mb"] = round(process.memory_info().rss / (1024 * 1024), 1)
 94:         report["system_metrics"]["cpu_percent"] = psutil.cpu_percent(interval=0.1)
 95:         report["system_metrics"]["ram_available_mb"] = round(psutil.virtual_memory().available / (1024 * 1024), 1)
 96:         report["system_metrics"]["disk_free_gb"] = round(psutil.disk_usage(APP_ROOT).free / (1024 ** 3), 2)
 97:     except Exception:
 98:         pass
 99:     
100:     try:
101:         filepath.write_text(
102:             json.dumps(report, indent=2, default=str, ensure_ascii=False),
103:             encoding="utf-8",
104:         )
105:         logger.info(f"Crash report written to {filepath}")
106:     except Exception as e:
107:         logger.error(f"Failed to write crash report: {e}")
108:     
109:     return filepath
````

## File: nexus_config/hardware.py
````python
  1: """
  2: NEXUS AI — Hardware Auto-Profiler & Diagnostics (OpenJarvis pattern).
  3: Detects CPU, system RAM, GPU/VRAM, Ollama/llama.cpp availability, installed models,
  4: and audio I/O devices, then recommends local Q4 quantizations suited to hardware.
  5: """
  6: 
  7: from __future__ import annotations
  8: 
  9: from dataclasses import asdict, dataclass, field
 10: import logging
 11: import os
 12: from pathlib import Path
 13: import platform
 14: import shutil
 15: import subprocess
 16: from typing import Any, Dict, List, Optional
 17: 
 18: import httpx
 19: 
 20: from nexus_config.runtime_spec import (
 21:     NexusRuntimeSpec,
 22:     describe_primitives,
 23:     load_runtime_spec,
 24:     render_runtime_toml,
 25:     resolve_toml_path,
 26: )
 27: 
 28: logger = logging.getLogger("nexus.hardware")
 29: 
 30: 
 31: @dataclass(slots=True)
 32: class GpuInfo:
 33:     vendor: str = ""
 34:     name: str = ""
 35:     vram_gb: float = 0.0
 36:     compute_capability: str = ""
 37:     count: int = 0
 38: 
 39: 
 40: @dataclass(slots=True)
 41: class HardwareInfo:
 42:     platform: str = ""
 43:     cpu_brand: str = ""
 44:     cpu_count: int = 1
 45:     ram_gb: float = 0.0
 46:     available_ram_gb: float = 0.0
 47:     gpu: Optional[GpuInfo] = None
 48: 
 49: 
 50: @dataclass(slots=True)
 51: class HardwareRecommendation:
 52:     tier: str
 53:     engine: str
 54:     fast_model: str
 55:     deep_model: str
 56:     vision_model: str
 57:     stt_model: str
 58:     quantization: str
 59:     notes: str
 60: 
 61: 
 62: @dataclass(slots=True)
 63: class EngineProbe:
 64:     name: str
 65:     url: str
 66:     healthy: bool = False
 67:     models: List[str] = field(default_factory=list)
 68:     error: str = ""
 69: 
 70: 
 71: @dataclass(slots=True)
 72: class AudioDeviceSummary:
 73:     available: bool = False
 74:     input_devices: List[str] = field(default_factory=list)
 75:     output_devices: List[str] = field(default_factory=list)
 76:     default_input: str = ""
 77:     default_output: str = ""
 78:     error: str = ""
 79: 
 80: 
 81: @dataclass(slots=True)
 82: class CheckResult:
 83:     name: str
 84:     status: str  # "ok" | "warn" | "fail" | "info"
 85:     summary: str
 86:     details: str = ""
 87: 
 88: 
 89: @dataclass(slots=True)
 90: class DoctorReport:
 91:     hardware: HardwareInfo
 92:     recommendation: HardwareRecommendation
 93:     engines: Dict[str, EngineProbe]
 94:     audio: AudioDeviceSummary
 95:     config_path: str
 96:     config_valid: bool
 97:     config_error: str
 98:     primitives: Dict[str, Dict[str, Any]]
 99:     checks: List[CheckResult]
100: 
101:     def to_dict(self) -> Dict[str, Any]:
102:         return {
103:             "hardware": {
104:                 "platform": self.hardware.platform,
105:                 "cpu_brand": self.hardware.cpu_brand,
106:                 "cpu_count": self.hardware.cpu_count,
107:                 "ram_gb": self.hardware.ram_gb,
108:                 "available_ram_gb": self.hardware.available_ram_gb,
109:                 "gpu": asdict(self.hardware.gpu) if self.hardware.gpu else None,
110:             },
111:             "recommendation": asdict(self.recommendation),
112:             "engines": {k: asdict(v) for k, v in self.engines.items()},
113:             "audio": asdict(self.audio),
114:             "config_path": self.config_path,
115:             "config_valid": self.config_valid,
116:             "config_error": self.config_error,
117:             "primitives": self.primitives,
118:             "checks": [asdict(c) for c in self.checks],
119:         }
120: 
121: 
122: def _run_cmd(cmd: List[str], timeout: float = 5.0) -> str:
123:     try:
124:         proc = subprocess.run(
125:             cmd,
126:             capture_output=True,
127:             text=True,
128:             timeout=timeout,
129:             creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
130:         )
131:         return proc.stdout.strip()
132:     except (FileNotFoundError, subprocess.TimeoutExpired, OSError):
133:         return ""
134: 
135: 
136: def _detect_cpu_brand() -> str:
137:     sys_name = platform.system()
138:     if sys_name == "Windows":
139:         brand = platform.processor().strip()
140:         if not brand:
141:             raw = _run_cmd(["wmic", "cpu", "get", "name"])
142:             lines = [ln.strip() for ln in raw.splitlines() if ln.strip() and ln.strip().lower() != "name"]
143:             if lines:
144:                 return lines[0]
145:         return brand or os.environ.get("PROCESSOR_IDENTIFIER", "x86_64 CPU")
146:     if sys_name == "Darwin":
147:         return _run_cmd(["sysctl", "-n", "machdep.cpu.brand_string"]) or platform.machine()
148:     try:
149:         for line in Path("/proc/cpuinfo").read_text(encoding="utf-8", errors="ignore").splitlines():
150:             if "model name" in line:
151:                 return line.split(":", 1)[1].strip()
152:     except OSError:
153:         pass
154:     return platform.processor() or platform.machine() or "CPU"
155: 
156: 
157: def _detect_ram_gb() -> tuple[float, float]:
158:     try:
159:         import psutil
160: 
161:         vm = psutil.virtual_memory()
162:         return round(vm.total / (1024**3), 1), round(vm.available / (1024**3), 1)
163:     except Exception:
164:         pass
165:     return 0.0, 0.0
166: 
167: 
168: def _detect_nvidia_gpu() -> Optional[GpuInfo]:
169:     if not shutil.which("nvidia-smi"):
170:         return None
171:     raw = _run_cmd(
172:         ["nvidia-smi", "--query-gpu=name,memory.total,count,compute_cap", "--format=csv,noheader,nounits"]
173:     )
174:     if not raw:
175:         return None
176:     try:
177:         parts = [p.strip() for p in raw.splitlines()[0].split(",")]
178:         name = parts[0]
179:         vram_mb = float(parts[1])
180:         count = int(parts[2]) if len(parts) > 2 else 1
181:         cap = parts[3] if len(parts) > 3 else ""
182:         return GpuInfo(
183:             vendor="nvidia",
184:             name=name,
185:             vram_gb=round(vram_mb / 1024.0, 1),
186:             compute_capability=cap,
187:             count=max(count, 1),
188:         )
189:     except (IndexError, ValueError):
190:         return None
191: 
192: 
193: def _detect_amd_gpu() -> Optional[GpuInfo]:
194:     if not shutil.which("rocm-smi"):
195:         return None
196:     raw = _run_cmd(["rocm-smi", "--showproductname"])
197:     if not raw:
198:         return None
199:     return GpuInfo(vendor="amd", name=raw.splitlines()[0], vram_gb=0.0, count=1)
200: 
201: 
202: def detect_hardware() -> HardwareInfo:
203:     """Auto-detect CPU, system RAM, and GPU/VRAM with graceful fallbacks."""
204:     total_gb, avail_gb = _detect_ram_gb()
205:     gpu = _detect_nvidia_gpu() or _detect_amd_gpu()
206:     return HardwareInfo(
207:         platform=platform.system().lower(),
208:         cpu_brand=_detect_cpu_brand(),
209:         cpu_count=os.cpu_count() or 1,
210:         ram_gb=total_gb,
211:         available_ram_gb=avail_gb,
212:         gpu=gpu,
213:     )
214: 
215: 
216: def recommend_profile(hw: HardwareInfo) -> HardwareRecommendation:
217:     """
218:     Recommend local models and quantization matching hardware constraints.
219:     Explicitly handles 4 GB VRAM laptops (e.g. GTX 1650 Ti) and 12 GB CPU-only machines.
220:     """
221:     gpu = hw.gpu
222:     if gpu is not None and gpu.vram_gb >= 8.0:
223:         return HardwareRecommendation(
224:             tier=f"gpu_{int(gpu.vram_gb)}gb",
225:             engine="ollama",
226:             fast_model="qwen3.5:4b",
227:             deep_model="qwen3.5:9b",
228:             vision_model="qwen2.5vl:7b",
229:             stt_model="small.en",
230:             quantization="Q4_K_M (GPU offload)",
231:             notes=f"Detected {gpu.name} ({gpu.vram_gb} GB VRAM); full GPU offload recommended.",
232:         )
233: 
234:     if gpu is not None and gpu.vram_gb >= 3.5:
235:         return HardwareRecommendation(
236:             tier="gpu_4gb_vram",
237:             engine="ollama",
238:             fast_model="qwen3.5:2b",
239:             deep_model="qwen3.5:4b",
240:             vision_model="qwen2.5vl:3b",
241:             stt_model="small.en",
242:             quantization="Q4_K_M (4 GB VRAM budget)",
243:             notes=(
244:                 f"Detected {gpu.name} ({gpu.vram_gb} GB VRAM); use 2B fast + 3B/4B Q4_K_M "
245:                 "deep models to stay safely under 4 GB VRAM."
246:             ),
247:         )
248: 
249:     if hw.ram_gb >= 10.0:
250:         return HardwareRecommendation(
251:             tier="cpu_12gb",
252:             engine="ollama",
253:             fast_model="qwen3.5:2b",
254:             deep_model="qwen3.5:4b",
255:             vision_model="moondream:1.8b",
256:             stt_model="base.en",
257:             quantization="Q4_K_M / Q4_0 (CPU INT8/AVX)",
258:             notes=(
259:                 f"CPU-only runtime ({hw.ram_gb:.1f} GB RAM); use qwen3.5:2b fast lane, "
260:                 "base.en CPU INT8 STT, and lazy model loading."
261:             ),
262:         )
263: 
264:     return HardwareRecommendation(
265:         tier="cpu_low_ram",
266:         engine="llamacpp",
267:         fast_model="qwen2.5:1.5b-instruct-q4_K_M",
268:         deep_model="qwen3.5:2b",
269:         vision_model="moondream:1.8b",
270:         stt_model="tiny.en",
271:         quantization="Q4_K_M / Q3_K_M (low-RAM)",
272:         notes=f"Low-RAM system ({hw.ram_gb:.1f} GB); keep model footprint <1.5 GB and enable tiny.en STT.",
273:     )
274: 
275: 
276: def probe_engine(name: str, url: str, *, timeout: float = 1.5) -> EngineProbe:
277:     """Check whether Ollama or llama.cpp endpoint responds locally."""
278:     endpoint = f"{url.rstrip('/')}/api/tags" if name == "ollama" else f"{url.rstrip('/')}/v1/models"
279:     try:
280:         resp = httpx.get(endpoint, timeout=timeout)
281:         if resp.status_code >= 400:
282:             return EngineProbe(name=name, url=url, healthy=False, error=f"HTTP {resp.status_code}")
283:         data = resp.json()
284:         models: List[str] = []
285:         if name == "ollama":
286:             models = [m.get("name", "") for m in data.get("models", []) if m.get("name")]
287:         else:
288:             models = [m.get("id", "") for m in data.get("data", []) if m.get("id")]
289:         return EngineProbe(name=name, url=url, healthy=True, models=models)
290:     except Exception as exc:
291:         return EngineProbe(name=name, url=url, healthy=False, error=str(exc))
292: 
293: 
294: def detect_audio_devices() -> AudioDeviceSummary:
295:     """Inspect system microphones and speakers safely."""
296:     try:
297:         import sounddevice as sd
298: 
299:         devices = sd.query_devices()
300:         inputs: List[str] = []
301:         outputs: List[str] = []
302:         for dev in devices:
303:             name = str(dev.get("name", "")).strip()
304:             if not name:
305:                 continue
306:             if int(dev.get("max_input_channels", 0)) > 0 and name not in inputs:
307:                 inputs.append(name)
308:             if int(dev.get("max_output_channels", 0)) > 0 and name not in outputs:
309:                 outputs.append(name)
310: 
311:         default_in = ""
312:         default_out = ""
313:         try:
314:             in_idx, out_idx = sd.default.device
315:             if isinstance(in_idx, int) and 0 <= in_idx < len(devices):
316:                 default_in = str(devices[in_idx].get("name", ""))
317:             if isinstance(out_idx, int) and 0 <= out_idx < len(devices):
318:                 default_out = str(devices[out_idx].get("name", ""))
319:         except Exception:
320:             pass
321: 
322:         return AudioDeviceSummary(
323:             available=bool(inputs or outputs),
324:             input_devices=inputs,
325:             output_devices=outputs,
326:             default_input=default_in,
327:             default_output=default_out,
328:         )
329:     except Exception as exc:
330:         return AudioDeviceSummary(available=False, error=str(exc))
331: 
332: 
333: def run_doctor_report(
334:     *,
335:     config_path: Optional[Path] = None,
336:     probe_local_engines: bool = True,
337: ) -> DoctorReport:
338:     """Collect hardware, backend, config, and audio diagnostics."""
339:     hw = detect_hardware()
340:     rec = recommend_profile(hw)
341: 
342:     resolved_path = resolve_toml_path(config_path)
343:     config_valid = True
344:     config_error = ""
345:     try:
346:         spec = load_runtime_spec(resolved_path)
347:     except Exception as exc:
348:         spec = NexusRuntimeSpec()
349:         config_valid = False
350:         config_error = str(exc)
351: 
352:     engines: Dict[str, EngineProbe] = {}
353:     if probe_local_engines:
354:         engines["ollama"] = probe_engine("ollama", spec.engine.ollama_url)
355:         engines["llamacpp"] = probe_engine("llamacpp", spec.engine.llamacpp_url)
356:     else:
357:         engines["ollama"] = EngineProbe(name="ollama", url=spec.engine.ollama_url)
358:         engines["llamacpp"] = EngineProbe(name="llamacpp", url=spec.engine.llamacpp_url)
359: 
360:     audio = detect_audio_devices()
361:     checks: List[CheckResult] = [
362:         CheckResult(
363:             name="Runtime Spec (nexus.toml)",
364:             status="ok" if config_valid else "fail",
365:             summary=str(resolved_path) if resolved_path else "Using built-in defaults",
366:             details=config_error,
367:         ),
368:         CheckResult(
369:             name="CPU & Memory",
370:             status="ok" if hw.ram_gb == 0.0 or hw.ram_gb >= 8.0 else "warn",
371:             summary=f"{hw.cpu_brand} | {hw.cpu_count} cores | {hw.ram_gb:.1f} GB RAM ({hw.available_ram_gb:.1f} GB free)",
372:         ),
373:         CheckResult(
374:             name="GPU / VRAM",
375:             status="ok" if hw.gpu else "info",
376:             summary=(
377:                 f"{hw.gpu.name} ({hw.gpu.vram_gb:.1f} GB VRAM)"
378:                 if hw.gpu
379:                 else "CPU-only mode (no discrete GPU detected)"
380:             ),
381:         ),
382:     ]
383: 
384:     ollama_probe = engines["ollama"]
385:     checks.append(
386:         CheckResult(
387:             name="Ollama Backend",
388:             status="ok" if ollama_probe.healthy else "warn",
389:             summary=(
390:                 f"Reachable ({len(ollama_probe.models)} model(s): {', '.join(ollama_probe.models[:4]) or 'none pulled'})"
391:                 if ollama_probe.healthy
392:                 else f"Not reachable at {ollama_probe.url}"
393:             ),
394:             details="" if ollama_probe.healthy else ollama_probe.error,
395:         )
396:     )
397: 
398:     checks.append(
399:         CheckResult(
400:             name="Audio Devices (Mic / Speaker)",
401:             status="ok" if (audio.input_devices and audio.output_devices) else "warn",
402:             summary=(
403:                 f"{len(audio.input_devices)} mic(s), {len(audio.output_devices)} speaker(s)"
404:                 if audio.available
405:                 else "No active PortAudio devices detected"
406:             ),
407:             details=audio.error,
408:         )
409:     )
410: 
411:     checks.append(
412:         CheckResult(
413:             name="Privacy & Security",
414:             status="ok",
415:             summary=(
416:                 f"local_first={spec.privacy.local_first}, "
417:                 f"scrub_secrets={spec.privacy.scrub_secrets_before_cloud}, "
418:                 f"vision_gate={spec.privacy.vision_privacy_gate}"
419:             ),
420:         )
421:     )
422: 
423:     return DoctorReport(
424:         hardware=hw,
425:         recommendation=rec,
426:         engines=engines,
427:         audio=audio,
428:         config_path=str(resolved_path) if resolved_path else "(defaults)",
429:         config_valid=config_valid,
430:         config_error=config_error,
431:         primitives=describe_primitives(spec),
432:         checks=checks,
433:     )
434: 
435: 
436: def format_doctor_report(report: DoctorReport) -> str:
437:     """Format a human-readable diagnostic report for `nexus doctor`."""
438:     tag_map = {"ok": "[OK]  ", "warn": "[WARN]", "fail": "[FAIL]", "info": "[INFO]"}
439:     lines = [
440:         "NEXUS AI System Doctor",
441:         "=" * 60,
442:     ]
443:     for chk in report.checks:
444:         tag = tag_map.get(chk.status, "[INFO]")
445:         lines.append(f"{tag} {chk.name}: {chk.summary}")
446:         if chk.details:
447:             lines.append(f"       -> {chk.details}")
448: 
449:     rec = report.recommendation
450:     lines.extend(
451:         [
452:             "",
453:             "Recommended Quantization Profile:",
454:             f"  Tier:         {rec.tier} ({rec.quantization})",
455:             f"  Engine:       {rec.engine}",
456:             f"  Fast Model:   {rec.fast_model}",
457:             f"  Deep Model:   {rec.deep_model}",
458:             f"  Vision Model: {rec.vision_model}",
459:             f"  STT Model:    {rec.stt_model}",
460:             f"  Note:         {rec.notes}",
461:             "",
462:             "5-Primitive Architecture: " + ", ".join(report.primitives.keys()),
463:         ]
464:     )
465:     return "\n".join(lines)
466: 
467: 
468: def build_recommended_spec(hw: Optional[HardwareInfo] = None, *, engine_override: Optional[str] = None) -> NexusRuntimeSpec:
469:     """Create a NexusRuntimeSpec tuned for detected hardware."""
470:     info = hw or detect_hardware()
471:     rec = recommend_profile(info)
472:     spec = NexusRuntimeSpec()
473:     spec.engine.default = engine_override or rec.engine  # type: ignore[assignment]
474:     spec.intelligence.fast_model = rec.fast_model
475:     spec.intelligence.deep_model = rec.deep_model
476:     spec.intelligence.vision_model = rec.vision_model
477:     spec.tools_and_memory.audio.stt_model = rec.stt_model
478:     return spec
479: 
480: 
481: def write_initial_config(
482:     output_path: Optional[Path] = None,
483:     *,
484:     force: bool = False,
485:     engine_override: Optional[str] = None,
486: ) -> Path:
487:     """Detect hardware and write a validated nexus.toml config file."""
488:     target = output_path or (Path.cwd() / "nexus.toml")
489:     target = Path(target).expanduser()
490:     if target.exists() and not force:
491:         raise FileExistsError(f"{target} already exists (pass --force to overwrite)")
492: 
493:     hw = detect_hardware()
494:     spec = build_recommended_spec(hw, engine_override=engine_override)
495:     rec = recommend_profile(hw)
496:     hw_comment = (
497:         f"Hardware: {hw.cpu_brand} ({hw.cpu_count} cores, {hw.ram_gb:.1f} GB RAM)\n"
498:         f"GPU: {hw.gpu.name + ' (' + str(hw.gpu.vram_gb) + ' GB VRAM)' if hw.gpu else 'CPU-only'}\n"
499:         f"Profile: {rec.tier} ({rec.quantization})"
500:     )
501:     toml_text = render_runtime_toml(spec, hardware_comment=hw_comment)
502:     target.parent.mkdir(parents=True, exist_ok=True)
503:     target.write_text(toml_text, encoding="utf-8")
504:     return target
````

## File: nexus_memory/bm25_index.py
````python
  1: """
  2: NEXUS AI v4.0 — Pure-Python BM25 Keyword Index & Hybrid Rank Fusion
  3: Merged from potlakai/nus-companion (companion/src/recall/bm25.js).
  4: 
  5: Provides fast keyword search over notes, memories, and documents with zero
  6: external dependencies, plus Reciprocal Rank Fusion (RRF) with semantic ChromaDB hits.
  7: """
  8: 
  9: from __future__ import annotations
 10: 
 11: import math
 12: import re
 13: import unicodedata
 14: from collections import Counter
 15: from typing import Any, Dict, List, Optional, Sequence, Tuple
 16: 
 17: _STOPWORDS = frozenset(
 18:     "a an and are as at be been but by can could did do does doing for from had has have "
 19:     "how i if in into is it its just me my of on or our so than that the their them then "
 20:     "there these they this to too us was we were what when where which who why will with "
 21:     "would you your".split()
 22: )
 23: 
 24: _ASK_STOPWORDS = frozenset(
 25:     "about across all any ask asked chat chats claude chatgpt gpt gemini conversation "
 26:     "conversations tell told say said know show give find look week month year today "
 27:     "yesterday last ago working work worked thing things stuff something vault note notes "
 28:     "file files please nus two both these those merge combine compare gap between talk "
 29:     "talked talking remember recall search mention mentioned ever before".split()
 30: )
 31: 
 32: _TOKEN_RE = re.compile(r"[a-z0-9][a-z0-9'+#.-]*")
 33: 
 34: 
 35: def tokenize(text: str) -> List[str]:
 36:     norm = unicodedata.normalize("NFKD", str(text or ""))
 37:     folded = "".join(c for c in norm if not unicodedata.combining(c)).lower()
 38:     out: List[str] = []
 39:     for w in _TOKEN_RE.findall(folded):
 40:         w = re.sub(r"^[.'-]+|[.'-]+$", "", w)
 41:         if w.endswith("'s"):
 42:             w = w[:-2]
 43:         if len(w) < 2 or len(w) > 40 or w in _STOPWORDS:
 44:             continue
 45:         if len(w) > 12 and any(ch.isdigit() for ch in w):
 46:             continue
 47:         if len(w) > 4 and w.endswith("s") and not w.endswith(("ss", "us", "is")):
 48:             w = w[:-1]
 49:         out.append(w)
 50:     return out
 51: 
 52: 
 53: def query_terms(text: str) -> List[str]:
 54:     seen = set()
 55:     terms: List[str] = []
 56:     for t in tokenize(text):
 57:         if t not in _ASK_STOPWORDS and t not in seen:
 58:             seen.add(t)
 59:             terms.append(t)
 60:     return terms
 61: 
 62: 
 63: class BM25Index:
 64:     """In-memory incremental BM25 inverted index."""
 65: 
 66:     def __init__(self, k1: float = 1.2, b: float = 0.75) -> None:
 67:         self.k1 = k1
 68:         self.b = b
 69:         self._docs: Dict[str, Dict[str, Any]] = {}
 70:         self._postings: Dict[str, Dict[str, int]] = {}
 71:         self._total_len: int = 0
 72: 
 73:     @property
 74:     def size(self) -> int:
 75:         return len(self._docs)
 76: 
 77:     def remove(self, doc_id: str) -> bool:
 78:         rec = self._docs.pop(doc_id, None)
 79:         if rec is None:
 80:             return False
 81:         self._total_len -= rec["len"]
 82:         for term in rec["tf"]:
 83:             posting = self._postings.get(term)
 84:             if posting is not None:
 85:                 posting.pop(doc_id, None)
 86:                 if not posting:
 87:                     del self._postings[term]
 88:         return True
 89: 
 90:     def add(self, doc_id: str, text: str, meta: Optional[Dict[str, Any]] = None) -> None:
 91:         self.remove(doc_id)
 92:         tokens = tokenize(text)
 93:         tf = Counter(tokens)
 94:         self._docs[doc_id] = {"len": len(tokens), "tf": tf, "text": text, "meta": meta or {}}
 95:         self._total_len += len(tokens)
 96:         for term, count in tf.items():
 97:             self._postings.setdefault(term, {})[doc_id] = count
 98: 
 99:     def search(self, query: str, limit: int = 10) -> List[Dict[str, Any]]:
100:         terms = query_terms(query)
101:         n_docs = len(self._docs)
102:         if not n_docs or not terms:
103:             return []
104:         avg_len = (self._total_len / n_docs) or 1.0
105:         scores: Dict[str, float] = {}
106:         matched: Dict[str, int] = {}
107: 
108:         for term in terms:
109:             posting = self._postings.get(term)
110:             if not posting:
111:                 continue
112:             df = len(posting)
113:             idf = math.log(1.0 + (n_docs - df + 0.5) / (df + 0.5))
114:             for doc_id, tf in posting.items():
115:                 d_len = self._docs[doc_id]["len"]
116:                 denom = tf + self.k1 * (1.0 - self.b + self.b * (d_len / avg_len))
117:                 scores[doc_id] = scores.get(doc_id, 0.0) + idf * (tf * (self.k1 + 1.0)) / denom
118:                 matched[doc_id] = matched.get(doc_id, 0) + 1
119: 
120:         ranked = sorted(scores.items(), key=lambda kv: (-kv[1], kv[0]))[:limit]
121:         return [
122:             {
123:                 "id": doc_id,
124:                 "score": round(score, 6),
125:                 "matched": matched[doc_id],
126:                 "text": self._docs[doc_id]["text"],
127:                 "meta": self._docs[doc_id]["meta"],
128:             }
129:             for doc_id, score in ranked
130:         ]
131: 
132:     def clear(self) -> None:
133:         self._docs.clear()
134:         self._postings.clear()
135:         self._total_len = 0
136: 
137: 
138: def hybrid_merge(
139:     semantic_ids: Sequence[str],
140:     bm25_hits: Sequence[Dict[str, Any]],
141:     keyword_weight: float = 0.35,
142:     rrf_k: int = 60,
143: ) -> List[Tuple[str, float]]:
144:     """Reciprocal Rank Fusion combining semantic rank list and BM25 hits."""
145:     kw = max(0.0, min(1.0, float(keyword_weight)))
146:     sw = 1.0 - kw
147:     fused: Dict[str, float] = {}
148:     for rank, doc_id in enumerate(semantic_ids):
149:         fused[doc_id] = fused.get(doc_id, 0.0) + sw * (1.0 / (rrf_k + rank + 1))
150:     for rank, hit in enumerate(bm25_hits):
151:         doc_id = str(hit["id"])
152:         fused[doc_id] = fused.get(doc_id, 0.0) + kw * (1.0 / (rrf_k + rank + 1))
153:     return sorted(fused.items(), key=lambda kv: -kv[1])
````

## File: nexus_overlay/__init__.py
````python
 1: """
 2: NEXUS AI v4.0 — Ring Overlay Subsystem
 3: Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API
 4: 
 5: A separate, decoupled overlay process for audio-reactive circular HUD.
 6: Communicates with NEXUS core via local WebSocket.
 7: Render layer: pywebview (native OS webview - WebView2 on Windows).
 8: """
 9: 
10: from typing import Any
11: 
12: # Lazy exports (PEP 562). Eager imports here would import overlay_process as a
13: # side effect, which triggers a runpy RuntimeWarning when the overlay is launched
14: # via `python -m nexus_overlay.overlay_process`.
15: _EXPORTS = {
16:     "OverlayConfig": "nexus_overlay.config",
17:     "get_overlay_config": "nexus_overlay.config",
18:     "OverlayWebSocketServer": "nexus_overlay.websocket_server",
19:     "get_ws_server": "nexus_overlay.websocket_server",
20:     "AudioTapManager": "nexus_overlay.audio_tap",
21:     "get_audio_tap_manager": "nexus_overlay.audio_tap",
22:     "OverlayProcess": "nexus_overlay.overlay_process",
23:     "run_overlay": "nexus_overlay.overlay_process",
24:     "OverlayIntegration": "nexus_overlay.core_integration",
25:     "get_overlay_integration": "nexus_overlay.core_integration",
26:     "OverlayState": "nexus_overlay.core_integration",
27: }
28: 
29: __all__ = list(_EXPORTS)
30: 
31: 
32: def __getattr__(name: str) -> Any:
33:     if name in _EXPORTS:
34:         import importlib
35: 
36:         value = getattr(importlib.import_module(_EXPORTS[name]), name)
37:         globals()[name] = value  # cache for next access
38:         return value
39:     raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
````

## File: nexus_cli/__init__.py
````python
1: """NEXUS AI v4.0 - CLI package."""
2: from nexus_cli.cli import cli
3: __all__ = ["cli"]
````

## File: nexus_memory/fact_extractor.py
````python
  1: """
  2: NEXUS AI v4.0 — Defensive Durable Fact Extractor
  3: Merged from OpenUltron (`memory/extractor.py`).
  4: 
  5: Extracts durable, long-term user facts/preferences from a conversation turn,
  6: accepting only concise JSON arrays and refusing secrets/credentials before
  7: persisting anything to long-term memory.
  8: """
  9: 
 10: from __future__ import annotations
 11: 
 12: import asyncio
 13: import json
 14: import logging
 15: import re
 16: from typing import Any, List, Optional
 17: 
 18: logger = logging.getLogger("nexus.fact_extractor")
 19: 
 20: _DEFAULT_SYSTEM_PROMPT = (
 21:     "You extract durable, long-term facts about the user from a single conversation exchange. "
 22:     "A good fact is stable over time and useful in future conversations: preferences, identity, "
 23:     "goals, ongoing projects, constraints, or relationships. Ignore one-off tasks, small talk, "
 24:     "and passwords/secrets.\n\n"
 25:     "Respond with ONLY a JSON array of short fact strings (each under 200 characters). "
 26:     "If nothing worth remembering, respond with []."
 27: )
 28: 
 29: 
 30: class FactExtractor:
 31:     """Extract memory-worthy durable facts from a conversation exchange. Never raises."""
 32: 
 33:     def __init__(
 34:         self,
 35:         llm_client: Any = None,
 36:         *,
 37:         max_facts_per_turn: int = 10,
 38:         max_fact_chars: int = 200,
 39:         system_prompt: Optional[str] = None,
 40:     ) -> None:
 41:         self._llm = llm_client
 42:         self._max_facts_per_turn = max_facts_per_turn
 43:         self._max_fact_chars = max_fact_chars
 44:         self._system_prompt = system_prompt or _DEFAULT_SYSTEM_PROMPT
 45: 
 46:     def extract(self, user_text: str, assistant_text: str = "") -> List[str]:
 47:         """Synchronously extract durable facts (best-effort, never raises)."""
 48:         user_text = (user_text or "").strip()
 49:         if not user_text:
 50:             return []
 51: 
 52:         exchange = f"User: {user_text}"
 53:         if assistant_text and assistant_text.strip():
 54:             exchange += f"\nAssistant: {assistant_text.strip()}"
 55: 
 56:         messages = [
 57:             {"role": "system", "content": self._system_prompt},
 58:             {"role": "user", "content": exchange},
 59:         ]
 60: 
 61:         try:
 62:             client = self._llm
 63:             if client is None:
 64:                 from nexus_brain.llm_router import get_llm_router
 65: 
 66:                 client = get_llm_router()
 67: 
 68:             if hasattr(client, "generate") and asyncio.iscoroutinefunction(client.generate):
 69:                 try:
 70:                     asyncio.get_running_loop()
 71:                     return []  # Caller should use extract_async inside active event loop
 72:                 except RuntimeError:
 73:                     resp = asyncio.run(
 74:                         client.generate(messages=messages, role="voice", temperature=0.0, max_tokens=512)
 75:                     )
 76:             elif hasattr(client, "generate"):
 77:                 resp = client.generate(messages=messages, temperature=0.0, max_tokens=512)
 78:             else:
 79:                 return []
 80: 
 81:             content = resp.get("content", "") if isinstance(resp, dict) else str(getattr(resp, "content", resp) or "")
 82:             return self._parse(content)
 83:         except Exception:
 84:             logger.debug("Fact extraction skipped", exc_info=True)
 85:             return []
 86: 
 87:     async def extract_async(self, user_text: str, assistant_text: str = "") -> List[str]:
 88:         """Async version of extract() safe to call from orchestrator background tasks."""
 89:         user_text = (user_text or "").strip()
 90:         if not user_text:
 91:             return []
 92:         norm = re.sub(r"^(?:(?:hey|ok|okay|hi|hello)\s+)?(?:nexus|jarvis|ultron)[\s,!.:;?]*", "", user_text, flags=re.IGNORECASE).strip().lower()
 93:         if norm in ("", "hi", "hello", "hey", "how are you", "how are you?", "what's up", "whats up", "thanks", "thank you", "bye", "goodbye"):
 94:             return []
 95: 
 96:         exchange = f"User: {user_text}"
 97:         if assistant_text and assistant_text.strip():
 98:             exchange += f"\nAssistant: {assistant_text.strip()}"
 99: 
100:         messages = [
101:             {"role": "system", "content": self._system_prompt},
102:             {"role": "user", "content": exchange},
103:         ]
104:         try:
105:             client = self._llm
106:             if client is None:
107:                 from nexus_brain.llm_router import get_llm_router
108: 
109:                 client = get_llm_router()
110:             resp = await client.generate(messages=messages, role="voice", temperature=0.0, max_tokens=512)
111:             content = resp.get("content", "") if isinstance(resp, dict) else str(getattr(resp, "content", resp) or "")
112:             return self._parse(content)
113:         except Exception:
114:             logger.debug("Async fact extraction skipped", exc_info=True)
115:             return []
116: 
117:     def _parse(self, content: str) -> List[str]:
118:         if not content or not content.strip():
119:             return []
120:         try:
121:             raw = json.loads(content.strip())
122:         except (json.JSONDecodeError, TypeError, ValueError):
123:             return []
124:         if not isinstance(raw, list) or any(not isinstance(item, str) for item in raw):
125:             return []
126:         facts: List[str] = []
127:         seen = set()
128:         for item in raw:
129:             fact = self._clean_fact(item)
130:             if not fact:
131:                 continue
132:             if len(fact) > self._max_fact_chars:
133:                 continue
134:             if any(
135:                 re.match(
136:                     r"^\s*(?:the user says|the assistant says|the conversation is)\b",
137:                     line,
138:                     re.IGNORECASE,
139:                 )
140:                 for line in fact.splitlines()
141:             ):
142:                 continue
143:             low = fact.lower()
144:             if low in seen:
145:                 continue
146:             seen.add(low)
147:             facts.append(fact)
148:             if len(facts) >= self._max_facts_per_turn:
149:                 break
150:         return facts
151: 
152:     def _clean_fact(self, item: str) -> str:
153:         from nexus_tools.security_guard import looks_secret
154: 
155:         fact = str(item).strip().strip("\"'").strip()
156:         if not fact or fact.lower() in ("[]", "none", "n/a", "null"):
157:             return ""
158:         if looks_secret(fact):
159:             return ""
160:         return fact
````

## File: nexus_memory/knowledge_graph.py
````python
  1: """
  2: NEXUS AI v4.0 — SQLite Entity-Relation Knowledge Graph Memory
  3: Merged from OpenUltron (`tools/storage/knowledge_graph.py`).
  4: 
  5: Provides entity and weighted relation storage with pattern queries and neighbor
  6: traversal so NEXUS can connect people, projects, files, and tools across sessions.
  7: """
  8: 
  9: from __future__ import annotations
 10: 
 11: import json
 12: import sqlite3
 13: import threading
 14: import time
 15: from dataclasses import dataclass, field
 16: from functools import lru_cache
 17: from pathlib import Path
 18: from typing import Any, Dict, List, Optional, Union
 19: 
 20: from nexus_config.settings import APP_ROOT
 21: 
 22: 
 23: @dataclass(slots=True)
 24: class Entity:
 25:     """A node in the knowledge graph."""
 26: 
 27:     entity_id: str
 28:     entity_type: str  # "person", "project", "tool", "app", "concept", etc.
 29:     name: str
 30:     properties: Dict[str, Any] = field(default_factory=dict)
 31:     created_at: float = 0.0
 32: 
 33: 
 34: @dataclass(slots=True)
 35: class Relation:
 36:     """A directed weighted edge between two entities."""
 37: 
 38:     source_id: str
 39:     target_id: str
 40:     relation_type: str  # "used", "works_on", "depends_on", "related_to", etc.
 41:     weight: float = 1.0
 42:     properties: Dict[str, Any] = field(default_factory=dict)
 43:     created_at: float = 0.0
 44: 
 45: 
 46: @dataclass(slots=True)
 47: class GraphQueryResult:
 48:     """Result from a graph pattern query."""
 49: 
 50:     entities: List[Entity] = field(default_factory=list)
 51:     relations: List[Relation] = field(default_factory=list)
 52: 
 53: 
 54: class KnowledgeGraphMemory:
 55:     """SQLite-backed knowledge graph store."""
 56: 
 57:     def __init__(self, db_path: Union[str, Path, None] = None) -> None:
 58:         self._db_path = Path(db_path) if db_path else (APP_ROOT / "db" / "knowledge_graph.db")
 59:         self._db_path.parent.mkdir(parents=True, exist_ok=True)
 60:         self._lock = threading.RLock()
 61:         with self._lock:
 62:             self._conn = sqlite3.connect(str(self._db_path), check_same_thread=False)
 63:             self._conn.execute("PRAGMA journal_mode=WAL")
 64:             self._conn.execute("PRAGMA busy_timeout=5000")
 65:         self._create_tables()
 66: 
 67:     def _create_tables(self) -> None:
 68:         with self._lock:
 69:             self._conn.executescript(
 70:                 """
 71:                 CREATE TABLE IF NOT EXISTS entities (
 72:                     entity_id   TEXT PRIMARY KEY,
 73:                     entity_type TEXT NOT NULL,
 74:                     name        TEXT NOT NULL,
 75:                     properties  TEXT DEFAULT '{}',
 76:                     created_at  REAL
 77:                 );
 78:                 CREATE TABLE IF NOT EXISTS relations (
 79:                     id            INTEGER PRIMARY KEY AUTOINCREMENT,
 80:                     source_id     TEXT NOT NULL,
 81:                     target_id     TEXT NOT NULL,
 82:                     relation_type TEXT NOT NULL,
 83:                     weight        REAL DEFAULT 1.0,
 84:                     properties    TEXT DEFAULT '{}',
 85:                     created_at    REAL,
 86:                     FOREIGN KEY (source_id) REFERENCES entities(entity_id),
 87:                     FOREIGN KEY (target_id) REFERENCES entities(entity_id)
 88:                 );
 89:                 CREATE INDEX IF NOT EXISTS idx_relations_source ON relations(source_id);
 90:                 CREATE INDEX IF NOT EXISTS idx_relations_target ON relations(target_id);
 91:                 CREATE INDEX IF NOT EXISTS idx_relations_type ON relations(relation_type);
 92:                 CREATE INDEX IF NOT EXISTS idx_entities_type ON entities(entity_type);
 93:                 """
 94:             )
 95:             self._conn.commit()
 96: 
 97:     def store(self, key: str, content: str, metadata: Optional[Dict[str, Any]] = None) -> None:
 98:         meta = metadata or {}
 99:         self.add_entity(
100:             Entity(
101:                 entity_id=key,
102:                 entity_type=str(meta.get("entity_type", "document")),
103:                 name=str(meta.get("name", key)),
104:                 properties={"content": content, **(meta.get("properties", {}))},
105:             )
106:         )
107: 
108:     def retrieve(self, key: str) -> Optional[str]:
109:         ent = self.get_entity(key)
110:         if not ent:
111:             return None
112:         return ent.properties.get("content", json.dumps(ent.properties))
113: 
114:     def search(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
115:         lim = max(1, min(int(top_k or 5), 50))
116:         with self._lock:
117:             rows = self._conn.execute(
118:                 "SELECT entity_id, entity_type, name, properties, created_at "
119:                 "FROM entities WHERE name LIKE ? OR entity_type LIKE ? OR properties LIKE ? LIMIT ?",
120:                 (f"%{query}%", f"%{query}%", f"%{query}%", lim),
121:             ).fetchall()
122:         results: List[Dict[str, Any]] = []
123:         for eid, etype, name, props_json, ts in rows:
124:             props = json.loads(props_json) if props_json else {}
125:             results.append(
126:                 {
127:                     "key": eid,
128:                     "content": props.get("content", ""),
129:                     "score": 1.0,
130:                     "metadata": {"entity_type": etype, "name": name, "created_at": ts},
131:                 }
132:             )
133:         return results
134: 
135:     def delete(self, key: str) -> bool:
136:         with self._lock:
137:             self._conn.execute(
138:                 "DELETE FROM relations WHERE source_id = ? OR target_id = ?", (key, key)
139:             )
140:             cur = self._conn.execute("DELETE FROM entities WHERE entity_id = ?", (key,))
141:             self._conn.commit()
142:             return cur.rowcount > 0
143: 
144:     def clear(self) -> None:
145:         with self._lock:
146:             self._conn.execute("DELETE FROM relations")
147:             self._conn.execute("DELETE FROM entities")
148:             self._conn.commit()
149: 
150:     def add_entity(self, entity: Entity) -> None:
151:         ts = entity.created_at or time.time()
152:         with self._lock:
153:             self._conn.execute(
154:                 "INSERT OR REPLACE INTO entities (entity_id, entity_type, name, properties, created_at) "
155:                 "VALUES (?, ?, ?, ?, ?)",
156:                 (
157:                     entity.entity_id,
158:                     entity.entity_type,
159:                     entity.name,
160:                     json.dumps(entity.properties),
161:                     ts,
162:                 ),
163:             )
164:             self._conn.commit()
165: 
166:     def get_entity(self, entity_id: str) -> Optional[Entity]:
167:         with self._lock:
168:             row = self._conn.execute(
169:                 "SELECT entity_id, entity_type, name, properties, created_at "
170:                 "FROM entities WHERE entity_id = ?",
171:                 (entity_id,),
172:             ).fetchone()
173:         if not row:
174:             return None
175:         return Entity(
176:             entity_id=row[0],
177:             entity_type=row[1],
178:             name=row[2],
179:             properties=json.loads(row[3]) if row[3] else {},
180:             created_at=row[4] or 0.0,
181:         )
182: 
183:     def add_relation(self, relation: Relation) -> None:
184:         ts = relation.created_at or time.time()
185:         with self._lock:
186:             # Ensure endpoints exist so graph walks stay referentially sound
187:             for node_id in (relation.source_id, relation.target_id):
188:                 self._conn.execute(
189:                     "INSERT OR IGNORE INTO entities (entity_id, entity_type, name, properties, created_at) "
190:                     "VALUES (?, ?, ?, ?, ?)",
191:                     (node_id, "concept", node_id, "{}", ts),
192:                 )
193:             self._conn.execute(
194:                 "INSERT INTO relations (source_id, target_id, relation_type, weight, properties, created_at) "
195:                 "VALUES (?, ?, ?, ?, ?, ?)",
196:                 (
197:                     relation.source_id,
198:                     relation.target_id,
199:                     relation.relation_type,
200:                     relation.weight,
201:                     json.dumps(relation.properties),
202:                     ts,
203:                 ),
204:             )
205:             self._conn.commit()
206: 
207:     def neighbors(
208:         self,
209:         entity_id: str,
210:         *,
211:         relation_type: Optional[str] = None,
212:         direction: str = "both",
213:         limit: int = 50,
214:     ) -> List[Entity]:
215:         lim = max(1, min(int(limit or 50), 200))
216:         peer_ids: List[str] = []
217:         with self._lock:
218:             if direction in ("out", "both"):
219:                 sql = "SELECT target_id FROM relations WHERE source_id = ?"
220:                 params: list = [entity_id]
221:                 if relation_type:
222:                     sql += " AND relation_type = ?"
223:                     params.append(relation_type)
224:                 sql += " LIMIT ?"
225:                 params.append(lim)
226:                 peer_ids.extend(r[0] for r in self._conn.execute(sql, params).fetchall())
227: 
228:             if direction in ("in", "both"):
229:                 sql = "SELECT source_id FROM relations WHERE target_id = ?"
230:                 params = [entity_id]
231:                 if relation_type:
232:                     sql += " AND relation_type = ?"
233:                     params.append(relation_type)
234:                 sql += " LIMIT ?"
235:                 params.append(lim)
236:                 peer_ids.extend(
237:                     r[0] for r in self._conn.execute(sql, params).fetchall() if r[0] != entity_id
238:                 )
239: 
240:         seen = set()
241:         out: List[Entity] = []
242:         for pid in peer_ids:
243:             if pid in seen:
244:                 continue
245:             seen.add(pid)
246:             ent = self.get_entity(pid)
247:             if ent:
248:                 out.append(ent)
249:             if len(out) >= lim:
250:                 break
251:         return out
252: 
253:     def query_pattern(
254:         self,
255:         *,
256:         entity_type: Optional[str] = None,
257:         relation_type: Optional[str] = None,
258:         limit: int = 50,
259:     ) -> GraphQueryResult:
260:         lim = max(1, min(int(limit or 50), 200))
261:         entities: List[Entity] = []
262:         relations: List[Relation] = []
263:         with self._lock:
264:             if entity_type:
265:                 rows = self._conn.execute(
266:                     "SELECT entity_id, entity_type, name, properties, created_at "
267:                     "FROM entities WHERE entity_type = ? LIMIT ?",
268:                     (entity_type, lim),
269:                 ).fetchall()
270:                 for row in rows:
271:                     entities.append(
272:                         Entity(
273:                             entity_id=row[0],
274:                             entity_type=row[1],
275:                             name=row[2],
276:                             properties=json.loads(row[3]) if row[3] else {},
277:                             created_at=row[4] or 0.0,
278:                         )
279:                     )
280:             if relation_type:
281:                 rows = self._conn.execute(
282:                     "SELECT source_id, target_id, relation_type, weight, properties, created_at "
283:                     "FROM relations WHERE relation_type = ? LIMIT ?",
284:                     (relation_type, lim),
285:                 ).fetchall()
286:                 for row in rows:
287:                     relations.append(
288:                         Relation(
289:                             source_id=row[0],
290:                             target_id=row[1],
291:                             relation_type=row[2],
292:                             weight=row[3],
293:                             properties=json.loads(row[4]) if row[4] else {},
294:                             created_at=row[5] or 0.0,
295:                         )
296:                     )
297:         return GraphQueryResult(entities=entities, relations=relations)
298: 
299:     def entity_count(self) -> int:
300:         with self._lock:
301:             row = self._conn.execute("SELECT COUNT(*) FROM entities").fetchone()
302:             return row[0] if row else 0
303: 
304:     def relation_count(self) -> int:
305:         with self._lock:
306:             row = self._conn.execute("SELECT COUNT(*) FROM relations").fetchone()
307:             return row[0] if row else 0
308: 
309:     def snapshot(self, limit: int = 30) -> Dict[str, Any]:
310:         """Return compact JSON-serializable entities and relations for the UI explorer."""
311:         lim = max(1, min(int(limit), 200))
312:         with self._lock:
313:             e_rows = self._conn.execute(
314:                 "SELECT entity_id, entity_type, name, properties, created_at "
315:                 "FROM entities ORDER BY created_at DESC LIMIT ?",
316:                 (lim,),
317:             ).fetchall()
318:             r_rows = self._conn.execute(
319:                 "SELECT source_id, target_id, relation_type, weight, properties, created_at "
320:                 "FROM relations ORDER BY id DESC LIMIT ?",
321:                 (lim,),
322:             ).fetchall()
323:         entities = [
324:             {
325:                 "id": row[0],
326:                 "type": row[1],
327:                 "name": row[2],
328:                 "properties": json.loads(row[3]) if row[3] else {},
329:                 "created_at": row[4] or 0.0,
330:             }
331:             for row in e_rows
332:         ]
333:         relations = [
334:             {
335:                 "source": row[0],
336:                 "target": row[1],
337:                 "type": row[2],
338:                 "weight": row[3],
339:                 "properties": json.loads(row[4]) if row[4] else {},
340:                 "created_at": row[5] or 0.0,
341:             }
342:             for row in r_rows
343:         ]
344:         return {"entities": entities, "relations": relations}
345: 
346:     def close(self) -> None:
347:         with self._lock:
348:             self._conn.close()
349: 
350: 
351: @lru_cache(maxsize=1)
352: def get_knowledge_graph() -> KnowledgeGraphMemory:
353:     return KnowledgeGraphMemory()
````

## File: nexus_memory/memory_store.py
````python
  1: """SQLite-backed permanent memory and ephemeral session scratchpad."""
  2: 
  3: from __future__ import annotations
  4: 
  5: import json
  6: import sqlite3
  7: import time
  8: import uuid
  9: from contextlib import closing
 10: from pathlib import Path
 11: from typing import Any, Dict, List, Optional
 12: 
 13: from nexus_config.settings import APP_ROOT
 14: 
 15: 
 16: def _sanitize_fts_query(query: str) -> str:
 17:     tokens = str(query or "").split()
 18:     return " ".join(f'"{token.replace(chr(34), " ").strip()}"' for token in tokens if token.strip())
 19: 
 20: 
 21: class MemoryStore:
 22:     def __init__(self, db_path: Optional[Path] = None, tmp_dir: Optional[Path] = None):
 23:         self.db_path = Path(db_path or APP_ROOT / "db" / "nexus_memory.db")
 24:         self.tmp_dir = Path(tmp_dir or APP_ROOT / ".nexus_tmp")
 25:         self.db_path.parent.mkdir(parents=True, exist_ok=True)
 26:         self.tmp_dir.mkdir(parents=True, exist_ok=True)
 27:         self._active_session_file = self.tmp_dir / f"sess_{int(time.time())}_{uuid.uuid4().hex}.jsonl"
 28:         self._active_session_file.touch(exist_ok=True)
 29:         self._init_db()
 30: 
 31:     def _connect(self) -> sqlite3.Connection:
 32:         conn = sqlite3.connect(str(self.db_path), timeout=30.0, isolation_level=None)
 33:         conn.row_factory = sqlite3.Row
 34:         conn.execute("PRAGMA journal_mode=WAL")
 35:         conn.execute("PRAGMA synchronous=NORMAL")
 36:         conn.execute("PRAGMA foreign_keys=ON")
 37:         return conn
 38: 
 39:     def _init_db(self) -> None:
 40:         with closing(self._connect()) as conn:
 41:             conn.executescript(
 42:                 """
 43:                 CREATE TABLE IF NOT EXISTS memories (
 44:                     doc_id TEXT PRIMARY KEY,
 45:                     collection TEXT NOT NULL,
 46:                     document TEXT NOT NULL,
 47:                     metadata_json TEXT DEFAULT '{}',
 48:                     created_at REAL,
 49:                     updated_at REAL
 50:                 );
 51:                 CREATE VIRTUAL TABLE IF NOT EXISTS memories_bm25 USING fts5(
 52:                     doc_id UNINDEXED, collection UNINDEXED, document
 53:                 );
 54:                 CREATE TABLE IF NOT EXISTS tasks (
 55:                     task_id TEXT PRIMARY KEY,
 56:                     title TEXT NOT NULL,
 57:                     resource_type TEXT NOT NULL,
 58:                     status TEXT NOT NULL,
 59:                     created_at REAL NOT NULL,
 60:                     updated_at REAL NOT NULL,
 61:                     completed_at REAL,
 62:                     summary TEXT DEFAULT '',
 63:                     artifact_path TEXT DEFAULT '',
 64:                     error TEXT DEFAULT ''
 65:                 );
 66:                 CREATE TABLE IF NOT EXISTS task_steps (
 67:                     task_id TEXT NOT NULL,
 68:                     step_id TEXT NOT NULL,
 69:                     idempotency_key TEXT NOT NULL,
 70:                     status TEXT NOT NULL,
 71:                     output_json TEXT DEFAULT '{}',
 72:                     updated_at REAL NOT NULL,
 73:                     PRIMARY KEY (task_id, step_id)
 74:                 );
 75:                 CREATE TABLE IF NOT EXISTS permanent_notes (
 76:                     note_id TEXT PRIMARY KEY,
 77:                     session_id TEXT NOT NULL,
 78:                     created_at REAL NOT NULL,
 79:                     category TEXT NOT NULL,
 80:                     content TEXT NOT NULL
 81:                 );
 82:                 CREATE TABLE IF NOT EXISTS routines (
 83:                     routine_id TEXT PRIMARY KEY,
 84:                     name TEXT UNIQUE NOT NULL,
 85:                     description TEXT DEFAULT '',
 86:                     trigger_phrases_json TEXT DEFAULT '[]',
 87:                     params_schema_json TEXT DEFAULT '{}',
 88:                     steps_json TEXT NOT NULL,
 89:                     version INTEGER DEFAULT 1,
 90:                     run_count INTEGER DEFAULT 0,
 91:                     heal_count INTEGER DEFAULT 0,
 92:                     last_run_ms REAL DEFAULT 0.0,
 93:                     created_at REAL NOT NULL,
 94:                     updated_at REAL NOT NULL
 95:                 );
 96:                 CREATE VIRTUAL TABLE IF NOT EXISTS memory_fts USING fts5(
 97:                     ref_id UNINDEXED, source_type UNINDEXED, title, body
 98:                 );
 99:                 """
100:             )
101: 
102:     def upsert_memory(self, doc_id: str, collection: str, document: str, metadata: Optional[Dict[str, Any]] = None) -> str:
103:         now = time.time()
104:         meta = json.dumps(metadata or {}, ensure_ascii=False)
105:         with closing(self._connect()) as conn:
106:             conn.execute(
107:                 "INSERT INTO memories(doc_id,collection,document,metadata_json,created_at,updated_at) "
108:                 "VALUES(?,?,?,?,?,?) ON CONFLICT(doc_id) DO UPDATE SET "
109:                 "collection=excluded.collection, document=excluded.document, "
110:                 "metadata_json=excluded.metadata_json, updated_at=excluded.updated_at",
111:                 (doc_id, collection, document, meta, now, now),
112:             )
113:             conn.execute("DELETE FROM memories_bm25 WHERE doc_id=?", (doc_id,))
114:             conn.execute(
115:                 "INSERT INTO memories_bm25(doc_id,collection,document) VALUES(?,?,?)",
116:                 (doc_id, collection, document),
117:             )
118:         return doc_id
119: 
120:     def get_memory(self, doc_id: str) -> Optional[Dict[str, Any]]:
121:         with closing(self._connect()) as conn:
122:             row = conn.execute("SELECT * FROM memories WHERE doc_id=?", (doc_id,)).fetchone()
123:         return self._memory_row(row) if row else None
124: 
125:     def delete_memory(self, doc_id: str) -> bool:
126:         with closing(self._connect()) as conn:
127:             cur = conn.execute("DELETE FROM memories WHERE doc_id=?", (doc_id,))
128:             conn.execute("DELETE FROM memories_bm25 WHERE doc_id=?", (doc_id,))
129:         return cur.rowcount > 0
130: 
131:     def search(self, query: str, collection: Optional[str] = None, limit: int = 20) -> List[Dict[str, Any]]:
132:         terms = _sanitize_fts_query(query)
133:         if not terms:
134:             return []
135:         sql = "SELECT m.rowid, m.doc_id, m.collection, m.document, m.metadata_json, bm25(memories_bm25) AS score " \
136:               "FROM memories_bm25 f JOIN memories m ON m.doc_id=f.doc_id WHERE memories_bm25 MATCH ?"
137:         params: List[Any] = [terms]
138:         if collection:
139:             sql += " AND m.collection=?"
140:             params.append(collection)
141:         sql += " ORDER BY score ASC LIMIT ?"
142:         params.append(limit)
143:         with closing(self._connect()) as conn:
144:             rows = conn.execute(sql, params).fetchall()
145:         return [
146:             {
147:                 "doc_id": r["doc_id"],
148:                 "id": r["doc_id"],
149:                 "collection": r["collection"],
150:                 "document": r["document"],
151:                 "metadata": json.loads(r["metadata_json"] or "{}"),
152:                 "score": float(r["score"]),
153:             }
154:             for r in rows
155:         ]
156: 
157:     def list_collections(self) -> List[Dict[str, Any]]:
158:         with closing(self._connect()) as conn:
159:             rows = conn.execute(
160:                 "SELECT collection, COUNT(*) AS count FROM memories GROUP BY collection ORDER BY collection"
161:             ).fetchall()
162:         return [{"name": r["collection"], "count": r["count"], "metadata": {}} for r in rows]
163: 
164:     def count(self, collection: Optional[str] = None) -> int:
165:         with closing(self._connect()) as conn:
166:             if collection:
167:                 return int(conn.execute("SELECT COUNT(*) FROM memories WHERE collection=?", (collection,)).fetchone()[0])
168:             return int(conn.execute("SELECT COUNT(*) FROM memories").fetchone()[0])
169: 
170:     def upsert_task(self, task_id: str, title: str, resource_type: str, status: str, summary: str = "", artifact_path: str = "", error: str = "") -> Dict[str, Any]:
171:         now = time.time()
172:         completed = now if status.lower() in ("done", "completed", "failed", "cancelled") else None
173:         with closing(self._connect()) as conn:
174:             conn.execute(
175:                 "INSERT INTO tasks(task_id,title,resource_type,status,created_at,updated_at,completed_at,summary,artifact_path,error) "
176:                 "VALUES(?,?,?,?,?,?,?,?,?,?) ON CONFLICT(task_id) DO UPDATE SET "
177:                 "title=excluded.title,resource_type=excluded.resource_type,status=excluded.status,"
178:                 "updated_at=excluded.updated_at,completed_at=excluded.completed_at,summary=excluded.summary,"
179:                 "artifact_path=excluded.artifact_path,error=excluded.error",
180:                 (task_id, title, resource_type, status, now, now, completed, summary, artifact_path, error),
181:             )
182:             conn.execute("DELETE FROM memory_fts WHERE ref_id=?", (task_id,))
183:             conn.execute(
184:                 "INSERT INTO memory_fts(ref_id,source_type,title,body) VALUES(?,?,?,?)",
185:                 (task_id, "task", title, summary),
186:             )
187:         return self.get_task(task_id)
188: 
189:     async def run_step(self, task_id: str, step_id: str, idempotency_key: str, fn):
190:         """Run a task step once, replaying successful JSON output from SQLite."""
191:         with closing(self._connect()) as conn:
192:             row = conn.execute(
193:                 "SELECT idempotency_key,status,output_json FROM task_steps "
194:                 "WHERE task_id=? AND step_id=?",
195:                 (task_id, step_id),
196:             ).fetchone()
197:         if row and row["status"] == "succeeded" and row["idempotency_key"] == idempotency_key:
198:             try:
199:                 return json.loads(row["output_json"] or "{}")
200:             except Exception:
201:                 pass
202: 
203:         try:
204:             result = await fn() if hasattr(fn, "__await__") or __import__("inspect").iscoroutinefunction(fn) else await __import__("asyncio").to_thread(fn)
205:             try:
206:                 encoded = json.dumps(result, ensure_ascii=False)
207:             except Exception:
208:                 encoded = json.dumps(str(result), ensure_ascii=False)
209:             status = "succeeded"
210:         except Exception as exc:
211:             encoded = json.dumps({"error": str(exc)}, ensure_ascii=False)
212:             status = "failed"
213:             result = {"error": str(exc)}
214:         with closing(self._connect()) as conn:
215:             conn.execute(
216:                 "INSERT INTO task_steps(task_id,step_id,idempotency_key,status,output_json,updated_at) "
217:                 "VALUES(?,?,?,?,?,?) ON CONFLICT(task_id,step_id) DO UPDATE SET "
218:                 "idempotency_key=excluded.idempotency_key,status=excluded.status,"
219:                 "output_json=excluded.output_json,updated_at=excluded.updated_at",
220:                 (task_id, step_id, idempotency_key, status, encoded, time.time()),
221:             )
222:         if status == "failed":
223:             raise RuntimeError(result["error"])
224:         return result
225: 
226:     def get_task(self, task_id: str) -> Optional[Dict[str, Any]]:
227:         with closing(self._connect()) as conn:
228:             row = conn.execute("SELECT * FROM tasks WHERE task_id=?", (task_id,)).fetchone()
229:         return dict(row) if row else None
230: 
231:     def get_task_steps(self, task_id: str) -> List[Dict[str, Any]]:
232:         with closing(self._connect()) as conn:
233:             rows = conn.execute(
234:                 "SELECT * FROM task_steps WHERE task_id=? ORDER BY updated_at ASC, step_id ASC",
235:                 (task_id,),
236:             ).fetchall()
237:         return [dict(r) for r in rows]
238: 
239:     def record_task_step(
240:         self,
241:         task_id: str,
242:         step_index: int,
243:         tool_name: str,
244:         status: str,
245:         detail: str = "",
246:         output_payload: Optional[Dict[str, Any]] = None,
247:     ) -> None:
248:         now = time.time()
249:         step_id = f"s{step_index}_{tool_name}"
250:         payload = output_payload if output_payload is not None else {"tool": tool_name, "detail": detail}
251:         with closing(self._connect()) as conn:
252:             conn.execute(
253:                 "INSERT INTO task_steps(task_id, step_id, idempotency_key, status, output_json, updated_at) "
254:                 "VALUES(?,?,?,?,?,?) ON CONFLICT(task_id, step_id) DO UPDATE SET "
255:                 "status=excluded.status, output_json=excluded.output_json, updated_at=excluded.updated_at",
256:                 (task_id, step_id, f"{task_id}:{step_id}", status, json.dumps(payload, ensure_ascii=False), now),
257:             )
258: 
259:     def save_routine(
260:         self,
261:         *,
262:         routine_id: str,
263:         name: str,
264:         description: str = "",
265:         trigger_phrases: Optional[List[str]] = None,
266:         params_schema: Optional[Dict[str, Any]] = None,
267:         steps: List[Dict[str, Any]],
268:         version: Optional[int] = None,
269:         heal_count: Optional[int] = None,
270:     ) -> Dict[str, Any]:
271:         now = time.time()
272:         trig_json = json.dumps(trigger_phrases or [], ensure_ascii=False)
273:         schema_json = json.dumps(params_schema or {}, ensure_ascii=False)
274:         steps_json = json.dumps(steps or [], ensure_ascii=False)
275:         with closing(self._connect()) as conn:
276:             existing = conn.execute("SELECT * FROM routines WHERE name=?", (name,)).fetchone()
277:             if existing:
278:                 new_ver = int(version if version is not None else (existing["version"] + 1))
279:                 new_heal = int(heal_count if heal_count is not None else existing["heal_count"])
280:                 conn.execute(
281:                     "UPDATE routines SET description=?, trigger_phrases_json=?, params_schema_json=?, "
282:                     "steps_json=?, version=?, heal_count=?, updated_at=? WHERE name=?",
283:                     (description, trig_json, schema_json, steps_json, new_ver, new_heal, now, name),
284:                 )
285:             else:
286:                 conn.execute(
287:                     "INSERT INTO routines(routine_id, name, description, trigger_phrases_json, params_schema_json, "
288:                     "steps_json, version, run_count, heal_count, last_run_ms, created_at, updated_at) "
289:                     "VALUES(?,?,?,?,?,?,?,0,0,0.0,?,?)",
290:                     (routine_id, name, description, trig_json, schema_json, steps_json, int(version or 1), now, now),
291:                 )
292:             row = conn.execute("SELECT * FROM routines WHERE name=?", (name,)).fetchone()
293:         return dict(row) if row else {}
294: 
295:     def get_routine(self, name: str) -> Optional[Dict[str, Any]]:
296:         with closing(self._connect()) as conn:
297:             row = conn.execute("SELECT * FROM routines WHERE name=?", (name,)).fetchone()
298:         return dict(row) if row else None
299: 
300:     def list_routines(self) -> List[Dict[str, Any]]:
301:         with closing(self._connect()) as conn:
302:             rows = conn.execute("SELECT * FROM routines ORDER BY updated_at DESC, name ASC").fetchall()
303:         return [dict(r) for r in rows]
304: 
305:     def delete_routine(self, name: str) -> bool:
306:         with closing(self._connect()) as conn:
307:             cur = conn.execute("DELETE FROM routines WHERE name=?", (name,))
308:             return cur.rowcount > 0
309: 
310:     def record_routine_run(self, name: str, duration_ms: float, healed: bool = False) -> None:
311:         now = time.time()
312:         with closing(self._connect()) as conn:
313:             conn.execute(
314:                 "UPDATE routines SET run_count = run_count + 1, "
315:                 "heal_count = heal_count + ?, last_run_ms = ?, updated_at = ? WHERE name=?",
316:                 (1 if healed else 0, float(duration_ms), now, name),
317:             )
318: 
319:     def get_active_tasks(self) -> List[Dict[str, Any]]:
320:         with closing(self._connect()) as conn:
321:             rows = conn.execute(
322:                 "SELECT * FROM tasks WHERE LOWER(status) NOT IN ('done','completed','failed','cancelled') "
323:                 "ORDER BY updated_at DESC"
324:             ).fetchall()
325:         return [dict(r) for r in rows]
326: 
327:     def recall_tasks(self, query: str = "", hours_back: Optional[float] = None, limit: int = 20) -> List[Dict[str, Any]]:
328:         if query:
329:             query = _sanitize_fts_query(query)
330:             with closing(self._connect()) as conn:
331:                 rows = conn.execute(
332:                     "SELECT t.* FROM memory_fts f JOIN tasks t ON t.task_id=f.ref_id "
333:                     "WHERE f.source_type='task' AND memory_fts MATCH ? LIMIT ?",
334:                     (query, limit),
335:                 ).fetchall()
336:             return [dict(r) for r in rows]
337:         cutoff = time.time() - float(hours_back or 24 * 365 * 100) * 3600
338:         with closing(self._connect()) as conn:
339:             rows = conn.execute(
340:                 "SELECT * FROM tasks WHERE updated_at>=? ORDER BY updated_at DESC LIMIT ?",
341:                 (cutoff, limit),
342:             ).fetchall()
343:         return [dict(r) for r in rows]
344: 
345:     def recall_permanent(self, query: str = "", limit: int = 20) -> List[Dict[str, Any]]:
346:         if query:
347:             query = _sanitize_fts_query(query)
348:             with closing(self._connect()) as conn:
349:                 rows = conn.execute(
350:                     "SELECT n.* FROM memory_fts f JOIN permanent_notes n ON n.note_id=f.ref_id "
351:                     "WHERE f.source_type='note' AND memory_fts MATCH ? LIMIT ?",
352:                     (query, limit),
353:                 ).fetchall()
354:             return [dict(r) for r in rows]
355:         with closing(self._connect()) as conn:
356:             rows = conn.execute(
357:                 "SELECT * FROM permanent_notes ORDER BY created_at DESC LIMIT ?", (limit,)
358:             ).fetchall()
359:         return [dict(r) for r in rows]
360: 
361:     def add_permanent_note(self, content: str, category: str = "fact", session_id: str = "") -> Dict[str, Any]:
362:         note_id = uuid.uuid4().hex
363:         now = time.time()
364:         with closing(self._connect()) as conn:
365:             conn.execute(
366:                 "INSERT INTO permanent_notes(note_id,session_id,created_at,category,content) VALUES(?,?,?,?,?)",
367:                 (note_id, session_id or "unknown", now, category, content),
368:             )
369:             conn.execute(
370:                 "INSERT INTO memory_fts(ref_id,source_type,title,body) VALUES(?,?,?,?)",
371:                 (note_id, "note", category, content),
372:             )
373:         return {"note_id": note_id, "category": category, "content": content}
374: 
375:     def prune_old_artifacts(self, max_age_hours: float = 48.0) -> int:
376:         cutoff = time.time() - float(max_age_hours) * 3600
377:         removed = 0
378:         for path in self.tmp_dir.iterdir():
379:             if path.is_file() and path.stat().st_mtime <= cutoff:
380:                 try:
381:                     path.unlink()
382:                     removed += 1
383:                 except OSError:
384:                     pass
385:         return removed
386: 
387:     def log_session_event(self, kind: str, content: str, meta: Optional[Dict[str, Any]] = None) -> None:
388:         event = {"ts": time.time(), "kind": kind, "content": content, "meta": meta or {}}
389:         with open(self._active_session_file, "a", encoding="utf-8") as handle:
390:             handle.write(json.dumps(event, ensure_ascii=False) + "\n")
391: 
392:     def search_current_session(self, query: str = "", limit: int = 15) -> List[Dict[str, Any]]:
393:         if not self._active_session_file.exists():
394:             return []
395:         needle = (query or "").lower().strip()
396:         matches: List[Dict[str, Any]] = []
397:         with open(self._active_session_file, "r", encoding="utf-8", errors="replace") as handle:
398:             for line in handle:
399:                 try:
400:                     event = json.loads(line)
401:                 except Exception:
402:                     continue
403:                 hay = f"{event.get('kind','')} {event.get('content','')}".lower()
404:                 if not needle or needle in hay:
405:                     matches.append(event)
406:         return matches[-limit:] if limit else matches
407: 
408:     async def distill_and_delete_session(self, llm_router: Any = None, target_file: Optional[Path] = None) -> bool:
409:         path = Path(target_file or self._active_session_file)
410:         if not path.exists():
411:             return False
412:         try:
413:             text = path.read_text(encoding="utf-8", errors="replace")[-45000:]
414:             if not text.strip():
415:                 path.unlink(missing_ok=True)
416:                 return True
417:             if llm_router is None:
418:                 try:
419:                     from nexus_brain.llm_router import get_llm_router
420:                     llm_router = get_llm_router()
421:                 except Exception:
422:                     llm_router = None
423:             if llm_router is None:
424:                 return False
425:             prompt = (
426:                 "Distill this transcript into a concise JSON array of durable items only. "
427:                 'Use [{"category":"task|preference|fact|todo","content":"..."}]. '
428:                 "Return JSON only.\n\n" + text
429:             )
430:             try:
431:                 result = await llm_router.generate(
432:                     [{"role": "user", "content": prompt}],
433:                     temperature=0.1,
434:                     max_tokens=1200,
435:                     response_format={"type": "json_object"},
436:                     role="fast",
437:                 )
438:                 raw = getattr(result, "content", result)
439:                 parsed = json.loads(str(raw).strip())
440:                 if isinstance(parsed, dict):
441:                     parsed = parsed.get("items") or parsed.get("notes") or []
442:                 if not isinstance(parsed, list):
443:                     parsed = []
444:                 for item in parsed:
445:                     if isinstance(item, dict) and item.get("content"):
446:                         category = str(item.get("category") or "fact").lower()
447:                         if category not in ("task", "preference", "fact", "todo"):
448:                             category = "fact"
449:                         self.add_permanent_note(str(item["content"]), category, path.stem)
450:                 path.unlink(missing_ok=True)
451:                 return True
452:             except Exception:
453:                 return False
454:         finally:
455:             pass
456: 
457:     async def recover_crashed_sessions(self, llm_router: Any = None) -> int:
458:         recovered = 0
459:         for path in self.tmp_dir.glob("sess_*.jsonl"):
460:             if path == self._active_session_file:
461:                 continue
462:             try:
463:                 ok = await self.distill_and_delete_session(llm_router, path)
464:                 if ok:
465:                     recovered += 1
466:             except Exception:
467:                 continue
468:         return recovered
469: 
470:     @staticmethod
471:     def _memory_row(row: sqlite3.Row) -> Dict[str, Any]:
472:         return {
473:             "doc_id": row["doc_id"],
474:             "id": row["doc_id"],
475:             "collection": row["collection"],
476:             "document": row["document"],
477:             "metadata": json.loads(row["metadata_json"] or "{}"),
478:             "created_at": row["created_at"],
479:             "updated_at": row["updated_at"],
480:         }
481: 
482: 
483: _memory_store: Optional[MemoryStore] = None
484: 
485: 
486: def get_memory_store() -> MemoryStore:
487:     global _memory_store
488:     if _memory_store is None:
489:         _memory_store = MemoryStore()
490:     return _memory_store
````

## File: nexus_brain/timing.py
````python
  1: """
  2: NEXUS AI v4.0 — High-precision timing tracer for request pipeline.
  3: Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API
  4: 
  5: Provides perf_counter spans for: input_received, routed, memory_done,
  6: llm_request_sent, first_token, ui_rendered, tool_started, tool_verified,
  7: plus backend_used. Writes to audit log with request_id.
  8: """
  9: 
 10: import time
 11: import uuid
 12: import logging
 13: import os
 14: from dataclasses import dataclass, field
 15: from typing import Dict, Optional, List
 16: from contextlib import contextmanager
 17: from threading import local
 18: 
 19: from nexus_config.audit_logger import get_audit_logger
 20: 
 21: logger = logging.getLogger("nexus.timing")
 22: 
 23: _thread_local = local()
 24: 
 25: DEBUG = os.environ.get("NEXUS_DEBUG", "0") == "1"
 26: 
 27: 
 28: @dataclass
 29: class TimingSpan:
 30:     """Single timing span with start/end perf_counter timestamps."""
 31:     name: str
 32:     start_ns: int
 33:     end_ns: int = 0
 34:     metadata: Dict[str, str] = field(default_factory=dict)
 35: 
 36:     @property
 37:     def duration_ms(self) -> float:
 38:         if self.end_ns == 0:
 39:             return (time.perf_counter_ns() - self.start_ns) / 1_000_000
 40:         return (self.end_ns - self.start_ns) / 1_000_000
 41: 
 42:     def finish(self, **metadata) -> None:
 43:         self.end_ns = time.perf_counter_ns()
 44:         self.metadata.update(metadata)
 45: 
 46: 
 47: @dataclass
 48: class RequestTrace:
 49:     """Complete trace for one user request."""
 50:     request_id: str
 51:     spans: List[TimingSpan] = field(default_factory=list)
 52:     backend_used: str = "unknown"
 53:     routed_intent: str = "unknown"
 54:     input_type: str = "text"
 55:     user_input_preview: str = ""
 56: 
 57:     def add_span(self, name: str, **metadata) -> TimingSpan:
 58:         span = TimingSpan(name=name, start_ns=time.perf_counter_ns(), metadata=metadata)
 59:         self.spans.append(span)
 60:         return span
 61: 
 62:     def get_span(self, name: str) -> Optional[TimingSpan]:
 63:         for span in self.spans:
 64:             if span.name == name:
 65:                 return span
 66:         return None
 67: 
 68:     def to_summary_line(self) -> str:
 69:         parts = [f"req={self.request_id[:8]}"]
 70:         for span in self.spans:
 71:             parts.append(f"{span.name}={span.duration_ms:.1f}ms")
 72:         parts.append(f"backend={self.backend_used}")
 73:         parts.append(f"intent={self.routed_intent}")
 74:         return " | ".join(parts)
 75: 
 76:     def to_audit_dict(self) -> Dict:
 77:         return {
 78:             "request_id": self.request_id,
 79:             "backend_used": self.backend_used,
 80:             "routed_intent": self.routed_intent,
 81:             "input_type": self.input_type,
 82:             "user_input_preview": self.user_input_preview[:100],
 83:             "spans": [
 84:                 {
 85:                     "name": s.name,
 86:                     "duration_ms": round(s.duration_ms, 2),
 87:                     "metadata": s.metadata,
 88:                 }
 89:                 for s in self.spans
 90:             ],
 91:         }
 92: 
 93: 
 94: class TimingTracer:
 95:     """
 96:     Thread-local timing tracer for the current request.
 97:     
 98:     Usage:
 99:         tracer = TimingTracer.get()
100:         tracer.start_request(input_type="text")
101:         with tracer.span("memory_retrieval"):
102:             # do work
103:         tracer.set_backend("ollama")
104:         tracer.set_routed_intent("chat")
105:         tracer.end_request()
106:     """
107: 
108:     _current_trace: Optional[RequestTrace] = None
109: 
110:     @classmethod
111:     def get(cls) -> "TimingTracer":
112:         if not hasattr(_thread_local, "tracer"):
113:             _thread_local.tracer = TimingTracer()
114:         return _thread_local.tracer
115: 
116:     @classmethod
117:     def clear(cls) -> None:
118:         if hasattr(_thread_local, "tracer"):
119:             _thread_local.tracer = None
120: 
121:     def start_request(self, input_type: str = "text", user_input: str = "") -> RequestTrace:
122:         self._current_trace = RequestTrace(
123:             request_id=uuid.uuid4().hex[:12],
124:             input_type=input_type,
125:             user_input_preview=user_input[:100],
126:         )
127:         self._current_trace.add_span("input_received")
128:         return self._current_trace
129: 
130:     def end_request(self) -> Optional[RequestTrace]:
131:         if self._current_trace is None:
132:             return None
133:         
134:         trace = self._current_trace
135:         trace.add_span("request_complete")
136:         
137:         duration_ms = sum(s.duration_ms for s in trace.spans)
138:         # Log to audit
139:         audit = get_audit_logger()
140:         audit.log(
141:             event_type="REQUEST_TIMING",
142:             data=trace.to_audit_dict(),
143:             module="nexus_brain.timing",
144:             function_name="end_request",
145:             duration_ms=duration_ms,
146:             success=True,
147:         )
148: 
149: 
150:         if DEBUG:
151:             print(f"[TIMING] {trace.to_summary_line()}")
152:         
153:         self._current_trace = None
154:         return trace
155: 
156:     @contextmanager
157:     def span(self, name: str, **metadata):
158:         if self._current_trace is None:
159:             yield None
160:             return
161:         
162:         span = self._current_trace.add_span(name, **metadata)
163:         try:
164:             yield span
165:         finally:
166:             span.finish()
167: 
168:     def set_backend(self, backend: str) -> None:
169:         if self._current_trace:
170:             self._current_trace.backend_used = backend
171: 
172:     def set_routed_intent(self, intent: str) -> None:
173:         if self._current_trace:
174:             self._current_trace.routed_intent = intent
175: 
176:     def mark(self, name: str, **metadata) -> None:
177:         """Add an instantaneous marker span (duration ~0)."""
178:         if self._current_trace:
179:             span = self._current_trace.add_span(name, **metadata)
180:             span.finish()
181: 
182:     def get_current(self) -> Optional[RequestTrace]:
183:         return self._current_trace
184: 
185: 
186: def get_tracer() -> TimingTracer:
187:     """Get the thread-local timing tracer."""
188:     return TimingTracer.get()
````

## File: nexus_config/__init__.py
````python
 1: """
 2: NEXUS AI v4.0 — Configuration Package Init
 3: Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API
 4: 
 5: Exports the main configuration objects used across the entire application.
 6: All imports are lazy to prevent circular dependencies at boot time.
 7: """
 8: 
 9: from nexus_config.settings import (
10:     get_settings,
11:     get_runtime_spec,
12:     validate_on_boot,
13:     APP_ROOT,
14:     BootStatus,
15: )
16: from nexus_config.runtime_spec import NexusRuntimeSpec, load_runtime_spec, describe_primitives
17: from nexus_config.audit_logger import get_audit_logger, auto_redact, audited
18: from nexus_config.crash_reporter import write_crash_report
19: from nexus_config.health_check import run_health_check, HealthCheckResult
20: 
21: __all__ = [
22:     "get_settings",
23:     "get_runtime_spec",
24:     "NexusRuntimeSpec",
25:     "load_runtime_spec",
26:     "describe_primitives",
27:     "validate_on_boot",
28:     "APP_ROOT",
29:     "BootStatus",
30:     "get_audit_logger",
31:     "auto_redact",
32:     "audited",
33:     "write_crash_report",
34:     "run_health_check",
35:     "HealthCheckResult",
36: ]
````

## File: nexus_overlay/audio_tap.py
````python
  1: """
  2: NEXUS AI v4.0 — Ring Overlay Audio Tap Manager
  3: Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API
  4: 
  5: Taps into existing audio pipelines without opening new streams:
  6: - Mic: Taps the Porcupine recorder's frame buffer (already running for wake word)
  7: - TTS: Taps pygame mixer's playback buffer (already playing TTS)
  8: 
  9: Computes FFT bins on the core side and pushes to WebSocket server.
 10: No new audio devices opened, no additional latency added to pipelines.
 11: """
 12: 
 13: import logging
 14: import threading
 15: import time
 16: from collections import deque
 17: from typing import Optional, Callable, List
 18: from functools import lru_cache
 19: 
 20: import numpy as np
 21: 
 22: from nexus_overlay.config import get_overlay_config
 23: from nexus_overlay.websocket_server import get_ws_server
 24: 
 25: logger = logging.getLogger("nexus.overlay.audio")
 26: 
 27: 
 28: class AudioTapManager:
 29:     """
 30:     Manages audio taps for mic and TTS streams.
 31:     
 32:     Taps existing audio pipelines:
 33:     - Mic: Reads from Porcupine recorder's frame buffer (via wake word daemon)
 34:     - TTS: Monitors pygame mixer playback (via TTSEngine)
 35:     
 36:     Computes FFT bins and sends to overlay via WebSocket.
 37:     Runs on a dedicated thread to avoid blocking audio pipelines.
 38:     """
 39:     
 40:     def __init__(self):
 41:         self._config = get_overlay_config()
 42:         self._ws_server = get_ws_server()
 43:         
 44:         # Audio buffers (ring buffers for rolling FFT)
 45:         self._mic_buffer: deque = deque(maxlen=int(self._config.sample_rate * self._config.audio_buffer_seconds))
 46:         self._tts_buffer: deque = deque(maxlen=int(self._config.sample_rate * self._config.audio_buffer_seconds))
 47:         
 48:         # Buffer locks
 49:         self._mic_lock = threading.Lock()
 50:         self._tts_lock = threading.Lock()
 51:         
 52:         # FFT state
 53:         self._fft_size = self._config.fft_size
 54:         self._bins = self._config.fft_bins
 55:         
 56:         # Window function for FFT
 57:         self._window = np.hanning(self._fft_size)
 58:         
 59:         # Control
 60:         self._running = False
 61:         self._thread: Optional[threading.Thread] = None
 62:         
 63:         # Source references (set by core during init)
 64:         self._wake_word_daemon = None
 65:         self._tts_engine = None
 66:         
 67:         # Last sent values for change detection
 68:         self._last_mic_level = 0.0
 69:         self._last_tts_level = 0.0
 70:         self._last_mic_bins: Optional[List[float]] = None
 71:         self._last_tts_bins: Optional[List[float]] = None
 72:         self._mic_rms_peak = 0.006
 73:         
 74:         # Callbacks for integration
 75:         self._mic_frame_callback: Optional[Callable[[bytes], None]] = None
 76:         self._tts_frame_callback: Optional[Callable[[bytes], None]] = None
 77:     
 78:     def set_wake_word_daemon(self, daemon) -> None:
 79:         """Set the wake word daemon to tap for mic audio."""
 80:         self._wake_word_daemon = daemon
 81:         # If daemon has a recorder, we can tap its frame buffer
 82:         if hasattr(daemon, '_recorder') and daemon._recorder:
 83:             logger.debug("Wake word daemon recorder found for mic tap")
 84:     
 85:     def set_tts_engine(self, engine) -> None:
 86:         """Set the TTS engine to tap for playback audio."""
 87:         self._tts_engine = engine
 88:         logger.debug("TTS engine set for playback tap")
 89:     
 90:     def set_mic_callback(self, callback: Callable[[bytes], None]) -> None:
 91:         """Set callback for raw mic frames (for external processing)."""
 92:         self._mic_frame_callback = callback
 93:     
 94:     def set_tts_callback(self, callback: Callable[[bytes], None]) -> None:
 95:         """Set callback for raw TTS frames (for external processing)."""
 96:         self._tts_frame_callback = callback
 97:     
 98:     def push_mic_frame(self, frame) -> None:
 99:         """
100:         Push a mic audio frame (called from wake word detection or push-to-talk loop).
101: 
102:         Frame is 512 samples at 16kHz = 32ms of 16-bit PCM (bytes or sequence of int16).
103:         """
104:         if not frame:
105:             return
106:         with self._mic_lock:
107:             if isinstance(frame, (bytes, bytearray, memoryview)):
108:                 if len(frame) >= 2:
109:                     samples = np.frombuffer(frame, dtype=np.int16)
110:                     self._mic_buffer.extend(samples.astype(np.float32) / 32768.0)
111:             else:
112:                 samples = np.asarray(frame, dtype=np.int16)
113:                 if len(samples) > 0:
114:                     self._mic_buffer.extend(samples.astype(np.float32) / 32768.0)
115:         
116:         # Call external callback if set
117:         if self._mic_frame_callback:
118:             try:
119:                 self._mic_frame_callback(frame)
120:             except Exception:
121:                 pass
122:     
123:     def push_tts_data(self, audio_data: bytes) -> None:
124:         """
125:         Push TTS audio data (called when TTS plays).
126:         
127:                 Audio data is MP3 decoded to PCM by pygame.
128:         """
129:         # Buffer unconditionally — frames may arrive before the processing
130:         # thread starts (e.g. early TTS) and must not be dropped.
131:         with self._tts_lock:
132:             if len(audio_data) >= 2:
133:                 samples = np.frombuffer(audio_data, dtype=np.int16)
134:                 self._tts_buffer.extend(samples.astype(np.float32) / 32768.0)
135:         
136:         if self._tts_frame_callback:
137:             try:
138:                 self._tts_frame_callback(audio_data)
139:             except Exception:
140:                 pass
141:     
142:     def start(self) -> bool:
143:         """Start the audio processing thread."""
144:         if self._running:
145:             return True
146:         
147:         self._running = True
148:         self._thread = threading.Thread(
149:             target=self._processing_loop,
150:             daemon=True,
151:             name="nexus-overlay-audio",
152:         )
153:         self._thread.start()
154:         logger.info("Audio tap manager started")
155:         return True
156:     
157:     def stop(self) -> None:
158:         """Stop the audio processing thread."""
159:         self._running = False
160:         if self._thread and self._thread.is_alive():
161:             self._thread.join(timeout=2.0)
162:         logger.info("Audio tap manager stopped")
163:     
164:     def _processing_loop(self) -> None:
165:         """Main audio processing loop (runs on dedicated thread)."""
166:         frame_interval = 1.0 / 30.0  # 30 FPS for audio frames
167:         
168:         while self._running:
169:             start = time.time()
170:             
171:             # Process mic buffer
172:             self._process_source("mic")
173:             
174:             # Process TTS buffer  
175:             self._process_source("tts")
176:             
177:             # Sleep to maintain frame rate
178:             elapsed = time.time() - start
179:             sleep_time = max(0.001, frame_interval - elapsed)
180:             time.sleep(sleep_time)
181:     
182:     def _process_source(self, source: str) -> None:
183:         """Process audio buffer for a source and send FFT bins."""
184:         if source == "mic":
185:             buffer = self._mic_buffer
186:             lock = self._mic_lock
187:             last_level = self._last_mic_level
188:             last_bins = self._last_mic_bins
189:         else:
190:             buffer = self._tts_buffer
191:             lock = self._tts_lock
192:             last_level = self._last_tts_level
193:             last_bins = self._last_tts_bins
194:         
195:         # Get buffer snapshot
196:         with lock:
197:             if len(buffer) < self._fft_size:
198:                 return
199:             # Take the most recent FFT_SIZE samples
200:             audio_data = np.array(list(buffer)[-self._fft_size:], dtype=np.float32)
201:         
202:         # Compute FFT
203:         level, bins = self._compute_fft(audio_data, source=source)
204:         
205:         # Only send if changed significantly (reduce WebSocket traffic)
206:         if self._should_send(source, level, bins, last_level, last_bins):
207:             self._ws_server.send_audio(source, level, bins)
208:             
209:             # Update last sent
210:             if source == "mic":
211:                 self._last_mic_level = level
212:                 self._last_mic_bins = bins
213:             else:
214:                 self._last_tts_level = level
215:                 self._last_tts_bins = bins
216:     
217:     def _compute_fft(self, audio_data: np.ndarray, source: str = "tts") -> tuple:
218:         """
219:         Compute FFT magnitude bins from audio data.
220:         
221:         Returns:
222:             (overall_level, bins_list)
223:         """
224:         # Apply window
225:         windowed = audio_data * self._window
226:         
227:         # Compute FFT
228:         fft_result = np.fft.rfft(windowed)
229:         magnitude = np.abs(fft_result)
230:         
231:         # Normalize to 0.0-1.0
232:         max_mag = np.max(magnitude)
233:         if max_mag > 0:
234:             magnitude = magnitude / max_mag
235:         
236:         # Overall level (RMS of windowed signal)
237:         raw_rms = float(np.sqrt(np.mean(windowed ** 2)))
238:         if source == "mic":
239:             if raw_rms > self._mic_rms_peak:
240:                 self._mic_rms_peak = 0.7 * raw_rms + 0.3 * self._mic_rms_peak
241:             else:
242:                 self._mic_rms_peak = max(0.004, self._mic_rms_peak * 0.995)
243:             level = min(1.0, raw_rms / max(self._mic_rms_peak, 0.004))
244:         else:
245:             level = min(1.0, raw_rms * 3.0)  # Scale for visibility
246:         
247:         # Downsample to target bin count
248:         if len(magnitude) > self._bins:
249:             # Average adjacent bins
250:             indices = np.linspace(0, len(magnitude) - 1, self._bins, dtype=int)
251:             bins = magnitude[indices]
252:         else:
253:             bins = magnitude[:self._bins]
254:         
255:         # Pad if needed
256:         if len(bins) < self._bins:
257:             bins = np.pad(bins, (0, self._bins - len(bins)), mode='constant')
258:         
259:         return level, bins.tolist()
260:     
261:     def _should_send(self, source: str, level: float, bins: List[float],
262:                      last_level: float, last_bins: Optional[List[float]]) -> bool:
263:         """Check if audio frame should be sent (change detection)."""
264:         # Always send if level changed significantly
265:         if abs(level - last_level) > 0.05:
266:             return True
267:         
268:         # Check bins change
269:         if last_bins is not None:
270:             bin_diff = sum(abs(b - lb) for b, lb in zip(bins, last_bins, strict=False))
271:             if bin_diff > 0.5:  # Threshold for total bin change
272:                 return True
273:         
274:         # Always send if active (non-silent)
275:         if level > 0.015:
276:             return True
277:         
278:         return False
279: 
280: 
281: @lru_cache(maxsize=1)
282: def get_audio_tap_manager() -> AudioTapManager:
283:     """Get the singleton AudioTapManager instance."""
284:     return AudioTapManager()
````

## File: nexus_config/health_check.py
````python
  1: """
  2: NEXUS AI v4.0 — Health check: validates all subsystems in < 5 seconds.
  3: Hardware: Intel i3 7th Gen · 12GB RAM · Groq API
  4: 
  5: Provides comprehensive subsystem validation used by:
  6: - Boot sequence (main.py)
  7: - CLI health command (nexus health)
  8: - Degradation detection
  9: """
 10: 
 11: import sys
 12: import logging
 13: from typing import List, Dict, Any
 14: from dataclasses import dataclass, field
 15: 
 16: from nexus_config.settings import validate_on_boot, get_settings, APP_ROOT
 17: 
 18: logger = logging.getLogger("nexus.health")
 19: 
 20: 
 21: @dataclass
 22: class HealthCheckResult:
 23:     """Result of a health check run."""
 24:     ok: bool
 25:     checks: Dict[str, Dict[str, Any]] = field(default_factory=dict)
 26:     warnings: List[str] = field(default_factory=list)
 27:     errors: List[str] = field(default_factory=list)
 28:     degraded_subsystems: List[str] = field(default_factory=list)
 29: 
 30: 
 31: def run_health_check(fast: bool = False) -> HealthCheckResult:
 32:     """
 33:     Run full system health check.
 34:     
 35:     Validates:
 36:     1. Configuration integrity
 37:     2. Python version
 38:     3. Key dependencies (SQLite FTS5, sounddevice, sherpa-onnx, Kokoro)
 39:     4. Disk space
 40:     5. Available RAM
 41:     6. Ollama connectivity (optional)
 42:     7. API key presence
 43:     
 44:     Returns:
 45:         HealthCheckResult with all check results.
 46:     """
 47:     result = HealthCheckResult(ok=True)
 48:     
 49:     # Check 1: Configuration
 50:     try:
 51:         boot = validate_on_boot(fast=fast) if "fast" in validate_on_boot.__code__.co_varnames else validate_on_boot()
 52:         result.checks["configuration"] = {
 53:             "status": "ok" if boot.ok else "issues",
 54:             "missing_keys": boot.missing_keys,
 55:             "warnings": len(boot.warnings),
 56:         }
 57:         if not boot.ok:
 58:             result.ok = False
 59:             result.errors.append("Configuration issues found")
 60:         result.warnings.extend(boot.warnings)
 61:         result.degraded_subsystems.extend(boot.degraded_subsystems)
 62:     except Exception as e:
 63:         result.checks["configuration"] = {"status": "error", "error": str(e)}
 64:         result.ok = False
 65:         result.errors.append(f"Configuration check failed: {e}")
 66:     
 67:     # Check 2: Python version
 68:     py_ok = sys.version_info >= (3, 10)
 69:     result.checks["python"] = {
 70:         "status": "ok" if py_ok else "warning",
 71:         "version": f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
 72:     }
 73:     if not py_ok:
 74:         result.warnings.append(f"Python {sys.version_info.major}.{sys.version_info.minor} < 3.10 required")
 75:     
 76:     # Check 3: Key dependencies
 77:     import importlib.util
 78:     deps = {
 79:         "sounddevice": {"import": "sounddevice", "required": False},
 80:         "sherpa_onnx": {"import": "sherpa_onnx", "required": False},
 81:         "kokoro_onnx": {"import": "kokoro_onnx", "required": False},
 82:         "psutil": {"import": "psutil", "required": False},
 83:         "httpx": {"import": "httpx", "required": False},
 84:         "pydantic": {"import": "pydantic", "required": True},
 85:         "langchain_core": {"import": "langchain_core", "required": True},
 86:     }
 87:     
 88:     dep_results = {}
 89:     for dep_name, dep_info in deps.items():
 90:         if fast:
 91:             found = importlib.util.find_spec(dep_info["import"]) is not None
 92:         else:
 93:             try:
 94:                 __import__(dep_info["import"])
 95:                 found = True
 96:             except ImportError:
 97:                 found = False
 98:         if found:
 99:             dep_results[dep_name] = {"status": "installed"}
100:         elif dep_info["required"]:
101:             dep_results[dep_name] = {"status": "missing", "required": True}
102:             result.warnings.append(f"Required dependency missing: {dep_name}")
103:         else:
104:             dep_results[dep_name] = {"status": "missing_optional"}
105:     
106:     missing_required = [
107:         name for name, info in dep_results.items() if info.get("status") == "missing"
108:     ]
109:     dep_results["status"] = "ok" if not missing_required else "issues"
110:     result.checks["dependencies"] = dep_results
111:     
112:     # Check 4: Disk space
113:     try:
114:         import shutil
115:         usage = shutil.disk_usage(APP_ROOT)
116:         free_gb = usage.free / (1024 ** 3)
117:         total_gb = usage.total / (1024 ** 3)
118:         result.checks["disk"] = {
119:             "status": "ok" if free_gb > 0.5 else "warning",
120:             "free_gb": round(free_gb, 2),
121:             "total_gb": round(total_gb, 2),
122:         }
123:         if free_gb < 0.5:
124:             result.warnings.append(f"Low disk space: {free_gb:.1f}GB free")
125:     except Exception as e:
126:         result.checks["disk"] = {"status": "error", "error": str(e)}
127:     
128:     # Check 5: Available RAM
129:     try:
130:         import psutil
131:         available_mb = psutil.virtual_memory().available / (1024 * 1024)
132:         total_mb = psutil.virtual_memory().total / (1024 * 1024)
133:         result.checks["memory"] = {
134:             "status": "ok" if available_mb > 1500 else "warning",
135:             "available_mb": round(available_mb, 1),
136:             "total_mb": round(total_mb, 1),
137:         }
138:         if available_mb < 1500:
139:             result.warnings.append(f"Low memory: {available_mb:.0f}MB available")
140:     except ImportError:
141:         result.checks["memory"] = {"status": "unknown", "note": "psutil not available"}
142:     
143:     # Check 6: Groq API key presence
144:     settings = get_settings()
145:     groq_ok = bool(settings.GROQ_API_KEY)
146:     result.checks["groq_api"] = {
147:         "status": "ok" if groq_ok else "missing",
148:         "models": {
149:             "planner": settings.PLANNER_MODEL,
150:             "automation": settings.AUTOMATION_MODEL,
151:             "voice": settings.VOICE_MODEL,
152:         },
153:     }
154:     if not groq_ok:
155:         result.warnings.append("GROQ_API_KEY not set — LLM features will be unavailable")
156:     
157:     # Summary
158:     all_ok = all(
159:         c.get("status") == "ok"
160:         for c in result.checks.values()
161:         if isinstance(c, dict) and "status" in c
162:     )
163:     if not all_ok:
164:         result.ok = False
165:     
166:     return result
167: 
168: 
169: def print_health_report(result: HealthCheckResult) -> None:
170:     """
171:     Print a human-readable health check report to stdout.
172:     
173:     Args:
174:         result: The HealthCheckResult to display.
175:     """
176:     GREEN = "\033[92m"
177:     YELLOW = "\033[93m"
178:     RED = "\033[91m"
179:     CYAN = "\033[96m"
180:     BOLD = "\033[1m"
181:     RESET = "\033[0m"
182:     
183:     print(f"\n{BOLD}{CYAN}NEXUS AI v4.0 — Health Check Report{RESET}")
184:     print("=" * 50)
185:     
186:     for check_name, check_result in result.checks.items():
187:         status = check_result.get("status", "unknown")
188:         if status == "ok":
189:             icon = f"{GREEN}✓{RESET}"
190:         elif status in ("warning", "issues"):
191:             icon = f"{YELLOW}~{RESET}"
192:         elif status == "unreachable":
193:             icon = f"{YELLOW}~{RESET}"
194:         else:
195:             icon = f"{RED}✗{RESET}"
196:         
197:         print(f"  {icon} {check_name.replace('_', ' ').title()}: {status}")
198:         
199:         if check_name == "disk":
200:             free = check_result.get("free_gb", "?")
201:             total = check_result.get("total_gb", "?")
202:             print(f"     Free: {free}GB / Total: {total}GB")
203:         elif check_name == "memory":
204:             avail = check_result.get("available_mb", "?")
205:             total = check_result.get("total_mb", "?")
206:             print(f"     Available: {avail}MB / Total: {total}MB")
207:         elif check_name == "groq_api" and status == "missing":
208:             print("     Set GROQ_API_KEY in ~/.nexus_ai/.env")
209:     
210:     if result.warnings:
211:         print(f"\n{BOLD}{YELLOW}Warnings ({len(result.warnings)}):{RESET}")
212:         for w in result.warnings:
213:             print(f"  {YELLOW}~{RESET} {w}")
214:     
215:     if result.errors:
216:         print(f"\n{BOLD}{RED}Errors ({len(result.errors)}):{RESET}")
217:         for e in result.errors:
218:             print(f"  {RED}✗{RESET} {e}")
219:     
220:     if result.degraded_subsystems:
221:         print(f"\n{BOLD}{YELLOW}Degraded subsystems:{RESET}")
222:         for s in result.degraded_subsystems:
223:             print(f"  {YELLOW}~{RESET} {s}")
224:     
225:     summary_color = GREEN if result.ok else RED
226:     print(f"\n{BOLD}{summary_color}Overall: {'PASS' if result.ok else 'FAIL'}{RESET}\n")
227: 
228: 
229: if __name__ == "__main__":
230:     result = run_health_check()
231:     print_health_report(result)
232:     sys.exit(0 if result.ok else 1)
````

## File: nexus_memory/vector_store.py
````python
  1: """SQLite FTS5 drop-in compatibility wrapper for the former vector store."""
  2: 
  3: from __future__ import annotations
  4: 
  5: import time
  6: import uuid
  7: from contextlib import asynccontextmanager
  8: from dataclasses import dataclass, field
  9: from typing import Any, AsyncGenerator, Dict, List, Optional
 10: 
 11: from nexus_memory.memory_store import get_memory_store
 12: 
 13: 
 14: @dataclass
 15: class MemoryRecord:
 16:     id: str
 17:     document: str
 18:     metadata: Dict[str, Any] = field(default_factory=dict)
 19:     embedding: Optional[List[float]] = None
 20:     collection: str = "default"
 21:     created_at: float = field(default_factory=time.time)
 22:     updated_at: float = field(default_factory=time.time)
 23: 
 24: 
 25: @dataclass
 26: class SearchResult:
 27:     id: str
 28:     document: str
 29:     metadata: Dict[str, Any]
 30:     score: float
 31:     collection: str
 32: 
 33: 
 34: @dataclass
 35: class CollectionInfo:
 36:     name: str
 37:     count: int
 38:     metadata: Dict[str, Any]
 39: 
 40: 
 41: class VectorStore:
 42:     DEFAULT_COLLECTIONS = {
 43:         "agent_memory": "Episodic memories",
 44:         "user_preferences": "User preferences",
 45:         "synthesized_tools": "Synthesized tool documentation",
 46:         "conversation_history": "Conversation summaries",
 47:         "tool_docs": "Tool documentation",
 48:     }
 49: 
 50:     def __init__(self):
 51:         self.store = get_memory_store()
 52:         self._initialized = True
 53: 
 54:     def initialize(self) -> bool:
 55:         self.store.count()
 56:         self._initialized = True
 57:         return True
 58: 
 59:     def warmup_async(self) -> None:
 60:         self.initialize()
 61: 
 62:     def heartbeat(self) -> bool:
 63:         try:
 64:             return self.store.count() >= 0
 65:         except Exception:
 66:             return False
 67: 
 68:     def add_memory(self, collection: str, document: str, metadata: Optional[Dict[str, Any]] = None, doc_id: Optional[str] = None) -> str:
 69:         doc_id = doc_id or f"{collection}_{uuid.uuid4().hex[:12]}"
 70:         meta = dict(metadata or {})
 71:         meta.setdefault("created_at", time.time())
 72:         meta["updated_at"] = time.time()
 73:         meta["collection"] = collection
 74:         self.store.upsert_memory(doc_id, collection, document, meta)
 75:         return doc_id
 76: 
 77:     def add_memories_batch(self, collection: str, documents: List[str], metadatas: Optional[List[Dict[str, Any]]] = None, doc_ids: Optional[List[str]] = None) -> List[str]:
 78:         ids = doc_ids or [f"{collection}_{uuid.uuid4().hex[:12]}" for _ in documents]
 79:         metas = metadatas or [{} for _ in documents]
 80:         for i, document in enumerate(documents):
 81:             self.add_memory(collection, document, metas[i] if i < len(metas) else {}, ids[i])
 82:         return ids
 83: 
 84:     def store_memory(self, collection: str, text: str, metadata: Optional[Dict[str, Any]] = None, doc_id: Optional[str] = None) -> str:
 85:         return self.add_memory(collection, text, metadata, doc_id)
 86: 
 87:     def update_memory(self, collection: str, doc_id: str, document: Optional[str] = None, metadata: Optional[Dict[str, Any]] = None) -> bool:
 88:         existing = self.store.get_memory(doc_id)
 89:         if not existing or existing["collection"] != collection:
 90:             return False
 91:         new_doc = document if document is not None else existing["document"]
 92:         new_meta = dict(existing["metadata"])
 93:         new_meta.update(metadata or {})
 94:         new_meta["updated_at"] = time.time()
 95:         self.store.upsert_memory(doc_id, collection, new_doc, new_meta)
 96:         return True
 97: 
 98:     def delete_memory(self, collection: str, doc_id: str) -> bool:
 99:         existing = self.store.get_memory(doc_id)
100:         if not existing or existing["collection"] != collection:
101:             return False
102:         return self.store.delete_memory(doc_id)
103: 
104:     def search(self, collection: str, query: str, n_results: int = 5, filter_metadata: Optional[Dict[str, Any]] = None, include_documents: bool = True, include_embeddings: bool = False) -> List[SearchResult]:
105:         rows = self.store.search(query, collection, n_results)
106:         out = []
107:         for row in rows:
108:             meta = row["metadata"]
109:             if filter_metadata and not all(meta.get(k) == v for k, v in filter_metadata.items()):
110:                 continue
111:             out.append(SearchResult(row["id"], row["document"], meta, float(row["score"]), collection))
112:         return out
113: 
114:     def search_memory(self, collection: str, query: str, n_results: int = 5, filter_metadata: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
115:         return [
116:             {"id": r.id, "document": r.document, "metadata": r.metadata, "score": r.score, "collection": r.collection}
117:             for r in self.search(collection, query, n_results, filter_metadata)
118:         ]
119: 
120:     def hybrid_search(self, collection: str, query: str, n_results: int = 5, filter_metadata: Optional[Dict[str, Any]] = None, keyword_weight: float = 0.3) -> List[SearchResult]:
121:         return self.search(collection, query, n_results, filter_metadata)
122: 
123:     def get_memory(self, collection: str, doc_id: str) -> Optional[MemoryRecord]:
124:         row = self.store.get_memory(doc_id)
125:         if not row or row["collection"] != collection:
126:             return None
127:         return MemoryRecord(id=row["id"], document=row["document"], metadata=row["metadata"], collection=collection, created_at=row["created_at"], updated_at=row["updated_at"])
128: 
129:     def count(self, collection: str) -> int:
130:         return self.store.count(collection)
131: 
132:     def list_collections(self) -> List[CollectionInfo]:
133:         existing = {c["name"]: c["count"] for c in self.store.list_collections()}
134:         return [CollectionInfo(name=name, count=existing.get(name, 0), metadata={"description": desc}) for name, desc in self.DEFAULT_COLLECTIONS.items()]
135: 
136:     def delete_collection(self, name: str) -> bool:
137:         from contextlib import closing
138:         with closing(self.store._connect()) as conn:
139:             conn.execute("DELETE FROM memories WHERE collection=?", (name,))
140:             conn.execute("DELETE FROM memories_bm25 WHERE collection=?", (name,))
141:         return True
142: 
143:     @asynccontextmanager
144:     async def lifespan(self) -> AsyncGenerator["VectorStore", None]:
145:         self.initialize()
146:         yield self
147: 
148: 
149: _vector_store: Optional[VectorStore] = None
150: 
151: 
152: def get_vector_store() -> VectorStore:
153:     global _vector_store
154:     if _vector_store is None:
155:         _vector_store = VectorStore()
156:     return _vector_store
157: 
158: 
159: def reset_vector_store() -> None:
160:     global _vector_store
161:     _vector_store = None
````

## File: nexus_cli/cli.py
````python
  1: """
  2: NEXUS AI v4.0 — Click CLI: nexus run, health, install, config, workflow, memory, logs.
  3: Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API
  4: 
  5: Command-line interface for NEXUS AI management and monitoring.
  6: Provides: run, health, install, workflow, memory, logs, config commands.
  7: """
  8: 
  9: import sys
 10: import logging
 11: 
 12: logger = logging.getLogger("nexus.cli")
 13: 
 14: 
 15: def cli() -> None:
 16:     """
 17:     Main CLI entry point. Dispatches to subcommands.
 18:     
 19:     Usage:
 20:         nexus run          Start NEXUS AI agent
 21:         nexus health       Run system health check
 22:         nexus install      Install a plugin
 23:         nexus workflow     Manage workflow macros
 24:         nexus memory       Query agent memory
 25:         nexus logs         View audit logs
 26:         nexus config       View/edit configuration
 27:     """
 28:     import argparse
 29:     
 30:     parser = argparse.ArgumentParser(
 31:         description="NEXUS AI v4.0 — Autonomous Desktop Omni-Agent",
 32:         formatter_class=argparse.RawDescriptionHelpFormatter,
 33:         epilog="""
 34: Examples:
 35:   nexus run              Start the agent (GUI mode)
 36:   nexus doctor           Auto-detect hardware & verify local backends
 37:   nexus init             Generate hardware-tuned nexus.toml
 38:   nexus serve            Start local OpenAI-compatible HTTP server
 39:   nexus health           Check system health
 40:   nexus install plugin   Install a marketplace plugin
 41:   nexus workflow list    List compiled workflows / skills
 42:   nexus memory query     Query agent memory
 43:   nexus logs             Show recent audit log entries
 44:   nexus config show      Display current configuration
 45:         """,
 46:     )
 47:     
 48:     parser.add_argument("command", nargs="?", default="run", help="Subcommand to execute")
 49:     parser.add_argument("args", nargs="*", help="Additional arguments for subcommand")
 50:     parser.add_argument("--headless", action="store_true", help="Run without GUI")
 51:     parser.add_argument("--verbose", "-v", action="store_true", help="Enable verbose output")
 52:     
 53:     args, extra_args = parser.parse_known_args()
 54:     subcommand_args = list(args.args) + list(extra_args)
 55:     
 56:     if args.verbose:
 57:         logging.basicConfig(level=logging.DEBUG)
 58:     else:
 59:         logging.basicConfig(level=logging.INFO)
 60:     
 61:     command_map = {
 62:         "run": _cmd_run,
 63:         "mcp": _cmd_mcp,
 64:         "replay": _cmd_replay,
 65:         "bench": _cmd_bench,
 66:         "doctor": _cmd_doctor,
 67:         "init": _cmd_init,
 68:         "serve": _cmd_serve,
 69:         "health": _cmd_health,
 70:         "install": _cmd_install,
 71:         "workflow": _cmd_workflow,
 72:         "memory": _cmd_memory,
 73:         "logs": _cmd_logs,
 74:         "config": _cmd_config,
 75:         "enroll-voice": _cmd_enroll_voice,
 76:     }
 77:     
 78:     cmd_func = command_map.get(args.command)
 79:     if cmd_func:
 80:         cmd_func(subcommand_args, headless=args.headless)
 81:     else:
 82:         print(f"Unknown command: {args.command}")
 83:         parser.print_help()
 84:         sys.exit(1)
 85: 
 86: 
 87: def _cmd_mcp(args: list, headless: bool = False) -> None:
 88:     """Launch the NEXUS stdio MCP server."""
 89:     from nexus.mcp_server import main
 90:     main()
 91: 
 92: 
 93: def _cmd_replay(args: list, headless: bool = False) -> None:
 94:     """Print recent actions with Six Clocks telemetry + p50/p95 summary."""
 95:     import argparse as _argparse
 96:     from nexus_brain.six_clocks import get_six_clocks
 97: 
 98:     p = _argparse.ArgumentParser(prog="nexus replay", add_help=False)
 99:     p.add_argument("--limit", type=int, default=20)
100:     parsed, _ = p.parse_known_args(args)
101:     tracker = get_six_clocks()
102:     rows = tracker.get_recent(limit=parsed.limit)
103:     summary = tracker.summarize(limit=100)
104:     print(f"{'TOOL':<20} {'TIER':<4} {'OBS':>7} {'INF':>7} {'DISP':>8} {'TOT':>8} {'0LLM':<5} {'OK'}")
105:     print("-" * 70)
106:     for r in rows:
107:         print(
108:             f"{str(r.get('tool',''))[:19]:<20} {int(r.get('tier',0)):<4} "
109:             f"{float(r.get('observation_ms',0)):>7.1f} {float(r.get('inference_ms',0)):>7.1f} "
110:             f"{float(r.get('dispatch_ms',0)):>8.1f} {float(r.get('total_ms',0)):>8.1f} "
111:             f"{str(bool(r.get('zero_llm'))):<5} {bool(r.get('success',True))}"
112:         )
113:     tot = (summary.get("clocks") or {}).get("total_ms") or {}
114:     print(
115:         f"\nSummary (n={summary.get('count',0)}): p50={tot.get('p50',0)}ms p95={tot.get('p95',0)}ms "
116:         f"zero_llm={summary.get('zero_llm_ratio',0)*100:.1f}% verified={summary.get('verified_ratio',0)*100:.1f}%"
117:     )
118: 
119: 
120: def _cmd_bench(args: list, headless: bool = False) -> None:
121:     """Run unmocked live Windows benchmark suite."""
122:     from nexus.bench_runner import run_all_benchmarks, print_bench_report
123: 
124:     live_api = "--live-api" in args
125:     report = run_all_benchmarks(live_api=live_api)
126:     print_bench_report(report)
127: 
128: 
129: def _cmd_doctor(args: list, headless: bool = False) -> None:
130:     """Detect hardware, backend reachability, audio devices, and model recommendations."""
131:     import json as _json
132:     from nexus_config.hardware import format_doctor_report, run_doctor_report
133: 
134:     as_json = "--json" in args
135:     probe_engines = "--no-probe" not in args
136:     report = run_doctor_report(probe_local_engines=probe_engines)
137:     if as_json:
138:         print(_json.dumps(report.to_dict(), indent=2))
139:     else:
140:         print(format_doctor_report(report))
141:     if not report.config_valid:
142:         sys.exit(1)
143: 
144: 
145: def _cmd_enroll_voice(args: list, headless: bool = False) -> None:
146:     """Enroll the owner's voice from three short 16 kHz PCM samples."""
147:     try:
148:         import numpy as np
149:         import sounddevice as sd
150:         from nexus_audio.voiceprint import VoiceprintVerifier
151: 
152:         verifier = VoiceprintVerifier()
153:         samples = []
154:         for index in range(1, 4):
155:             print(f"Recording voiceprint sample {index}/3 - speak for 2 seconds...")
156:             recording = sd.rec(int(2.0 * 16000), samplerate=16000, channels=1, dtype="float32")
157:             sd.wait()
158:             samples.append(np.asarray(recording).reshape(-1).tolist())
159:         if verifier.enroll(samples):
160:             print(f"Voiceprint enrolled at {verifier.path}")
161:         else:
162:             print("Voiceprint enrollment failed: speaker model unavailable.")
163:     except Exception as exc:
164:         print(f"Voiceprint enrollment failed: {exc}")
165: 
166: 
167: def _cmd_init(args: list, headless: bool = False) -> None:
168:     """Detect hardware and generate a validated nexus.toml config."""
169:     import argparse as _argparse
170:     from pathlib import Path as _Path
171:     from nexus_config.hardware import detect_hardware, recommend_profile, write_initial_config
172: 
173:     p = _argparse.ArgumentParser(prog="nexus init", add_help=False)
174:     p.add_argument("--output", default=None)
175:     p.add_argument("--force", action="store_true")
176:     p.add_argument("--engine", default=None)
177:     parsed, _ = p.parse_known_args(args)
178: 
179:     out_path = _Path(parsed.output) if parsed.output else None
180:     try:
181:         written = write_initial_config(
182:             out_path,
183:             force=parsed.force,
184:             engine_override=parsed.engine,
185:         )
186:     except FileExistsError as exc:
187:         print(f"Error: {exc}")
188:         sys.exit(1)
189: 
190:     rec = recommend_profile(detect_hardware())
191:     print(f"Wrote {written} (profile={rec.tier}, engine={parsed.engine or rec.engine}, fast={rec.fast_model})")
192: 
193: 
194: def _cmd_serve(args: list, headless: bool = False) -> None:
195:     """Start local OpenAI-compatible HTTP endpoint on 127.0.0.1."""
196:     import argparse as _argparse
197:     from nexus.server import serve
198:     from nexus_config.runtime_spec import load_runtime_spec
199: 
200:     spec = load_runtime_spec()
201:     p = _argparse.ArgumentParser(prog="nexus serve", add_help=False)
202:     p.add_argument("--host", default=spec.tools_and_memory.ui.serve_host)
203:     p.add_argument("--port", type=int, default=spec.tools_and_memory.ui.serve_port)
204:     parsed, _ = p.parse_known_args(args)
205:     serve(host=parsed.host, port=parsed.port)
206: 
207: 
208: def _cmd_run(args: list, headless: bool = False) -> None:
209:     """Start the NEXUS AI agent."""
210:     from main import main as boot_main
211:     sys.argv = ["nexus", "--ui-mode", "headless" if headless else "web"] + list(args)
212:     boot_main()
213: 
214: 
215: def _cmd_health(args: list, headless: bool = False) -> None:
216:     """Run system health check."""
217:     from nexus_config.health_check import run_health_check, print_health_report
218:     result = run_health_check()
219:     print_health_report(result)
220:     sys.exit(0 if result.ok else 1)
221: 
222: 
223: def _cmd_install(args: list, headless: bool = False) -> None:
224:     """Plugin installer removed (skills/MCP are configured via nexus.toml)."""
225:     print("Plugin installer has been removed; configure skills and MCP servers in nexus.toml.")
226:     sys.exit(0)
227: 
228: 
229: def _cmd_workflow(args: list, headless: bool = False) -> None:
230:     """Manage workflow macros."""
231:     if not args or args[0] == "list":
232:         from nexus_config.settings import APP_ROOT
233:         wf_dir = APP_ROOT / "workflows"
234:         if wf_dir.exists():
235:             workflows = list(wf_dir.glob("*.nexflow.json"))
236:             if workflows:
237:                 print(f"Compiled workflows ({len(workflows)}):")
238:                 for wf in workflows:
239:                     print(f"  - {wf.stem}")
240:             else:
241:                 print("No compiled workflows found.")
242:         else:
243:             print("No workflows directory found.")
244:     else:
245:         print("Usage: nexus workflow [list]")
246: 
247: 
248: def _cmd_memory(args: list, headless: bool = False) -> None:
249:     """Query agent memory."""
250:     query = " ".join(args) if args else "latest tasks"
251:     try:
252:         from nexus_memory.vector_store import get_vector_store
253:         store = get_vector_store()
254:         results = store.query_memories(query, n_results=5)
255:         if results:
256:             print(f"Memory results for: {query}")
257:             for i, r in enumerate(results[:5]):
258:                 print(f"  {i+1}. {str(r)[:100]}...")
259:         else:
260:             print("No memory results found.")
261:     except Exception as e:
262:         print(f"Memory query failed: {e}")
263: 
264: 
265: def _cmd_logs(args: list, headless: bool = False) -> None:
266:     """View recent audit log entries."""
267:     n = 10
268:     if args:
269:         try:
270:             n = int(args[0])
271:         except ValueError:
272:             pass
273:     
274:     try:
275:         from nexus_config.audit_logger import get_audit_logger
276:         entries = get_audit_logger().get_recent_entries(n)
277:         if entries:
278:             print(f"Recent audit log entries ({len(entries)}):")
279:             for entry in entries:
280:                 ts = entry.get("timestamp", "")[11:19] if len(entry.get("timestamp", "")) >= 19 else ""
281:                 et = entry.get("event_type", "UNKNOWN")
282:                 fn = entry.get("function_name", "unknown")
283:                 ok = "✓" if entry.get("success", True) else "✗"
284:                 print(f"  [{ts}] {et:20s} {fn:25s} {ok}")
285:         else:
286:             print("No audit log entries found.")
287:     except Exception as e:
288:         print(f"Failed to read audit log: {e}")
289: 
290: 
291: def _cmd_config(args: list, headless: bool = False) -> None:
292:     """View/edit configuration."""
293:     sub = args[0] if args else "show"
294:     
295:     if sub == "show":
296:         from nexus_config.settings import get_settings
297:         settings = get_settings()
298:         print("NEXUS AI Configuration:")
299:         print(f"  Version: {settings.app_version}")
300:         print(f"  Platform: {settings.platform_name}")
301:         print(f"  Ollama URL: {settings.OLLAMA_BASE_URL}")
302:         print(f"  Primary Model: {settings.OLLAMA_MODEL}")
303:         print(f"  Intent Model: {settings.OLLAMA_INTENT_MODEL}")
304:         print(f"  Theme: {settings.UI_THEME}")
305:         print(f"  Groq Fallback: {'***set***' if settings.GROQ_API_KEY else 'not set (local only)'}")
306:     else:
307:         print("Usage: nexus config [show]")
308: 
309: 
310: if __name__ == "__main__":
311:     cli()
````

## File: nexus_config/runtime_spec.py
````python
  1: """
  2: NEXUS AI — Declarative Runtime Spec organized around OpenJarvis's 5 Primitives:
  3:   1. Intelligence (routing policy, model lanes, fallback chain)
  4:   2. Engine       (local inference backends & transport limits)
  5:   3. Agents       (orchestration bounds, UI serialization, approvals)
  6:   4. Tools & Memory (Top-K retrieval, hybrid memory, voice pipeline, HUD)
  7:   5. Learning     (unified SKILL.md skill engine & eval-gated optimization)
  8: plus explicit Privacy guardrails.
  9: """
 10: 
 11: from __future__ import annotations
 12: 
 13: import logging
 14: import os
 15: from pathlib import Path
 16: import tomllib
 17: from typing import Any, Dict, List, Literal, Optional
 18: 
 19: from pydantic import BaseModel, ConfigDict, Field
 20: 
 21: logger = logging.getLogger("nexus.runtime_spec")
 22: 
 23: 
 24: class IntelligenceSpec(BaseModel):
 25:     """Model lanes, routing policy, and failover chain."""
 26: 
 27:     model_config = ConfigDict(extra="forbid")
 28: 
 29:     routing_policy: Literal["auto", "local_only", "cloud_first", "balanced"] = "auto"
 30:     fast_model: str = Field("qwen3.5:2b", min_length=1)
 31:     deep_model: str = Field("qwen3.5:4b", min_length=1)
 32:     vision_model: str = Field("qwen2.5vl:3b", min_length=1)
 33:     intent_model: str = Field("tinyllama:1.1b-chat-v1-q4_K_M", min_length=1)
 34:     temperature: float = Field(0.1, ge=0.0, le=2.0)
 35:     max_tokens: int = Field(8192, ge=256, le=32768)
 36:     fallback_order: List[str] = Field(
 37:         default_factory=lambda: ["google", "nvidia_nim", "groq", "cloudflare", "mistral", "sambanova", "openrouter", "kilo", "cohere", "ollama"]
 38:     )
 39: 
 40: 
 41: class EngineSpec(BaseModel):
 42:     """Local/remote inference engine transport configuration."""
 43: 
 44:     model_config = ConfigDict(extra="forbid")
 45: 
 46:     default: Literal["ollama", "llamacpp", "groq", "nvidia_nim", "openrouter"] = "ollama"
 47:     ollama_url: str = Field("http://localhost:11434", min_length=1)
 48:     llamacpp_url: str = Field("http://127.0.0.1:8080", min_length=1)
 49:     request_timeout_s: int = Field(120, ge=5, le=600)
 50:     max_concurrent_requests: int = Field(2, ge=1, le=16)
 51: 
 52: 
 53: class AgentsSpec(BaseModel):
 54:     """Orchestration bounds, serialization, and human-in-the-loop defaults."""
 55: 
 56:     model_config = ConfigDict(extra="forbid")
 57: 
 58:     default_agent: str = Field("orchestrator", min_length=1)
 59:     max_recursion_depth: int = Field(3, ge=1, le=10)
 60:     max_dag_nodes: int = Field(20, ge=1, le=100)
 61:     max_debug_retries: int = Field(3, ge=1, le=10)
 62:     ui_serialization_lock: bool = True
 63:     approval_mode: Literal["strict", "balanced", "auto"] = "balanced"
 64:     desktop_control_mode: Literal["dry_run", "background", "drive"] = "background"
 65: 
 66: 
 67: class ToolsSpec(BaseModel):
 68:     """Tool registry retrieval and execution guardrails."""
 69: 
 70:     model_config = ConfigDict(extra="forbid")
 71: 
 72:     retrieval_top_k: int = Field(6, ge=1, le=40)
 73:     always_on_tools: List[str] = Field(
 74:         default_factory=lambda: [
 75:             "think",
 76:             "file_manager",
 77:             "run_system_command",
 78:             "open_application",
 79:             "web_search",
 80:             "approval_guard",
 81:         ]
 82:     )
 83:     sandbox_enabled: bool = True
 84:     parallel_tool_workers: int = Field(3, ge=1, le=16)
 85: 
 86: 
 87: class MemorySpec(BaseModel):
 88:     """Vector + BM25 hybrid memory configuration."""
 89: 
 90:     model_config = ConfigDict(extra="forbid")
 91: 
 92:     vector_store: Literal["sqlite", "chromadb", "in_memory"] = "sqlite"
 93:     bm25_enabled: bool = True
 94:     hybrid_rrf_k: int = Field(60, ge=1, le=200)
 95:     injection_results: int = Field(5, ge=1, le=20)
 96:     max_tokens: int = Field(500, ge=100, le=2000)
 97:     working_memory_turns: int = Field(20, ge=5, le=100)
 98: 
 99: 
100: class AudioSpec(BaseModel):
101:     """Streaming STT/TTS voice pipeline configuration."""
102: 
103:     model_config = ConfigDict(extra="forbid")
104: 
105:     stt_backend: Literal["faster_whisper", "whisper_cpp", "groq", "disabled"] = "faster_whisper"
106:     stt_model: str = Field("base.en", min_length=1)
107:     tts_backend: Literal["kokoro_onnx", "edge_tts", "sapi5", "pyttsx3", "disabled"] = "kokoro_onnx"
108:     tts_voice: str = Field("NEXUS_PRIME", min_length=1)
109:     tts_fallback: Literal["sapi5", "pyttsx3", "none"] = "sapi5"
110:     barge_in_enabled: bool = True
111:     wake_word_enabled: bool = True
112:     keyless_wake_word_enabled: bool = False
113:     wake_words: List[str] = Field(default_factory=lambda: ["nexus", "jarvis"])
114:     hold_to_talk_enabled: bool = True
115:     hold_to_talk_hotkey: str = Field("right_alt", min_length=1)
116:     hands_free_enabled: bool = False
117:     wake_phrase: str = "HEY NEXUS"
118:     voiceprint_enabled: bool = False
119:     voiceprint_threshold: float = Field(0.55, ge=0.0, le=1.0)
120: 
121: 
122: class LiveSpec(BaseModel):
123:     """Native full-duplex Gemini Live audio/vision spine configuration."""
124: 
125:     model_config = ConfigDict(extra="forbid")
126: 
127:     enabled: bool = True
128:     model: str = Field("gemini-4-live", min_length=1)
129:     fallback_model: str = Field("gemini-3.8-live", min_length=1)
130:     voice: str = Field("Puck", min_length=1)
131:     thinking_level: Literal["MINIMAL", "LOW", "MEDIUM", "HIGH", "XHIGH"] = "MINIMAL"
132:     affective_dialog: bool = False
133:     vision_enabled: bool = False
134:     proactive_video_enabled: bool = True
135:     google_search_grounding: bool = False
136:     silence_stop_s: float = Field(0.8, gt=0.0)
137:     no_speech_timeout_s: float = Field(6.0, gt=0.0)
138: 
139: 
140: class UISpec(BaseModel):
141:     """Desktop HUD, overlay bridge, and local OpenAI endpoint settings."""
142: 
143:     model_config = ConfigDict(extra="forbid")
144: 
145:     mode: Literal["web", "hud", "headless"] = "web"
146:     theme: Literal["jarvis", "jarvis_classic", "jarvis_prime", "midnight_blue", "void_black"] = "jarvis"
147:     ws_host: str = Field("127.0.0.1", min_length=1)
148:     ws_port: int = Field(8765, ge=1024, le=65535)
149:     stealth_mode: bool = False
150:     serve_host: str = Field("127.0.0.1", min_length=1)
151:     serve_port: int = Field(8787, ge=1024, le=65535)
152: 
153: 
154: class ToolsAndMemorySpec(BaseModel):
155:     """Fourth primitive: tools, hybrid memory, voice pipeline, and UI surface."""
156: 
157:     model_config = ConfigDict(extra="forbid")
158: 
159:     tools: ToolsSpec = Field(default_factory=ToolsSpec)
160:     memory: MemorySpec = Field(default_factory=MemorySpec)
161:     audio: AudioSpec = Field(default_factory=AudioSpec)
162:     ui: UISpec = Field(default_factory=UISpec)
163: 
164: 
165: 
166: 
167: 
168: class PersonaSpec(BaseModel):
169:     """Living spoken persona configuration."""
170: 
171:     model_config = ConfigDict(extra="forbid")
172: 
173:     name: str = Field("NEXUS", min_length=1)
174:     style: str = Field("witty_warm", min_length=1)
175:     humor_level: float = Field(0.7, ge=0.0, le=1.0)
176:     warmth_level: float = Field(0.8, ge=0.0, le=1.0)
177:     jester_banter: bool = True
178: 
179: 
180: class PrivacySpec(BaseModel):
181:     """Privacy-first and secret/vision boundary controls."""
182: 
183:     model_config = ConfigDict(extra="forbid")
184: 
185:     local_first: bool = True
186:     scrub_secrets_before_cloud: bool = True
187:     vision_privacy_gate: Literal["block_cloud", "warn", "allow_local_only"] = "block_cloud"
188:     audit_log_max_bytes: int = Field(10485760, ge=65536)
189:     excluded_apps: List[str] = Field(default_factory=lambda: ["1password", "bitwarden", "keepass", "keepassxc", "authy"])
190:     target_app_masking: bool = True
191: 
192: 
193: class NexusRuntimeSpec(BaseModel):
194:     """Root declarative runtime specification loaded from nexus.toml."""
195: 
196:     model_config = ConfigDict(extra="forbid")
197: 
198:     intelligence: IntelligenceSpec = Field(default_factory=IntelligenceSpec)
199:     engine: EngineSpec = Field(default_factory=EngineSpec)
200:     agents: AgentsSpec = Field(default_factory=AgentsSpec)
201:     tools_and_memory: ToolsAndMemorySpec = Field(default_factory=ToolsAndMemorySpec)
202:     persona: PersonaSpec = Field(default_factory=PersonaSpec)
203:     privacy: PrivacySpec = Field(default_factory=PrivacySpec)
204:     live: LiveSpec = Field(default_factory=LiveSpec)
205: 
206: 
207: def resolve_toml_path(config_path: Optional[Path] = None) -> Optional[Path]:
208:     """Locate the highest-priority existing nexus.toml path."""
209:     if config_path is not None:
210:         return Path(config_path)
211: 
212:     env_path = os.environ.get("NEXUS_CONFIG_PATH", "").strip()
213:     if env_path:
214:         p = Path(env_path).expanduser()
215:         if p.exists():
216:             return p
217: 
218:     cwd_toml = Path.cwd() / "nexus.toml"
219:     if cwd_toml.exists():
220:         return cwd_toml
221: 
222:     repo_toml = Path(__file__).resolve().parent.parent / "nexus.toml"
223:     if repo_toml.exists():
224:         return repo_toml
225: 
226:     user_toml = Path.home() / ".nexus_ai" / "nexus.toml"
227:     if user_toml.exists():
228:         return user_toml
229: 
230:     return None
231: 
232: 
233: def load_runtime_spec(config_path: Optional[Path] = None) -> NexusRuntimeSpec:
234:     """Load and strictly validate NexusRuntimeSpec from TOML (or defaults if absent)."""
235:     target = resolve_toml_path(config_path)
236:     if target is None:
237:         return NexusRuntimeSpec()
238:     if not target.exists():
239:         raise FileNotFoundError(f"nexus.toml not found: {target}")
240: 
241:     with open(target, "rb") as fh:
242:         raw = tomllib.load(fh)
243:     return NexusRuntimeSpec.model_validate(raw)
244: 
245: 
246: def _format_toml_value(val: Any) -> str:
247:     if isinstance(val, bool):
248:         return "true" if val else "false"
249:     if isinstance(val, (int, float)):
250:         return str(val)
251:     if isinstance(val, list):
252:         rendered = ", ".join(_format_toml_value(item) for item in val)
253:         return f"[{rendered}]"
254:     escaped = str(val).replace("\\", "\\\\").replace('"', '\\"')
255:     return f'"{escaped}"'
256: 
257: 
258: def render_runtime_toml(
259:     spec: NexusRuntimeSpec,
260:     *,
261:     hardware_comment: str = "",
262: ) -> str:
263:     """Serialize a validated NexusRuntimeSpec to clean, commented TOML."""
264:     lines: List[str] = ["# NEXUS AI Declarative Runtime Specification (5 Primitives)"]
265:     if hardware_comment:
266:         for comment_line in hardware_comment.strip().splitlines():
267:             lines.append(f"# {comment_line.lstrip('# ')}")
268:     lines.append("")
269: 
270:     def _emit_section(header: str, data: Dict[str, Any]) -> None:
271:         lines.append(f"[{header}]")
272:         for key, value in data.items():
273:             lines.append(f"{key} = {_format_toml_value(value)}")
274:         lines.append("")
275: 
276:     _emit_section("intelligence", spec.intelligence.model_dump())
277:     _emit_section("engine", spec.engine.model_dump())
278:     _emit_section("agents", spec.agents.model_dump())
279:     _emit_section("tools_and_memory.tools", spec.tools_and_memory.tools.model_dump())
280:     _emit_section("tools_and_memory.memory", spec.tools_and_memory.memory.model_dump())
281:     _emit_section("tools_and_memory.audio", spec.tools_and_memory.audio.model_dump())
282:     _emit_section("tools_and_memory.ui", spec.tools_and_memory.ui.model_dump())
283:     _emit_section("learning", spec.learning.model_dump())
284:     _emit_section("persona", spec.persona.model_dump())
285:     _emit_section("privacy", spec.privacy.model_dump())
286:     _emit_section("live", spec.live.model_dump())
287:     return "\n".join(lines).rstrip() + "\n"
288: 
289: 
290: def describe_primitives(spec: Optional[NexusRuntimeSpec] = None) -> Dict[str, Dict[str, Any]]:
291:     """Return a structured summary of the 5 OpenJarvis-aligned runtime primitives."""
292:     cfg = spec or load_runtime_spec()
293:     return {
294:         "Intelligence": {
295:             "routing_policy": cfg.intelligence.routing_policy,
296:             "fast_model": cfg.intelligence.fast_model,
297:             "deep_model": cfg.intelligence.deep_model,
298:             "vision_model": cfg.intelligence.vision_model,
299:             "fallback_order": cfg.intelligence.fallback_order,
300:         },
301:         "Engine": {
302:             "default": cfg.engine.default,
303:             "ollama_url": cfg.engine.ollama_url,
304:             "llamacpp_url": cfg.engine.llamacpp_url,
305:             "request_timeout_s": cfg.engine.request_timeout_s,
306:         },
307:         "Agents": {
308:             "default_agent": cfg.agents.default_agent,
309:             "max_recursion_depth": cfg.agents.max_recursion_depth,
310:             "max_dag_nodes": cfg.agents.max_dag_nodes,
311:             "ui_serialization_lock": cfg.agents.ui_serialization_lock,
312:             "approval_mode": cfg.agents.approval_mode,
313:         },
314:         "Tools & Memory": {
315:             "retrieval_top_k": cfg.tools_and_memory.tools.retrieval_top_k,
316:             "vector_store": cfg.tools_and_memory.memory.vector_store,
317:             "bm25_enabled": cfg.tools_and_memory.memory.bm25_enabled,
318:             "stt_backend": cfg.tools_and_memory.audio.stt_backend,
319:             "tts_backend": cfg.tools_and_memory.audio.tts_backend,
320:             "ui_mode": cfg.tools_and_memory.ui.mode,
321:         },
322:     }
````

## File: nexus_config/settings.py
````python
  1: # NEXUS AI v4.0 - Configuration Hub (Pydantic BaseSettings)
  2: import functools
  3: import logging
  4: import platform
  5: import sys
  6: from collections import namedtuple
  7: from pathlib import Path
  8: from typing import List, Literal, Optional
  9: from dotenv import load_dotenv
 10: from pydantic import Field, field_validator, model_validator
 11: from pydantic_settings import BaseSettings
 12: 
 13: APP_ROOT = Path.home() / ".nexus_ai"
 14: _REQUIRED_DIRS = [
 15:     APP_ROOT, APP_ROOT / "logs", APP_ROOT / "db", APP_ROOT / "db" / "model_cache",
 16:     APP_ROOT / "plugins", APP_ROOT / "workflows", APP_ROOT / "synthesized_tools",
 17:     APP_ROOT / "temp", APP_ROOT / "metrics", APP_ROOT / "crash_reports",
 18:     APP_ROOT / "assets" / "sounds", APP_ROOT / "assets" / "fonts"
 19: ]
 20: for d in _REQUIRED_DIRS:
 21:     d.mkdir(parents=True, exist_ok=True)
 22: 
 23: BootStatus = namedtuple("BootStatus", ["ok", "missing_keys", "warnings", "platform_notes", "degraded_subsystems"])
 24: def is_windows(): return platform.system() == "Windows"
 25: def is_macos(): return platform.system() == "Darwin"
 26: def is_linux(): return platform.system() == "Linux"
 27: 
 28: 
 29: class Settings(BaseSettings):
 30:     # ── LLM Primary (Ollama — Local, Free, Unlimited) ──────────────────────────
 31:     OLLAMA_BASE_URL: str = Field(
 32:         "http://localhost:11434",
 33:         description="Ollama server URL. Default: localhost."
 34:     )
 35:     OLLAMA_MODEL: str = Field(
 36:         "llama3.2:3b-instruct-q4_K_M",
 37:         description="Ollama model name. Recommended: llama3.2:3b-instruct-q4_K_M (2.1GB RAM)"
 38:     )
 39:     OLLAMA_INTENT_MODEL: str = Field(
 40:         "tinyllama:1.1b-chat-v1-q4_K_M",
 41:         description="Ultra-fast local model for intent classification only."
 42:     )
 43: 
 44:     # ── LLM Primary when online (Groq — Cloud, >27B Default) ─────────────────
 45:     GROQ_API_KEY: Optional[str] = Field(
 46:         None,
 47:         description="Groq API key for cloud LLM inference. Get at https://console.groq.com"
 48:     )
 49:     PLANNER_MODEL: str = Field("openai/gpt-oss-120b")
 50:     AUTOMATION_MODEL: str = Field("openai/gpt-oss-120b")
 51:     VOICE_MODEL: str = Field("openai/gpt-oss-20b")
 52: 
 53:     # Backward compat aliases (used by orchestrator / context builder)
 54:     PRIMARY_MODEL: str = Field("llama3.2:3b-instruct-q4_K_M")
 55:     FALLBACK_MODEL: str = Field("llama3.2:3b-instruct-q4_K_M")
 56:     INTENT_MODEL: str = Field("tinyllama:1.1b-chat-v1-q4_K_M")
 57:     OPENAI_API_KEY: Optional[str] = Field(None)
 58:     GEMINI_API_KEY: Optional[str] = Field(
 59:         None,
 60:         description="Google GenAI API key for the native Gemini Live full-duplex spine."
 61:     )
 62:     GOOGLE_API_KEY: Optional[str] = Field(None)
 63: 
 64:     AGENT_MAX_RETRIES: int = Field(10, ge=1, le=10)
 65:     AGENT_MAX_ITERATIONS: int = Field(50, ge=5, le=50)
 66:     LLM_TEMPERATURE: float = Field(0.1, ge=0.0, le=2.0)
 67:     LLM_MAX_TOKENS: int = Field(32768, ge=256, le=32768)
 68:     LLM_REQUEST_TIMEOUT: int = Field(300, ge=10, le=300)
 69:     CIRCUIT_BREAKER_FAILURES: int = Field(10, ge=1, le=10)
 70:     CIRCUIT_BREAKER_RESET_SECONDS: int = Field(60, ge=10, le=600)
 71:     GROQ_REQUESTS_PER_MINUTE: int = Field(1000, ge=1, le=1000)
 72:     OPENAI_REQUESTS_PER_MINUTE: int = Field(1000, ge=1, le=1000)
 73: 
 74:     PORCUPINE_ACCESS_KEY: Optional[str] = Field(None)
 75:     WAKE_WORDS: List[str] = Field(["nexus", "jarvis"])
 76:     WAKE_WORD_SENSITIVITY: float = Field(0.5, ge=0.0, le=1.0)
 77:     DEFAULT_TTS_VOICE: str = Field("NEXUS_PRIME")
 78:     TTS_SPEAKING_RATE: str = Field("+10%")
 79:     AUDIO_SAMPLE_RATE: int = Field(22050)
 80:     AUDIO_BUFFER_SIZE: int = Field(512)
 81:     WHISPER_MODEL_SIZE: str = Field("base")
 82:     WHISPER_RECORD_SECONDS: float = Field(5.0, ge=1.0, le=30.0)
 83:     ENABLE_WAKE_WORD: bool = Field(True)
 84:     ENABLE_KEYLESS_WAKE_WORD: bool = Field(False)
 85:     ENABLE_TTS: bool = Field(True)
 86:     SANDBOX_TIMEOUT_SECONDS: int = Field(30, ge=5, le=300)
 87:     SANDBOX_MAX_MEMORY_MB: int = Field(512, ge=64, le=4096)
 88:     ENABLE_DOCKER_SANDBOX: bool = Field(False)
 89:     PLUGIN_HOT_RELOAD: bool = Field(True)
 90:     PLUGIN_RELOAD_DEBOUNCE_SECONDS: float = Field(2.0, ge=0.5, le=30.0)
 91:     ENABLE_BUNDLED_PLUGINS: bool = Field(True)
 92:     PARALLEL_TOOL_WORKERS: int = Field(3, ge=1, le=16)
 93:     MEMORY_INJECTION_RESULTS: int = Field(5, ge=1, le=20)
 94:     MEMORY_MAX_TOKENS: int = Field(500, ge=100, le=2000)
 95:     SYNTHESIS_MAX_RETRIES: int = Field(3, ge=1, le=5)
 96:     CONVERSATION_CONTEXT_WINDOW: int = Field(20, ge=5, le=100)
 97:     WORKFLOW_HISTORY_LENGTH: int = Field(100, ge=10, le=500)
 98:     UI_THEME: Literal["jarvis", "jarvis_classic", "jarvis_prime", "midnight_blue", "void_black"] = Field("jarvis")
 99:     UI_PARTICLE_COUNT: int = Field(60, ge=0, le=200)
100:     UI_ANIMATION_FPS: int = Field(60, ge=30, le=120)
101:     UI_FONT_SCALE: float = Field(1.0, ge=0.5, le=2.0)
102:     WINDOW_WIDTH: int = Field(1400, ge=800, le=3840)
103:     WINDOW_HEIGHT: int = Field(900, ge=600, le=2160)
104:     
105:     # ── Ring Overlay Settings ─────────────────────────────────────────────────
106:     OVERLAY_ENABLED: bool = Field(True, description="Enable ring overlay (pywebview)")
107:     OVERLAY_WS_HOST: str = Field("127.0.0.1", description="WebSocket host for overlay")
108:     OVERLAY_WS_PORT: int = Field(8765, ge=1024, le=65535, description="WebSocket port for overlay")
109:     OVERLAY_WINDOW_WIDTH: int = Field(360, ge=160, le=480, description="Overlay window width")
110:     OVERLAY_WINDOW_HEIGHT: int = Field(520, ge=160, le=720, description="Overlay window height")
111:     OVERLAY_ALWAYS_ON_TOP: bool = Field(True, description="Keep overlay always on top")
112:     OVERLAY_FRAMELESS: bool = Field(True, description="Frameless overlay window")
113:     OVERLAY_TRANSPARENT: bool = Field(True, description="Transparent overlay background")
114:     
115:     AUDIT_LOG_MAX_BYTES: int = Field(10485760)
116:     AUDIT_LOG_BACKUP_COUNT: int = Field(5, ge=1, le=20)
117:     METRICS_ENABLED: bool = Field(True)
118:     CRASH_REPORT_ENABLED: bool = Field(True)
119: 
120:     # ── LAW 1.1 Bounds ───────────────────────────────────────────────────
121:     MAX_RECURSION_DEPTH: int = Field(3, ge=1, le=10)
122:     MAX_DAG_NODES: int = Field(20, ge=1, le=100)
123:     MAX_DEBUG_RETRIES: int = Field(3, ge=1, le=10)
124:     MAX_SEND_DAILY: int = Field(20, ge=0, le=500)
125:     NEW_SENDER_DAILY_CAP: int = Field(20, ge=0, le=100)
126: 
127:     # ── Runtime State (not persisted, computed at boot) ───────────────────────
128:     api_key_missing: bool = Field(False, exclude=True)
129:     platform_name: str = Field(default_factory=lambda: {"Windows": "Windows", "Darwin": "macOS", "Linux": "Linux"}.get(platform.system(), "Unknown"), exclude=True)
130:     app_version: str = Field("4.0.0", exclude=True)
131: 
132:     model_config = {
133:         "env_file": str(APP_ROOT / ".env"),
134:         "env_file_encoding": "utf-8",
135:         "extra": "ignore",
136:         "case_sensitive": False,
137:     }
138: 
139:     @classmethod
140:     def settings_customise_sources(
141:         cls,
142:         settings_cls,
143:         init_settings,
144:         env_settings,
145:         dotenv_settings,
146:         file_secret_settings,
147:     ):
148:         """Precedence: init kwargs > env vars > .env > nexus.toml > Field defaults."""
149: 
150:         def toml_settings_source() -> dict:
151:             try:
152:                 from nexus_config.runtime_spec import load_runtime_spec, resolve_toml_path
153: 
154:                 if resolve_toml_path() is None:
155:                     return {}
156:                 spec = load_runtime_spec()
157:                 return {
158:                     "OLLAMA_BASE_URL": spec.engine.ollama_url,
159:                     "LLM_TEMPERATURE": spec.intelligence.temperature,
160:                     "LLM_REQUEST_TIMEOUT": min(max(spec.engine.request_timeout_s, 10), 300),
161:                     "MAX_RECURSION_DEPTH": spec.agents.max_recursion_depth,
162:                     "MAX_DAG_NODES": spec.agents.max_dag_nodes,
163:                     "MAX_DEBUG_RETRIES": spec.agents.max_debug_retries,
164:                     "PARALLEL_TOOL_WORKERS": spec.tools_and_memory.tools.parallel_tool_workers,
165:                     "MEMORY_INJECTION_RESULTS": spec.tools_and_memory.memory.injection_results,
166:                     "MEMORY_MAX_TOKENS": spec.tools_and_memory.memory.max_tokens,
167:                     "CONVERSATION_CONTEXT_WINDOW": spec.tools_and_memory.memory.working_memory_turns,
168:                     "ENABLE_WAKE_WORD": spec.tools_and_memory.audio.wake_word_enabled,
169:                     "ENABLE_KEYLESS_WAKE_WORD": spec.tools_and_memory.audio.keyless_wake_word_enabled,
170:                     "WAKE_WORDS": spec.tools_and_memory.audio.wake_words,
171:                     "DEFAULT_TTS_VOICE": spec.tools_and_memory.audio.tts_voice,
172:                     "UI_THEME": spec.tools_and_memory.ui.theme,
173:                     "OVERLAY_WS_HOST": spec.tools_and_memory.ui.ws_host,
174:                     "OVERLAY_WS_PORT": spec.tools_and_memory.ui.ws_port,
175:                     "AUDIT_LOG_MAX_BYTES": spec.privacy.audit_log_max_bytes,
176:                 }
177:             except Exception:
178:                 return {}
179: 
180:         return (
181:             init_settings,
182:             env_settings,
183:             dotenv_settings,
184:             toml_settings_source,
185:             file_secret_settings,
186:         )
187: 
188:     @property
189:     def runtime_spec(self):
190:         """Return validated NexusRuntimeSpec loaded from nexus.toml."""
191:         from nexus_config.runtime_spec import load_runtime_spec
192: 
193:         return load_runtime_spec()
194: 
195:     @field_validator("WAKE_WORDS")
196:     @classmethod
197:     def validate_wake_words(cls, v: List[str]) -> List[str]:
198:         """Ensure wake words are lowercase and non-empty."""
199:         validated = [w.lower().strip() for w in v if w.strip()]
200:         if not validated:
201:             raise ValueError("WAKE_WORDS must contain at least one non-empty keyword.")
202:         return validated
203: 
204:     @field_validator("OLLAMA_MODEL")
205:     @classmethod
206:     def validate_ollama_model(cls, v: str) -> str:
207:         """Warn if model name doesn't include quantization suffix."""
208:         if ":" not in v:
209:             logging.getLogger("nexus.settings").warning(
210:                 f"OLLAMA_MODEL '{v}' has no quantization tag (e.g., :3b-instruct-q4_K_M). "
211:                 f"This may pull a large model. Consider specifying a Q4 quantized variant."
212:             )
213:         return v
214: 
215:     @model_validator(mode="after")
216:     def warn_on_missing_groq_key(self) -> "Settings":
217:         """Emit a warning if GROQ_API_KEY is not set (optional cloud fallback)."""
218:         if not self.GROQ_API_KEY:
219:             logging.getLogger("nexus.settings").info(
220:                 "GROQ_API_KEY not set. Using Ollama (local) only. "
221:                 "Add GROQ_API_KEY to ~/.nexus_ai/.env for cloud fallback."
222:             )
223:         return self
224: 
225: 
226: def get_settings() -> Settings:
227:     """
228:     Get settings instance.
229: 
230:     Explicit environment variables always take precedence over .env defaults.
231:     Use nexus_brain.config_watcher.get_config_watcher().reload_settings() to force reload .env.
232:     """
233:     load_dotenv(APP_ROOT / ".env", override=False)
234:     return Settings()
235: 
236: 
237: # Keep the old cached version for backward compatibility
238: @functools.lru_cache(maxsize=1)
239: def get_cached_settings() -> Settings:
240:     """Get cached settings (does not support hot-reload)."""
241:     load_dotenv(APP_ROOT / ".env", override=False)
242:     return Settings()
243: 
244: 
245: # Alias for backward compatibility
246: get_settings_cached = get_cached_settings
247: 
248: 
249: def get_runtime_spec(config_path=None):
250:     """Return validated NexusRuntimeSpec (nexus.toml + 5-primitive defaults)."""
251:     from nexus_config.runtime_spec import load_runtime_spec
252: 
253:     return load_runtime_spec(config_path)
254: 
255: 
256: def validate_on_boot(fast: bool = False):
257:     import importlib.util
258:     settings = get_settings()
259:     missing_keys = []
260:     warnings = []
261:     platform_notes = []
262:     degraded = []
263: 
264:     # Check 1: Groq API key
265:     if not settings.GROQ_API_KEY:
266:         warnings.append(
267:             "No GROQ_API_KEY configured. NEXUS AI will use Ollama (local) only. "
268:             "Add GROQ_API_KEY to ~/.nexus_ai/.env for cloud inference."
269:         )
270: 
271:     # Check 2: Porcupine key (required for wake word)
272:     if not settings.PORCUPINE_ACCESS_KEY:
273:         degraded.append("wake_word")
274:         warnings.append("No Porcupine key. Wake word disabled. Use Ctrl+Shift+N for voice input.")
275: 
276:     # Check 3: Python version
277:     if sys.version_info < (3, 10):
278:         warnings.append(
279:             f"Python {sys.version_info.major}.{sys.version_info.minor} detected. "
280:             f"NEXUS AI requires Python 3.10+. Some features may not work."
281:         )
282: 
283:     # Check 4: SQLite memory
284:     try:
285:         import sqlite3
286:         conn = sqlite3.connect(":memory:")
287:         conn.execute("CREATE VIRTUAL TABLE test_fts USING fts5(body)")
288:         conn.close()
289:     except Exception as e:
290:         degraded.append("vector_memory")
291:         warnings.append(f"SQLite FTS5 unavailable ({e}).")
292: 
293:     # Check 5: local audio
294:     if fast:
295:         if importlib.util.find_spec("sounddevice") is None:
296:             degraded.append("audio")
297:             warnings.append("sounddevice unavailable. Kokoro/SAPI audio fallback may be limited.")
298:     else:
299:         try:
300:             import sounddevice
301:             sounddevice.query_devices()
302:         except Exception as e:
303:             degraded.append("audio")
304:             warnings.append(f"Audio initialization failed: {e}. TTS disabled, using text fallback.")
305: 
306:     # Check 6: Disk space
307:     try:
308:         import shutil
309:         free_gb = shutil.disk_usage(APP_ROOT).free / (1024 ** 3)
310:         if free_gb < 0.5:
311:             warnings.append(f"Low disk space: {free_gb:.1f}GB free in {APP_ROOT}. Min 500MB recommended.")
312:         elif free_gb < 2.0:
313:             warnings.append(f"Disk space getting low: {free_gb:.1f}GB free. Consider cleanup.")
314:     except Exception:
315:         pass
316: 
317:     # Check 7: Available RAM
318:     try:
319:         import psutil
320:         available_mb = psutil.virtual_memory().available / (1024 * 1024)
321:         if available_mb < 1500:
322:             degraded.append("whisper")
323:             warnings.append(
324:                 f"Low available RAM: {available_mb:.0f}MB free. "
325:                 f"Whisper model will not pre-load. Voice transcription may be slow."
326:             )
327:     except ImportError:
328:         pass
329: 
330:     # Check 8: Ollama connectivity (skip blocking probe on fast boot when Groq is configured)
331:     if not (fast and settings.GROQ_API_KEY):
332:         try:
333:             import urllib.request
334:             req = urllib.request.Request(
335:                 f"{settings.OLLAMA_BASE_URL}/api/tags",
336:                 headers={"User-Agent": "NexusAI/4.0"},
337:             )
338:             with urllib.request.urlopen(req, timeout=1.5 if fast else 3) as response:
339:                 if response.status != 200:
340:                     degraded.append("ollama")
341:                     warnings.append("Ollama not responding. Local model fallback unavailable.")
342:         except Exception:
343:             degraded.append("ollama")
344:             warnings.append(
345:                 f"Ollama not reachable at {settings.OLLAMA_BASE_URL}. "
346:                 f"Install Ollama: https://ollama.ai — then: ollama pull {settings.OLLAMA_MODEL}"
347:             )
348: 
349:     # Check 9: Platform-specific notes
350:     if is_windows():
351:         platform_notes.append("Windows: Using pyautogui for desktop automation. Run as administrator for full control.")
352:         platform_notes.append("Windows: Audio uses WASAPI backend via pygame.")
353:     elif is_macos():
354:         platform_notes.append("macOS: Screen recording permission required for desktop automation (System Settings → Privacy).")
355:         platform_notes.append("macOS: Microphone permission required for voice input.")
356:     elif is_linux():
357:         platform_notes.append("Linux: Ensure DISPLAY environment variable is set for pyautogui.")
358:         platform_notes.append("Linux: ALSA errors suppressed at startup (normal behavior).")
359: 
360:     ok = len(missing_keys) == 0 or (settings.OLLAMA_BASE_URL and "ollama" not in degraded)
361: 
362:     return BootStatus(
363:         ok=ok,
364:         missing_keys=missing_keys,
365:         warnings=warnings,
366:         platform_notes=platform_notes,
367:         degraded_subsystems=degraded,
368:     )
````

## File: nexus_overlay/websocket_server.py
````python
  1: """
  2: NEXUS AI v4.0 - Ring Overlay WebSocket Server
  3: Hardware: Intel i3 7th Gen - 12GB RAM - Ollama + Groq API
  4: 
  5: WebSocket server running in the NEXUS core process. The overlay (separate
  6: pywebview process) connects as a client.
  7: 
  8: Message schema (core -> overlay) - intentionally minimal:
  9:   {"type": "state", "value": "idle"|"listening"|"thinking"|"speaking"|"error"}
 10:   {"type": "audio", "source": "mic"|"tts", "level": 0.0-1.0, "bins": [0.0-1.0, ...]}
 11: 
 12: The overlay is a passive visual surface: it only receives state + audio and
 13: never sends control frames back, so the schema stays tiny and the core ReAct
 14: loop is never touched by inbound traffic.
 15: 
 16: Threading model:
 17:   * The server (bind + dispatch) runs on a dedicated daemon thread with its own
 18:     asyncio event loop.
 19:   * Sends from the core / ReAct thread are enqueued with
 20:     loop.call_soon_threadsafe(...) and drained by a dispatch task on the
 21:     server loop. This is the only safe way to touch an asyncio.Queue from a
 22:     thread that is not its owner; a bare put_nowait from the ReAct thread can
 23:     set a Future's result on the wrong thread ("Future attached to a different
 24:     loop").
 25:   * If no overlay is connected yet the frame is buffered/dropped - the core
 26:     never blocks or crashes. On (re)connect the server re-pushes current state.
 27: """
 28: 
 29: import asyncio
 30: import json
 31: import logging
 32: import threading
 33: import time
 34: from dataclasses import dataclass
 35: from typing import Any, Awaitable, Callable, Dict, Optional, Set
 36: from functools import lru_cache
 37: 
 38: from websockets.asyncio.server import serve as ws_serve
 39: from websockets.exceptions import ConnectionClosed
 40: 
 41: from nexus_overlay.config import get_overlay_config
 42: 
 43: logger = logging.getLogger("nexus.overlay.ws")
 44: 
 45: # Single source of truth for the core->overlay "state" value. No other states
 46: # are ever sent, keeping the wire schema minimal.
 47: VALID_STATES = ("idle", "listening", "thinking", "speaking", "error")
 48: 
 49: 
 50: @dataclass
 51: class OverlayMessage:
 52:     """A frame sent to the overlay. Schema: state|audio|message."""
 53: 
 54:     type: str  # "state" | "audio" | "message"
 55:     value: Optional[str] = None  # state: idle|listening|thinking|speaking|error
 56:     source: Optional[str] = None  # audio: mic|tts
 57:     level: Optional[float] = None  # audio: 0.0-1.0
 58:     bins: Optional[list] = None  # audio: list of 0.0-1.0 floats
 59:     role: Optional[str] = None  # message: user|assistant
 60:     text: Optional[str] = None  # message: clean final text
 61: 
 62:     def to_json(self) -> str:
 63:         if self.type == "state":
 64:             return json.dumps({"type": "state", "value": self.value})
 65:         if self.type == "audio":
 66:             return json.dumps(
 67:                 {
 68:                     "type": "audio",
 69:                     "source": self.source,
 70:                     "level": self.level,
 71:                     "bins": self.bins,
 72:                 }
 73:             )
 74:         if self.type == "message":
 75:             payload = {
 76:                 "type": "message",
 77:                 "role": self.role,
 78:                 "text": self.text,
 79:             }
 80:             if self.source:
 81:                 payload["source"] = self.source
 82:             return json.dumps(payload)
 83:         return json.dumps({"type": self.type})
 84: 
 85: 
 86: class OverlayWebSocketServer:
 87:     """WebSocket server for overlay communication (runs inside the NEXUS core)."""
 88: 
 89:     # Max pending frames buffered ahead of a slow/disconnected overlay. Bounded so
 90:     # a stuck overlay can't grow RAM unbounded on an i3.
 91:     _QUEUE_MAXSIZE = 256
 92: 
 93:     def __init__(self):
 94:         self._config = get_overlay_config()
 95:         self._server = None
 96:         self._clients: Set = set()
 97:         self._clients_lock = threading.Lock()
 98:         self._running = False
 99:         self._stopped = False
100:         self._loop: Optional[asyncio.AbstractEventLoop] = None
101:         self._thread: Optional[threading.Thread] = None
102:         self._startup_event = threading.Event()
103:         self._startup_error: Optional[BaseException] = None
104:         # Created inside the server's own event loop (see _run_server) so the
105:         # asyncio.Queue is always owned by the loop that drains it.
106:         self._send_queue: Optional[asyncio.Queue] = None
107:         # State debouncing (anti-flapping - never flicker < ~150ms in a state)
108:         self._last_state: Optional[str] = None
109:         self._last_state_time: float = 0.0
110:         # Audio frame rate limiting
111:         self._last_audio_send: float = 0.0
112:         self._audio_send_interval: float = 1.0 / 30.0  # Max 30 fps for audio frames
113:         # Last known state - re-pushed to a (re)connecting overlay so it never
114:         # lands on a stale frame.
115:         self._current_state: str = "idle"
116:         # Diagnostics callbacks (optional, for logging/debugging only)
117:         self._state_change_callback: Optional[Callable[[str], None]] = None
118:         self._audio_frame_callback: Optional[Callable[[str, float, list], None]] = None
119:         self._input_callback: Optional[Callable[[str], Awaitable[str]]] = None
120:         self._mic_callback: Optional[Callable[[str], Awaitable[None]]] = None
121:         self._voice_input_callback: Optional[Callable[[str, str], Awaitable[str]]] = None
122:         self._control_callback: Optional[Callable[[str], Awaitable[None]]] = None
123:         # Live status provider used to re-sync a (re)connecting HUD immediately.
124:         self._live_status_provider: Optional[Callable[[], Optional[Dict[str, Any]]]] = None
125: 
126:     def set_live_status_provider(
127:         self, provider: Callable[[], Optional[Dict[str, Any]]]
128:     ) -> None:
129:         """Register a callback returning the current live_status payload."""
130:         self._live_status_provider = provider
131: 
132:     def set_state_callback(self, callback: Callable[[str], None]) -> None:
133:         self._state_change_callback = callback
134: 
135:     def set_audio_callback(self, callback: Callable[[str, float, list], None]) -> None:
136:         """Set callback for audio frames (for logging/debugging only)."""
137:         self._audio_frame_callback = callback
138: 
139:     # - Enqueue (called from the core / ReAct thread) ----------------------------
140: 
141:     def _enqueue(self, message: str) -> bool:
142:         """
143:         Enqueue a frame for broadcast to all connected overlays.
144: 
145:         Non-blocking and safe to call from any thread (including the ReAct loop
146:         thread). Uses call_soon_threadsafe to touch the asyncio.Queue only from
147:         its owning loop. Returns False if there is nowhere to enqueue yet
148:         (server not up / loop not running) - the message is dropped, never
149:         blocking the caller.
150:         """
151:         loop = self._loop
152:         if loop is None or not loop.is_running() or self._send_queue is None:
153:             return False
154:         queue_ref = self._send_queue
155: 
156:         def _put() -> None:
157:             try:
158:                 queue_ref.put_nowait(message)
159:             except asyncio.QueueFull:
160:                 pass  # backpressure: drop the tail frame (audio is rate-limited)
161: 
162:         try:
163:             loop.call_soon_threadsafe(_put)
164:             return True
165:         except RuntimeError:
166:             return False  # loop closed while scheduling
167: 
168:     def _normalize_state(self, state: str) -> str:
169:         """Validate/normalize a state value; returns '' if invalid."""
170:         if state not in VALID_STATES:
171:             logger.warning(
172:                 "Ignoring invalid state '%s' (expected %s)", state, VALID_STATES
173:             )
174:             return ""
175:         return state
176: 
177:     def send_state(self, state: str) -> None:
178:         """
179:         Push a state change to the overlay (non-blocking, debounced).
180: 
181:         Debouncing: the same state is not sent twice, and a transition lasting
182:         less than state_debounce_ms (default 150ms) is suppressed so the ring
183:         never flickers between modes.
184:         """
185:         state = self._normalize_state(state)
186:         if not state:
187:             return
188: 
189:         now = time.time()
190:         # Never send the same state twice in a row.
191:         if state == self._last_state:
192:             return
193:         # Suppress rapid flapping below the debounce window (never drop terminal idle/error).
194:         if (
195:             state not in ("idle", "error")
196:             and now - self._last_state_time < self._config.state_debounce_ms / 1000.0
197:         ):
198:             return
199: 
200:         self._last_state = state
201:         self._last_state_time = now
202:         self._current_state = state
203:         self._enqueue(OverlayMessage(type="state", value=state).to_json())
204: 
205:         if self._state_change_callback:
206:             try:
207:                 self._state_change_callback(state)
208:             except Exception:
209:                 pass
210: 
211:     def send_message(self, role: str, text: str, source: Optional[str] = None) -> None:
212:         """Push a clean final message event to the overlay (enforcing bridge-level leak sanitization)."""
213:         role = (role or "").strip().lower()
214:         if role not in ("user", "assistant", "system"):
215:             logger.warning("Ignoring message with invalid role '%s'", role)
216:             return
217:         text = (text or "").strip()
218:         if role == "assistant" and text:
219:             try:
220:                 from nexus_overlay.core_integration import sanitize_for_chat
221: 
222:                 text = sanitize_for_chat(text)
223:             except Exception:
224:                 pass
225:         if not text:
226:             return
227:         self._enqueue(
228:             OverlayMessage(
229:                 type="message",
230:                 role=role,
231:                 text=text,
232:                 source=source,
233:             ).to_json()
234:         )
235: 
236:     def send_subtitle_delta(self, text: str, *, reset: bool = False) -> None:
237:         """Stream incremental spoken subtitle delta to the overlay (never raw tool leaks)."""
238:         chunk = str(text or "")
239:         if not chunk and not reset:
240:             return
241:         try:
242:             from nexus_brain.orchestrator import contains_tool_leak
243:             from nexus_tools.security_guard import redact_secrets
244: 
245:             if contains_tool_leak(chunk):
246:                 return
247:             chunk = redact_secrets(chunk)
248:         except Exception:
249:             pass
250:         self._enqueue(
251:             json.dumps(
252:                 {
253:                     "type": "subtitle_delta",
254:                     "text": chunk,
255:                     "reset": bool(reset),
256:                     "timestamp": time.time(),
257:                 }
258:             )
259:         )
260: 
261:     def send_approval_request(self, action: Dict[str, Any]) -> None:
262:         """Emit an interactive approval card request over the WebSocket bridge."""
263:         if not action:
264:             return
265:         self._enqueue(
266:             json.dumps(
267:                 {
268:                     "type": "approval_request",
269:                     "action": action,
270:                     "timestamp": time.time(),
271:                 }
272:             )
273:         )
274: 
275:     def send_context_constellation(self, sources: list, query: str = "") -> None:
276:         """Emit live memory/tool/KG constellation sources currently being consulted."""
277:         self._enqueue(
278:             json.dumps(
279:                 {
280:                     "type": "context_constellation",
281:                     "sources": list(sources or [])[:12],
282:                     "query": query,
283:                     "timestamp": time.time(),
284:                 }
285:             )
286:         )
287: 
288:     def send_ui_pointer(
289:         self,
290:         x: int,
291:         y: int,
292:         label: str = "",
293:         width: int = 0,
294:         height: int = 0,
295:         duration_ms: int = 4000,
296:     ) -> None:
297:         """Emit an on-screen visual pointer/highlight ring target."""
298:         self._enqueue(
299:             json.dumps(
300:                 {
301:                     "type": "ui_pointer",
302:                     "x": int(x),
303:                     "y": int(y),
304:                     "label": str(label or ""),
305:                     "width": int(width),
306:                     "height": int(height),
307:                     "duration_ms": int(duration_ms),
308:                     "timestamp": time.time(),
309:                 }
310:             )
311:         )
312: 
313:     def send_stealth_command(self, enabled: bool) -> bool:
314:         """Broadcast a cross-process stealth command (`set_stealth`) to the pywebview frontend."""
315:         return self._enqueue(
316:             json.dumps({"type": "set_stealth", "enabled": bool(enabled), "timestamp": time.time()})
317:         )
318: 
319:     def send_live_status(self, status: Dict[str, Any]) -> None:
320:         """Push native Live/LOCAL mode status to the HUD (non-blocking)."""
321:         payload = dict(status or {})
322:         payload.setdefault("type", "live_status")
323:         self._enqueue(json.dumps(payload))
324: 
325:     def send_vision_status(self, enabled: bool) -> None:
326:         """Push EYE screen-vision state so the HUD can glow the indicator."""
327:         self._enqueue(
328:             json.dumps(
329:                 {
330:                     "type": "vision_status",
331:                     "enabled": bool(enabled),
332:                     "timestamp": time.time(),
333:                 }
334:             )
335:         )
336: 
337:     def send_tool_event(
338:         self, tool: str, status: str, duration_ms: Optional[float] = None
339:     ) -> None:
340:         """Push a compact tool execution status event to the overlay (non-blocking)."""
341:         if not tool:
342:             return
343:         payload = {"type": "tool_event", "tool": tool, "status": status}
344:         if duration_ms is not None:
345:             payload["duration_ms"] = round(float(duration_ms), 1)
346:         self._enqueue(json.dumps(payload))
347: 
348:     def send_json(self, payload: Dict[str, Any]) -> None:
349:         """Send an arbitrary Mission Control or diagnostics frame."""
350:         self._enqueue(json.dumps(payload, ensure_ascii=False))
351: 
352:     def send_layers_snapshot(self, layers: list) -> None:
353:         self.send_json({"type": "layers_snapshot", "layers": layers})
354: 
355:     def send_routines_snapshot(self, routines: list) -> None:
356:         self.send_json({"type": "routines_snapshot", "routines": routines})
357: 
358:     def send_clocks_snapshot(self, summary: Dict[str, Any], recent: list) -> None:
359:         self.send_json({"type": "clocks_snapshot", "summary": summary, "recent": recent})
360: 
361:     def send_hydra_status(self, status: Dict[str, Any]) -> None:
362:         self.send_json({"type": "hydra_status", **status})
363: 
364:     def send_status_alert(self, message: str, level: str = "warning") -> None:
365:         """Push a status alert to the HUD (non-blocking)."""
366:         self._enqueue(
367:             json.dumps(
368:                 {
369:                     "type": "status_alert",
370:                     "message": str(message),
371:                     "level": str(level),  # "info", "warning", "error", "success"
372:                     "timestamp": time.time(),
373:                 }
374:             )
375:         )
376: 
377:     def send_audio(self, source: str, level: float, bins: list) -> None:
378:         """
379:         Push an audio frame to the overlay (non-blocking, rate-limited to 30 FPS).
380: 
381:         Args:
382:             source: "mic" or "tts"
383:             level:  Overall RMS level 0.0-1.0
384:             bins:   FFT magnitude bins (already 0.0-1.0), truncated to config.fft_bins
385:         """
386:         if source not in ("mic", "tts"):
387:             logger.warning("Ignoring audio from unknown source '%s'", source)
388:             return
389: 
390:         now = time.time()
391:         if now - self._last_audio_send < self._audio_send_interval:
392:             return  # rate limit; the ring would skip frames anyway
393:         self._last_audio_send = now
394: 
395:         level = max(0.0, min(1.0, float(level)))
396:         bins = [max(0.0, min(1.0, float(b))) for b in bins[: self._config.fft_bins]]
397: 
398:         self._enqueue(
399:             OverlayMessage(
400:                 type="audio",
401:                 source=source,
402:                 level=level,
403:                 bins=bins,
404:             ).to_json()
405:         )
406: 
407:         if self._audio_frame_callback:
408:             try:
409:                 self._audio_frame_callback(source, level, bins)
410:             except Exception:
411:                 pass
412: 
413:     @property
414:     def connected_clients(self) -> int:
415:         with self._clients_lock:
416:             return len(self._clients)
417: 
418:     @property
419:     def is_running(self) -> bool:
420:         return self._running and not self._stopped
421: 
422:     # - Lifecycle ---------------------------------------------------------------
423: 
424:     def start(self) -> bool:
425:         """Start the WebSocket server on a background thread. Returns True on success."""
426:         if self._running:
427:             return True
428:         self._stopped = False
429:         self._running = True
430:         self._startup_error = None
431:         self._startup_event.clear()
432:         self._thread = threading.Thread(
433:             target=self._run_server, daemon=True, name="nexus-overlay-ws"
434:         )
435:         self._thread.start()
436:         started = self._startup_event.wait(timeout=3.0)
437:         success = (
438:             started
439:             and self._startup_error is None
440:             and self._server is not None
441:             and self._thread.is_alive()
442:         )
443:         if success:
444:             logger.info(
445:                 "Overlay WebSocket server on ws://%s:%d%s",
446:                 self._config.ws_host,
447:                 self._config.ws_port,
448:                 self._config.ws_path,
449:             )
450:         else:
451:             self._running = False
452:             self._stopped = True
453:             if self._startup_error is not None:
454:                 logger.error("Overlay WebSocket server failed to bind: %s", self._startup_error)
455:             elif not started:
456:                 logger.error("Overlay WebSocket server startup timed out before binding")
457:             else:
458:                 logger.error("Overlay WebSocket server thread died during startup")
459:         return success
460: 
461:     def stop(self) -> None:
462:         """Stop the WebSocket server and release the socket."""
463:         if not self._running:
464:             return
465:         self._stopped = True
466:         self._running = False
467:         loop = self._loop
468:         if loop is not None and loop.is_running():
469:             try:
470:                 future = asyncio.run_coroutine_threadsafe(self._do_stop(), loop)
471:                 future.result(timeout=3.0)
472:             except Exception:
473:                 pass
474:         if self._thread is not None:
475:             self._thread.join(timeout=2.0)
476:         with self._clients_lock:
477:             self._clients.clear()
478:         logger.info("Overlay WebSocket server stopped")
479: 
480:     async def _do_stop(self) -> None:
481:         """Runs on the server loop: close the socket then stop the loop."""
482:         try:
483:             if self._server is not None:
484:                 self._server.close()
485:                 await self._server.wait_closed()
486:         except Exception:
487:             pass
488:         # Stop the loop that is running _serve(); serve_forever() will exit.
489:         if self._loop is not None:
490:             self._loop.stop()
491: 
492:     def _run_server(self) -> None:
493:         """Background thread: own event loop + bind + serve + dispatch."""
494:         loop = asyncio.new_event_loop()
495:         asyncio.set_event_loop(loop)
496:         # The queue must be created on the loop that owns/destroys it.
497:         self._send_queue = asyncio.Queue(maxsize=self._QUEUE_MAXSIZE)
498:         self._loop = loop
499:         try:
500:             loop.run_until_complete(self._serve())
501:         except asyncio.CancelledError:
502:             pass
503:         except Exception as e:  # pragma: no cover - defensive
504:             self._startup_error = e
505:             self._startup_event.set()
506:             self._running = False
507:             if not self._stopped:
508:                 logger.error("Overlay WS server error: %s", e)
509:         finally:
510:             if not self._startup_event.is_set():
511:                 self._startup_error = RuntimeError("server stopped before binding")
512:                 self._startup_event.set()
513:             self._running = False
514:             self._server = None
515:             self._loop = None
516:             self._send_queue = None
517:             try:
518:                 loop.close()
519:             except Exception:
520:                 pass
521: 
522:     async def _serve(self) -> None:
523:         """Bind the socket and run the connection handler + message dispatcher."""
524:         self._server = await ws_serve(
525:             self._handle_connection,
526:             self._config.ws_host,
527:             self._config.ws_port,
528:             # The overlay is a thin passive client; we don't need the server's
529:             # keepalive ping/pong chatter consuming CPU on an i3.
530:             ping_interval=None,
531:             ping_timeout=None,
532:         )
533:         self._startup_event.set()
534:         if self._stopped:
535:             self._server.close()
536:             await self._server.wait_closed()
537:             return
538:         dispatch = asyncio.create_task(self._drain_queue())
539:         try:
540:             await self._server.serve_forever()
541:         except asyncio.CancelledError:
542:             pass
543:         finally:
544:             dispatch.cancel()
545:             try:
546:                 await dispatch
547:             except (asyncio.CancelledError, Exception):
548:                 pass
549: 
550:     async def _handle_connection(self, websocket) -> None:
551:         """Accept an overlay client: re-sync state, then handle incoming messages."""
552:         # Check path (overlay connects to /nexus/overlay)
553:         path = getattr(websocket.request, "path", "/")
554:         if path != self._config.ws_path and path != "/":
555:             logger.debug("Overlay connection rejected: wrong path %s", path)
556:             await websocket.close()
557:             return
558: 
559:         with self._clients_lock:
560:             self._clients.add(websocket)
561:         logger.info("Overlay connected (%d client(s))", len(self._clients))
562: 
563:         # Re-push the current state so a late/reconnecting overlay never
564:         # shows a stale frame (e.g. still "thinking" after the agent finished).
565:         self._enqueue(OverlayMessage(type="state", value=self._current_state).to_json())
566: 
567:         # Re-push real Live connection state so the HUD LIVE/LOCAL button is
568:         # correct on the very first frame after connect/reconnect.
569:         provider = self._live_status_provider
570:         if provider is not None:
571:             try:
572:                 status = provider()
573:                 if status:
574:                     payload = dict(status)
575:                     payload.setdefault("type", "live_status")
576:                     self._enqueue(json.dumps(payload))
577:             except Exception as exc:
578:                 logger.debug("Live status re-sync skipped: %s", exc)
579: 
580:         try:
581:             async for message in websocket:
582:                 await self._handle_incoming_message(websocket, message)
583:         except ConnectionClosed:
584:             pass
585:         except Exception as e:
586:             logger.debug("Overlay connection error: %s", e)
587:         finally:
588:             with self._clients_lock:
589:                 self._clients.discard(websocket)
590:             logger.info("Overlay disconnected (%d client(s) left)", len(self._clients))
591: 
592:     async def _schedule_callback(
593:         self,
594:         websocket,
595:         callback: Callable[..., Awaitable[Any]],
596:         label: str,
597:         *args,
598:         send_result: bool = True,
599:     ) -> None:
600:         """Run a callback without blocking the receive loop; keep replies client-local."""
601:         async def _run_callback() -> None:
602:             try:
603:                 result = await callback(*args)
604:             except Exception as exc:
605:                 logger.error("%s callback error: %s", label, exc, exc_info=True)
606:                 if websocket is not None:
607:                     await self._send_to_client(
608:                         websocket,
609:                         {"type": "message", "role": "system", "text": f"{label} failed: {exc}"},
610:                     )
611:                 return
612:             if send_result and result is not None:
613:                 await self._send_to_client(websocket, result)
614: 
615:         task = asyncio.create_task(_run_callback())
616:         if websocket is None:
617:             await task
618:         else:
619:             await asyncio.sleep(0)
620: 
621:     async def _handle_incoming_message(self, websocket, message: str) -> None:
622:         """Handle incoming message from overlay (text input, voice input, etc.)."""
623:         try:
624:             data = json.loads(message)
625:         except json.JSONDecodeError:
626:             logger.warning("Overlay sent invalid JSON: %s", message[:100])
627:             return
628: 
629:         msg_type = data.get("type")
630: 
631:         if msg_type == "input" or msg_type == "user_input":
632:             text = str(data.get("text", "") or "").strip()
633:             if not text:
634:                 logger.warning("Overlay sent empty '%s' payload", msg_type)
635:                 await self._send_to_client(
636:                     websocket, {"type": "message", "role": "system", "text": "Please enter a non-empty message."}
637:                 )
638:                 return
639:             logger.debug("Handoff[ws->core] text input: %s", text[:80])
640:             if not self._input_callback:
641:                 logger.error("Overlay text input received before input_callback was wired")
642:                 await self._send_to_client(
643:                     websocket, {"type": "message", "role": "system", "text": "Agent input handler is not ready yet."}
644:                 )
645:                 return
646: 
647:             async def _dispatch_input() -> None:
648:                 try:
649:                     response = await self._input_callback(text)
650:                     if response and websocket is not None:
651:                         await self._send_to_client(
652:                             websocket, {"type": "response", "text": response}
653:                         )
654:                 except Exception as e:
655:                     logger.error("Input callback error: %s", e, exc_info=True)
656:                     if websocket is not None:
657:                         await self._send_to_client(
658:                             websocket, {"type": "message", "role": "system", "text": f"Request failed: {e}"}
659:                         )
660: 
661:             if websocket is not None:
662:                 asyncio.create_task(_dispatch_input())
663:             else:
664:                 await _dispatch_input()
665: 
666:         elif msg_type in ("mic_toggle", "mic_start", "mic_stop"):
667:             if self._mic_callback:
668:                 await self._schedule_callback(
669:                     websocket, self._mic_callback, "Mic", msg_type, send_result=False
670:                 )
671:             else:
672:                 await self._send_to_client(
673:                     websocket,
674:                     {"type": "message", "role": "system", "text": "Voice input is not initialized."},
675:                 )
676: 
677:         elif msg_type == "get_live_status":
678:             if self._control_callback:
679:                 await self._schedule_callback(
680:                     websocket, self._control_callback, "Live status", "get_live_status"
681:                 )
682: 
683:         elif msg_type == "stop_speaking":
684:             if self._control_callback:
685:                 await self._schedule_callback(
686:                     websocket, self._control_callback, "Control", "stop_speaking",
687:                     send_result=False,
688:                 )
689: 
690:         elif msg_type == "speak_text":
691:             text = (data.get("text") or "").strip()
692:             if text and self._control_callback:
693:                 await self._schedule_callback(
694:                     websocket, self._control_callback, "Speak text", f"speak_text:{text}",
695:                     send_result=False,
696:                 )
697: 
698:         elif msg_type == "get_models":
699:             if self._control_callback:
700:                 await self._schedule_callback(
701:                     websocket, self._control_callback, "Get models", "get_models"
702:                 )
703: 
704:         elif msg_type == "set_model":
705:             model = (data.get("model") or "").strip()
706:             if model and self._control_callback:
707:                 await self._schedule_callback(
708:                     websocket, self._control_callback, "Set model", f"set_model:{model}"
709:                 )
710: 
711:         elif msg_type == "voice_input":
712:             audio_b64 = data.get("audio", "")
713:             audio_fmt = data.get("format", "webm")
714:             if audio_b64 and self._voice_input_callback:
715:                 await self._schedule_callback(
716:                     websocket,
717:                     self._voice_input_callback,
718:                     "Voice input",
719:                     audio_b64,
720:                     audio_fmt,
721:                     send_result=False,
722:                 )
723:             else:
724:                 logger.debug("Overlay voice input received without handler")
725: 
726:         elif msg_type == "get_actions":
727:             if self._control_callback:
728:                 await self._schedule_callback(
729:                     websocket, self._control_callback, "Get actions", "get_actions"
730:                 )
731: 
732:         elif msg_type == "get_app_usage":
733:             if self._control_callback:
734:                 await self._schedule_callback(
735:                     websocket, self._control_callback, "Get app usage", "get_app_usage"
736:                 )
737: 
738:         elif msg_type == "get_approvals":
739:             if self._control_callback:
740:                 await self._schedule_callback(
741:                     websocket, self._control_callback, "Get approvals", "get_approvals"
742:                 )
743: 
744:         elif msg_type == "approval_decision":
745:             if self._control_callback:
746:                 payload_json = json.dumps(
747:                     {
748:                         "action_id": data.get("action_id", ""),
749:                         "decision": data.get("decision", ""),
750:                         "payload": data.get("payload"),
751:                     }
752:                 )
753:                 await self._schedule_callback(
754:                     websocket,
755:                     self._control_callback,
756:                     "Approval decision",
757:                     f"approval_decision:{payload_json}",
758:                 )
759: 
760:         elif msg_type == "get_knowledge_graph":
761:             if self._control_callback:
762:                 await self._schedule_callback(
763:                     websocket,
764:                     self._control_callback,
765:                     "Get knowledge graph",
766:                     "get_knowledge_graph",
767:                 )
768: 
769:         elif msg_type == "toggle_stealth":
770:             if self._control_callback:
771:                 await self._schedule_callback(
772:                     websocket,
773:                     self._control_callback,
774:                     "Toggle stealth",
775:                     f"toggle_stealth:{bool(data.get('enabled', True))}",
776:                 )
777: 
778:         elif msg_type == "stealth_result":
779:             if self._control_callback:
780:                 payload_json = json.dumps(
781:                     {
782:                         "supported": bool(data.get("supported", False)),
783:                         "enabled": bool(data.get("enabled", False)),
784:                         "reason": data.get("reason"),
785:                     }
786:                 )
787:                 await self._schedule_callback(
788:                     websocket,
789:                     self._control_callback,
790:                     "Stealth result",
791:                     f"stealth_result:{payload_json}",
792:                 )
793: 
794:         elif msg_type in ("set_private_mode", "toggle_private_mode"):
795:             if self._control_callback:
796:                 if msg_type == "toggle_private_mode":
797:                     action = "toggle_private_mode"
798:                 else:
799:                     action = f"set_private_mode:{bool(data.get('enabled', True))}"
800:                 await self._schedule_callback(
801:                     websocket, self._control_callback, "Private mode", action
802:                 )
803: 
804:         elif msg_type in ("screen_vision", "eye_vision"):
805:             if self._control_callback:
806:                 mode = str(data.get("mode", "single") or "single")
807:                 await self._schedule_callback(
808:                     websocket,
809:                     self._control_callback,
810:                     "Screen vision",
811:                     f"screen_vision:{mode}",
812:                 )
813: 
814:         elif msg_type in ("toggle_hands_free", "hands_free_status", "enroll_voiceprint"):
815:             if self._control_callback:
816:                 if msg_type == "toggle_hands_free":
817:                     action = f"toggle_hands_free:{bool(data.get('enabled', True))}"
818:                 else:
819:                     action = msg_type
820:                 await self._schedule_callback(
821:                     websocket, self._control_callback, "Hands-free voice", action
822:                 )
823: 
824:         elif msg_type == "live_toggle":
825:             if self._control_callback:
826:                 await self._schedule_callback(
827:                     websocket, self._control_callback, "Live toggle", "toggle_live"
828:                 )
829: 
830:         elif msg_type == "get_config":
831:             # Client requesting config - already sent on connect via injection
832:             pass
833: 
834:         elif msg_type in ("get_routines", "get_clocks"):
835:             if self._control_callback:
836:                 await self._schedule_callback(
837:                     websocket,
838:                     self._control_callback,
839:                     msg_type,
840:                     msg_type,
841:                 )
842: 
843:         elif msg_type == "run_routine":
844:             name = str(data.get("name") or "")
845:             params = data.get("params") or {}
846:             if self._control_callback:
847:                 await self._schedule_callback(
848:                     websocket,
849:                     self._control_callback,
850:                     "Run routine",
851:                     f"run_routine:{json.dumps({'name': name, 'params': params})}",
852:                 )
853: 
854:         elif msg_type == "control":
855:             action = str(data.get("action") or "")
856:             if action and self._control_callback:
857:                 await self._schedule_callback(
858:                     websocket,
859:                     self._control_callback,
860:                     "Control",
861:                     action,
862:                 )
863: 
864:         elif msg_type == "get_layers":
865:             try:
866:                 from nexus_brain.task_kernel import get_task_kernel
867:                 kernel = get_task_kernel()
868:                 self.send_layers_snapshot(kernel.list_layers(include_finished=True))
869:                 from nexus_brain.llm_router import get_llm_router
870:                 self.send_hydra_status(get_llm_router().get_pool_status())
871:             except Exception as exc:
872:                 logger.debug("get_layers failed: %s", exc)
873: 
874:         elif msg_type == "layer_control":
875:             try:
876:                 from nexus_brain.task_kernel import get_task_kernel
877:                 kernel = get_task_kernel()
878:                 task_id = str(data.get("task_id") or "")
879:                 action = str(data.get("action") or "").strip().lower()
880:                 if action == "pause":
881:                     kernel.pause_layer(task_id)
882:                 elif action == "resume":
883:                     kernel.resume_layer(task_id)
884:                 elif action == "cancel":
885:                     kernel.cancel_layer(task_id)
886:             except Exception as exc:
887:                 logger.debug("layer_control failed: %s", exc)
888: 
889:         elif msg_type == "ping":
890:             # Heartbeat - respond with pong
891:             self._enqueue(json.dumps({"type": "pong", "ts": data.get("ts")}))
892: 
893:         else:
894:             logger.debug("Overlay unknown message type: %s", msg_type)
895: 
896:     async def _send_to_client(self, websocket, message: dict) -> None:
897:         """Send a message to a specific client."""
898:         try:
899:             await websocket.send(json.dumps(message))
900:         except Exception as e:
901:             logger.debug("Failed to send to client: %s", e)
902: 
903:     def set_input_callback(self, callback: Callable[[str], Awaitable[str]]) -> None:
904:         """Set async callback for text input from overlay. Returns response."""
905:         self._input_callback = callback
906: 
907:     def set_mic_callback(self, callback: Callable[[str], Awaitable[None]]) -> None:
908:         """Set async callback for mic toggle/start/stop actions from overlay."""
909:         self._mic_callback = callback
910: 
911:     def set_voice_input_callback(self, callback: Callable[[str, str], Awaitable[str]]) -> None:
912:         """Set async callback for base64 voice audio from overlay."""
913:         self._voice_input_callback = callback
914: 
915:     def set_control_callback(self, callback: Callable[[str], Awaitable[None]]) -> None:
916:         """Set async callback for overlay control actions (e.g. stop_speaking)."""
917:         self._control_callback = callback
918: 
919:     async def _drain_queue(self) -> None:
920:         """Background task: pull enqueued frames and broadcast to all clients."""
921:         while self._running and not self._stopped:
922:             try:
923:                 message = await asyncio.wait_for(self._send_queue.get(), timeout=1.0)
924:             except asyncio.TimeoutError:
925:                 continue
926:             if message is None:
927:                 break
928:             await self._broadcast(message)
929: 
930:     async def _broadcast(self, message: str) -> None:
931:         """Send a frame to every connected overlay; reap dead connections."""
932:         if not self._clients:
933:             # No overlay connected - frame is just dropped here (already buffered/
934:             # dropped on queue overflow). Core never blocks on this.
935:             return
936:         dead = []
937:         for ws in list(self._clients):
938:             try:
939:                 await ws.send(message)
940:             except (ConnectionClosed, Exception):
941:                 dead.append(ws)
942:         if dead:
943:             with self._clients_lock:
944:                 for ws in dead:
945:                     self._clients.discard(ws)
946: 
947: 
948: @lru_cache(maxsize=1)
949: def get_ws_server() -> OverlayWebSocketServer:
950:     """Get the singleton OverlayWebSocketServer instance."""
951:     return OverlayWebSocketServer()
````

## File: nexus_overlay/core_integration.py
````python
   1: """
   2: NEXUS AI v4.0 — Ring Overlay Core Integration
   3: Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API
   4: 
   5: Integrates the ring overlay with NEXUS core components:
   6: - AgentOrchestrator: state transitions (idle -> thinking -> speaking)
   7: - WakeWordDaemon: mic audio tap + listening state + voice input transcription
   8: - AudioCapture: push-to-talk mic capture when wake word is disabled/manual
   9: - TTSEngine: TTS audio tap + speaking state
  10: 
  11: All integration is non-blocking and follows the existing callback architecture.
  12: """
  13: 
  14: import asyncio
  15: import base64
  16: import enum as _enum
  17: import json
  18: import logging
  19: import os
  20: import tempfile
  21: import threading
  22: import time
  23: from typing import Optional, Dict, Any, List
  24: from functools import lru_cache
  25: 
  26: from nexus_overlay.config import get_overlay_config
  27: from nexus_overlay.websocket_server import get_ws_server
  28: from nexus_overlay.audio_tap import get_audio_tap_manager
  29: from nexus_brain.events import (
  30:     get_event_bus,
  31:     EventType,
  32:     AssistantTextFinal,
  33:     UserMessage,
  34: )
  35: 
  36: logger = logging.getLogger("nexus.overlay.integration")
  37: 
  38: 
  39: class OverlayIntegration:
  40:     """
  41:     Central integration point for the ring overlay.
  42: 
  43:     Wires together:
  44:     - WebSocket server (core <-> overlay)
  45:     - Audio tap manager (mic/TTS -> FFT -> overlay)
  46:     - Orchestrator state transitions
  47:     - Wake word daemon + push-to-talk AudioCapture (mic tap + voice input)
  48:     - TTS engine (speaking state + audio tap)
  49: 
  50:     All state pushes go through ws_server.send_state()/send_audio() which are
  51:     non-blocking (thread-safe enqueue). The core ReAct loop is never blocked.
  52:     """
  53: 
  54:     def __init__(self):
  55:         self._config = get_overlay_config()
  56:         self._ws_server = get_ws_server()
  57:         self._audio_tap = get_audio_tap_manager()
  58:         self._orchestrator = None
  59:         self._wake_word_daemon = None
  60:         self._tts_engine = None
  61:         self._current_state = "idle"
  62:         self._state_lock = threading.Lock()
  63:         self._monitor_thread = None
  64:         self._monitor_running = False
  65:         self._main_loop: Optional[asyncio.AbstractEventLoop] = None
  66:         self._chat_history: list = []
  67:         self._thread_id: str = "overlay-main"
  68:         self._ready_event = threading.Event()
  69:         self._bus_subscribed = False
  70:         self._speaking_started_at: float = 0.0
  71:         self._mic_toggling: bool = False
  72:         # Hold-to-speak (global hotkey)
  73:         self._hold_thread: Optional[threading.Thread] = None
  74:         self._hold_running = False
  75:         self._hold_active = False
  76:         self._hold_lock = threading.Lock()
  77:         # Native Gemini Live full-duplex spine (LOCAL/private mode toggles here)
  78:         self._live_session: Optional[Any] = None
  79:         self._live_spec: Optional[Any] = None
  80:         self._private_mode: bool = False
  81: 
  82:     def initialize(
  83:         self, orchestrator=None, wake_word_daemon=None, tts_engine=None
  84:     ) -> bool:
  85:         """
  86:         Initialize integration with core components.
  87: 
  88:         Called after components are created but before they are started.
  89:         """
  90:         self._orchestrator = orchestrator
  91:         self._wake_word_daemon = wake_word_daemon
  92:         self._tts_engine = tts_engine
  93: 
  94:         if wake_word_daemon:
  95:             self._audio_tap.set_wake_word_daemon(wake_word_daemon)
  96:             self._hook_wake_word_callback()
  97: 
  98:         if tts_engine:
  99:             self._audio_tap.set_tts_engine(tts_engine)
 100:             self._hook_tts_engine()
 101: 
 102:         # Wire orchestrator state changes to overlay
 103:         if orchestrator:
 104:             self._hook_orchestrator()
 105:             if hasattr(self, "_ready_event"):
 106:                 self._ready_event.set()
 107: 
 108:         # Wire websocket callbacks (text, mic toggle, voice audio, controls)
 109:         self._ws_server.set_input_callback(self._process_text_input)
 110:         self._ws_server.set_mic_callback(self._handle_mic_toggle)
 111:         self._ws_server.set_voice_input_callback(self._handle_voice_input)
 112:         self._ws_server.set_control_callback(self._handle_control)
 113:         if hasattr(self._ws_server, "set_live_status_provider"):
 114:             self._ws_server.set_live_status_provider(self._current_live_status)
 115: 
 116:         # main.py initializes twice (early UI boot, then with real components).
 117:         # Never clobber an existing/connecting Live session on the second call.
 118:         if self._live_session is None:
 119:             self._build_live_session()
 120: 
 121:         # Subscribe to EventBus once to broadcast clean final messages & tool status to overlay
 122:         if not getattr(self, "_bus_subscribed", False):
 123:             try:
 124:                 bus = get_event_bus()
 125:                 bus.subscribe(EventType.ASSISTANT_TEXT_DELTA, self._on_assistant_delta)
 126:                 bus.subscribe(EventType.ASSISTANT_TEXT_FINAL, self._on_assistant_final)
 127:                 bus.subscribe(EventType.UI_STATE_CHANGE, self._on_ui_state_change)
 128:                 bus.subscribe(EventType.USER_MESSAGE, self._on_user_message)
 129:                 bus.subscribe(EventType.TOOL_CALL, self._on_tool_call)
 130:                 bus.subscribe(EventType.TOOL_RESULT, self._on_tool_result)
 131:                 self._bus_subscribed = True
 132:             except Exception as e:
 133:                 logger.debug("EventBus subscription failed: %s", e)
 134: 
 135:         logger.info("Overlay integration initialized")
 136:         return True
 137: 
 138:     def _push_live_status(self, payload: Dict[str, Any]) -> None:
 139:         ws = self._ws_server
 140:         if hasattr(ws, "send_live_status"):
 141:             ws.send_live_status(payload)
 142:         elif hasattr(ws, "_enqueue"):
 143:             ws._enqueue(json.dumps(payload))
 144: 
 145:     def _push_vision_status(self, enabled: bool) -> None:
 146:         ws = self._ws_server
 147:         if hasattr(ws, "send_vision_status"):
 148:             ws.send_vision_status(enabled)
 149:         elif hasattr(ws, "_enqueue"):
 150:             ws._enqueue(json.dumps({"type": "vision_status", "enabled": bool(enabled)}))
 151: 
 152:     def _build_live_session(self) -> Optional[Any]:
 153:         """Construct the Gemini Live spine from [live] config (no network yet)."""
 154:         try:
 155:             from nexus_brain.live_session import (
 156:                 GeminiLiveSession,
 157:                 LiveRuntimeConfig,
 158:                 LiveSessionCallbacks,
 159:             )
 160:             from nexus_config.runtime_spec import load_runtime_spec
 161: 
 162:             spec = load_runtime_spec().live
 163:             if not bool(getattr(spec, "enabled", True)):
 164:                 return None
 165:             cfg = LiveRuntimeConfig.from_spec(spec)
 166:             self._live_spec = spec
 167: 
 168:             def on_state(state: str) -> None:
 169:                 self.set_state(state)
 170: 
 171:             def on_user_transcript(text: str) -> None:
 172:                 self._ws_server.send_message("user", text, source="voice")
 173: 
 174:             def on_subtitle_delta(text: str, reset: bool) -> None:
 175:                 self._ws_server.send_subtitle_delta(text, reset=bool(reset))
 176: 
 177:             def on_tool_event(tool: str, status: str, duration_ms) -> None:
 178:                 self._ws_server.send_tool_event(tool, status, duration_ms)
 179: 
 180:             def on_audio_output(pcm: bytes) -> None:
 181:                 self._audio_tap.push_tts_data(pcm)
 182: 
 183:             def on_error(message: str) -> None:
 184:                 text = (
 185:                     message
 186:                     if message.startswith("Gemini Live quota exceeded")
 187:                     else f"Gemini Live: {message}"
 188:                 )
 189:                 self._ws_server.send_message("system", text)
 190: 
 191:             self._live_session = GeminiLiveSession(
 192:                 cfg,
 193:                 callbacks=LiveSessionCallbacks(
 194:                     on_state=on_state,
 195:                     on_user_transcript=on_user_transcript,
 196:                     on_subtitle_delta=on_subtitle_delta,
 197:                     on_tool_event=on_tool_event,
 198:                     on_status=self._push_live_status,
 199:                     on_vision_status=self._push_vision_status,
 200:                     on_audio_output=on_audio_output,
 201:                     on_mic_frame=self._audio_tap.push_mic_frame,
 202:                     on_error=on_error,
 203:                 ),
 204:             )
 205:             try:
 206:                 from nexus_tools.screen_probe import set_active_live_session
 207:                 set_active_live_session(self._live_session)
 208:             except Exception:
 209:                 pass
 210:             return self._live_session
 211:         except Exception as exc:
 212:             logger.debug("Gemini Live spine unavailable: %s", exc)
 213:             return None
 214: 
 215:     def _current_live_status(self) -> Optional[Dict[str, Any]]:
 216:         """Latest Live status, used to re-sync a (re)connecting HUD immediately."""
 217:         live = getattr(self, "_live_session", None)
 218:         if live is not None:
 219:             try:
 220:                 return live._status()
 221:             except Exception:
 222:                 pass
 223:         return {
 224:             "type": "live_status",
 225:             "enabled": False,
 226:             "connected": False,
 227:             "private_mode": bool(self._private_mode),
 228:             "model": "",
 229:             "vision_enabled": False,
 230:             "vision_watch": False,
 231:             "active": False,
 232:         }
 233: 
 234:     def _live_enabled(self) -> bool:
 235:         """Whether the native Live spine is configured for voice turns."""
 236:         live = getattr(self, "_live_session", None)
 237:         if live is None:
 238:             return False
 239:         spec = getattr(self, "_live_spec", None)
 240:         return bool(getattr(spec, "enabled", True))
 241: 
 242:     async def _ensure_live_for_voice(self) -> bool:
 243:         """
 244:         Transparently reconnect a Live socket dropped by the 120s idle timeout.
 245: 
 246:         Returns True only when Live is actually usable; the caller then falls
 247:         back to Groq/local with a visible status note when this is False.
 248:         """
 249:         live = getattr(self, "_live_session", None)
 250:         if live is None or self._private_mode or live.private_mode or not self._live_enabled():
 251:             return False
 252:         if live.connected:
 253:             return True
 254:         try:
 255:             ok = await asyncio.wait_for(live.start(), timeout=10.0)
 256:         except Exception as exc:
 257:             logger.debug("Live transparent reconnect failed: %s", exc)
 258:             ok = False
 259:         if ok and live.connected:
 260:             self._hook_live_barge_in()
 261:             return True
 262:         if not bool(getattr(live, "quota_cooldown_active", False)):
 263:             self._ws_server.send_message("system", "Live offline — using fallback")
 264:         return False
 265: 
 266:     def _barge_in_is_speaking(self) -> bool:
 267:         """Only enable passive mic VAD interruption for local TTS."""
 268:         live = getattr(self, "_live_session", None)
 269:         if live is not None and live.connected:
 270:             return False
 271:         return bool(self._tts_engine and self._tts_engine.is_speaking())
 272: 
 273:     @staticmethod
 274:     def _filter_fallback_transcript(transcript: str) -> str:
 275:         cleaned = (transcript or "").strip()
 276:         if not cleaned:
 277:             return ""
 278:         try:
 279:             from nexus_audio.wake_word import is_whisper_hallucination
 280: 
 281:             return "" if is_whisper_hallucination(cleaned) else cleaned
 282:         except Exception as exc:
 283:             logger.warning("Fallback transcript validation failed: %s", exc)
 284:             return ""
 285: 
 286:     def _dispatch_barge_in(self) -> None:
 287:         """Ignore passive VAD during Live; Live barge-in is always explicit."""
 288:         live = getattr(self, "_live_session", None)
 289:         if live is not None and live.connected:
 290:             return
 291:         self._on_vad_barge_in()
 292: 
 293:     def _register_barge_in_handler(self) -> None:
 294:         """Register the one barge-in handler; never overwrite it later."""
 295:         try:
 296:             from nexus_audio.capture import get_audio_capture
 297: 
 298:             get_audio_capture().set_barge_in_handler(
 299:                 on_barge_in=self._dispatch_barge_in,
 300:                 is_speaking_fn=self._barge_in_is_speaking,
 301:             )
 302:         except Exception as exc:
 303:             logger.debug("Unified barge-in registration skipped: %s", exc)
 304: 
 305:     def _hook_live_barge_in(self) -> None:
 306:         """Register the VAD dispatcher; it suppresses passive interruption in Live."""
 307:         self._register_barge_in_handler()
 308: 
 309:     def start(self) -> bool:
 310:         """Start all overlay services."""
 311:         success = True
 312: 
 313:         if not self._ws_server.start():
 314:             logger.warning("Failed to start WebSocket server")
 315:             success = False
 316: 
 317:         if not self._audio_tap.start():
 318:             logger.warning("Failed to start audio tap manager")
 319:             success = False
 320: 
 321:         # Lazily hook mic capture now that the daemon thread may have started
 322:         if self._wake_word_daemon:
 323:             self._audio_tap.set_wake_word_daemon(self._wake_word_daemon)
 324:             self._hook_mic_capture()
 325: 
 326:         self._monitor_running = True
 327:         self._monitor_thread = threading.Thread(
 328:             target=self._monitor_loop,
 329:             daemon=True,
 330:             name="nexus-overlay-monitor",
 331:         )
 332:         self._monitor_thread.start()
 333: 
 334:         self._start_hold_to_talk_hotkey()
 335: 
 336:         if self._live_session is not None and not self._private_mode:
 337:             self._run_coro_threadsafe(self._live_session.start())
 338:             self._hook_live_barge_in()
 339: 
 340:         self.set_state("idle")
 341:         logger.info("Overlay integration started")
 342:         try:
 343:             from nexus_brain.task_kernel import set_task_kernel_broadcast_enabled
 344:             set_task_kernel_broadcast_enabled(True)
 345:         except Exception:
 346:             pass
 347:         return success
 348: 
 349:     def stop(self) -> None:
 350:         """Stop all overlay services."""
 351:         try:
 352:             from nexus_brain.task_kernel import set_task_kernel_broadcast_enabled
 353:             set_task_kernel_broadcast_enabled(False)
 354:         except Exception:
 355:             pass
 356:         self._monitor_running = False
 357:         self._hold_running = False
 358:         if self._monitor_thread and self._monitor_thread.is_alive():
 359:             self._monitor_thread.join(timeout=2.0)
 360:         if self._hold_thread and self._hold_thread.is_alive():
 361:             self._hold_thread.join(timeout=1.0)
 362:         if self._live_session is not None:
 363:             self._run_coro_threadsafe(self._live_session.stop())
 364:         try:
 365:             from nexus_tools.screen_probe import set_active_live_session
 366:             set_active_live_session(None)
 367:         except Exception:
 368:             pass
 369:         self._audio_tap.stop()
 370:         self._ws_server.stop()
 371:         logger.info("Overlay integration stopped")
 372: 
 373:     def set_state(self, state: str) -> None:
 374:         """Set overlay state (thread-safe). Delegated to ws_server.send_state."""
 375:         with self._state_lock:
 376:             if state == self._current_state:
 377:                 return
 378:             self._current_state = state
 379:         if self._wake_word_daemon:
 380:             setter = getattr(self._wake_word_daemon, "set_nexus_state", None)
 381:             if callable(setter):
 382:                 setter(state)
 383:         self._ws_server.send_state(state)
 384:         logger.debug("Overlay state: %s", state)
 385: 
 386:     def _run_coro_threadsafe(self, coro) -> None:
 387:         """Schedule an async coroutine on the WS server loop or a daemon thread."""
 388:         loop = getattr(self._ws_server, "_loop", None) or self._main_loop
 389:         if loop is not None and loop.is_running():
 390:             asyncio.run_coroutine_threadsafe(coro, loop)
 391:             return
 392: 
 393:         def _runner():
 394:             try:
 395:                 asyncio.run(coro)
 396:             except Exception as e:
 397:                 logger.debug("Background coro runner error: %s", e)
 398: 
 399:         threading.Thread(target=_runner, daemon=True, name="nexus-overlay-async").start()
 400: 
 401:     def _hook_orchestrator(self) -> None:
 402:         """Hook into orchestrator to send state updates to overlay."""
 403:         if not self._orchestrator:
 404:             return
 405: 
 406:         original_run = self._orchestrator.run
 407: 
 408:         async def wrapped_run(
 409:             user_input: str,
 410:             session_context: Optional[Dict[str, Any]] = None,
 411:             input_type: str = "text",
 412:         ):
 413:             self.set_state("thinking")
 414:             try:
 415:                 result = await original_run(
 416:                     user_input, session_context=session_context, input_type=input_type
 417:                 )
 418:                 if self._tts_engine and self._tts_engine.is_speaking():
 419:                     self.set_state("speaking")
 420:                 else:
 421:                     self.set_state("idle")
 422:                 return result
 423:             except Exception as e:
 424:                 logger.error("Orchestrator run error: %s", e)
 425:                 self.set_state("error")
 426:                 raise
 427: 
 428:         self._orchestrator.run = wrapped_run
 429:         logger.debug("Orchestrator hooked for overlay state updates")
 430: 
 431:     def _hook_wake_word_callback(self) -> None:
 432:         """Hook the wake-word daemon event callback to overlay state transitions."""
 433:         if not self._wake_word_daemon:
 434:             return
 435: 
 436:         original_callback = self._wake_word_daemon._callback
 437: 
 438:         def combined_callback(event):
 439:             from nexus_audio.wake_word import WakeWordState
 440: 
 441:             if event.type == "wake":
 442:                 self.set_state("listening")
 443:             elif event.type == "transcription":
 444:                 text = getattr(event, "text", "").strip()
 445:                 if text:
 446:                     logger.info("Wake word transcription: %s", text[:80])
 447:                     self._run_coro_threadsafe(
 448:                         self._process_text_input(text, input_type="voice")
 449:                     )
 450:             elif event.type == "state_change":
 451:                 if event.state == WakeWordState.IDLE:
 452:                     if not (self._tts_engine and self._tts_engine.is_speaking()):
 453:                         self.set_state("idle")
 454:                 elif event.state == WakeWordState.WAKE_DETECTED:
 455:                     self.set_state("listening")
 456:                 elif event.state == WakeWordState.TRANSCRIBING:
 457:                     self.set_state("thinking")
 458:                 elif event.state == WakeWordState.ERROR:
 459:                     self.set_state("error")
 460: 
 461:             if original_callback:
 462:                 try:
 463:                     original_callback(event)
 464:                 except Exception as e:
 465:                     logger.debug("Original wake word callback error: %s", e)
 466: 
 467:         self._wake_word_daemon.set_callback(combined_callback)
 468:         logger.debug("Wake word callback hooked for overlay state updates")
 469: 
 470:     def _hook_mic_capture(self) -> None:
 471:         """Hook the wake-word daemon's microphone recorder to push audio frames."""
 472:         if not self._wake_word_daemon:
 473:             return
 474: 
 475:         daemon = self._wake_word_daemon
 476:         recorder = None
 477:         for _ in range(30):
 478:             recorder = getattr(daemon, "_recorder", None)
 479:             if recorder is not None:
 480:                 break
 481:             time.sleep(0.1)
 482: 
 483:         if recorder is None or not hasattr(recorder, "read"):
 484:             logger.debug("Overlay: wake-word recorder not active, skipping PvRecorder tap")
 485:             return
 486: 
 487:         original_read = recorder.read
 488: 
 489:         def tapped_read():
 490:             try:
 491:                 frame = original_read()
 492:                 if frame:
 493:                     self._audio_tap.push_mic_frame(frame)
 494:                 return frame
 495:             except Exception as e:
 496:                 logger.debug("Overlay: mic frame tap error: %s", e)
 497:                 try:
 498:                     return original_read()
 499:                 except Exception:
 500:                     return None
 501: 
 502:         recorder.read = tapped_read
 503:         logger.debug("Overlay: mic capture hooked (recorder.read wrapped)")
 504: 
 505:     def _hook_tts_engine(self) -> None:
 506:         """Register TTS callbacks and wrap say() for speaking state."""
 507:         if not self._tts_engine:
 508:             return
 509:         try:
 510:             from nexus_audio.tts_engine import (
 511:                 set_tts_audio_tap_callback,
 512:                 set_tts_failure_callback,
 513:             )
 514: 
 515:             set_tts_audio_tap_callback(self._tts_frame_pushed)
 516:             set_tts_failure_callback(self._on_tts_failure)
 517:         except Exception as e:
 518:             logger.warning("Failed to register TTS callbacks: %s", e)
 519: 
 520:         original_say = getattr(self._tts_engine, "say", None)
 521:         if callable(original_say) and not getattr(self._tts_engine, "_nexus_overlay_hooked", False):
 522:             async def wrapped_say(*args, **kwargs):
 523:                 ok = await original_say(*args, **kwargs)
 524:                 if ok:
 525:                     self._speaking_started_at = time.monotonic()
 526:                     self.set_state("speaking")
 527:                 return ok
 528: 
 529:             self._tts_engine.say = wrapped_say
 530: 
 531:             original_begin = getattr(self._tts_engine, "begin_sentence_stream", None)
 532:             if callable(original_begin):
 533:                 def wrapped_begin(*args, **kwargs):
 534:                     gen_id = original_begin(*args, **kwargs)
 535:                     if gen_id:
 536:                         self._speaking_started_at = time.monotonic()
 537:                     return gen_id
 538: 
 539:                 self._tts_engine.begin_sentence_stream = wrapped_begin
 540: 
 541:             original_enqueue = getattr(self._tts_engine, "enqueue_sentence", None)
 542:             if callable(original_enqueue):
 543:                 def wrapped_enqueue(*args, **kwargs):
 544:                     ok = original_enqueue(*args, **kwargs)
 545:                     if ok:
 546:                         self._speaking_started_at = time.monotonic()
 547:                         self.set_state("speaking")
 548:                     return ok
 549: 
 550:                 self._tts_engine.enqueue_sentence = wrapped_enqueue
 551: 
 552:             try:
 553:                 self._tts_engine._nexus_overlay_hooked = True
 554:             except Exception:
 555:                 pass
 556: 
 557:         # Register ONE dispatcher that prefers Live playback and falls back to
 558:         # local TTS. This must not clobber the Live barge-in hook on the second
 559:         # initialize() call from main.py.
 560:         self._register_barge_in_handler()
 561: 
 562:     def _on_tts_failure(self, message: str) -> None:
 563:         """Show a clear subtitle warning when every audio backend fails."""
 564:         text = f"Voice output unavailable: {message}"
 565:         logger.warning("TTS audio failure reported to HUD: %s", message)
 566:         try:
 567:             self._ws_server.send_message("system", text)
 568:         except Exception as e:
 569:             logger.warning("Could not broadcast TTS warning: %s", e)
 570: 
 571:     def _on_vad_barge_in(self) -> None:
 572:         """Immediately cancel TTS and transition HUD straight to listening on speech."""
 573:         # Our own speakers feed the mic; ignore echo right after playback starts.
 574:         if time.monotonic() - self._speaking_started_at < 0.5:
 575:             logger.debug("Barge-in ignored (playback just started)")
 576:             return
 577:         if self._tts_engine:
 578:             barge_fn = getattr(self._tts_engine, "barge_in", None)
 579:             if callable(barge_fn):
 580:                 barge_fn()
 581:             else:
 582:                 stop_sync = getattr(self._tts_engine, "_stop_current", None)
 583:                 if callable(stop_sync):
 584:                     stop_sync()
 585:         self.set_state("listening")
 586: 
 587:     def _tts_frame_pushed(self, pcm_data: bytes) -> None:
 588:         """Called back by the TTS engine each time an utterance's PCM is ready."""
 589:         if pcm_data:
 590:             self._audio_tap.push_tts_data(pcm_data)
 591: 
 592:     def _monitor_loop(self) -> None:
 593:         """
 594:         Keep-alive monitor for Live PCM and local TTS playback completion.
 595:         Re-broadcasts current state every ~5s for reconnecting overlays.
 596:         """
 597:         ticks = 0
 598:         while self._monitor_running:
 599:             try:
 600:                 with self._state_lock:
 601:                     cur = self._current_state
 602:                 if cur == "speaking":
 603:                     live = getattr(self, "_live_session", None)
 604:                     live_playing = bool(live and live.is_playing())
 605:                     tts_playing = bool(
 606:                         self._tts_engine and self._tts_engine.is_speaking()
 607:                     )
 608:                     if not live_playing and not tts_playing:
 609:                         self.set_state("idle")
 610:                 if ticks % 10 == 0:
 611:                     self._ws_server.send_state(self._current_state)
 612:             except Exception as e:
 613:                 logger.debug("Monitor state push error: %s", e)
 614:             ticks += 1
 615:             time.sleep(0.5)
 616: 
 617:     async def _handle_control(self, action: str) -> Any:
 618:         """Handle overlay control actions (stop TTS, replay TTS, models, Live)."""
 619:         live = getattr(self, "_live_session", None)
 620: 
 621:         if action == "stop_speaking":
 622:             # Barge-in from the HUD must halt Live playback immediately.
 623:             if live is not None and live.connected:
 624:                 live.flush_playback()
 625:                 self.set_state("idle")
 626:                 return None
 627:             if self._tts_engine:
 628:                 try:
 629:                     await self._tts_engine.stop()
 630:                 except Exception:
 631:                     pass
 632:             self.set_state("idle")
 633:             return None
 634: 
 635:         if action.startswith("speak_text:"):
 636:             text = action[len("speak_text:"):].strip()
 637:             if text and self._tts_engine:
 638:                 try:
 639:                     ok = await self._tts_engine.say(text)
 640:                     if ok is False:
 641:                         logger.warning("TTS replay did not speak (no audio backend)")
 642:                 except Exception as e:
 643:                     logger.warning("TTS replay failed: %s", e)
 644:             return None
 645: 
 646:         if action == "get_models":
 647:             def _load_models() -> Dict[str, Any]:
 648:                 models = []
 649:                 try:
 650:                     import json as _json
 651:                     import urllib.request
 652:                     from nexus_config.settings import get_settings
 653:                     from nexus_brain.complexity import is_embed_only_model
 654: 
 655:                     settings = get_settings()
 656:                     try:
 657:                         with urllib.request.urlopen(
 658:                             f"{settings.OLLAMA_BASE_URL}/api/tags", timeout=1.5
 659:                         ) as response:
 660:                             data = _json.loads(response.read().decode("utf-8"))
 661:                             for model in data.get("models", []):
 662:                                 name = model.get("name")
 663:                                 if name and not is_embed_only_model(name):
 664:                                     models.append({"id": name, "provider": "ollama"})
 665:                     except Exception:
 666:                         pass
 667:                     for fallback, provider in (
 668:                         (getattr(settings, "GROQ_MODEL", ""), "groq"),
 669:                         (settings.OLLAMA_MODEL, "configured"),
 670:                         (settings.OLLAMA_INTENT_MODEL, "configured"),
 671:                         (settings.PLANNER_MODEL, "configured"),
 672:                     ):
 673:                         if (
 674:                             fallback
 675:                             and not is_embed_only_model(fallback)
 676:                             and not any(model["id"] == fallback for model in models)
 677:                         ):
 678:                             models.append({"id": fallback, "provider": provider})
 679:                     current = (
 680:                         getattr(settings, "GROQ_MODEL", "")
 681:                         if getattr(settings, "GROQ_API_KEY", "")
 682:                         else settings.OLLAMA_MODEL
 683:                     )
 684:                     return {"type": "models", "models": models, "current": current}
 685:                 except Exception:
 686:                     return {"type": "models", "models": [], "current": ""}
 687: 
 688:             return await asyncio.to_thread(_load_models)
 689: 
 690:         if action.startswith("set_model:"):
 691:             model = action[len("set_model:"):].strip()
 692:             if model:
 693:                 try:
 694:                     import os
 695:                     os.environ["OLLAMA_MODEL"] = model
 696:                     if self._orchestrator and getattr(self._orchestrator, "_llm_router", None):
 697:                         router = self._orchestrator._llm_router
 698:                         if hasattr(router, "_settings"):
 699:                             router._settings.OLLAMA_MODEL = model
 700:                     self._ws_server.send_message("system", f"Active local model set to: {model}")
 701:                     return {"type": "model_changed", "model": model}
 702:                 except Exception as e:
 703:                     logger.debug("Model switch failed: %s", e)
 704:             return None
 705: 
 706:         if action == "get_actions":
 707:             def _load_actions() -> Dict[str, Any]:
 708:                 try:
 709:                     from nexus_tools.security_guard import recent_actions
 710:                     return {"type": "actions_log", "actions": recent_actions(limit=30)}
 711:                 except Exception:
 712:                     return {"type": "actions_log", "actions": []}
 713: 
 714:             return await asyncio.to_thread(_load_actions)
 715: 
 716:         if action == "get_app_usage":
 717:             def _load_app_usage() -> Dict[str, Any]:
 718:                 try:
 719:                     from nexus_brain.app_tracker import get_app_tracker
 720:                     return {"type": "app_usage", "summary": get_app_tracker().summary(days=1)}
 721:                 except Exception:
 722:                     return {"type": "app_usage", "summary": []}
 723: 
 724:             return await asyncio.to_thread(_load_app_usage)
 725: 
 726:         if action == "get_approvals":
 727:             def _load_approvals() -> Dict[str, Any]:
 728:                 try:
 729:                     from dataclasses import asdict
 730:                     from nexus_brain.approval_store import get_approval_store
 731: 
 732:                     pending = [asdict(item) for item in get_approval_store().list_pending()]
 733:                     return {"type": "approval_requests", "actions": pending}
 734:                 except Exception:
 735:                     return {"type": "approval_requests", "actions": []}
 736: 
 737:             return await asyncio.to_thread(_load_approvals)
 738: 
 739:         if action.startswith("approval_decision:"):
 740:             raw_json = action[len("approval_decision:") :].strip()
 741:             def _record_approval() -> Dict[str, Any]:
 742:                 try:
 743:                     from dataclasses import asdict
 744:                     from nexus_brain.approval_store import get_approval_store
 745: 
 746:                     data = json.loads(raw_json) if raw_json else {}
 747:                     action_id = str(data.get("action_id") or "").strip()
 748:                     decision = str(data.get("decision") or "").strip().lower()
 749:                     edited_payload = data.get("payload")
 750:                     store = get_approval_store()
 751:                     if isinstance(edited_payload, dict) and action_id:
 752:                         store.update_payload(action_id, edited_payload)
 753: 
 754:                     if decision in ("approve", "approved", "yes", "always_allow", "always_approve"):
 755:                         approved = True
 756:                         remember = decision in ("always_allow", "always_approve")
 757:                     elif decision in ("deny", "denied", "no", "reject"):
 758:                         approved = False
 759:                         remember = False
 760:                     else:
 761:                         return {"type": "error", "message": f"Invalid approval decision: {decision}"}
 762: 
 763:                     updated = store.record_decision(action_id, approved, remember=remember)
 764:                     pending = [asdict(item) for item in store.list_pending()]
 765:                     return {
 766:                         "type": "approval_updated",
 767:                         "action_id": action_id,
 768:                         "decision": decision,
 769:                         "action": asdict(updated) if updated else None,
 770:                         "pending": pending,
 771:                     }
 772:                 except Exception as exc:
 773:                     logger.warning("approval_decision failed: %s", exc)
 774:                     return {"type": "error", "message": str(exc)}
 775: 
 776:             return await asyncio.to_thread(_record_approval)
 777: 
 778:         if action == "get_knowledge_graph":
 779:             def _load_knowledge_graph() -> Dict[str, Any]:
 780:                 entities = []
 781:                 relations = []
 782:                 due_items = []
 783:                 try:
 784:                     from nexus_memory.knowledge_graph import get_knowledge_graph
 785: 
 786:                     snapshot = get_knowledge_graph().snapshot(limit=40)
 787:                     entities = snapshot.get("entities", [])
 788:                     relations = snapshot.get("relations", [])
 789:                 except Exception:
 790:                     pass
 791:                 try:
 792:                     from nexus_brain.chief_of_staff import get_chief_of_staff
 793: 
 794:                     due = get_chief_of_staff().get_due(days_ahead=14)
 795:                     if isinstance(due, dict):
 796:                         due_items = (
 797:                             list(due.get("overdue", []))
 798:                             + list(due.get("today", []))
 799:                             + list(due.get("upcoming", []))
 800:                         ) or list(due.get("items", []))
 801:                 except Exception:
 802:                     pass
 803:                 return {
 804:                     "type": "knowledge_graph",
 805:                     "entities": entities,
 806:                     "relations": relations,
 807:                     "due_items": due_items,
 808:                 }
 809: 
 810:             return await asyncio.to_thread(_load_knowledge_graph)
 811: 
 812:         # ── Native Live / LOCAL private mode / EYE screen vision ─────────────
 813:         if action == "get_live_status":
 814:             status = self._current_live_status()
 815:             self._push_live_status(status)
 816:             return status
 817: 
 818:         if action.startswith("toggle_hands_free"):
 819:             raw = action.split(":", 1)[1].strip().lower() if ":" in action else ""
 820:             enabled = raw in ("1", "true", "yes", "on")
 821:             if self._wake_word_daemon:
 822:                 if enabled:
 823:                     resume = getattr(self._wake_word_daemon, "resume", None)
 824:                     if callable(resume):
 825:                         resume()
 826:                 else:
 827:                     pause = getattr(self._wake_word_daemon, "pause", None)
 828:                     if callable(pause):
 829:                         pause()
 830:             self._ws_server._enqueue(json.dumps({"type": "hands_free_status", "enabled": enabled}))
 831:             return {"type": "hands_free_status", "enabled": enabled}
 832: 
 833:         if action == "enroll_voiceprint":
 834:             try:
 835:                 from nexus_audio.capture import get_audio_capture
 836:                 capture = get_audio_capture()
 837:                 result = capture.capture_once(duration_s=2.0) if hasattr(capture, "capture_once") else None
 838:                 return {"type": "voiceprint_status", "success": bool(result)}
 839:             except Exception as exc:
 840:                 return {"type": "voiceprint_status", "success": False, "error": str(exc)}
 841: 
 842:         if action in ("toggle_private_mode", "set_private_mode") or action.startswith(
 843:             "set_private_mode:"
 844:         ):
 845:             if live is None:
 846:                 status = {
 847:                     "type": "live_status",
 848:                     "enabled": False,
 849:                     "connected": False,
 850:                     "private_mode": True,
 851:                     "model": "",
 852:                     "vision_enabled": False,
 853:                     "vision_watch": False,
 854:                     "active": False,
 855:                 }
 856:                 self._private_mode = True
 857:                 self._push_live_status(status)
 858:                 return status
 859:             raw = action.split(":", 1)[1].strip().lower() if ":" in action else ""
 860:             enabled = (
 861:                 (raw in ("1", "true", "yes", "on"))
 862:                 if raw
 863:                 else (not bool(live.private_mode) if action == "toggle_private_mode" else True)
 864:             )
 865:             status = await live.set_private_mode(enabled)
 866:             self._private_mode = bool(status.get("private_mode", enabled))
 867:             self._push_live_status(status)
 868:             self._push_vision_status(False)
 869:             return status
 870: 
 871:         if action == "toggle_live":
 872:             if live is None:
 873:                 return {"type": "live_status", "enabled": False, "connected": False}
 874:             if live.private_mode:
 875:                 status = await live.set_private_mode(False)
 876:             elif live.connected:
 877:                 await live.stop()
 878:                 status = live._status()
 879:             else:
 880:                 await live.start()
 881:                 status = live._status()
 882:             self._private_mode = bool(status.get("private_mode", False))
 883:             self._push_live_status(status)
 884:             return status
 885: 
 886:         if action == "screen_vision" or action.startswith("screen_vision:"):
 887:             mode = action.split(":", 1)[1].strip().lower() if ":" in action else "single"
 888:             if live is None or live.private_mode:
 889:                 self._push_vision_status(False)
 890:                 return {"type": "vision_status", "enabled": False, "reason": "private_mode"}
 891:             if mode == "toggle":
 892:                 enabled = await live.set_vision_watch(not bool(getattr(live, "_vision_watch", False)))
 893:             elif mode == "watch":
 894:                 enabled = await live.set_vision_watch(True)
 895:             else:
 896:                 enabled = await live.send_screen_frame(watch=False)
 897:             self._push_vision_status(bool(enabled))
 898:             return {"type": "vision_status", "enabled": bool(enabled)}
 899: 
 900:         if action.startswith("toggle_stealth") or action.startswith("set_stealth"):
 901:             raw_flag = action.split(":", 1)[1].strip().lower() if ":" in action else "true"
 902:             enabled = raw_flag in ("1", "true", "yes", "on")
 903:             applied = False
 904:             try:
 905:                 from nexus_ui.webview_app import set_stealth_mode
 906: 
 907:                 applied = bool(set_stealth_mode(enabled))
 908:             except Exception:
 909:                 applied = False
 910:             broadcast = False
 911:             ws = getattr(self, "_ws_server", None)
 912:             if ws is not None and hasattr(ws, "send_stealth_command"):
 913:                 try:
 914:                     broadcast = bool(ws.send_stealth_command(enabled))
 915:                 except Exception:
 916:                     broadcast = False
 917:             return {
 918:                 "type": "stealth_status",
 919:                 "enabled": enabled,
 920:                 "applied": applied,
 921:                 "broadcast": broadcast,
 922:             }
 923: 
 924:         if action == "get_routines":
 925:             try:
 926:                 from nexus_memory.memory_store import get_memory_store
 927:                 rows = get_memory_store().list_routines()
 928:             except Exception:
 929:                 rows = []
 930:             ws = getattr(self, "_ws_server", None)
 931:             if ws is not None and hasattr(ws, "send_routines_snapshot"):
 932:                 ws.send_routines_snapshot(rows)
 933:             return {"type": "routines_snapshot", "routines": rows}
 934: 
 935:         if action.startswith("run_routine:"):
 936:             rname = action[len("run_routine:") :].strip()
 937:             try:
 938:                 from nexus_brain.routine_compiler import RoutineRunner
 939:                 res = await RoutineRunner().run_routine(rname)
 940:             except Exception as exc:
 941:                 res = {"success": False, "error": str(exc)}
 942:             return {"type": "routine_result", "name": rname, **res}
 943: 
 944:         if action == "get_clocks":
 945:             try:
 946:                 from nexus_brain.six_clocks import get_six_clocks
 947:                 sc = get_six_clocks()
 948:                 summary = sc.summarize(limit=100)
 949:                 recent = sc.get_recent(limit=5)
 950:             except Exception:
 951:                 summary, recent = {"count": 0, "zero_llm_ratio": 0.0, "verified_ratio": 0.0, "clocks": {}}, []
 952:             ws = getattr(self, "_ws_server", None)
 953:             if ws is not None and hasattr(ws, "send_clocks_snapshot"):
 954:                 ws.send_clocks_snapshot(summary, recent)
 955:             return {"type": "clocks_snapshot", "summary": summary, "recent": recent}
 956: 
 957:         if action.startswith("canvas_user_input:"):
 958:             raw_json = action[len("canvas_user_input:") :].strip()
 959:             try:
 960:                 parsed = json.loads(raw_json) if raw_json else {}
 961:             except Exception:
 962:                 parsed = {}
 963:             if live is not None and live.connected and hasattr(live, "send_text_turn"):
 964:                 try:
 965:                     await live.send_text_turn(f"[Canvas User Input] {json.dumps(parsed)}")
 966:                 except Exception:
 967:                     pass
 968:             return {"type": "canvas_user_input_ack", "received": parsed}
 969: 
 970:         if action.startswith("stealth_result:"):
 971:             raw_json = action[len("stealth_result:") :].strip()
 972:             try:
 973:                 parsed = json.loads(raw_json) if raw_json else {}
 974:             except Exception:
 975:                 parsed = {}
 976:             supported = bool(parsed.get("supported", False))
 977:             enabled = bool(parsed.get("enabled", False))
 978:             reason = parsed.get("reason")
 979:             self._stealth_status = {"supported": supported, "enabled": enabled, "reason": reason}
 980:             return {
 981:                 "type": "stealth_status",
 982:                 "supported": supported,
 983:                 "enabled": enabled,
 984:                 "applied": bool(supported and enabled) if enabled else bool(supported),
 985:                 "reason": reason,
 986:             }
 987: 
 988:     async def _handle_mic_toggle(self, action: str) -> None:
 989:         """Handle mic toggle/start/stop from overlay UI."""
 990:         if getattr(self, "_mic_toggling", False):
 991:             return
 992:         self._mic_toggling = True
 993:         try:
 994:             await self._handle_mic_toggle_inner(action)
 995:         finally:
 996:             self._mic_toggling = False
 997: 
 998:     def _start_hold_to_talk_hotkey(self) -> None:
 999:         """Start a lightweight global hold-to-talk hotkey (Windows GetAsyncKeyState polling)."""
1000:         if os.name != "nt":
1001:             return
1002:         try:
1003:             from nexus_config.runtime_spec import load_runtime_spec
1004:             spec = load_runtime_spec()
1005:             enabled = bool(getattr(spec.tools_and_memory.audio, "hold_to_talk_enabled", True))
1006:             hotkey = str(getattr(spec.tools_and_memory.audio, "hold_to_talk_hotkey", "right_alt") or "right_alt")
1007:         except Exception:
1008:             enabled, hotkey = True, "right_alt"
1009:         if not enabled:
1010:             logger.info("Hold-to-talk hotkey disabled by config")
1011:             return
1012:         if self._hold_thread and self._hold_thread.is_alive():
1013:             return
1014:         self._hold_running = True
1015:         self._hold_thread = threading.Thread(
1016:             target=self._hold_to_talk_loop,
1017:             args=(hotkey,),
1018:             daemon=True,
1019:             name="nexus-hold-to-talk",
1020:         )
1021:         self._hold_thread.start()
1022:         logger.info("Hold-to-talk hotkey enabled: %s", hotkey)
1023: 
1024:     @staticmethod
1025:     def _hold_hotkey_vk(hotkey: str) -> tuple[int, int | None]:
1026:         """Map config hotkey name to (primary_vk, modifier_vk_or_None)."""
1027:         hk = (hotkey or "").strip().lower().replace("-", "+").replace(" ", "+")
1028:         mapping = {
1029:             "right_alt": (0xA5, None),  # VK_RMENU
1030:             "alt_gr": (0xA5, None),
1031:             "left_alt": (0xA4, None),
1032:             "right_ctrl": (0xA3, None),
1033:             "left_ctrl": (0xA2, None),
1034:             "ctrl+space": (0x20, 0x11),  # VK_SPACE + VK_CONTROL
1035:             "control+space": (0x20, 0x11),
1036:             "right_shift": (0xA1, None),
1037:         }
1038:         return mapping.get(hk, (0xA5, None))  # default Right Alt
1039: 
1040:     @staticmethod
1041:     def _is_vk_down(vk: int) -> bool:
1042:         try:
1043:             import ctypes
1044:             return bool(ctypes.windll.user32.GetAsyncKeyState(int(vk)) & 0x8000)
1045:         except Exception:
1046:             return False
1047: 
1048:     def _hold_to_talk_loop(self, hotkey: str) -> None:
1049:         """Poll global key state; on press start capture, on release finalize immediately."""
1050:         primary_vk, mod_vk = self._hold_hotkey_vk(hotkey)
1051:         was_down = False
1052:         # Debounce / startup settle
1053:         time.sleep(0.5)
1054:         while self._hold_running:
1055:             try:
1056:                 down = self._is_vk_down(primary_vk) and (self._is_vk_down(mod_vk) if mod_vk else True)
1057:                 if down and not was_down:
1058:                     # Key down -> start hold capture
1059:                     self._run_coro_threadsafe(self._handle_hold_to_talk("down"))
1060:                 elif (not down) and was_down:
1061:                     # Key up -> finalize immediately (no silence wait)
1062:                     self._run_coro_threadsafe(self._handle_hold_to_talk("up"))
1063:                 was_down = down
1064:             except Exception as e:
1065:                 logger.debug("Hold-to-talk loop error: %s", e)
1066:             time.sleep(0.03)
1067: 
1068:     async def _handle_hold_to_talk(self, phase: str) -> None:
1069:         """Start/stop hold-to-talk capture (global hotkey)."""
1070:         if phase == "down":
1071:             self.on_user_turn_start()
1072:         try:
1073:             from nexus_audio.capture import get_audio_capture
1074:             capture = get_audio_capture()
1075:         except Exception as e:
1076:             logger.debug("Hold-to-talk capture unavailable: %s", e)
1077:             return
1078: 
1079:         live = getattr(self, "_live_session", None)
1080:         if live is not None and not live.private_mode and self._live_enabled():
1081:             # Transparently reconnect a socket dropped by idle timeout; only
1082:             # fall through to Groq/local when the reconnect really fails.
1083:             use_live = live.connected
1084:             if not use_live and phase == "down":
1085:                 use_live = await self._ensure_live_for_voice()
1086:             if not use_live or not live.connected:
1087:                 # _ensure_live_for_voice() already emitted the visible
1088:                 # "Live offline — using fallback" note; just use local STT.
1089:                 pass
1090:             else:
1091:                 # Full-duplex path: signal activity to Gemini instead of
1092:                 # running a second local STT capture. The audio pump streams
1093:                 # mic PCM only inside this activity window.
1094:                 if phase == "down":
1095:                     with self._hold_lock:
1096:                         if self._hold_active:
1097:                             return
1098:                         self._hold_active = True
1099:                     if self._wake_word_daemon:
1100:                         pause_fn = getattr(self._wake_word_daemon, "pause", None)
1101:                         if callable(pause_fn):
1102:                             try:
1103:                                 pause_fn()
1104:                             except Exception:
1105:                                 pass
1106:                 elif phase == "up":
1107:                     with self._hold_lock:
1108:                         if not self._hold_active:
1109:                             return
1110:                 await live.hold_activity(phase)
1111:                 if phase == "up":
1112:                     if self._wake_word_daemon:
1113:                         resume_fn = getattr(self._wake_word_daemon, "resume", None)
1114:                         if callable(resume_fn):
1115:                             try:
1116:                                 resume_fn()
1117:                             except Exception:
1118:                                 pass
1119:                     with self._hold_lock:
1120:                         self._hold_active = False
1121:                 return
1122: 
1123:         if phase == "down":
1124:             with self._hold_lock:
1125:                 if self._hold_active or capture.is_capturing() or getattr(self, "_mic_toggling", False):
1126:                     return
1127:                 self._hold_active = True
1128: 
1129:             # Barge-in: stop speaking when user presses hold key
1130:             if self._tts_engine and self._tts_engine.is_speaking():
1131:                 try:
1132:                     await self._tts_engine.stop()
1133:                 except Exception:
1134:                     pass
1135: 
1136:             def _pause_wake_word() -> None:
1137:                 if self._wake_word_daemon:
1138:                     pause_fn = getattr(self._wake_word_daemon, "pause", None)
1139:                     if callable(pause_fn):
1140:                         try:
1141:                             pause_fn()
1142:                         except Exception:
1143:                             pass
1144: 
1145:             def _resume_wake_word() -> None:
1146:                 if self._wake_word_daemon:
1147:                     resume_fn = getattr(self._wake_word_daemon, "resume", None)
1148:                     if callable(resume_fn):
1149:                         try:
1150:                             resume_fn()
1151:                         except Exception:
1152:                             pass
1153: 
1154:             _pause_wake_word()
1155:             started = await asyncio.to_thread(capture.ensure_started)
1156:             if not started:
1157:                 _resume_wake_word()
1158:                 with self._hold_lock:
1159:                     self._hold_active = False
1160:                 return
1161: 
1162:             def on_transcript(transcript: str) -> None:
1163:                 try:
1164:                     cleaned = self._filter_fallback_transcript(transcript)
1165:                     if cleaned:
1166:                         self.set_state("thinking")
1167:                         self._ws_server.send_message("user", cleaned, source="voice")
1168:                         self._run_coro_threadsafe(self._process_text_input(cleaned, input_type="voice"))
1169:                     else:
1170:                         self.set_state("idle")
1171:                 finally:
1172:                     _resume_wake_word()
1173:                     with self._hold_lock:
1174:                         self._hold_active = False
1175: 
1176:             ok = capture.capture_once(
1177:                 callback=on_transcript,
1178:                 max_duration=30.0,
1179:                 silence_timeout=0.55,
1180:                 min_speech_duration=0.15,
1181:                 on_frame=self._audio_tap.push_mic_frame,
1182:                 on_transcribing=lambda: (self.set_state("thinking"), self._ws_server.send_message("system", "Transcribing...")),
1183:                 hold_mode=True,
1184:             )
1185:             if ok:
1186:                 try:
1187:                     import winsound
1188:                     winsound.Beep(880, 40)
1189:                 except Exception:
1190:                     pass
1191:                 self.set_state("listening")
1192:                 self._ws_server.send_message("system", "Listening (hold)...")
1193:             else:
1194:                 _resume_wake_word()
1195:                 with self._hold_lock:
1196:                     self._hold_active = False
1197:             return
1198: 
1199:         # phase == "up"
1200:         with self._hold_lock:
1201:             if not self._hold_active:
1202:                 return
1203:         # Finalize immediately: no silence-timeout wait
1204:         try:
1205:             if capture.is_capturing():
1206:                 try:
1207:                     import winsound
1208:                     winsound.Beep(660, 35)
1209:                 except Exception:
1210:                     pass
1211:                 self.set_state("thinking")
1212:                 self._ws_server.send_message("system", "Transcribing...")
1213:                 capture.stop_capture()  # triggers finalize + transcribe in capture session thread
1214:         except Exception as e:
1215:             logger.debug("Hold-to-talk release finalize error: %s", e)
1216:             with self._hold_lock:
1217:                 self._hold_active = False
1218: 
1219:     async def _handle_mic_toggle_inner(self, action: str) -> None:
1220:         self.on_user_turn_start()
1221:         live = getattr(self, "_live_session", None)
1222:         if live is not None and not live.private_mode and self._live_enabled():
1223:             # HUD click-to-talk maps onto Gemini Live activity signals. A
1224:             # dropped socket reconnects transparently before any fallback.
1225:             if not live.connected and action != "mic_stop":
1226:                 await self._ensure_live_for_voice()
1227:             if live.connected:
1228:                 if action == "mic_stop":
1229:                     await live.hold_activity("up")
1230:                 else:
1231:                     await live.toggle_activity()
1232:                 self.set_state("listening" if live.activity_active else "thinking")
1233:                 return
1234: 
1235:         if self._tts_engine and self._tts_engine.is_speaking():
1236:             await self._handle_control("stop_speaking")
1237:             if action == "mic_stop":
1238:                 return
1239: 
1240:         # Push-to-talk always uses shared AudioCapture (adaptive calibration, AGC, VAD, Groq STT)
1241:         try:
1242:             from nexus_audio.capture import get_audio_capture
1243: 
1244:             capture = get_audio_capture()
1245:         except Exception as e:
1246:             logger.warning("AudioCapture unavailable: %s", e)
1247:             self._ws_server.send_message(
1248:                 "system", "Microphone subsystem unavailable."
1249:             )
1250:             self.set_state("idle")
1251:             return
1252: 
1253:         def _pause_wake_word() -> None:
1254:             if self._wake_word_daemon:
1255:                 pause_fn = getattr(self._wake_word_daemon, "pause", None)
1256:                 if callable(pause_fn):
1257:                     try:
1258:                         pause_fn()
1259:                     except Exception:
1260:                         pass
1261: 
1262:         def _resume_wake_word() -> None:
1263:             if self._wake_word_daemon:
1264:                 resume_fn = getattr(self._wake_word_daemon, "resume", None)
1265:                 if callable(resume_fn):
1266:                     try:
1267:                         resume_fn()
1268:                     except Exception:
1269:                         pass
1270: 
1271:         if capture.is_capturing() or action == "mic_stop":
1272:             capture.stop_capture()
1273:             _resume_wake_word()
1274:             self.set_state("idle")
1275:             return
1276: 
1277:         _pause_wake_word()
1278:         started = await asyncio.to_thread(capture.ensure_started)
1279:         if not started:
1280:             _resume_wake_word()
1281:             reason = getattr(capture, "last_error", None) or "Check audio device permissions."
1282:             self._ws_server.send_message(
1283:                 "system",
1284:                 f"Could not open microphone ({reason}); switching to browser mic…",
1285:             )
1286:             self.set_state("error")
1287:             if hasattr(self._ws_server, "_enqueue"):
1288:                 self._ws_server._enqueue(json.dumps({"type": "mic_fallback", "reason": reason}))
1289:             return
1290: 
1291:         def on_transcribing() -> None:
1292:             self.set_state("thinking")
1293:             self._ws_server.send_message("system", "Transcribing…")
1294: 
1295:         def on_transcript(transcript: str) -> None:
1296:             try:
1297:                 cleaned = self._filter_fallback_transcript(transcript)
1298:                 if cleaned:
1299:                     self.set_state("thinking")
1300:                     self._ws_server.send_message("user", cleaned, source="voice")
1301:                     self._run_coro_threadsafe(
1302:                         self._process_text_input(cleaned, input_type="voice")
1303:                     )
1304:                 elif getattr(capture, "last_error", None):
1305:                     err_reason = str(capture.last_error)
1306:                     self.set_state("error")
1307:                     self._ws_server.send_message(
1308:                         "system", f"Microphone error: {err_reason}"
1309:                     )
1310:                     if hasattr(self._ws_server, "_enqueue"):
1311:                         self._ws_server._enqueue(json.dumps({"type": "mic_fallback", "reason": err_reason}))
1312:                 else:
1313:                     self.set_state("idle")
1314:                     self._ws_server.send_message("system", "No speech detected.")
1315:             finally:
1316:                 _resume_wake_word()
1317: 
1318:         session_ok = capture.capture_once(
1319:             callback=on_transcript,
1320:             max_duration=20.0,
1321:             silence_timeout=0.55,
1322:             min_speech_duration=0.25,
1323:             on_frame=self._audio_tap.push_mic_frame,
1324:             on_transcribing=on_transcribing,
1325:         )
1326:         if session_ok:
1327:             self.set_state("listening")
1328:             self._ws_server.send_message("system", "Listening…")
1329:         elif getattr(capture, "last_error", None):
1330:             _resume_wake_word()
1331:             err_reason = str(capture.last_error)
1332:             self.set_state("error")
1333:             if hasattr(self._ws_server, "_enqueue"):
1334:                 self._ws_server._enqueue(json.dumps({"type": "mic_fallback", "reason": err_reason}))
1335:         else:
1336:             _resume_wake_word()
1337:             self.set_state("idle")
1338: 
1339:     async def _handle_voice_input(self, audio_b64: str, audio_fmt: str) -> str:
1340:         """Handle base64-encoded voice audio uploaded from the browser fallback."""
1341:         self.set_state("thinking")
1342:         self._ws_server.send_message("system", "Transcribing…")
1343:         try:
1344:             raw_bytes = base64.b64decode(audio_b64)
1345:             text = await asyncio.to_thread(
1346:                 self._transcribe_uploaded_audio, raw_bytes, audio_fmt
1347:             )
1348:             text = self._filter_fallback_transcript(text)
1349:             if text:
1350:                 self._ws_server.send_message("user", text, source="voice")
1351:                 return await self._process_text_input(text, input_type="voice")
1352:             self._ws_server.send_message("system", "No speech detected.")
1353:             self.set_state("idle")
1354:             return ""
1355:         except Exception as e:
1356:             logger.warning("Voice input handling failed: %s", e)
1357:             self._ws_server.send_message("system", f"Voice transcription failed: {e}")
1358:             self.set_state("idle")
1359:             return ""
1360: 
1361:     def _transcribe_uploaded_audio(self, raw_bytes: bytes, audio_fmt: str) -> str:
1362:         """Transcribe uploaded audio bytes (webm/wav) via pydub + Whisper/Groq."""
1363:         suffix = f".{audio_fmt or 'webm'}"
1364:         tmp_in = None
1365:         tmp_wav = None
1366:         try:
1367:             with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as f:
1368:                 f.write(raw_bytes)
1369:                 tmp_in = f.name
1370: 
1371:             wav_path = tmp_in
1372:             if suffix.lower() != ".wav":
1373:                 from pydub import AudioSegment
1374: 
1375:                 seg = AudioSegment.from_file(tmp_in)
1376:                 seg = seg.set_frame_rate(16000).set_channels(1).set_sample_width(2)
1377:                 with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as wf:
1378:                     tmp_wav = wf.name
1379:                 seg.export(tmp_wav, format="wav")
1380:                 wav_path = tmp_wav
1381: 
1382:             from nexus_config.settings import get_settings
1383:             from nexus_audio.wake_word import is_whisper_hallucination, normalize_wake_transcript
1384: 
1385:             settings = get_settings()
1386:             if settings.GROQ_API_KEY:
1387:                 try:
1388:                     from groq import Groq
1389: 
1390:                     client = Groq(api_key=settings.GROQ_API_KEY)
1391:                     with open(wav_path, "rb") as af:
1392:                         resp = client.audio.transcriptions.create(
1393:                             file=af,
1394:                             model="whisper-large-v3-turbo",
1395:                             language="en",
1396:                             response_format="text",
1397:                             temperature=0.0,
1398:                         )
1399:                     if resp and str(resp).strip():
1400:                         clean_text = normalize_wake_transcript(str(resp).strip())
1401:                         return "" if is_whisper_hallucination(clean_text) else clean_text
1402:                 except Exception as e:
1403:                     logger.debug("Groq transcription failed, falling back: %s", e)
1404: 
1405:             from faster_whisper import WhisperModel
1406: 
1407:             model = WhisperModel(
1408:                 model_size_or_path=settings.WHISPER_MODEL_SIZE,
1409:                 device="cpu",
1410:                 compute_type="int8",
1411:                 cpu_threads=2,
1412:             )
1413:             segments, _ = model.transcribe(wav_path, beam_size=1, language="en")
1414:             clean_text = normalize_wake_transcript(" ".join(s.text for s in segments).strip())
1415:             return "" if is_whisper_hallucination(clean_text) else clean_text
1416:         finally:
1417:             for p in (tmp_in, tmp_wav):
1418:                 if p and os.path.exists(p):
1419:                     try:
1420:                         os.unlink(p)
1421:                     except Exception:
1422:                         pass
1423: 
1424:     async def _process_text_input(
1425:         self, text: str, input_type: str = "text"
1426:     ) -> str:
1427:         self.on_user_turn_start()
1428:         """Route transcribed or typed text through the orchestrator."""
1429:         if not self._orchestrator:
1430:             ready_ev = getattr(self, "_ready_event", None)
1431:             if ready_ev is not None:
1432:                 await asyncio.to_thread(ready_ev.wait, 15.0)
1433:         if not self._orchestrator:
1434:             logger.error("Handoff[ws->orchestrator] failed: orchestrator not initialized after wait")
1435:             self._ws_server.send_message(
1436:                 "system", "NEXUS core is still initializing or failed to start; please retry."
1437:             )
1438:             self.set_state("error")
1439:             return ""
1440:         if not isinstance(text, str) or not text.strip():
1441:             logger.warning("Handoff[ws->orchestrator] rejected empty text")
1442:             return ""
1443:         logger.debug("Handoff[bridge->orchestrator] forwarding %d chars", len(text.strip()))
1444:         # Barge-in: talking or typing while NEXUS is speaking interrupts TTS immediately
1445:         if self._tts_engine and self._tts_engine.is_speaking():
1446:             try:
1447:                 await self._tts_engine.stop()
1448:             except Exception:
1449:                 pass
1450:         try:
1451:             history = getattr(self, "_chat_history", None)
1452:             if history is None:
1453:                 history = []
1454:                 self._chat_history = history
1455:             thread_id = getattr(self, "_thread_id", "overlay-main")
1456:             session_ctx = {"history": list(history[-12:]), "thread_id": thread_id}
1457:             result = await self._orchestrator.run(
1458:                 text, session_context=session_ctx, input_type=input_type
1459:             )
1460:             final_resp = result.get("final_response", "") if isinstance(result, dict) else ""
1461:             if text.strip():
1462:                 history.append({"role": "user", "content": text})
1463:             if final_resp:
1464:                 history.append({"role": "assistant", "content": final_resp})
1465:             if len(history) > 24:
1466:                 del history[:-24]
1467:             return final_resp
1468:         except Exception as e:
1469:             logger.error("Overlay: submit text to orchestrator failed: %s", e, exc_info=True)
1470:             self._ws_server.send_message("system", f"Request failed: {e}")
1471:             self.set_state("error")
1472:             return ""
1473: 
1474:     async def _on_assistant_delta(self, event) -> None:
1475:         text = str(getattr(event, "content", "") or "")
1476:         is_first = bool(getattr(event, "is_first", False))
1477:         if not text and not is_first:
1478:             return
1479:         try:
1480:             from nexus_brain.orchestrator import contains_tool_leak
1481: 
1482:             if contains_tool_leak(text):
1483:                 return
1484:         except Exception:
1485:             pass
1486:         if hasattr(self._ws_server, "send_subtitle_delta"):
1487:             self._ws_server.send_subtitle_delta(text, reset=is_first)
1488: 
1489:     async def _on_ui_state_change(self, event) -> None:
1490:         raw_state = getattr(event, "state", None)
1491:         val = raw_state.value if hasattr(raw_state, "value") else str(raw_state or "").lower()
1492:         if val == "speaking":
1493:             self._speaking_started_at = time.monotonic()
1494:             self.set_state("speaking")
1495:         elif val == "thinking":
1496:             self.set_state("thinking")
1497:         elif val == "listening":
1498:             self.set_state("listening")
1499:         elif val == "error":
1500:             self.set_state("error")
1501:         elif val == "idle":
1502:             if not (
1503:                 self._tts_engine
1504:                 and callable(getattr(self._tts_engine, "is_speaking", None))
1505:                 and self._tts_engine.is_speaking()
1506:             ):
1507:                 self.set_state("idle")
1508: 
1509:     async def _on_assistant_final(self, event: AssistantTextFinal) -> None:
1510:         text = (getattr(event, "content", "") or "").strip()
1511:         if not text:
1512:             return
1513:         cleaned = self._sanitize_for_chat(text)
1514:         if not cleaned:
1515:             return
1516:         self._ws_server.send_message("assistant", cleaned)
1517: 
1518:     async def _on_user_message(self, event: UserMessage) -> None:
1519:         text = (getattr(event, "content", "") or "").strip()
1520:         if not text:
1521:             return
1522:         source = getattr(event, "source", "text")
1523:         self._ws_server.send_message("user", text, source=source)
1524: 
1525:     async def _on_tool_call(self, event) -> None:
1526:         tool_name = getattr(event, "tool_name", "")
1527:         if tool_name:
1528:             self._ws_server.send_tool_event(tool_name, "running")
1529:             sources = [{"kind": "tool", "name": tool_name, "status": "reading"}]
1530: 
1531:             def _knowledge_sources() -> List[Dict[str, str]]:
1532:                 result: List[Dict[str, str]] = []
1533:                 try:
1534:                     from nexus_memory.knowledge_graph import get_knowledge_graph
1535: 
1536:                     graph = get_knowledge_graph()
1537:                     count = graph.entity_count()
1538:                     if count > 0:
1539:                         result.append(
1540:                             {
1541:                                 "kind": "knowledge_graph",
1542:                                 "name": f"KG ({count} nodes)",
1543:                                 "status": "active",
1544:                             }
1545:                         )
1546:                 except Exception:
1547:                     pass
1548:                 return result
1549: 
1550:             try:
1551:                 sources.extend(await asyncio.to_thread(_knowledge_sources))
1552:             except Exception:
1553:                 pass
1554:             self._ws_server.send_context_constellation(sources)
1555: 
1556:     async def _on_tool_result(self, event) -> None:
1557:         tool_name = getattr(event, "tool_name", "")
1558:         if tool_name:
1559:             status = "success" if getattr(event, "success", False) else "error"
1560:             dur = getattr(event, "duration_ms", None)
1561:             self._ws_server.send_tool_event(tool_name, status, duration_ms=dur)
1562: 
1563:             # Surface new pending approval cards or screen pointer highlights cleanly
1564:             try:
1565:                 if tool_name in ("approval_guard", "email_client"):
1566:                     def _pending_approvals() -> List[Dict[str, Any]]:
1567:                         from dataclasses import asdict
1568:                         from nexus_brain.approval_store import get_approval_store
1569: 
1570:                         return [
1571:                             asdict(action)
1572:                             for action in get_approval_store().list_pending()
1573:                         ]
1574: 
1575:                     for act in await asyncio.to_thread(_pending_approvals):
1576:                         self._ws_server.send_approval_request(act)
1577:             except Exception:
1578:                 pass
1579: 
1580:             # Emit Approval Diff Card for DESTRUCTIVE_OR_EXTERNAL actions requiring approval
1581:             try:
1582:                 preview = str(getattr(event, "result", "") or "")
1583:                 if preview and preview.strip().startswith("{"):
1584:                     parsed = json.loads(preview)
1585:                     if isinstance(parsed, dict):
1586:                         requires_approval = parsed.get("requires_approval")
1587:                         action_id = parsed.get("action_id")
1588:                         risk = parsed.get("risk")
1589:                         if requires_approval and action_id and risk == "DESTRUCTIVE_OR_EXTERNAL":
1590:                             # Emit approval diff card with full payload for HUD
1591:                             self._ws_server._enqueue(
1592:                                 json.dumps({
1593:                                     "type": "approval_diff_card",
1594:                                     "action_id": action_id,
1595:                                     "risk": risk,
1596:                                     "description": f"Pending approval: {tool_name}",
1597:                                     "payload": getattr(event, "tool_args", {}),
1598:                                     "timestamp": time.time(),
1599:                                 })
1600:                             )
1601:             except Exception:
1602:                 pass
1603: 
1604:             try:
1605:                 preview = str(getattr(event, "result", "") or "")
1606:                 if tool_name in ("screen_probe", "desktop_automation") and preview:
1607:                     parsed = json.loads(preview) if preview.strip().startswith("{") else {}
1608:                     res = parsed.get("result") if isinstance(parsed, dict) else None
1609:                     if isinstance(res, dict) and isinstance(res.get("matches"), list) and res["matches"]:
1610:                         m0 = res["matches"][0]
1611:                         if "cx" in m0 and "cy" in m0:
1612:                             self._ws_server.send_ui_pointer(
1613:                                 int(m0["cx"]),
1614:                                 int(m0["cy"]),
1615:                                 label=str(m0.get("text", "Target")),
1616:                             )
1617:             except Exception:
1618:                 pass
1619: 
1620:     def on_user_turn_start(self) -> None:
1621:         """
1622:         Called when an explicit user voice/text turn begins.
1623:         Resets AutomationGuard abort event so double-Escape can be used again.
1624:         """
1625:         try:
1626:             from nexus_tools.automation_guard import get_automation_guard
1627:             get_automation_guard().reset_abort()
1628:             logger.debug("AutomationGuard abort reset at user turn start")
1629:         except Exception:
1630:             pass
1631: 
1632:     def on_guard_alert(self, message: str, level: str = "warning") -> None:
1633:         """Emit AutomationGuard status alert to HUD."""
1634:         if hasattr(self._ws_server, "send_status_alert"):
1635:             self._ws_server.send_status_alert(message, level)
1636:         else:
1637:             self._ws_server._enqueue(
1638:                 json.dumps({
1639:                     "type": "status_alert",
1640:                     "message": message,
1641:                     "level": level,
1642:                     "timestamp": time.time(),
1643:                 })
1644:             )
1645: 
1646:     def _sanitize_for_chat(self, text: str) -> str:
1647:         return sanitize_for_chat(text)
1648: 
1649: 
1650: def sanitize_for_chat(text: str) -> str:
1651:     """
1652:     Bridge-level leak elimination: delegates to canonical orchestrator sanitizer
1653:     and runs secret redaction before emitting assistant messages to the HUD.
1654:     """
1655:     if not text:
1656:         return ""
1657:     from nexus_brain.orchestrator import sanitize_assistant_output
1658: 
1659:     cleaned = sanitize_assistant_output(text)
1660:     if not cleaned:
1661:         return ""
1662:     try:
1663:         from nexus_tools.security_guard import redact_secrets
1664: 
1665:         cleaned = redact_secrets(cleaned)
1666:     except Exception as exc:
1667:         logger.error("Bridge redact_secrets failed: %s", exc, exc_info=True)
1668:     return cleaned
1669: 
1670: 
1671: class OverlayState(_enum.Enum):
1672:     """Enum of the five ring states — single source of truth for state values."""
1673: 
1674:     IDLE = "idle"
1675:     LISTENING = "listening"
1676:     THINKING = "thinking"
1677:     SPEAKING = "speaking"
1678:     ERROR = "error"
1679: 
1680: 
1681: @lru_cache(maxsize=1)
1682: def get_overlay_integration() -> OverlayIntegration:
1683:     """Get or create the OverlayIntegration singleton."""
1684:     return OverlayIntegration()
````
