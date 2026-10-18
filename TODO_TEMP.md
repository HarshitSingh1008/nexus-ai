# Temporary To-Do List for Nexus AI Fixes
Date: 2026-10-18

## Task: Fix the .exe crashes and test properly
User request: "every time i want to open nexus ai , i have to go to vs code , open the direwctory , type python main.py , make it so that i can launch it like every other app through its .exe"
Then later: "the app crashes whenever i open it , fix it , run some test cases to see if its working properly or not , and some mcp are failing fix them first , also create a temporary detailed to do list for all these tasks and keep it updated at all times so i can track your progress"

## Current Status
- Built .exe with PyInstaller (onedir) - dist/NexusAI/
- Copied to Desktop and Start Menu
- EXE crashes on launch due to missing onnxruntime in bundled package
- Need to debug and fix all crashes
- Need to test properly
- MCPs failing - need to fix first

## Detailed Tasks

### 1. Fix PyInstaller bundle (CRITICAL - app crashes)
- [x] Identify crash cause: ModuleNotFoundError: No module named 'onnxruntime' in chromadb default embedding
- [x] Update NexusAI.spec to include onnxruntime hiddenimports
- [ ] Rebuild with updated spec and verify onnxruntime is bundled
- [ ] Test the built .exe to see if it launches without crashing
- [ ] If still crashing, debug and fix next issue
- [ ] Also check for other missing deps (sentence-transformers, chromadb, etc.)

### 2. Fix MCP failures (PRIORITY)
- [ ] Check which MCPs are failing - look in opencode config, error logs
- [ ] Fix MCP configuration/issues
- [ ] Test MCPs work correctly

### 3. Investigate app behavior after launch
- [ ] Test if app boots to UI (overlay/HUD/headless)
- [ ] Check for tkinter/customtkinter issues in bundled app
- [ ] Check for pywebview/websocket issues
- [ ] Fix any runtime issues in bundled environment

### 4. Run test cases
- [ ] Create/run basic smoke tests
- [ ] Test core functionality
- [ ] Verify UI launches properly
- [ ] Test with different UI modes (--ui-mode overlay/hud/headless)

### 5. Finalize .exe distribution
- [ ] Build clean .exe (consider --onefile or --onedir - both work)
- [ ] Create proper shortcut
- [ ] Test launching from Desktop/Start Menu
- [ ] Document any known issues

## Notes
- Keep updating this file as tasks progress/completed
- Focus on fixing crash first, then MCPs, then testing
- The bundled exe needs all deps - onnxruntime is needed by chromadb's default embedding
