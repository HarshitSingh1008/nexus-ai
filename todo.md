# Task: Fix boot/runtime errors from NEXUS AI startup log

- [x] Diagnose Ollama connection failures ("All connection attempts failed" on port 11434)
      — Ollama server was not running at boot; added `_ensure_ollama_running()` auto-start in main.py Step 3.5
- [x] Fix browser_ghost Playwright error (chromium executable missing)
      — venv playwright 1.61 expects chromium-1228; ran `python -m playwright install chromium`; navigate test passed
- [x] Fix overlay `runpy` RuntimeWarning (`nexus_overlay.overlay_process` in sys.modules)
      — nexus_overlay/__init__.py now uses PEP 562 lazy imports; warning gone
- [x] Verify fixes (re-run health checks / relevant tests)
