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

datas += collect_data_files('chromadb')
datas += collect_data_files('google.genai')

hiddenimports = [
    'nexus_brain.live_session',
    'onnxruntime',
    'onnxruntime.capi.onnxruntime_pybind11_state',
    'nexus_ui.webview_app',
    'nexus_overlay.core_integration',
    'nexus_overlay.websocket_server',
    'nexus_overlay.audio_tap',
    'nexus_overlay.config',
    'nexus_brain.scheduler',
    'nexus_brain.loop_guard',
    'nexus_brain.reflex_router',
    'nexus_brain.focus_guard',
    'nexus_brain.chief_of_staff',
    'nexus_brain.complexity',
    'nexus_brain.app_tracker',
    'nexus_brain.approval_store',
    'nexus_brain.action_policy',
    'nexus_memory.bm25_index',
    'nexus_memory.knowledge_graph',
    'nexus_memory.fact_extractor',
    'nexus_memory.user_profile',
    'nexus_tools.security_guard',
    'nexus_tools.mcp_client',
    'nexus_tools.screen_probe',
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
    'edge_tts',
    'pygame',
    'faster_whisper',
    'ctranslate2',
    'webrtcvad',
    'tiktoken_ext',
    'tiktoken_ext.openai_public',
    'chromadb.api.segment',
    'chromadb.db.impl.sqlite',
    'chromadb.db.impl.sqlite_pool',
    'chromadb.db.mixins.embeddings_queue',
    'chromadb.db.mixins.sysdb',
    'chromadb.ingest.impl',
    'chromadb.ingest.impl.simple_policy',
    'chromadb.ingest.impl.utils',
    'chromadb.segment.impl.manager.local',
    'chromadb.segment.impl.metadata.sqlite',
    'chromadb.segment.impl.vector.batch',
    'chromadb.segment.impl.vector.brute_force_index',
    'chromadb.segment.impl.vector.hnsw_params',
    'chromadb.segment.impl.vector.local_hnsw',
    'chromadb.segment.impl.vector.local_persistent_hnsw',
]
hiddenimports += collect_submodules('chromadb')
hiddenimports += collect_submodules('google.genai')
hiddenimports += collect_submodules('mcp')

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
        'torch', 'tensorflow', 'scipy', 'sklearn', 'pandas', 'transformers',
        'psycopg2', 'psycopg2_binary', 'asyncpg', 'sqlalchemy', 'alembic',
        'fastapi', 'uvicorn', 'starlette', 'stripe',
        'nexus_cloud_backend', 'nexus_enterprise', 'nexus_billing',
        'langchain', 'langgraph', 'langchain_core', 'langchain_groq', 'langchain_openai',
        'customtkinter', 'tkinter', 'matplotlib', 'docx', 'pptx', 'openpyxl',
        'pypdf2', 'pytesseract', 'plyer', 'click', 'aiohttp',
        'beautifulsoup4', 'readability_lxml', 'posthog', 'python_dotenv',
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
