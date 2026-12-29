# -*- mode: python ; coding: utf-8 -*-
from pathlib import Path
from PyInstaller.utils.hooks import collect_data_files, collect_submodules

ROOT = Path(SPECPATH)

datas = []
frontend_dist = ROOT / 'frontend' / 'dist'
if frontend_dist.exists():
    datas.append((str(frontend_dist), 'frontend/dist'))

tools_dir = ROOT / 'nexus_tools' / 'tools'
if tools_dir.exists():
    datas.append((str(tools_dir), 'nexus_tools/tools'))

toml_file = ROOT / 'nexus.toml'
if toml_file.exists():
    datas.append((str(toml_file), '.'))

mcp_example_file = ROOT / 'mcp_servers.example.json'
if mcp_example_file.exists():
    datas.append((str(mcp_example_file), '.'))

datas += collect_data_files('google.genai')

hiddenimports = [
    'nexus_brain.live_session',
    'nexus_brain.live_config',
    'nexus_brain.live_audio',
    'nexus_brain.live_vision',
    'nexus_brain.hydra_pool',
    'nexus_brain.llm_providers',
    'nexus_brain.llm_router',
    'onnxruntime',
    'onnxruntime.capi.onnxruntime_pybind11_state',
    'nexus_ui.webview_app',
    'nexus_overlay.core_integration',
    'nexus_overlay.control_handlers',
    'nexus_overlay.voice_input',
    'nexus_overlay.websocket_server',
    'nexus_overlay.audio_tap',
    'nexus_overlay.config',
    'nexus_brain.scheduler',
    'nexus_brain.loop_guard',
    'nexus_brain.task_kernel',
    'nexus_brain.watchers',
    'nexus_brain.superhuman_controller',
    'nexus_brain.computer_use',
    'nexus_brain.routine_compiler',
    'nexus_brain.six_clocks',
    'nexus_ui.canvas_overlay',
    'nexus_tools.observation_diff',
    'nexus_tools.live_sandbox',
    'nexus_tools.tools.t42_task_runner',
    'nexus.mcp_server',
    'nexus.bench_runner',
    'nexus_brain.reflex_router',
    'nexus_brain.focus_guard',
    'nexus_brain.chief_of_staff',
    'nexus_brain.complexity',
    'nexus_brain.app_tracker',
    'nexus_brain.approval_store',
    'nexus_brain.action_policy',
    'nexus_memory.bm25_index',
    'nexus_memory.memory_store',
    'nexus_memory.vector_store',
    'nexus_audio.voiceprint',
    'nexus_memory.knowledge_graph',
    'nexus_memory.fact_extractor',
    'nexus_memory.user_profile',
    'nexus_tools.security_guard',
    'nexus_tools.mcp_client',
    'nexus_tools.mcp_catalog',
    'nexus_tools.mcp_hub',
    'nexus_brain.checkpoint_worker',
    'nexus_brain.completion_verifier',
    'nexus_brain.thinking_executor',
    'nexus_tools.screen_probe',
    'nexus_tools.win_driver',
    'nexus_tools.win_driver.errors',
    'nexus_tools.win_driver.mouse',
    'nexus_tools.win_driver.keyboard',
    'nexus_tools.win_driver.clipboard',
    'nexus_tools.win_driver.uia_actions',
    'nexus_tools.win_driver.creative_actions',
    'nexus_tools.win_driver.vision',
    'nexus_tools.brain_steer',
    'nexus_ui.overlay_renderer',
    'nexus_overlay.phone_remote',
    'nexus_tools.uia_worker',
    'nexus_tools.automation_guard',
    'httpx',
    'ddgs',
    'webview',
    'bottle',
    'proxy_tools',
    'websockets',
    'sounddevice',
    'screeninfo',
    'requests',
    'urllib3',
    'charset_normalizer',
    'idna',
    'certifi',
    'webrtcvad',
    'tiktoken_ext',
    'tiktoken_ext.openai_public',
    'sherpa_onnx',
    'kokoro_onnx',
    'comtypes',
    'comtypes.client',
    'comtypes.gen',
    'pyautogui',
    'pyscreeze',
    'pytweening',
    'mouseinfo',
    'pymsgbox',
    'pygetwindow',
    'pyrect',
    'pyperclip',
    'PIL',
    'PIL.Image',
    'PIL.ImageGrab',
    'win32com',
    'win32com.client',
    'pythoncom',
    'pywintypes',
    'dotenv',
]
try:
    datas += collect_dynamic_libs('sherpa_onnx')
    datas += collect_dynamic_libs('kokoro_onnx')
except Exception:
    pass
_no_tests = lambda name: ".tests" not in name and not name.endswith(".tests") and ".test_" not in name
hiddenimports += collect_submodules('google.genai', filter=_no_tests)
hiddenimports += collect_submodules('mcp', filter=_no_tests)

a = Analysis(
    ['main.py'],
    pathex=[str(ROOT)],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[str(ROOT / 'pyinstaller_hooks')],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        'faster_whisper', 'ctranslate2', 'av', 'huggingface_hub', 'tokenizers',
        'IPython', 'jupyter',
        'chromadb', 'sentence_transformers', 'pygame', 'pydub',
        'edge_tts', 'pvporcupine', 'pvrecorder',
        'torch', 'tensorflow', 'scipy', 'sklearn', 'pandas', 'transformers',
        'psycopg2', 'psycopg2_binary', 'asyncpg', 'sqlalchemy', 'alembic',
        'fastapi', 'uvicorn', 'starlette', 'stripe',
        'nexus_cloud_backend', 'nexus_enterprise', 'nexus_billing',
        'langchain', 'langgraph', 'langchain_core', 'langchain_groq', 'langchain_openai',
        'customtkinter', 'tkinter', 'matplotlib', 'docx', 'pptx', 'openpyxl',
        'pypdf2', 'pytesseract', 'plyer', 'click', 'aiohttp',
        'beautifulsoup4', 'readability_lxml', 'posthog',
        'pytest', '_pytest', 'pluggy', 'iniconfig', 'py', 'google.genai.tests',
    ],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='NexusAI',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='NexusAI',
)
