This file is a merged representation of a subset of the codebase, containing files not matching ignore patterns, combined into a single document by Repomix.
The content has been processed where content has been compressed (code blocks are separated by ⋮---- delimiter).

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
- Files matching these patterns are excluded: venv/**, dist/**, build/**, frontend/node_modules/**, frontend/dist/**, frontend/package-lock.json, tests/**, nexus-ai-*.md, dead_code_map.md, *.txt, *.log, *.db, *.pyc, __pycache__/**, .freebuff/**
- Files matching patterns in .gitignore are excluded
- Files matching default ignore patterns are excluded
- Content has been compressed - code blocks are separated by ⋮---- delimiter
- Files are sorted by Git change count (files with more changes are at the bottom)

# Directory Structure
````
.github/
  ISSUE_TEMPLATE/
    bug_report.md
    feature_request.md
  workflows/
    ci.yml
    release.yml
    security-scan.yml
.opencode/
  TODO.md
extras/
  cloud_saas/
    nexus_billing/
      __init__.py
      billing_client.py
      license_manager.py
      offline_grace.py
      tier_gate.py
      usage_metering.py
    nexus_cloud_backend/
      admin/
        __init__.py
        analytics_api.py
      auth/
        __init__.py
        models.py
        routes.py
      billing/
        __init__.py
        customer_portal.py
        license_issuer.py
        paddle_webhooks.py
        provider.py
        stripe_webhooks.py
      core/
        __init__.py
        config.py
        security.py
      db/
        migrations/
          README.md
        __init__.py
        models.py
        session.py
      marketplace/
        __init__.py
        plugin_payouts.py
        workflow_payouts.py
      tests/
        __init__.py
        test_provider.py
      __init__.py
      Dockerfile
      main.py
      requirements.txt
    nexus_enterprise/
      __init__.py
      admin_cli.py
      audit_exporter.py
      policy_engine.py
      sso_handler.py
    tests/
      conftest.py
      test_billing.py
      test_cloud_security.py
      test_customer_portal.py
      test_license_issuer.py
      test_stripe_webhooks.py
    docker-compose.yml
    README.md
    requirements.txt
frontend/
  public/
    favicon.svg
    icons.svg
  src/
    bridge/
      ws.ts
    components/
      RingHUD.tsx
    config/
      hud.config.ts
    App.tsx
    index.css
    main.tsx
    types.ts
  .gitignore
  index.html
  package.json
  tsconfig.json
  vite.config.ts
nexus/
  __init__.py
  selftest.py
  server.py
nexus_audio/
  __init__.py
  audio_processor.py
  audio_utils.py
  capture.py
  tts_engine.py
  wake_word.py
nexus_brain/
  __init__.py
  agent_state.py
  app_tracker.py
  approval_store.py
  chief_of_staff.py
  complexity.py
  config_watcher.py
  context_builder.py
  conversation_summarizer.py
  events.py
  focus_guard.py
  intent_classifier.py
  learning_gate.py
  llm_router.py
  loop_guard.py
  middleware.py
  orchestrator.py
  persona.py
  playbook_engine.py
  proactive_engine.py
  reflex_router.py
  scheduler.py
  service_lifecycle.py
  skill_catalog.py
  skill_discovery.py
  skill_engine.py
  task_planner.py
  telemetry.py
  testable_singleton.py
  timing.py
  token_counter.py
  walkthrough_store.py
  workflow_compiler.py
nexus_cli/
  __init__.py
  cli.py
  installer.py
nexus_config/
  __init__.py
  audit_logger.py
  crash_reporter.py
  hardware.py
  health_check.py
  metrics.py
  runtime_spec.py
  settings.py
nexus_memory/
  __init__.py
  bm25_index.py
  fact_extractor.py
  knowledge_graph.py
  memory_compressor.py
  memory_manager.py
  session_context.py
  user_profile.py
  vector_store.py
nexus_overlay/
  __init__.py
  audio_tap.py
  config.py
  core_integration.py
  README.md
  websocket_server.py
nexus_plugins/
  __init__.py
  calendar_plugin.py
  email_plugin.py
  github_plugin.py
  jira_plugin.py
  notion_plugin.py
  plugin_base.py
  slack_plugin.py
  telegram_channel.py
nexus_tools/
  tools/
    __init__.py
    t01_system_command.py
    t02_file_manager.py
    t03_web_search.py
    t04_web_fetch.py
    t05_browser_ghost.py
    t06_desktop_automation.py
    t07_python_interpreter.py
    t08_document_builder.py
    t09_pdf_reader.py
    t10_window_manager.py
    t11_clipboard_manager.py
    t12_local_vector_db.py
    t13_system_monitor.py
    t14_code_editor_control.py
    t15_email_client.py
    t16_workflow_macro.py
    t17_image_processor.py
    t18_data_analyzer.py
    t19_process_manager.py
    t20_notification_sender.py
    t21_calendar_manager.py
    t22_git_operations.py
    t23_open_application.py
    t24_web_manager.py
    t26_scheduler.py
    t27_mcp_bridge.py
    t28_http_request.py
    t29_apply_patch.py
    t30_db_query.py
    t31_skill_loader.py
    t32_screen_probe.py
    t33_walkthrough.py
    t34_focus_guard.py
    t35_chief_of_staff.py
    t36_capability_synthesizer.py
    t37_think.py
    t38_knowledge_graph.py
    t39_device_control.py
    t40_approval_guard.py
    t41_security_recon.py
  __init__.py
  api_discovery.py
  capability_synthesizer.py
  mcp_client.py
  rate_limiter.py
  registry.py
  screen_probe.py
  secure_sandbox.py
  security_guard.py
  tool_retriever.py
  tool_validator.py
nexus_ui/
  __init__.py
  animation_engine.py
  custom_hud.py
  dag_visualizer.py
  notification_manager.py
  onboarding.py
  theme_engine.py
  tray_launcher.py
  webview_app.py
pyinstaller_hooks/
  hook-webrtcvad.py
.env.example
.env.ollama
.gitignore
.pre-commit-config.yaml
CHANGELOG.md
CONTRIBUTING.md
Dockerfile
Fix-FlashingWindow.ps1
LAW_X_Presence_Telemetry_Addendum.md
LICENSE
main.py
Makefile
nexus.toml
NexusAI.spec
OLLAMA_SETUP.md
pyproject.toml
README.md
scaffold_manifest.json
setup.py
start-nexus.bat
todo.md
verify_ollama.py
````

# Files

## File: pyinstaller_hooks/hook-webrtcvad.py
````python
datas = []
⋮----
datas = copy_metadata(dist_name)
````

## File: .github/ISSUE_TEMPLATE/bug_report.md
````markdown
# Bug Report

Bug report template
````

## File: .github/ISSUE_TEMPLATE/feature_request.md
````markdown
# Feature Request

Feature request template
````

## File: .opencode/TODO.md
````markdown
# TODO

## Context
- Working dir: E:\Codes\nexus-ai
- User wants: rebuild UI as TypeScript+React+Vite with pywebview, integrate three.js ring HUD, fix tool-call leakage at bridge (not frontend), extend existing WS bridge (ws://127.0.0.1:8765/nexus/overlay). Existing overlay=pywebview+Canvas2D default; CTk HUD separate.
- Leak confirmed at orchestrator.py:562-586 (stream_mode="values", non-`{`-prefixed content forwarded as deltas).
- Bridge needs to emit `{"type":"message","role":"user"|"assistant","text":"..."}` (final only) and accept `{"type":"user_input","text":"..."}`; keep `state`/`audio`.
- Ring HUD target: three.js r160+ + EffectComposer + RenderPass + UnrealBloomPass + OutputPass. 2D SVG overlay for bars+status. Choreography mirrors overlay.html.
- Restrictions: UI only scope; don't fix latency/Notepad/mic; don't touch unrelated git changes; ask before large refactors; test-and-verify before done.

## Detailed Plan
- [x] Create `frontend/` Vite+React+TS project; add deps (three@0.170, postprocessing@6.37, react/react-dom, vite/@vitejs/plugin-react, typescript). Fixed TS/build issues.
- [x] Implement `frontend/src/bridge/ws.ts` (message types, reconnect, heartbeat, sendUserInput).
- [x] Implement `frontend/src/components/RingHUD.tsx` (three.js scene + bloom + particles + 2D bars/status).
- [x] Implement `frontend/src/App.tsx` (chat panel, input, draggable region CSS; renders only `message` events). 
- [ ] Python bridge: extend `nexus_overlay/websocket_server.py` to accept `user_input` (and `input` compat), add `send_message(role, text)`, extend `OverlayMessage` to support `message` type. 
- [ ] `nexus_overlay/core_integration.py`: subscribe to EventBus `ASSISTANT_TEXT_FINAL` and `USER_MESSAGE` (broadcast via WS `message`), publish `UserMessage` on overlay input. Filter assistant text at bridge? For FINAL events, sanitize using `custom_hud._LEAK_PATTERNS` style (reject if starts with `{`, matches tool markers, ```tool```, Thought:/Action:/Observation:, function call JSON). Only forward FINAL clean text. 
- [ ] Sanitize function: add `_sanitize_for_chat` in core_integration (or websocket_server) and apply to assistant final before sending.
- [ ] Add `nexus_ui/webview_app.py` (pywebview entry) that serves Vite build in prod or dev server in dev (http://localhost:5173). Add optional `--dev` flag.
- [ ] Update `main.py`: add `--ui-mode web` (or repurpose `overlay` to use webview_app) to spawn webview_app; keep `--ui-mode hud` intact. Make web the default? User chose: new TS default, keep CTk hud intact, delete old overlay files. So set `web` as default (or change `overlay` mode to use webview_app).
- [ ] Delete old overlay files: `nexus_overlay/assets/overlay.html`, `nexus_overlay/overlay_process.py` (legacy Canvas2D pywebview host). 
- [ ] Update README to document frontend dev/build, bridge schema, deviations.
- [ ] Test & verify: `cd frontend && npm run build && npx tsc --noEmit`; relevant Python tests; ruff check; quick smoke.

## Key changes (from subagent analysis)
- WS server: add `send_message` (broadcast), accept `user_input` in `_handle_incoming_message`. Extend `OverlayMessage.to_json` for `message`.
- Core integration: subscribe to EventBus on init; on `ASSISTANT_TEXT_FINAL` sanitize and `send_message("assistant", ...)`; on `USER_MESSAGE` `send_message("user", ...)`; in `_process_text_input` publish `UserMessage` before running.
- Filtering (leak): apply sanitization to assistant FINAL only at bridge (not frontend). Reuse regex patterns similar to `custom_hud._LEAK_PATTERNS`. Reject empty after cleaning. Also avoid forwarding if text looks like tool JSON.

## Questions answered
1. UI direction: New TS default, keep CTk hud intact, delete old overlay files.
2. Bridge: Extend existing (nexus_overlay/websocket_server.py + core_integration.py).
````

## File: extras/cloud_saas/nexus_billing/__init__.py
````python
"""
NEXUS AI v4.0 — Billing & Licensing Module (Client-Side)

Offline-first license validation, tier gating, usage metering, and
communication with the NEXUS Cloud billing backend.

Architecture:
  - LicenseManager: Ed25519-signed license token verification (air-gapped safe)
  - @requires_tier decorator: feature/tool-level entitlement enforcement
  - UsageMetering: local free-tier task counter (advisory/UX only)
  - BillingClient: communicates with cloud backend for checkout/portal/refresh
  - OfflineGrace: grace-period messaging surfaced to the HUD
"""
⋮----
__all__ = [
````

## File: extras/cloud_saas/nexus_billing/billing_client.py
````python
"""
nexus_billing/billing_client.py

Client-side communication with the NEXUS Cloud billing backend.

Handles:
  - Fetching a checkout link for upgrades
  - Fetching the customer portal link for managing subscriptions
  - Silent background license token refresh
  - Graceful offline fallback (no crash if backend is unreachable)
"""
⋮----
logger = logging.getLogger("nexus.billing_client")
⋮----
# Default cloud backend URL — override via settings or env
DEFAULT_CLOUD_URL = "https://api.nexus-ai.dev"
⋮----
@dataclass
class BillingResponse
⋮----
success: bool
data: Optional[dict] = None
error: Optional[str] = None
⋮----
class BillingClient
⋮----
"""HTTP client for the NEXUS Cloud billing backend.

    All methods are safe to call offline — network errors return a BillingResponse
    with success=False and a descriptive error, never raise.
    """
⋮----
def __init__(self)
⋮----
self._timeout = 10  # seconds
⋮----
def _request(self, endpoint: str, method: str = "GET", body: Optional[dict] = None) -> BillingResponse
⋮----
"""Make an HTTP request to the cloud backend.

        Args:
            endpoint: API path (e.g., "/v1/checkout").
            method: HTTP method.
            body: Optional JSON body for POST requests.

        Returns:
            BillingResponse with parsed JSON data or error.
        """
url = f"{self._cloud_url}{endpoint}"
headers = {
⋮----
data = None
⋮----
data = json.dumps(body).encode("utf-8")
⋮----
req = Request(url, data=data, headers=headers, method=method)
⋮----
response_data = json.loads(resp.read().decode("utf-8"))
⋮----
def get_checkout_url(self, tier: str, return_url: str) -> BillingResponse
⋮----
"""Get a hosted checkout URL for upgrading to a paid tier.

        Args:
            tier: The target tier ("personal_pro", "team", "enterprise").
            return_url: URL to redirect to after checkout.

        Returns:
            BillingResponse with {"url": "https://..."} on success.
        """
⋮----
def get_portal_url(self, return_url: str) -> BillingResponse
⋮----
"""Get the customer billing portal URL (manage subscription, cancel, etc.).

        Args:
            return_url: URL to redirect to after portal session.

        Returns:
            BillingResponse with {"url": "https://..."} on success.
        """
⋮----
def refresh_license(self) -> BillingResponse
⋮----
"""Silently refresh the license token from the backend.

        Called periodically by the background services thread. If successful,
        installs the new token via LicenseManager.install_token().

        Returns:
            BillingResponse indicating success/failure.
        """
response = self._request("/v1/license/refresh", method="GET")
⋮----
lm = get_license_manager()
⋮----
def get_usage_sync(self, tasks_completed: int) -> BillingResponse
⋮----
"""Sync local usage counter to the backend (advisory only per LAW B5).

        Args:
            tasks_completed: Number of tasks completed this month.

        Returns:
            BillingResponse indicating success/failure.
        """
⋮----
_client_instance: Optional[BillingClient] = None
⋮----
def get_billing_client() -> BillingClient
⋮----
_client_instance = BillingClient()
````

## File: extras/cloud_saas/nexus_billing/license_manager.py
````python
"""
nexus_billing/license_manager.py

Offline-first license validation for NEXUS AI.

Design goal: a paying Enterprise customer running fully air-gapped (the Tier 4
promise in the core NEXUS AI prompt) must be able to prove their entitlement
WITHOUT any network call. A Personal Pro / Team customer who is online gets a
periodic silent refresh so cancellations/refunds propagate within days.

Cryptographic model:
  - The billing backend holds an Ed25519 PRIVATE key. Never shipped to any client.
  - The corresponding Ed25519 PUBLIC key is embedded as a constant below and
    shipped inside every desktop install.
  - At checkout/renewal the backend issues a small signed JSON payload (a
    LicenseToken) containing tier, seats, feature flags, issue time, and
    expiry. The client verifies the signature locally.
"""
⋮----
# ─── PUBLIC KEY (safe to embed — this only lets us VERIFY, never issue) ──────
# Generate the keypair once, server-side only:
#   openssl genpkey -algorithm ed25519 -out license_signing_private.pem
#   openssl pkey -in license_signing_private.pem -pubout -out license_signing_public.pem
# The private key NEVER leaves the billing backend's secrets manager.
NEXUS_LICENSE_PUBLIC_KEY_B64 = "HI2kKg90OQtTNpB50n1jJbH/O0NnpGcAY87h29/xFKc="
⋮----
LICENSE_CACHE_PATH = APP_ROOT / "license.json"
⋮----
Tier = Literal["free", "personal_pro", "team", "enterprise"]
⋮----
# LAW B2 — grace period before a lapsed/unreachable license soft-downgrades.
GRACE_PERIOD_DAYS: dict[str, int] = {
⋮----
"enterprise": 90,   # air-gapped: long grace, manual refresh via admin_cli
⋮----
@dataclass
class LicenseToken
⋮----
user_id: str
org_id: Optional[str]
tier: Tier
seats: int
features: List[str]
issued_at: str        # ISO 8601
expires_at: str        # ISO 8601 — subscription period end, not license permanence
signature: str          # base64 Ed25519 signature over the canonical payload
⋮----
def _canonical_payload(token: LicenseToken) -> bytes
⋮----
"""Deterministic bytes for everything EXCEPT the signature. Field order and
    formatting here must exactly match what the backend signs (Section 6.1's
    counterpart in license_issuer.py)."""
payload = {
⋮----
def verify_license_signature(token: LicenseToken) -> bool
⋮----
"""Verify the Ed25519 signature entirely offline. No network call.
    Returns False on any malformed input rather than raising — callers must
    treat False as 'fall back to free tier', never crash the app."""
⋮----
public_key = Ed25519PublicKey.from_public_bytes(
⋮----
class LicenseManager
⋮----
"""Loads, verifies, and caches the active license. Read path is safe from
    any thread; refresh/write happens on the background services thread
    (Thread 3 per the core NEXUS AI Section 2.4 thread plan), never the UI
    thread."""
⋮----
def __init__(self)
⋮----
def _load_from_disk(self) -> None
⋮----
raw = json.loads(LICENSE_CACHE_PATH.read_text(encoding="utf-8"))
token = LicenseToken(**raw)
⋮----
def install_token(self, raw_token_json: str) -> bool
⋮----
"""Called by the onboarding wizard or `nexus license activate <file>`.
        Validates BEFORE writing to disk — never persist an unverifiable token."""
⋮----
token = LicenseToken(**json.loads(raw_token_json))
⋮----
def current_tier(self) -> Tier
⋮----
"""The single source of truth every tool-gate and UI feature flag
        must call. NEVER read settings.TIER directly for entitlement
        decisions — that field is a display cache, not the trust boundary
        (LAW B1)."""
⋮----
expires_at = datetime.fromisoformat(self._cached_token.expires_at)
grace_days = GRACE_PERIOD_DAYS.get(self._cached_token.tier, 0)
hard_cutoff = expires_at + timedelta(days=grace_days)
⋮----
# Past subscription end AND past grace period: soft-downgrade.
# Never delete synthesized tools, memory, or workflows (LAW B2) —
# only gate tier-restricted features going forward.
⋮----
def has_feature(self, feature_name: str) -> bool
⋮----
def days_until_hard_cutoff(self) -> Optional[int]
⋮----
"""Used by the HUD to show a friendly 'renew within N days' banner."""
⋮----
remaining = (expires_at + timedelta(days=grace_days) - datetime.now(timezone.utc)).days
⋮----
def get_token_info(self) -> Optional[dict]
⋮----
"""Return the current token info for display/debug purposes.
        Never use this for entitlement decisions — always call current_tier()."""
⋮----
_manager: Optional[LicenseManager] = None
⋮----
def get_license_manager() -> LicenseManager
⋮----
_manager = LicenseManager()
````

## File: extras/cloud_saas/nexus_billing/offline_grace.py
````python
"""
nexus_billing/offline_grace.py

Grace-period messaging surfaced to the HUD and CLI.

Provides user-facing messages about the current license state:
  - Days remaining before hard cutoff (grace period)
  - Friendly upgrade prompts
  - Expiration warnings
"""
⋮----
class OfflineGrace
⋮----
"""Generates user-facing messages about license state for the HUD and CLI."""
⋮----
def __init__(self)
⋮----
def get_status_message(self) -> Tuple[str, str]
⋮----
"""Get the current license status message and severity.

        Returns:
            (message: str, severity: str) where severity is one of:
            "success", "warning", "critical", "info"
        """
token_info = self._license_manager.get_token_info()
tier = self._license_manager.current_tier()
⋮----
# Check if there's a lapsed paid license
⋮----
days = self._license_manager.days_until_hard_cutoff() or 0
⋮----
days = self._license_manager.days_until_hard_cutoff()
⋮----
def get_hud_banner(self) -> Optional[str]
⋮----
"""Get a short banner for the HUD, or None if no banner is needed.

        Returns:
            A short message string, or None for no banner.
        """
⋮----
return None  # No banner needed for healthy states
⋮----
def get_upgrade_url(self) -> Optional[str]
⋮----
"""Get the upgrade URL if the user is not on a paid tier or is downgraded.

        Returns:
            URL string or None if already on a paid tier.
        """
⋮----
@staticmethod
    def _tier_name(tier: str) -> str
⋮----
names = {
````

## File: extras/cloud_saas/nexus_billing/tier_gate.py
````python
"""
nexus_billing/tier_gate.py

Tier-gating decorator for tools and features.

Usage:
    @requires_tier("personal_pro")
    @tool
    def sync_memory_to_cloud(...) -> str:
        ...

The decorator enforces LAW B1: never trust the client for entitlement.
Every gated call re-derives the current tier from the signed LicenseToken
via get_license_manager().current_tier().
"""
⋮----
# Tier ranking for comparison. Higher index = higher privilege.
TIER_RANK = {"free": 0, "personal_pro": 1, "team": 2, "enterprise": 3}
⋮----
def requires_tier(minimum_tier: str)
⋮----
"""Decorator that gates a tool or function behind a minimum subscription tier.

    Args:
        minimum_tier: The minimum tier required ("free", "personal_pro", "team", "enterprise").

    Returns:
        A decorator that wraps the function with entitlement checking.

    The wrapped function returns a JSON dict with the standard NEXUS plugin
    contract (matching v4.0 LAW 5):
        {"success": bool, "result": any, "error": str|null}
    """
def decorator(func)
⋮----
@wraps(func)
        def wrapper(*args, **kwargs)
⋮----
current = get_license_manager().current_tier()
⋮----
def check_tier_access(minimum_tier: str) -> tuple[bool, Optional[str]]
⋮----
"""Programmatic tier check (non-decorator) for use in service-layer code.

    Args:
        minimum_tier: The minimum tier required.

    Returns:
        (allowed: bool, error_message: Optional[str])
    """
⋮----
def _tier_display_name(tier: str) -> str
⋮----
"""Convert internal tier name to a user-facing display string."""
names = {
````

## File: extras/cloud_saas/nexus_billing/usage_metering.py
````python
"""
nexus_billing/usage_metering.py

Free-tier task counter. Per LAW B5, this LOCAL count is advisory/UX only —
it lets a free-tier user see "72 / 100 tasks used this month" with zero
network latency. Anything that actually affects billing is reconciled
server-side, never trusted from this file alone, since a modified client
could report anything.
"""
⋮----
USAGE_PATH = APP_ROOT / "usage_counter.json"
FREE_TIER_MONTHLY_LIMIT = 100
⋮----
@dataclass
class UsageCounter
⋮----
month_key: str       # "2026-07"
tasks_completed: int
⋮----
def _current_month_key() -> str
⋮----
now = datetime.now(timezone.utc)
⋮----
def _load() -> UsageCounter
⋮----
data = json.loads(USAGE_PATH.read_text(encoding="utf-8"))
counter = UsageCounter(**data)
⋮----
def _save(counter: UsageCounter) -> None
⋮----
"""Atomic write — matches the Section 2.5 atomic-rename pattern from the
    core NEXUS AI prompt. Never corrupt this file mid-task."""
tmp_path = USAGE_PATH.with_suffix(".tmp")
⋮----
class UsageMetering
⋮----
"""Local usage metering for the free tier.

    Thread-safe for single-process access. The counter is reset monthly.
    """
⋮----
def __init__(self)
⋮----
def increment_and_check(self, tier: str) -> Tuple[bool, int, int]
⋮----
"""Call once per completed agent task.

        Args:
            tier: The current tier from LicenseManager.current_tier().

        Returns:
            (allowed, used, limit). limit is -1 for unlimited tiers (Pro+).
        """
⋮----
counter = _load()
⋮----
def current_usage(self) -> Tuple[int, int]
⋮----
"""Get current usage stats without incrementing.

        Returns:
            (tasks_completed_this_month, monthly_limit)
        """
⋮----
def reset_counter(self) -> None
⋮----
"""Force-reset the monthly counter. Used for testing or manual admin."""
counter = UsageCounter(month_key=_current_month_key(), tasks_completed=0)
⋮----
# Module-level convenience function matching the spec's API
_metering_instance: Optional[UsageMetering] = None
⋮----
def increment_and_check(tier: str) -> Tuple[bool, int, int]
⋮----
"""Module-level convenience: call once per completed agent task.

    Args:
        tier: The current tier from LicenseManager.current_tier().

    Returns:
        (allowed, used, limit). limit is -1 for unlimited tiers.
    """
⋮----
_metering_instance = UsageMetering()
````

## File: extras/cloud_saas/nexus_cloud_backend/admin/__init__.py
````python

````

## File: extras/cloud_saas/nexus_cloud_backend/admin/analytics_api.py
````python
"""
nexus_cloud_backend/admin/analytics_api.py

Admin analytics dashboard API.

Feeds the metrics from v4.0 Section 1.5 into a dashboard:
  - Active users (free vs paid)
  - Monthly Recurring Revenue (MRR)
  - Subscription counts by tier
  - Task completion counts
  - Marketplace sales

All endpoints use real SQLAlchemy queries against the database.
"""
⋮----
logger = logging.getLogger("nexus.cloud.admin")
⋮----
router = APIRouter(prefix="/admin", tags=["admin"])
⋮----
"""Get the admin dashboard overview metrics.

    Returns:
        Dict with active users, MRR, subscription counts, and task metrics.
    """
now = datetime.now(timezone.utc)
month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
⋮----
# Total active users
result = await db.execute(
total_users = result.scalar() or 0
⋮----
# Subscription counts by tier
⋮----
sub_counts = {row[0].value if hasattr(row[0], 'value') else row[0]: row[1] for row in result.all()}
⋮----
# Paid users count
paid_tiers = [TierEnum.personal_pro, TierEnum.team, TierEnum.enterprise]
⋮----
paid_users = result.scalar() or 0
free_users = total_users - paid_users
⋮----
# MRR (Monthly Recurring Revenue) — estimated from active subscriptions
# In production, this would use actual price IDs from the payment provider
# For now, use estimated prices per tier
tier_prices = {
⋮----
"personal_pro": 2900,  # $29/mo in cents
"team": 7900,          # $79/user/mo in cents
"enterprise": 29900,   # $299/user/mo in cents
⋮----
mrr = 0
⋮----
tier_enum = TierEnum(tier_str)
⋮----
count = result.scalar() or 0
⋮----
# Marketplace stats
result = await db.execute(select(func.count(PluginListing.id)))
plugin_count = result.scalar() or 0
⋮----
result = await db.execute(select(func.count(WorkflowListing.id)))
workflow_count = result.scalar() or 0
⋮----
marketplace_revenue = result.scalar() or 0
⋮----
"tasks_completed_total": 0,  # Requires task tracking integration
⋮----
"""Get revenue analytics for the specified period.

    Args:
        days: Number of days to look back (default 30, max 365).

    Returns:
        Revenue breakdown by source.
    """
cutoff = datetime.now(timezone.utc) - timedelta(days=days)
⋮----
# Active subscriptions by tier
⋮----
by_tier = {}
total_sub_revenue = 0
⋮----
revenue = count * price
⋮----
# Marketplace revenue in period
⋮----
plugin_revenue = result.scalar() or 0
⋮----
workflow_revenue = result.scalar() or 0
⋮----
marketplace_revenue = plugin_revenue + workflow_revenue
total_revenue = total_sub_revenue + marketplace_revenue
⋮----
"refunds_usd_cents": 0,  # Requires refund tracking
⋮----
"""Get subscription analytics including churn and lifetime value.

    Returns:
        Subscription metrics with churn rate and LTV estimates.
    """
⋮----
last_month_start = (month_start - timedelta(days=1)).replace(day=1)
⋮----
# Total active subscriptions
⋮----
total_active = result.scalar() or 0
⋮----
# New subscriptions this month
⋮----
new_this_month = result.scalar() or 0
⋮----
# Canceled this month
⋮----
canceled_this_month = result.scalar() or 0
⋮----
# Monthly churn rate
⋮----
subs_at_start = result.scalar() or 0
⋮----
churn_rate = 0.0
⋮----
churn_rate = round((canceled_this_month / subs_at_start) * 100, 2)
⋮----
# Estimated LTV
avg_revenue_per_sub = 2900  # $29/mo placeholder
⋮----
avg_lifetime_months = 1 / (churn_rate / 100)
estimated_ltv = int(avg_revenue_per_sub * avg_lifetime_months)
⋮----
estimated_ltv = avg_revenue_per_sub * 12  # Default 12 months
⋮----
# Upgrades/downgrades this month (tier changes)
# In production, track via subscription history table
upgrades = 0
downgrades = 0
⋮----
"""Get marketplace analytics.

    Returns:
        Plugin and workflow marketplace metrics.
    """
# Plugin stats
⋮----
plugin_listings = result.scalar() or 0
⋮----
plugin_downloads = result.scalar() or 0
⋮----
plugin_developers = result.scalar() or 0
⋮----
# Workflow stats
⋮----
workflow_listings = result.scalar() or 0
⋮----
workflow_downloads = result.scalar() or 0
⋮----
workflow_developers = result.scalar() or 0
````

## File: extras/cloud_saas/nexus_cloud_backend/auth/__init__.py
````python

````

## File: extras/cloud_saas/nexus_cloud_backend/auth/models.py
````python
"""
nexus_cloud_backend/auth/models.py

Pydantic models for auth request/response schemas.
"""
⋮----
class SignupRequest(BaseModel)
⋮----
email: EmailStr
password: Optional[str] = None
oauth_provider: Optional[str] = None
oauth_token: Optional[str] = None
⋮----
class LoginRequest(BaseModel)
⋮----
password: str
⋮----
class AuthResponse(BaseModel)
⋮----
access_token: str
token_type: str = "bearer"
user_id: str
email: str
⋮----
class UserProfileResponse(BaseModel)
⋮----
id: str
⋮----
tier: str = "free"
org_id: Optional[str] = None
telemetry_consent: bool = False
created_at: datetime
````

## File: extras/cloud_saas/nexus_cloud_backend/auth/routes.py
````python
"""
nexus_cloud_backend/auth/routes.py

Authentication endpoints: signup, login, OAuth2 callback, profile.
Enforces password hashing, DB user lookup, and JWT verification (fail-closed).
"""
⋮----
from jose import jwt  # type: ignore[no-redef]
⋮----
router = APIRouter(prefix="/auth", tags=["auth"])
⋮----
def _create_jwt(user_id: str, email: str) -> str
⋮----
"""Create a JWT access token."""
settings = get_settings()
secret = (settings.SECRET_KEY or "").strip()
⋮----
payload = {
⋮----
"""Create a new user account with salted scrypt password hash."""
⋮----
existing = await db.execute(select(User).where(User.email == request.email))
⋮----
user_id = str(uuid.uuid4())
user = User(
⋮----
token = _create_jwt(user_id, request.email)
⋮----
"""Authenticate a user with email and password against stored hash."""
result = await db.execute(select(User).where(User.email == request.email))
user = result.scalar_one_or_none()
⋮----
token = _create_jwt(user.id, user.email)
⋮----
"""Get the authenticated user's profile from a verified Bearer JWT."""
⋮----
raw_token = authorization[len("Bearer "):].strip()
⋮----
claims = verify_jwt_token(raw_token)
⋮----
user_id = claims.get("sub")
⋮----
result = await db.execute(select(User).where(User.id == user_id))
⋮----
sub_result = await db.execute(
sub = sub_result.scalar_one_or_none()
tier = sub.tier.value if sub and hasattr(sub.tier, "value") else "free"
⋮----
"""Exchange a Google OAuth2 authorization code and authenticate the verified user."""
⋮----
token_resp = await client.post(
⋮----
id_token = token_resp.json().get("id_token")
⋮----
info_resp = await client.get(
⋮----
info = info_resp.json()
⋮----
email = str(info["email"])
oauth_sub = str(info.get("sub", ""))
res = await db.execute(select(User).where(User.email == email))
user = res.scalar_one_or_none()
````

## File: extras/cloud_saas/nexus_cloud_backend/billing/__init__.py
````python

````

## File: extras/cloud_saas/nexus_cloud_backend/billing/customer_portal.py
````python
"""
nexus_cloud_backend/billing/customer_portal.py

Customer billing portal endpoints.

LAW B6: self-serve cancellation via a hosted billing portal, reachable in
two clicks from account settings. No retention gauntlet, no "call to cancel."

Uses the configured PaymentProvider to create real checkout and portal
sessions. Falls back to stub URLs when no provider keys are configured.
"""
⋮----
logger = logging.getLogger("nexus.cloud.billing.portal")
⋮----
router = APIRouter(prefix="/portal", tags=["billing"])
⋮----
class PortalRequest(BaseModel)
⋮----
return_url: str = "https://nexus-ai.dev/account"
⋮----
class CheckoutRequest(BaseModel)
⋮----
tier: str
⋮----
# Tier → Stripe Price ID mapping (built from settings)
def _get_price_id(tier: str) -> Optional[str]
⋮----
"""Get the Stripe Price ID for a given tier.

    Returns None if the tier is invalid or no price is configured.
    """
settings = get_settings()
price_map = {
# Try monthly first, then annual
⋮----
key = f"{tier}{suffix}"
⋮----
"""Create a hosted checkout session for upgrading to a paid tier.

    Args:
        tier: The target tier ("personal_pro", "team", "enterprise").
        return_url: URL to redirect to after checkout.

    Returns:
        {"url": "https://..."} for the hosted checkout page.

    In production, this:
      1. Looks up the user's Stripe/Paddle customer ID
      2. Maps the tier to a price ID
      3. Creates the checkout session via the payment provider
    """
# Validate tier
valid_tiers = {"personal_pro", "team", "enterprise"}
⋮----
# Get price ID
price_id = _get_price_id(request.tier)
⋮----
# No provider configured — return a stub URL for development
⋮----
# In production, look up the user's customer ID from the DB
# For now, create a checkout without a specific customer
⋮----
provider = get_provider()
session = provider.create_checkout(
⋮----
customer_id="",  # Will be created by Stripe on first checkout
⋮----
"""Create a customer billing portal session.

    The portal allows users to:
      - View their current plan
      - Upgrade/downgrade
      - Update payment method
      - Cancel subscription (LAW B6)

    Args:
        return_url: URL to redirect to after portal session.

    Returns:
        {"url": "https://..."} for the hosted portal page.
    """
# In production, look up the user's customer ID from auth context
# For now, return a stub or try the provider
⋮----
session = provider.create_portal(
⋮----
customer_id="",  # Will be resolved from auth context in production
⋮----
"""Cancel the user's subscription (self-serve).

    LAW B6: cancellation is as easy as signup. No retention gauntlet.

    In production, this would:
      1. Authenticate the user
      2. Look up their active subscription
      3. Cancel at period end via the provider
      4. Not revoke license token (LAW B2 — grace period applies)
    """
# Stub: return success
````

## File: extras/cloud_saas/nexus_cloud_backend/billing/license_issuer.py
````python
"""
nexus_cloud_backend/billing/license_issuer.py

Issues signed LicenseTokens for the desktop client.

Called by webhook handlers after successful checkout/renewal, and by the
license refresh endpoint when the client polls for updates.

The /refresh endpoint looks up the user's active subscription from the
database and issues a new token if the subscription is still active.
"""
⋮----
logger = logging.getLogger("nexus.cloud.billing.license")
⋮----
router = APIRouter(prefix="/license", tags=["billing"])
⋮----
"""Create and sign a license token for a user.

    Args:
        user_id: The user's UUID.
        tier: Subscription tier ("personal_pro", "team", "enterprise").
        expires_at: When the subscription period ends.
        org_id: Optional organization ID for Team/Enterprise.
        seats: Number of seats (default 1).
        features: List of feature flags.

    Returns:
        JSON string of the signed LicenseToken, ready to send to the client.
    """
⋮----
# Default feature sets per tier — keep in sync with the pricing table
feature_map = {
features = feature_map.get(tier, feature_map["free"])
⋮----
now = datetime.now(timezone.utc)
⋮----
payload = {
⋮----
signature = sign_license_payload(payload)
⋮----
"""Refresh a license token for the requesting user.

    Called periodically by the desktop client. Returns a new signed token
    if the user's subscription is still active.

    Args:
        user_id: The user's UUID (passed as query parameter).

    Returns:
        {"token": "..."} with a signed LicenseToken JSON string.

    Raises:
        404: If the user is not found.
        402: If the user has no active subscription.
    """
# Look up the user
result = await db.execute(select(User).where(User.id == user_id))
user = result.scalar_one_or_none()
⋮----
# Look up the user's active subscription
result = await db.execute(
sub = result.scalar_one_or_none()
⋮----
# Active subscription found — issue token with subscription details
tier = sub.tier.value
expires_at = sub.current_period_end
⋮----
# No active subscription — issue a free-tier token with short expiry
tier = "free"
expires_at = datetime.now(timezone.utc).replace(
⋮----
token = issue_license_token(
⋮----
"""Activate a validated enterprise license key against DB subscriptions or configured key hashes."""
normalized_key = (license_key or "").strip()
⋮----
key_hash = hashlib.sha256(normalized_key.encode("utf-8")).hexdigest()
settings = get_settings()
configured_hashes = [
matches_env_key = any(hmac.compare_digest(key_hash, h) for h in configured_hashes)
⋮----
expires_at = datetime.now(timezone.utc) + timedelta(days=365)
⋮----
user_res = await db.execute(select(User).where(User.id == sub.user_id))
user = user_res.scalar_one_or_none()
expires_at = sub.current_period_end or (datetime.now(timezone.utc) + timedelta(days=365))
````

## File: extras/cloud_saas/nexus_cloud_backend/billing/paddle_webhooks.py
````python
"""
nexus_cloud_backend/billing/paddle_webhooks.py

Receives and processes webhook events from Merchant of Record providers
(Paddle, Dodo Payments, Lemon Squeezy) using the same contract as
stripe_webhooks.py.

LAW B3: every handler verifies the provider's signature AND dedupes by
event ID before touching the database.

The Paddle/Dodo webhook payload format differs from Stripe's, but the
logical flow is identical: signature verification → idempotency check →
subscription state update → license token issuance or lapse.
"""
⋮----
logger = logging.getLogger("nexus.cloud.billing.paddle")
⋮----
router = APIRouter(prefix="/webhooks", tags=["billing"])
⋮----
def _verify_paddle_signature(payload: bytes, signature: str, webhook_secret: str) -> bool
⋮----
"""Verify a Paddle webhook signature using HMAC-SHA256.

    Paddle signs webhooks with a shared secret using HMAC-SHA256.
    The signature is in the `Paddle-Signature` header as a hex string.
    """
⋮----
expected = hmac.new(
⋮----
# Paddle subscription status → NEXUS subscription status mapping
PADDLE_STATUS_MAP = {
⋮----
def _parse_paddle_event(event_body: dict) -> Optional[dict]
⋮----
"""Parse a Paddle webhook event body into a normalized structure.

    Returns a dict with keys: event_id, event_type, data.
    Returns None if the event is malformed.
    """
⋮----
"""Handle incoming Paddle/Dodo webhook events.

    Verifies HMAC signature, dedupes by event ID, and processes
    subscription lifecycle events.
    """
settings = get_settings()
payload = await request.body()
signature = request.headers.get("paddle-signature", "")
⋮----
# Verify signature against PADDLE_WEBHOOK_SECRET (fail closed if unset)
paddle_secret = (settings.PADDLE_WEBHOOK_SECRET or "").strip()
⋮----
# Parse payload
⋮----
event_body = json.loads(payload)
⋮----
parsed = _parse_paddle_event(event_body)
⋮----
event_id = parsed["event_id"]
event_type = parsed["event_type"]
data = parsed["data"]
⋮----
# Idempotency check
existing = await db.execute(
⋮----
# Map Paddle event types to handlers
⋮----
# Record successful processing
⋮----
"""Handle Paddle subscription created/updated events.

    Paddle subscription events contain: id, status, customer_email,
    items (with price), current_period_end, etc.
    """
sub_id = data.get("id") or data.get("subscription_id")
⋮----
status = PADDLE_STATUS_MAP.get(data.get("status", ""), "active")
customer_email = data.get("customer_email") or data.get("user_email", "")
⋮----
# Find or create user
user = None
⋮----
result = await db.execute(
user = result.scalar_one_or_none()
⋮----
# Find or create subscription
⋮----
sub = result.scalar_one_or_none()
⋮----
# Determine tier from the price/plan ID
items = data.get("items") or data.get("data", {}).get("items", [])
tier = "personal_pro"  # default
⋮----
price_id = items[0].get("price_id") or items[0].get("price", {}).get("id", "")
# Simple mapping — in production, use a proper price_id → tier map
⋮----
tier = "enterprise"
⋮----
tier = "team"
⋮----
period_end = datetime.now(timezone.utc)
⋮----
period_end = datetime.fromisoformat(data["current_period_end"].replace("Z", "+00:00"))
⋮----
# Update existing
⋮----
# Create new subscription record
sub = Subscription(
⋮----
# Issue license token if active
⋮----
token_json = issue_license_token(
⋮----
"""Handle Paddle subscription cancellation.

    LAW B2: don't revoke immediately. Token remains valid through grace period.
    """
⋮----
"""Handle completed one-time transactions (used for marketplace purchases).

    In production, this would:
    1. Identify the purchased item (plugin/workflow)
    2. Calculate the revenue share
    3. Record the transaction and update developer balances
    """
transaction_id = data.get("id")
⋮----
"""Handle failed subscription payments.

    Paddle retries automatically. No action needed — existing token
    remains valid through its grace period.
    """
````

## File: extras/cloud_saas/nexus_cloud_backend/billing/provider.py
````python
"""
nexus_cloud_backend/billing/provider.py

Thin payment provider interface. Swap providers by changing the
BILLING_PROVIDER config value — the interface stays the same.

Supported providers:
  - Stripe (direct)
  - Paddle / Dodo Payments / Lemon Squeezy (Merchant of Record)
  - Razorpay International (India export collection)
"""
⋮----
@dataclass
class CheckoutSession
⋮----
url: str
session_id: str
⋮----
@dataclass
class PortalSession
⋮----
@dataclass
class CustomerInfo
⋮----
customer_id: str
email: str
⋮----
class PaymentProvider(ABC)
⋮----
"""Abstract interface for payment providers.

    Implementations handle:
      - Creating checkout sessions
      - Creating customer portal sessions
      - Verifying webhook signatures
      - Retrieving subscription details
    """
⋮----
@abstractmethod
    def create_checkout(self, customer_id: str, price_id: str, return_url: str) -> CheckoutSession
⋮----
"""Create a hosted checkout session for a subscription."""
⋮----
@abstractmethod
    def create_portal(self, customer_id: str, return_url: str) -> PortalSession
⋮----
"""Create a customer billing portal session."""
⋮----
@abstractmethod
    def verify_webhook(self, payload: bytes, signature: str) -> Optional[dict]
⋮----
"""Verify a webhook signature and return the parsed event.

        Returns None if verification fails.
        """
⋮----
@abstractmethod
    def get_subscription(self, subscription_id: str) -> dict
⋮----
"""Retrieve subscription details from the provider."""
⋮----
@abstractmethod
    def cancel_subscription(self, subscription_id: str) -> bool
⋮----
"""Cancel a subscription at period end."""
⋮----
class StripeProvider(PaymentProvider)
⋮----
"""Stripe payment provider implementation."""
⋮----
def __init__(self)
⋮----
settings = get_settings()
⋮----
def create_checkout(self, customer_id: str, price_id: str, return_url: str) -> CheckoutSession
⋮----
session = self._stripe.checkout.Session.create(
⋮----
def create_portal(self, customer_id: str, return_url: str) -> PortalSession
⋮----
session = self._stripe.billing_portal.Session.create(
⋮----
def verify_webhook(self, payload: bytes, signature: str) -> Optional[dict]
⋮----
event = self._stripe.Webhook.construct_event(payload, signature, self._webhook_secret)
⋮----
def get_subscription(self, subscription_id: str) -> dict
⋮----
def cancel_subscription(self, subscription_id: str) -> bool
⋮----
class PaddleProvider(PaymentProvider)
⋮----
"""Paddle/Dodo Payments (Merchant of Record) provider stub.

    Replace with actual Paddle SDK calls when implementing.
    """
⋮----
# Stub: return a mock URL
⋮----
secret = (settings.PADDLE_WEBHOOK_SECRET or "").strip()
⋮----
expected = hmac.new(
⋮----
def get_provider() -> PaymentProvider
⋮----
"""Factory: return the configured payment provider instance."""
⋮----
provider_map = {
⋮----
"dodo": PaddleProvider,  # Dodo uses similar API to Paddle
⋮----
provider_class = provider_map.get(settings.BILLING_PROVIDER, StripeProvider)
````

## File: extras/cloud_saas/nexus_cloud_backend/billing/stripe_webhooks.py
````python
"""
nexus_cloud_backend/billing/stripe_webhooks.py

Receives and processes Stripe subscription lifecycle events, then issues or
lets lapse a signed LicenseToken for the affected user.

LAW B3: every handler verifies the Stripe signature AND dedupes by event.id
before touching the database. Stripe retries webhooks aggressively (up to
3 days) on any non-2xx response, so this MUST be idempotent.

LAW B2: cancellation does not immediately revoke access. The already-issued
token runs to its natural expires_at + grace period.
"""
⋮----
logger = logging.getLogger("nexus.cloud.billing.stripe")
⋮----
router = APIRouter(prefix="/webhooks", tags=["billing"])
⋮----
def _build_price_map() -> dict[str, str]
⋮----
"""Build the price-to-tier mapping from settings.

    Never infer tier from the price amount — prices change. Always map
    explicitly from known Price IDs.
    """
settings = get_settings()
mapping: dict[str, str] = {}
⋮----
"""Handle incoming Stripe webhook events.

    Verifies signature, dedupes by event ID, and processes subscription
    lifecycle events. Idempotent — safe to receive the same event twice.
    """
⋮----
payload = await request.body()
sig_header = request.headers.get("stripe-signature", "")
⋮----
provider = get_provider()
⋮----
event = provider.verify_webhook(payload, sig_header)
⋮----
event_id = event["id"]
event_type = event["type"]
data_object = event["data"]["object"]
⋮----
# ── Idempotency (LAW B3) ──────────────────────────────────────────
# Check if we've already processed this event. Stripe event IDs are
# globally unique and stable across retries.
existing = await db.execute(
⋮----
price_map = _build_price_map()
⋮----
# Record AFTER successful processing so a crash mid-handler causes
# a safe retry (Stripe resends) rather than a silently dropped event.
⋮----
"""Process a completed checkout session.

    1. Look up the user by provider_customer_id
    2. Retrieve the subscription from Stripe
    3. Create a Subscription record
    4. Issue a signed license token
    """
customer_id = session.get("customer")
subscription_id = session.get("subscription")
⋮----
# Look up user
result = await db.execute(
user = result.scalar_one_or_none()
⋮----
# In production, the user should already exist from the auth flow.
# For now, log and skip — the subscription will be linked on next sync.
⋮----
# Retrieve subscription details from Stripe
⋮----
stripe_sub = provider.get_subscription(subscription_id)
price_id = stripe_sub["items"]["data"][0]["price"]["id"]
tier = price_map.get(price_id, "free")
period_end = datetime.fromtimestamp(
status = stripe_sub.get("status", "active")
⋮----
# Create subscription record
sub = Subscription(
⋮----
# Issue license token
token_json = issue_license_token(
⋮----
"""Process a subscription update event.

    Updates the local subscription record and re-issues a license token
    if the subscription is active.
    """
sub_id = stripe_sub.get("id")
⋮----
sub = result.scalar_one_or_none()
⋮----
# Create a stub subscription record
⋮----
# Update fields
⋮----
# Re-issue license token if active
⋮----
result = await db.execute(select(User).where(User.id == sub.user_id))
⋮----
"""Process a subscription cancellation.

    LAW B2: don't revoke immediately. Let the already-issued token run to
    its natural expires_at + grace period. Cancellation is not an instant lockout.
    """
⋮----
"""Process a failed payment.

    Stripe's Smart Retries re-attempt automatically (dunning). We simply
    don't issue a new token on failure — the existing one runs out
    naturally, and the grace period gives the customer time to update
    their card before anything actually degrades.
    """
invoice_id = invoice.get("id")
subscription_id = invoice.get("subscription")
````

## File: extras/cloud_saas/nexus_cloud_backend/core/__init__.py
````python

````

## File: extras/cloud_saas/nexus_cloud_backend/core/config.py
````python
"""
nexus_cloud_backend/core/config.py

Pydantic BaseSettings for the cloud backend. Loads from environment variables
and .env file in the backend's root directory.
"""
⋮----
class CloudSettings(BaseSettings)
⋮----
"""Configuration for the NEXUS Cloud billing backend."""
⋮----
# ── App ──────────────────────────────────────────────────────────────
APP_NAME: str = Field("NEXUS Cloud Backend")
APP_VERSION: str = Field("0.1.0")
DEBUG: bool = Field(False)
⋮----
# ── Database ─────────────────────────────────────────────────────────
DATABASE_URL: str = Field("postgresql+asyncpg://nexus:nexus@localhost:5432/nexus_cloud")
DATABASE_SYNC_URL: str = Field("postgresql://nexus:nexus@localhost:5432/nexus_cloud")
⋮----
# ── Redis ────────────────────────────────────────────────────────────
REDIS_URL: str = Field("redis://localhost:6379/0")
⋮----
# ── Auth ─────────────────────────────────────────────────────────────
SECRET_KEY: str = Field(..., min_length=16, description="Required JWT signing secret from environment")
JWT_ALGORITHM: str = Field("HS256")
JWT_EXPIRY_HOURS: int = Field(72, ge=1, le=720)
GOOGLE_CLIENT_ID: Optional[str] = Field(None)
GOOGLE_CLIENT_SECRET: Optional[str] = Field(None)
⋮----
# ── License Signing ──────────────────────────────────────────────────
# Ed25519 private key (base64-encoded). Required env var; fail closed if unset.
LICENSE_SIGNING_PRIVATE_KEY: str = Field(
ENTERPRISE_ACTIVATION_KEY_HASHES: str = Field(
⋮----
# ── Payment Provider ─────────────────────────────────────────────────
BILLING_PROVIDER: str = Field("stripe")  # "stripe" | "paddle" | "dodo" | "razorpay"
STRIPE_SECRET_KEY: Optional[str] = Field(None)
STRIPE_WEBHOOK_SECRET: Optional[str] = Field(None)
PADDLE_WEBHOOK_SECRET: Optional[str] = Field(None)
STRIPE_PRICE_PERSONAL_PRO_MONTHLY: Optional[str] = Field(None)
STRIPE_PRICE_PERSONAL_PRO_ANNUAL: Optional[str] = Field(None)
STRIPE_PRICE_TEAM_MONTHLY: Optional[str] = Field(None)
STRIPE_PRICE_ENTERPRISE_ANNUAL: Optional[str] = Field(None)
⋮----
# ── Marketplace ──────────────────────────────────────────────────────
MARKETPLACE_REVENUE_SHARE_PLUGIN: float = Field(0.30, ge=0.0, le=1.0)
MARKETPLACE_REVENUE_SHARE_WORKFLOW: float = Field(0.20, ge=0.0, le=1.0)
⋮----
# ── CORS ─────────────────────────────────────────────────────────────
CORS_ORIGINS: str = Field(
⋮----
model_config = {
⋮----
@lru_cache(maxsize=1)
def get_settings() -> CloudSettings
````

## File: extras/cloud_saas/nexus_cloud_backend/core/security.py
````python
"""
nexus_cloud_backend/core/security.py

Ed25519 signing for license tokens, JWT auth helpers, and scrypt password hashing.
"""
⋮----
from jose import jwt  # type: ignore[no-redef]
⋮----
def get_signing_key() -> Ed25519PrivateKey
⋮----
"""Load the Ed25519 private key from settings. Fail closed if unset or invalid."""
settings = get_settings()
raw_b64 = (settings.LICENSE_SIGNING_PRIVATE_KEY or "").strip()
⋮----
key_bytes = base64.b64decode(raw_b64, validate=True)
⋮----
def sign_license_payload(payload: dict) -> str
⋮----
"""Sign a license payload with the Ed25519 private key.

    Args:
        payload: Dict with fields: user_id, org_id, tier, seats, features,
                issued_at, expires_at. Must match the canonical ordering
                expected by the client's _canonical_payload().

    Returns:
        Base64-encoded Ed25519 signature.
    """
canonical = {
data = json.dumps(canonical, sort_keys=True, separators=(",", ":")).encode("utf-8")
⋮----
private_key = get_signing_key()
signature = private_key.sign(data)
⋮----
def hash_password(password: str) -> str
⋮----
"""Hash a plaintext password using scrypt with a random 16-byte salt."""
⋮----
salt = os.urandom(16)
digest = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=2**14, r=8, p=1)
⋮----
def verify_password(password: str, stored_hash: str) -> bool
⋮----
"""Verify a plaintext password against a stored scrypt hash in constant time."""
⋮----
salt = base64.b64decode(salt_b64)
expected = base64.b64decode(digest_b64)
actual = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=2**14, r=8, p=1)
⋮----
def verify_jwt_token(token: str) -> Dict[str, Any]
⋮----
"""Decode and verify a JWT access token; raises ValueError/jwt.PyJWTError on failure."""
⋮----
secret = (settings.SECRET_KEY or "").strip()
````

## File: extras/cloud_saas/nexus_cloud_backend/db/migrations/README.md
````markdown
# Alembic Database Migrations

## Setup

```bash
# Install alembic
pip install alembic

# Initialize (already done — this directory exists)
alembic init -t async migrations

# Generate a new migration
alembic revision --autogenerate -m "description of changes"

# Apply migrations
alembic upgrade head

# Rollback one step
alembic downgrade -1
```

## Environment

Migrations use the sync database URL from settings (`DATABASE_SYNC_URL`).
Make sure your `.env` file has the correct connection string before running migrations.

## Current Schema

See `nexus_cloud_backend/db/models.py` for the ORM model definitions.
Migrations are auto-generated from model changes.

## First Migration

To create the initial migration from the current models:

```bash
cd nexus_cloud_backend
alembic revision --autogenerate -m "initial_schema"
alembic upgrade head
````

## File: extras/cloud_saas/nexus_cloud_backend/db/__init__.py
````python

````

## File: extras/cloud_saas/nexus_cloud_backend/db/models.py
````python
"""
nexus_cloud_backend/db/models.py

SQLAlchemy ORM models for the NEXUS Cloud billing backend.

Covers:
  - Users and Organizations
  - Subscriptions
  - Webhook event deduplication (LAW B3)
  - Plugin and Workflow marketplace listings
  - Payout records (Section 7)
"""
⋮----
Base = declarative_base()
⋮----
class TierEnum(str, enum.Enum)
⋮----
free = "free"
personal_pro = "personal_pro"
team = "team"
enterprise = "enterprise"
⋮----
class User(Base)
⋮----
__tablename__ = "users"
⋮----
id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
email = Column(String, unique=True, nullable=False, index=True)
password_hash = Column(String, nullable=True)          # null if OAuth-only
oauth_provider = Column(String, nullable=True)          # "google" | "saml_okta" | "saml_azure"
oauth_id = Column(String, nullable=True, index=True)    # provider-specific user ID
provider_customer_id = Column(String, unique=True, nullable=True, index=True)
org_id = Column(String, ForeignKey("organizations.id"), nullable=True)
created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
telemetry_consent = Column(Boolean, default=False)     # LAW B9
is_active = Column(Boolean, default=True)
⋮----
# Relationships
subscriptions = relationship("Subscription", back_populates="user", lazy="selectin")
organization = relationship("Organization", back_populates="members", lazy="selectin")
plugin_listings = relationship("PluginListing", back_populates="developer", lazy="selectin")
workflow_listings = relationship("WorkflowListing", back_populates="developer", lazy="selectin")
⋮----
class Organization(Base)
⋮----
__tablename__ = "organizations"
⋮----
name = Column(String, nullable=False)
tier = Column(Enum(TierEnum), default=TierEnum.team)
seat_limit = Column(Integer, default=5)
sso_provider = Column(String, nullable=True)            # "google" | "saml_okta" | "saml_azure"
policy_config = Column(Text, nullable=True)             # JSON-encoded tool whitelist/blacklist
⋮----
members = relationship("User", back_populates="organization", lazy="selectin")
⋮----
class Subscription(Base)
⋮----
__tablename__ = "subscriptions"
⋮----
user_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
provider = Column(String, nullable=False)               # "stripe" | "paddle" | "dodo" | "razorpay"
provider_subscription_id = Column(String, unique=True, nullable=False)
tier = Column(Enum(TierEnum), nullable=False)
status = Column(String, nullable=False)                 # active | past_due | canceled | trialing
current_period_end = Column(DateTime, nullable=False)
⋮----
canceled_at = Column(DateTime, nullable=True)
⋮----
user = relationship("User", back_populates="subscriptions", lazy="selectin")
⋮----
class ProcessedWebhookEvent(Base)
⋮----
"""LAW B3 — dedupe table. Primary key IS the provider's event ID."""
__tablename__ = "processed_webhook_events"
⋮----
event_id = Column(String, primary_key=True)
event_type = Column(String, nullable=False)
processed_at = Column(DateTime, nullable=False)
⋮----
class PluginListing(Base)
⋮----
__tablename__ = "plugin_listings"
⋮----
developer_user_id = Column(String, ForeignKey("users.id"), nullable=False)
⋮----
description = Column(Text, nullable=True)
price_usd_cents = Column(Integer, default=0)            # integer minor units — never float
payout_account_id = Column(String, nullable=True)       # Connect Express or MoR equivalent
downloads = Column(Integer, default=0)
rating_avg_x100 = Column(Integer, default=0)             # store 0-500, divide by 100 to display
is_published = Column(Boolean, default=False)
⋮----
developer = relationship("User", back_populates="plugin_listings", lazy="selectin")
payouts = relationship("PluginPayoutRecord", back_populates="listing", lazy="selectin")
⋮----
class WorkflowListing(Base)
⋮----
__tablename__ = "workflow_listings"
⋮----
price_usd_cents = Column(Integer, default=0)
payout_account_id = Column(String, nullable=True)
⋮----
rating_avg_x100 = Column(Integer, default=0)
⋮----
developer = relationship("User", back_populates="workflow_listings", lazy="selectin")
payouts = relationship("WorkflowPayoutRecord", back_populates="listing", lazy="selectin")
⋮----
class PluginPayoutRecord(Base)
⋮----
"""Record of a payout to a plugin developer (Section 7).

    Tracks the platform fee, developer share, and provider payout ID
    for audit trail and dispute resolution.
    """
__tablename__ = "plugin_payout_records"
⋮----
listing_id = Column(String, ForeignKey("plugin_listings.id"), nullable=False)
⋮----
amount_usd_cents = Column(Integer, nullable=False)       # total sale amount
platform_fee_cents = Column(Integer, nullable=False)     # NEXUS AI's cut (30%)
developer_share_cents = Column(Integer, nullable=False)  # developer's cut (70%)
provider_payout_id = Column(String, nullable=True)       # Stripe Connect transfer ID
status = Column(String, nullable=False, default="pending")  # pending | completed | failed
⋮----
completed_at = Column(DateTime, nullable=True)
⋮----
listing = relationship("PluginListing", back_populates="payouts", lazy="selectin")
⋮----
class WorkflowPayoutRecord(Base)
⋮----
"""Record of a payout to a workflow developer (Section 7).

    Same structure as PluginPayoutRecord with a different revenue share (20%).
    """
__tablename__ = "workflow_payout_records"
⋮----
listing_id = Column(String, ForeignKey("workflow_listings.id"), nullable=False)
⋮----
amount_usd_cents = Column(Integer, nullable=False)
platform_fee_cents = Column(Integer, nullable=False)     # NEXUS AI's cut (20%)
developer_share_cents = Column(Integer, nullable=False)  # developer's cut (80%)
provider_payout_id = Column(String, nullable=True)
status = Column(String, nullable=False, default="pending")
⋮----
listing = relationship("WorkflowListing", back_populates="payouts", lazy="selectin")
````

## File: extras/cloud_saas/nexus_cloud_backend/db/session.py
````python
"""
nexus_cloud_backend/db/session.py

Database session management for the NEXUS Cloud backend.

Provides async and sync session factories, plus a FastAPI dependency
for injecting DB sessions into route handlers.
"""
⋮----
logger = logging.getLogger("nexus.cloud.db")
⋮----
# ── Engines ──────────────────────────────────────────────────────────────
⋮----
_settings = get_settings()
⋮----
# Async engine (for FastAPI routes)
async_engine = create_async_engine(
⋮----
# Sync engine (for Alembic migrations, scripts)
sync_engine = create_engine(
⋮----
# ── Session Factories ────────────────────────────────────────────────────
⋮----
AsyncSessionLocal = async_sessionmaker(
⋮----
SyncSessionLocal = sessionmaker(
⋮----
# ── FastAPI Dependencies ─────────────────────────────────────────────────
⋮----
async def get_async_db() -> AsyncGenerator[AsyncSession, None]
⋮----
"""FastAPI dependency: yields an async DB session for the request lifetime."""
⋮----
def get_sync_db() -> Generator[Session, None, None]
⋮----
"""Sync DB session for scripts and background tasks."""
⋮----
# ── Table Creation ───────────────────────────────────────────────────────
⋮----
def create_all_tables()
⋮----
"""Create all tables defined in models.py. Used for dev/test setup."""
⋮----
def drop_all_tables()
⋮----
"""Drop all tables. Used for test teardown only."""
````

## File: extras/cloud_saas/nexus_cloud_backend/marketplace/__init__.py
````python

````

## File: extras/cloud_saas/nexus_cloud_backend/marketplace/plugin_payouts.py
````python
"""
nexus_cloud_backend/marketplace/plugin_payouts.py

Plugin Marketplace payout handling (30% rev-share).

Uses Stripe Connect (Express) or MoR equivalent to split payments between
NEXUS AI (platform fee) and the plugin developer.

Key principle (Section 7): Never hold marketplace funds longer than the
provider's standard settlement window. Sitting on developer payouts to
"smooth cash flow" is both a trust-destroying practice and can trigger
money-transmitter licensing obligations.
"""
⋮----
logger = logging.getLogger("nexus.cloud.marketplace.plugins")
⋮----
router = APIRouter(prefix="/marketplace/plugins", tags=["marketplace"])
⋮----
class PluginPayoutRequest(BaseModel)
⋮----
developer_id: str
listing_id: str
amount_usd_cents: int
⋮----
class PayoutResponse(BaseModel)
⋮----
payout_id: str
status: str
⋮----
platform_fee_cents: int
developer_share_cents: int
provider_payout_id: Optional[str] = None
message: str = ""
⋮----
"""Process a payout to a plugin developer.

    Calculates the platform fee (30% by default), creates a payout record
    in the database, and initiates the transfer via the payment provider.

    Args:
        developer_id: The developer's user UUID.
        listing_id: The plugin listing UUID.
        amount_usd_cents: The total sale amount in cents.

    Returns:
        PayoutResponse with payout details.
    """
settings = get_settings()
platform_fee = int(request.amount_usd_cents * settings.MARKETPLACE_REVENUE_SHARE_PLUGIN)
developer_share = request.amount_usd_cents - platform_fee
⋮----
# Validate developer exists
result = await db.execute(select(User).where(User.id == request.developer_id))
developer = result.scalar_one_or_none()
⋮----
# Validate listing exists
result = await db.execute(select(PluginListing).where(PluginListing.id == request.listing_id))
listing = result.scalar_one_or_none()
⋮----
# Create payout record
payout = PluginPayoutRecord(
⋮----
status="completed",  # In production, initiate via Stripe Connect first
⋮----
# In production, initiate Stripe Connect transfer here:
# if listing.payout_account_id:
#     stripe.Transfer.create(
#         amount=developer_share,
#         currency="usd",
#         destination=listing.payout_account_id,
#         transfer_group=f"plugin_{request.listing_id}",
#     )
#     payout.provider_payout_id = transfer.id
#     payout.status = "completed"
⋮----
"""Get all payout records for a developer.

    Args:
        developer_id: The developer's user UUID.

    Returns:
        Dict with payouts list and total earnings.
    """
result = await db.execute(
payouts = result.scalars().all()
⋮----
# Calculate total earnings
total_result = await db.execute(
total_earned = total_result.scalar()
⋮----
"""Get all payout records for a specific plugin listing.

    Args:
        listing_id: The plugin listing UUID.

    Returns:
        Dict with payouts for the listing.
    """
⋮----
total_sales = total_result.scalar()
````

## File: extras/cloud_saas/nexus_cloud_backend/marketplace/workflow_payouts.py
````python
"""
nexus_cloud_backend/marketplace/workflow_payouts.py

Workflow Marketplace payout handling (20% rev-share).

Same split-payment mechanism as plugin payouts, with a lower platform fee.
"""
⋮----
logger = logging.getLogger("nexus.cloud.marketplace.workflows")
⋮----
router = APIRouter(prefix="/marketplace/workflows", tags=["marketplace"])
⋮----
class WorkflowPayoutRequest(BaseModel)
⋮----
developer_id: str
listing_id: str
amount_usd_cents: int
⋮----
class PayoutResponse(BaseModel)
⋮----
payout_id: str
status: str
⋮----
platform_fee_cents: int
developer_share_cents: int
provider_payout_id: Optional[str] = None
message: str = ""
⋮----
"""Process a payout to a workflow developer.

    The platform fee is MARKETPLACE_REVENUE_SHARE_WORKFLOW (default 20%).
    Creates a payout record and initiates the transfer.

    Args:
        developer_id: The developer's user UUID.
        listing_id: The workflow listing UUID.
        amount_usd_cents: The total sale amount in cents.

    Returns:
        PayoutResponse with payout details.
    """
settings = get_settings()
platform_fee = int(request.amount_usd_cents * settings.MARKETPLACE_REVENUE_SHARE_WORKFLOW)
developer_share = request.amount_usd_cents - platform_fee
⋮----
# Validate developer exists
result = await db.execute(select(User).where(User.id == request.developer_id))
developer = result.scalar_one_or_none()
⋮----
# Validate listing exists
result = await db.execute(select(WorkflowListing).where(WorkflowListing.id == request.listing_id))
listing = result.scalar_one_or_none()
⋮----
# Create payout record
payout = WorkflowPayoutRecord(
⋮----
# In production, initiate Stripe Connect transfer here:
# if listing.payout_account_id:
#     stripe.Transfer.create(...)
⋮----
"""Get all payout records for a workflow developer.

    Args:
        developer_id: The developer's user UUID.

    Returns:
        Dict with payouts list and total earnings.
    """
result = await db.execute(
payouts = result.scalars().all()
⋮----
total_result = await db.execute(
total_earned = total_result.scalar()
⋮----
"""Get all payout records for a specific workflow listing.

    Args:
        listing_id: The workflow listing UUID.

    Returns:
        Dict with payouts for the listing.
    """
⋮----
total_sales = total_result.scalar()
````

## File: extras/cloud_saas/nexus_cloud_backend/tests/__init__.py
````python
"""
NEXUS Cloud Backend — Test Suite
"""
````

## File: extras/cloud_saas/nexus_cloud_backend/tests/test_provider.py
````python
"""
Tests for the payment provider interface and implementations.

Tests cover:
  - Provider factory (get_provider)
  - StripeProvider checkout/portal creation
  - PaddleProvider stub implementation
  - Webhook signature verification
"""
⋮----
# Ensure the project root is on sys.path
⋮----
def _make_stripe_mock()
⋮----
"""Create a mock stripe module that matches the v15+ API."""
mock = MagicMock()
⋮----
# Define SignatureVerificationError as a real Exception subclass
# so the except clause in verify_webhook works properly.
# Use a real object instead of MagicMock to avoid auto-attribute creation.
class MockStripeError
⋮----
SignatureVerificationError = type("SignatureVerificationError", (Exception,), {})
⋮----
def _ensure_test_cloud_env()
⋮----
raw = Ed25519PrivateKey.generate().private_bytes(
⋮----
def _with_stripe_mock(test_func)
⋮----
"""Inject a mock stripe module into sys.modules, then import provider classes."""
⋮----
mock = _make_stripe_mock()
original = sys.modules.get('stripe', None)
⋮----
# Import AFTER mock is in place
⋮----
def test_get_provider_default()
⋮----
"""Test that get_provider returns a provider instance."""
⋮----
# get_provider() doesn't import stripe, so this is safe
⋮----
provider = get_provider()
⋮----
def test_stripe_provider_instantiation()
⋮----
"""Test that StripeProvider can be instantiated."""
def _run(mock, _, StripeProvider, *args)
⋮----
provider = StripeProvider()
⋮----
def test_stripe_create_checkout()
⋮----
"""Test StripeProvider.create_checkout returns a CheckoutSession."""
def _run(mock, _, StripeProvider, __, CheckoutSession, ___)
⋮----
session = provider.create_checkout(
⋮----
def test_stripe_create_portal()
⋮----
"""Test StripeProvider.create_portal returns a PortalSession."""
def _run(mock, _, StripeProvider, __, ___, PortalSession)
⋮----
session = provider.create_portal(
⋮----
def test_stripe_verify_webhook_valid()
⋮----
"""Test StripeProvider.verify_webhook with a valid signature."""
⋮----
event = provider.verify_webhook(b"{}", "test_sig")
⋮----
def test_stripe_verify_webhook_invalid()
⋮----
"""Test StripeProvider.verify_webhook with an invalid signature."""
⋮----
# Raise the properly set up SignatureVerificationError
⋮----
event = provider.verify_webhook(b"{}", "bad_sig")
⋮----
def test_stripe_get_subscription()
⋮----
"""Test StripeProvider.get_subscription returns subscription data."""
⋮----
sub = provider.get_subscription("sub_test")
⋮----
def test_stripe_cancel_subscription()
⋮----
"""Test StripeProvider.cancel_subscription."""
⋮----
result = provider.cancel_subscription("sub_test")
⋮----
def test_paddle_provider_instantiation()
⋮----
"""Test that PaddleProvider can be instantiated."""
# PaddleProvider doesn't import stripe, so this is safe
⋮----
provider = PaddleProvider()
⋮----
def test_paddle_create_checkout()
⋮----
"""Test PaddleProvider.create_checkout returns a CheckoutSession."""
⋮----
def test_paddle_create_portal()
⋮----
"""Test PaddleProvider.create_portal returns a PortalSession."""
⋮----
def test_paddle_verify_webhook()
⋮----
"""Test PaddleProvider.verify_webhook verifies HMAC-SHA256 using PADDLE_WEBHOOK_SECRET."""
⋮----
payload = json.dumps({"event_id": "evt_test", "event_type": "subscription.created"}).encode()
sig = hmac.new(b"paddle_test_secret", payload, hashlib.sha256).hexdigest()
event = provider.verify_webhook(payload, sig)
⋮----
def test_paddle_verify_webhook_invalid()
⋮----
"""Test PaddleProvider.verify_webhook rejects invalid JSON."""
⋮----
event = provider.verify_webhook(b"not json", "test_sig")
⋮----
tests = [
⋮----
passed = 0
failed = 0
````

## File: extras/cloud_saas/nexus_cloud_backend/__init__.py
````python
"""
NEXUS AI v4.0 — Cloud Billing Backend

FastAPI-based backend for authentication, payment processing, license issuance,
marketplace payouts, and admin analytics.

This is a standalone service, deployable independently from the desktop client.
"""
⋮----
__version__ = "0.1.0"
````

## File: extras/cloud_saas/nexus_cloud_backend/Dockerfile
````dockerfile
# ─────────────────────────────────────────────────────────────
# NEXUS AI Cloud Backend — Docker Image
# ─────────────────────────────────────────────────────────────
# FastAPI + PostgreSQL + Redis backend for billing, auth, 
# marketplace, and cloud memory sync.
# ─────────────────────────────────────────────────────────────

FROM python:3.12-slim AS builder

WORKDIR /app

# Install build dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir --user -r requirements.txt


FROM python:3.12-slim AS runtime

WORKDIR /app

# Install runtime dependencies only
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq5 \
    && rm -rf /var/lib/apt/lists/*

# Copy installed packages from builder
COPY --from=builder /root/.local /root/.local

# Ensure scripts in .local are usable
ENV PATH=/root/.local/bin:$PATH

# Copy application code
COPY . .

# Health check
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')" || exit 1

# Run with uvicorn
EXPOSE 8000
CMD ["uvicorn", "nexus_cloud_backend.main:app", "--host", "0.0.0.0", "--port", "8000"]
````

## File: extras/cloud_saas/nexus_cloud_backend/main.py
````python
"""
NEXUS AI v4.0 — Cloud Billing Backend Entrypoint

FastAPI application that provides:
  - Auth (email/password + OAuth2)
  - Payment checkout + webhooks
  - License token issuance
  - Marketplace payouts
  - Admin analytics dashboard

Usage:
    uvicorn nexus_cloud_backend.main:app --reload
"""
⋮----
logger = logging.getLogger("nexus.cloud")
⋮----
@asynccontextmanager
async def lifespan(app: FastAPI)
⋮----
"""Application lifespan: startup and shutdown events."""
settings = get_settings()
⋮----
app = FastAPI(
⋮----
# CORS — allow desktop client and web dashboard
⋮----
# ── Routes ──────────────────────────────────────────────────────────────
⋮----
app.include_router(stripe_webhook_router)  # /webhooks/stripe
app.include_router(paddle_webhook_router)  # /webhooks/paddle
⋮----
@app.get("/v1/health")
async def health_check()
⋮----
"""Health check endpoint."""
````

## File: extras/cloud_saas/nexus_cloud_backend/requirements.txt
````
# NEXUS Cloud Backend — Python Dependencies
# Install with: pip install -r requirements.txt

# Web framework
fastapi>=0.110.0
uvicorn[standard]>=0.27.0

# Database
sqlalchemy[asyncio]>=2.0.25
asyncpg>=0.29.0
alembic>=1.13.0

# Auth
python-jose[cryptography]>=3.3.0
passlib[bcrypt]>=1.7.4
python-multipart>=0.0.6

# Payment providers
stripe>=7.0.0

# License signing
cryptography>=42.0.0

# Validation
pydantic>=2.5.0
pydantic-settings>=2.1.0
email-validator>=2.1.0

# CORS
# (included with FastAPI)

# Testing
pytest>=8.0.0
pytest-asyncio>=0.23.0
httpx>=0.26.0
````

## File: extras/cloud_saas/nexus_enterprise/__init__.py
````python
"""
NEXUS AI v4.0 — Enterprise Tier Additions Package Init
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Enterprise features: policy engine, SSO, audit export, admin CLI.
"""
⋮----
__all__ = [
````

## File: extras/cloud_saas/nexus_enterprise/admin_cli.py
````python
"""
NEXUS AI v4.0 — nexus-admin CLI for user management and policy config.
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Enterprise CLI for managing users, policies, and system configuration.
"""
⋮----
logger = logging.getLogger("nexus.enterprise.admin")
⋮----
class AdminCLI
⋮----
"""
    Enterprise admin CLI for system management.
    
    Provides administrative commands for:
    - User management (add/remove/list)
    - Policy management (add/remove/list)
    - System health and monitoring
    """
⋮----
def __init__(self)
⋮----
def add_policy(self, role: str, tools: List[str], mode: str = "whitelist", departments: Optional[List[str]] = None) -> None
⋮----
"""Add a policy rule."""
rule = PolicyRule(role=role, mode=mode, tools=tools, departments=departments or [])
⋮----
def remove_policy(self, role: str) -> None
⋮----
"""Remove a policy rule."""
⋮----
def list_policies(self) -> List[dict]
⋮----
"""List all policy rules."""
````

## File: extras/cloud_saas/nexus_enterprise/audit_exporter.py
````python
"""
NEXUS AI v4.0 — Audit log export to CSV and SIEM-compatible formats.
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Exports audit logs for enterprise compliance and SIEM integration.
"""
⋮----
logger = logging.getLogger("nexus.enterprise.audit_export")
⋮----
class AuditExporter
⋮----
"""
    Enterprise audit log exporter.
    
    Supports:
    - CSV export (spreadsheet-compatible)
    - JSON export (SIEM-compatible)
    - Date-range filtering
    - Event type filtering
    """
⋮----
def __init__(self)
⋮----
def export_csv(self, output_path: Optional[Path] = None) -> str
⋮----
"""
        Export audit log as CSV.
        
        Args:
            output_path: Optional path to write CSV file.
                        If None, returns CSV as string.
        
        Returns:
            CSV content as string.
        """
entries = self._read_entries()
⋮----
output = io.StringIO()
writer = csv.DictWriter(
⋮----
csv_content = output.getvalue()
⋮----
def export_json(self, output_path: Optional[Path] = None) -> str
⋮----
"""
        Export audit log as JSON array.
        
        Args:
            output_path: Optional path to write JSON file.
        
        Returns:
            JSON content as string.
        """
⋮----
json_content = json.dumps(entries, indent=2, default=str)
⋮----
def _read_entries(self) -> List[Dict[str, Any]]
⋮----
"""Read all entries from the audit log file."""
entries = []
⋮----
line = line.strip()
⋮----
@lru_cache(maxsize=1)
def get_audit_exporter() -> AuditExporter
⋮----
"""Return the singleton AuditExporter instance."""
````

## File: extras/cloud_saas/nexus_enterprise/policy_engine.py
````python
"""
NEXUS AI v4.0 — Tool whitelist/blacklist policy engine per role/department.
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Enterprise feature: defines which tools each user/role can access.
Supports whitelist (only these tools) and blacklist (all except these) modes.
"""
⋮----
logger = logging.getLogger("nexus.enterprise.policy")
⋮----
@dataclass
class PolicyRule
⋮----
"""A single policy rule for tool access control."""
role: str
mode: str = "whitelist"  # "whitelist" or "blacklist"
tools: List[str] = field(default_factory=list)
departments: List[str] = field(default_factory=list)
⋮----
class PolicyEngine
⋮----
"""
    Enterprise policy engine for tool access control.
    
    Supports:
    - Role-based whitelist/blacklist
    - Department-level policies
    - Policy file persistence
    - Runtime policy reload
    """
⋮----
def __init__(self)
⋮----
def is_tool_allowed(self, tool_name: str, role: str = "user", department: str = "") -> bool
⋮----
"""
        Check if a tool is allowed for the given role/department.
        
        Args:
            tool_name: Name of the tool to check.
            role: User role (e.g., "admin", "developer", "analyst").
            department: Department name (e.g., "engineering", "finance").
        
        Returns:
            True if the tool is allowed.
        """
# Admin can access everything
⋮----
# Check role-based policies
⋮----
def add_policy(self, rule: PolicyRule) -> None
⋮----
"""Add or update a policy rule."""
⋮----
def remove_policy(self, role: str) -> None
⋮----
"""Remove a policy rule by role."""
⋮----
def get_allowed_tools(self, role: str = "user", department: str = "") -> List[str]
⋮----
"""Get list of allowed tools for a role/department."""
⋮----
registry = get_tool_registry()
all_tools = list(registry._tools.keys())
⋮----
def _load_policies(self) -> None
⋮----
"""Load policies from disk."""
⋮----
data = json.loads(self._policy_file.read_text(encoding="utf-8"))
⋮----
rule = PolicyRule(**item)
⋮----
def _save_policies(self) -> None
⋮----
"""Save policies to disk."""
⋮----
data = []
⋮----
@lru_cache(maxsize=1)
def get_policy_engine() -> PolicyEngine
⋮----
"""Return the singleton PolicyEngine instance."""
````

## File: extras/cloud_saas/nexus_enterprise/sso_handler.py
````python
"""
NEXUS AI v4.0 — SAML 2.0 and OAuth 2.0 SSO assertion handler.
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Enterprise SSO support for SAML 2.0 (Okta, Azure AD) and OAuth 2.0 (Google Workspace).
"""
⋮----
logger = logging.getLogger("nexus.enterprise.sso")
⋮----
@dataclass
class SSOUser
⋮----
"""Authenticated SSO user information."""
email: str
name: str
role: str = "user"
department: str = ""
provider: str = ""
token: str = ""
⋮----
class SSOHandler
⋮----
"""
    Enterprise SSO authentication handler.
    
    Supports:
    - SAML 2.0 (Okta, Azure AD)
    - OAuth 2.0 (Google Workspace)
    - Token validation and user info extraction
    """
⋮----
def __init__(self)
⋮----
def configure_saml(self, metadata_url: str, entity_id: str, acs_url: str) -> None
⋮----
"""
        Configure SAML 2.0 authentication.
        
        Args:
            metadata_url: SAML metadata URL from identity provider.
            entity_id: SAML entity ID (your application identifier).
            acs_url: Assertion Consumer Service URL.
        """
⋮----
def configure_oauth(self, client_id: str, client_secret: str, provider: str = "google") -> None
⋮----
"""
        Configure OAuth 2.0 authentication.
        
        Args:
            client_id: OAuth client ID.
            client_secret: OAuth client secret.
            provider: Provider name ("google", "azure", "okta").
        """
⋮----
def validate_token(self, token: str) -> Optional[SSOUser]
⋮----
"""
        Validate an SSO token and extract user information.
        
        Args:
            token: The SAML assertion or OAuth token to validate.
        
        Returns:
            SSOUser if validation succeeds, None otherwise.
        """
⋮----
# For now, decode basic token info
# In production, this would call the IdP's validation endpoint
⋮----
parts = token.split(".")
⋮----
padding = 4 - len(parts[1]) % 4
⋮----
payload = json.loads(base64.b64decode(parts[1]))
⋮----
@lru_cache(maxsize=1)
def get_sso_handler() -> SSOHandler
⋮----
"""Return the singleton SSOHandler instance."""
````

## File: extras/cloud_saas/tests/conftest.py
````python
"""Shared fixtures for optional Cloud SaaS tests."""
⋮----
CLOUD_SAAS_ROOT = Path(__file__).resolve().parent.parent
REPO_ROOT = CLOUD_SAAS_ROOT.parent.parent
⋮----
@pytest.fixture(autouse=True)
def _ephemeral_cloud_secrets(monkeypatch)
⋮----
"""Provide ephemeral per-test signing keys (never hardcoded) and clear cached CloudSettings."""
priv = Ed25519PrivateKey.generate()
priv_raw = priv.private_bytes(
pub_raw = priv.public_key().public_bytes(
priv_b64 = base64.b64encode(priv_raw).decode("ascii")
pub_b64 = base64.b64encode(pub_raw).decode("ascii")
````

## File: extras/cloud_saas/tests/test_billing.py
````python
"""
Tests for the NEXUS AI billing & licensing infrastructure.

Tests cover:
  - LicenseManager initialization and tier detection
  - LicenseToken signature verification
  - @requires_tier decorator
  - UsageMetering
  - OfflineGrace messaging
  - BillingClient interface
"""
⋮----
# Ensure the project root is on sys.path
⋮----
def test_license_manager_singleton()
⋮----
"""Test that get_license_manager returns a singleton."""
lm1 = get_license_manager()
lm2 = get_license_manager()
⋮----
def test_license_manager_default_tier()
⋮----
"""Test that without a license file, the tier is 'free'."""
lm = get_license_manager()
tier = lm.current_tier()
⋮----
def test_license_manager_no_token_info()
⋮----
"""Test that without a license, get_token_info returns None."""
⋮----
info = lm.get_token_info()
⋮----
def test_license_manager_has_feature_default()
⋮----
"""Test that without a license, has_feature returns False."""
⋮----
def test_grace_periods()
⋮----
"""Test that grace periods are defined for all tiers."""
⋮----
def test_tier_rank()
⋮----
"""Test tier ranking order."""
⋮----
def test_tier_display_name()
⋮----
"""Test tier display name formatting."""
⋮----
def test_check_tier_access_free()
⋮----
"""Test that free tier can access free features."""
⋮----
def test_check_tier_access_blocked()
⋮----
"""Test that free tier is blocked from pro features."""
⋮----
def test_usage_metering_free()
⋮----
"""Test usage metering for free tier."""
⋮----
def test_usage_metering_pro()
⋮----
"""Test usage metering for pro tier (unlimited)."""
⋮----
def test_offline_grace_free()
⋮----
"""Test OfflineGrace messaging for free tier."""
og = OfflineGrace()
⋮----
def test_offline_grace_banner()
⋮----
"""Test that HUD banner is generated for free tier."""
⋮----
banner = og.get_hud_banner()
# Banner may be None if no banner needed, or a string
⋮----
def test_offline_grace_upgrade_url()
⋮----
"""Test that upgrade URL is provided for free tier."""
⋮----
url = og.get_upgrade_url()
⋮----
def test_billing_client_instantiation()
⋮----
"""Test that BillingClient can be instantiated."""
client = get_billing_client()
⋮----
def test_public_key_format()
⋮----
"""Test that the public key is valid base64."""
⋮----
key_bytes = base64.b64decode(NEXUS_LICENSE_PUBLIC_KEY_B64)
⋮----
def test_canonical_payload_determinism()
⋮----
"""Test that _canonical_payload produces deterministic output."""
token1 = LicenseToken(
token2 = LicenseToken(
⋮----
features=["unlimited_tasks", "cloud_memory_sync"],  # different order
⋮----
payload1 = _canonical_payload(token1)
payload2 = _canonical_payload(token2)
⋮----
def test_verify_license_signature_invalid()
⋮----
"""Test that an invalid signature returns False."""
token = LicenseToken(
⋮----
signature="aW52YWxpZA==",  # invalid base64 sig
⋮----
result = verify_license_signature(token)
⋮----
tests = [
⋮----
passed = 0
failed = 0
````

## File: extras/cloud_saas/tests/test_cloud_security.py
````python
"""Security regression tests for quarantined Cloud SaaS auth & webhooks."""
⋮----
@pytest.mark.asyncio
async def test_auth_login_rejects_wrong_password()
⋮----
user = SimpleNamespace(
mock_res = AsyncMock()
⋮----
mock_db = AsyncMock()
⋮----
ok = await login(LoginRequest(email="alice@example.com", password="CorrectHorseBatteryStaple"), db=mock_db)
⋮----
@pytest.mark.asyncio
async def test_auth_me_requires_valid_bearer_token()
⋮----
@pytest.mark.asyncio
async def test_auth_oauth_google_fails_closed_when_unconfigured()
⋮----
@pytest.mark.asyncio
async def test_paddle_webhook_requires_paddle_secret_not_stripe(monkeypatch)
⋮----
payload = json.dumps({"event_id": "evt_1", "event_type": "transaction.completed", "data": {}}).encode()
sig_with_stripe = hmac.new(b"stripe_only_secret", payload, hashlib.sha256).hexdigest()
⋮----
req = MagicMock()
````

## File: extras/cloud_saas/tests/test_customer_portal.py
````python
"""
Tests for the customer billing portal endpoints.

Tests cover:
  - /portal/checkout endpoint (create checkout session)
  - /portal/portal endpoint (create customer portal session)
  - /portal/cancel endpoint (self-serve cancellation, LAW B6)
  - Tier validation for checkout requests
  - Provider fallback behavior (stub URLs when no provider configured)
"""
⋮----
@pytest.fixture
def configured_billing_settings()
⋮----
"""Patch customer_portal.get_settings so tier→price mapping resolves.

    Without price IDs, create_checkout returns a stub URL and never calls
    the payment provider.
    """
settings = MagicMock()
⋮----
class TestCheckoutEndpoint
⋮----
"""Tests for the /portal/checkout endpoint."""
⋮----
"""Test that a valid tier creates a checkout session."""
⋮----
mock_db = AsyncMock()
request = CheckoutRequest(tier="personal_pro")
⋮----
# Mock the provider
mock_provider = MagicMock()
⋮----
result = await create_checkout(request, mock_db)
⋮----
@pytest.mark.asyncio
    async def test_checkout_invalid_tier_returns_400(self)
⋮----
"""Test that an invalid tier returns 400."""
⋮----
request = CheckoutRequest(tier="invalid_tier")
⋮----
"""Test that provider errors return 502."""
⋮----
@pytest.mark.asyncio
    async def test_checkout_team_tier(self, configured_billing_settings)
⋮----
"""Test that Team tier creates a checkout."""
⋮----
request = CheckoutRequest(tier="team")
⋮----
@pytest.mark.asyncio
    async def test_checkout_enterprise_tier(self, configured_billing_settings)
⋮----
"""Test that Enterprise tier creates a checkout."""
⋮----
request = CheckoutRequest(tier="enterprise")
⋮----
@pytest.mark.asyncio
    async def test_checkout_free_tier_rejected(self)
⋮----
"""Test that 'free' is rejected as a checkout tier."""
⋮----
request = CheckoutRequest(tier="free")
⋮----
class TestPortalEndpoint
⋮----
"""Tests for the /portal/portal endpoint."""
⋮----
@pytest.mark.asyncio
    async def test_portal_creates_session(self)
⋮----
"""Test that the portal redirect creates a session."""
⋮----
request = PortalRequest(return_url="https://nexus-ai.dev/account")
⋮----
result = await create_portal(request, mock_db)
⋮----
@pytest.mark.asyncio
    async def test_portal_fallback_to_stub(self)
⋮----
"""Test that portal falls back to stub URL when provider fails."""
⋮----
@pytest.mark.asyncio
    async def test_portal_with_custom_return_url(self)
⋮----
"""Test that the portal respects custom return URLs."""
⋮----
custom_url = "https://app.nexus-ai.dev/settings"
request = PortalRequest(return_url=custom_url)
⋮----
# Verify the provider was called with the right return_url
⋮----
class TestCancelEndpoint
⋮----
"""Tests for the /portal/cancel endpoint (LAW B6)."""
⋮----
@pytest.mark.asyncio
    async def test_cancel_returns_success(self)
⋮----
"""Test that self-serve cancellation returns success."""
⋮----
result = await cancel_subscription(db=mock_db)
⋮----
@pytest.mark.asyncio
    async def test_cancel_one_click_no_gauntlet(self)
⋮----
"""Test that cancellation has no retention gauntlet (LAW B6).

        The response should be immediate and straightforward, not asking
        the user to confirm multiple times or offering discounts.
        """
⋮----
# LAW B6: No retention gauntlet
message = result["message"].lower()
assert "but" not in message  # No "but wait" or "but you'll lose"
assert "sure" not in message  # No "are you sure"
assert "discount" not in message  # No retention offers
assert "special" not in message  # No special offers
````

## File: extras/cloud_saas/tests/test_license_issuer.py
````python
"""
Tests for the license issuance and refresh endpoints.

Tests cover:
  - issue_license_token() with per-tier feature sets
  - /refresh endpoint with active subscription
  - /refresh endpoint without subscription (free-tier fallback)
  - /activate endpoint for Enterprise manual activation
  - Edge cases: expired tokens, unknown user, missing subscription
  - Feature flag correctness per tier
"""
⋮----
class TestIssueLicenseToken
⋮----
"""Tests for the issue_license_token() function."""
⋮----
def test_issue_free_token(self)
⋮----
"""Test issuing a free-tier license token."""
⋮----
expires_at = datetime.now(timezone.utc) + timedelta(days=1)
token_json = issue_license_token(
token = json.loads(token_json)
⋮----
# Free tier features
⋮----
def test_issue_personal_pro_token(self)
⋮----
"""Test issuing a Personal Pro license token."""
⋮----
expires_at = datetime.now(timezone.utc) + timedelta(days=30)
⋮----
# Personal Pro features
features = token["features"]
⋮----
# These should NOT be in Personal Pro
⋮----
def test_issue_team_token(self)
⋮----
"""Test issuing a Team license token."""
⋮----
# Team features
⋮----
# Should NOT have enterprise features
⋮----
def test_issue_enterprise_token(self)
⋮----
"""Test issuing an Enterprise license token."""
⋮----
expires_at = datetime.now(timezone.utc) + timedelta(days=365)
⋮----
# Enterprise features
⋮----
def test_issue_token_with_custom_features(self)
⋮----
"""Test issuing a token with custom feature overrides."""
⋮----
custom_features = ["custom_feature_1", "custom_feature_2"]
⋮----
def test_issue_token_has_signature(self)
⋮----
"""Test that issued tokens have a valid Ed25519 signature."""
⋮----
# Verify the signature using the client-side verifier
license_token = LicenseToken(
⋮----
class TestLicenseRefreshEndpoint
⋮----
"""Tests for the /license/refresh endpoint."""
⋮----
@pytest.mark.asyncio
    async def test_refresh_with_active_subscription(self)
⋮----
"""Test that /refresh returns a signed token when user has active subscription."""
⋮----
# Mock DB session
mock_db = AsyncMock()
mock_user = MagicMock()
⋮----
mock_sub = MagicMock()
⋮----
# Mock execute for user query
mock_user_result = AsyncMock()
⋮----
# Mock execute for subscription query
mock_sub_result = AsyncMock()
⋮----
# Return different results on first and second execute
⋮----
result = await refresh_license(user_id="user_test_001", db=mock_db)
⋮----
token = json.loads(result["token"])
⋮----
@pytest.mark.asyncio
    async def test_refresh_without_subscription_returns_free(self)
⋮----
"""Test that /refresh returns free-tier token when no active subscription."""
⋮----
# Mock execute for subscription query (none found)
⋮----
result = await refresh_license(user_id="user_test_002", db=mock_db)
⋮----
@pytest.mark.asyncio
    async def test_refresh_unknown_user_returns_404(self)
⋮----
"""Test that /refresh returns 404 for unknown users."""
⋮----
@pytest.mark.asyncio
    async def test_refresh_with_expired_subscription_returns_free(self)
⋮----
"""Test that /refresh returns free-tier when subscription is expired."""
⋮----
# Subscription query returns a subscription but it's past_due
⋮----
result = await refresh_license(user_id="user_test_003", db=mock_db)
⋮----
assert token["tier"] == "personal_pro"  # Still returns the sub's tier even if past_due
⋮----
class TestLicenseActivateEndpoint
⋮----
"""Tests for the /license/activate endpoint."""
⋮----
@pytest.mark.asyncio
    async def test_activate_rejects_arbitrary_key(self)
⋮----
"""Arbitrary unregistered keys must fail closed with 403."""
⋮----
mock_res = AsyncMock()
⋮----
@pytest.mark.asyncio
    async def test_activate_valid_registered_key_is_verifiable(self, monkeypatch)
⋮----
"""A registered enterprise activation key hash returns a verifiable enterprise token."""
⋮----
raw_key = "ENT-VALID-KEY-67890"
key_hash = hashlib.sha256(raw_key.encode("utf-8")).hexdigest()
⋮----
result = await activate_license(license_key=raw_key, db=mock_db)
⋮----
class TestFeatureFlags
⋮----
"""Tests for per-tier feature flag correctness."""
⋮----
def test_free_tier_features(self)
⋮----
"""Test free tier has only the right features."""
⋮----
token_json = issue_license_token(user_id="test", tier="free", expires_at=expires_at)
⋮----
features = set(token["features"])
⋮----
expected = {"local_tasks", "ollama_inference"}
unexpected = {"cloud_memory_sync", "unlimited_tasks", "saml_sso", "air_gapped"}
⋮----
def test_personal_pro_features(self)
⋮----
"""Test Personal Pro has correct features."""
⋮----
token_json = issue_license_token(user_id="test", tier="personal_pro", expires_at=expires_at)
⋮----
expected = {"local_tasks", "ollama_inference", "cloud_memory_sync", "unlimited_tasks"}
unexpected = {"shared_workflows", "saml_sso", "air_gapped"}
⋮----
def test_team_features(self)
⋮----
"""Test Team has correct features."""
⋮----
token_json = issue_license_token(user_id="test", tier="team", expires_at=expires_at)
⋮----
expected = {"shared_workflows", "org_memory", "admin_dashboard", "google_sso"}
unexpected = {"saml_sso", "air_gapped", "policy_engine"}
⋮----
def test_enterprise_features(self)
⋮----
"""Test Enterprise has all features including exclusive ones."""
⋮----
token_json = issue_license_token(user_id="test", tier="enterprise", expires_at=expires_at)
⋮----
expected = {"saml_sso", "policy_engine", "audit_export", "air_gapped", "support_sla"}
````

## File: extras/cloud_saas/tests/test_stripe_webhooks.py
````python
"""
Tests for the Stripe webhook handlers.

Tests cover:
  - Signature verification (valid + invalid)
  - Idempotency (duplicate event detection)
  - checkout.session.completed handler
  - customer.subscription.updated handler
  - customer.subscription.deleted handler
  - invoice.payment_failed handler
  - Error handling and rollback
"""
⋮----
def _make_stripe_provider_mock()
⋮----
"""A MagicMock that passes the handler's isinstance(StripeProvider) check."""
⋮----
def _empty_db_result()
⋮----
"""A DB result whose scalar_one_or_none() returns None (no existing row)."""
result = AsyncMock()
⋮----
@pytest.fixture
def mock_stripe_event()
⋮----
"""Create a standard mock Stripe webhook event."""
⋮----
@pytest.fixture
def mock_subscription_data()
⋮----
"""Create mock Stripe subscription data."""
⋮----
@pytest.fixture
def mock_db_session()
⋮----
"""Create a mock async DB session."""
session = AsyncMock()
⋮----
# Mock execute to return empty results by default
mock_result = AsyncMock()
⋮----
@pytest.fixture
def mock_user()
⋮----
"""Create a mock user."""
⋮----
user = MagicMock(spec=User)
⋮----
@pytest.fixture
def mock_subscription_record()
⋮----
"""Create a mock Subscription ORM record."""
⋮----
sub = MagicMock(spec=Subscription)
⋮----
class TestStripeWebhookSignature
⋮----
"""Tests for webhook signature verification."""
⋮----
def test_valid_signature_passes(self, mock_stripe_event)
⋮----
"""Test that a valid signature is accepted."""
⋮----
provider = StripeProvider()
# Mock the stripe module's construct_event to return a valid event
⋮----
event = provider.verify_webhook(b"{}", "valid_sig")
⋮----
def test_invalid_signature_rejected(self)
⋮----
"""Test that an invalid signature is rejected."""
⋮----
# The except clause needs a REAL exception class at
# stripe.error.SignatureVerificationError in order to catch.
class SigError(Exception)
⋮----
event = provider.verify_webhook(b"{}", "bad_sig")
⋮----
class TestStripeWebhookIdempotency
⋮----
"""Tests for webhook idempotency (LAW B3)."""
⋮----
@pytest.mark.asyncio
    async def test_duplicate_event_skipped(self, mock_db_session, mock_stripe_event)
⋮----
"""Test that duplicate events are detected and skipped."""
⋮----
# Mock the DB to return an existing processed event
⋮----
# Create a mock request
mock_request = MagicMock()
⋮----
# Mock the provider
⋮----
mock_provider = _make_stripe_provider_mock()
⋮----
result = await handle_stripe_webhook(mock_request, mock_db_session)
⋮----
# Verify no DB mutations happened
⋮----
class TestStripeWebhookCheckoutCompleted
⋮----
"""Tests for checkout.session.completed handler."""
⋮----
"""Test that a completed checkout creates a subscription and issues a license."""
⋮----
# Mock user lookup to return a user. First execute call is the
# idempotency check (must return None), second is the user lookup.
mock_user_result = AsyncMock()
⋮----
# Mock request
⋮----
# Mock provider
⋮----
# Verify subscription was added (first db.add), plus the
# ProcessedWebhookEvent dedupe record (second db.add)
⋮----
first_added = mock_db_session.add.call_args_list[0][0][0]
⋮----
# Verify license was issued
⋮----
"""Test that checkout without a matching user is handled gracefully."""
⋮----
# Mock user lookup to return None
⋮----
# Verify no subscription was added
mock_db_session.add.assert_called_once()  # Only the processed event record
⋮----
class TestStripeWebhookSubscriptionUpdated
⋮----
"""Tests for customer.subscription.updated handler."""
⋮----
"""Test that subscription updates re-issue the license token."""
⋮----
# Create an updated event
event = {
⋮----
# Mock subscription lookup to return existing record
mock_sub_result = AsyncMock()
⋮----
# Mock user lookup
⋮----
# Three execute calls: idempotency check, sub lookup, user lookup
⋮----
_empty_db_result(),  # First call: idempotency check (no duplicate)
mock_sub_result,  # Second call: subscription lookup
mock_user_result,  # Third call: user lookup
⋮----
# Verify license was re-issued
⋮----
"""Test that updates for unknown subscriptions create stub records."""
⋮----
# Mock subscription lookup to return None (unknown sub)
⋮----
# Verify stub subscription was added
⋮----
class TestStripeWebhookSubscriptionCanceled
⋮----
"""Tests for customer.subscription.deleted handler."""
⋮----
"""Test that cancellation sets status to 'canceled' without revoking immediately (LAW B2)."""
⋮----
# Mock subscription lookup to return existing record. First execute
# call is the idempotency check (must return None), second is the
# subscription lookup.
⋮----
# Verify status was set to canceled
⋮----
# Verify canceled_at was set
⋮----
@pytest.mark.asyncio
    async def test_subscription_canceled_unknown_skips(self, mock_db_session)
⋮----
"""Test that cancellation for unknown subscriptions is handled gracefully."""
⋮----
# Mock subscription lookup to return None
⋮----
class TestStripeWebhookPaymentFailed
⋮----
"""Tests for invoice.payment_failed handler."""
⋮----
@pytest.mark.asyncio
    async def test_payment_failed_logs_and_continues(self, mock_db_session)
⋮----
"""Test that payment failures are logged but don't revoke access (LAW B2 grace period)."""
⋮----
# No subscription mutations should happen for payment failures
# Only the processed event record is added
⋮----
class TestStripeWebhookErrorHandling
⋮----
"""Tests for webhook error handling."""
⋮----
@pytest.mark.asyncio
    async def test_handler_rollback_on_error(self, mock_db_session, mock_stripe_event)
⋮----
"""Test that errors trigger a rollback."""
⋮----
# First execute call is the idempotency check (outside the try
# block) — let it pass, then raise inside the handler so the
# rollback path is exercised.
⋮----
# Verify rollback was called
⋮----
@pytest.mark.asyncio
    async def test_invalid_signature_returns_400(self, mock_db_session)
⋮----
"""Test that invalid signatures return 400."""
````

## File: extras/cloud_saas/README.md
````markdown
# Optional Cloud & Enterprise SaaS Workspace

This directory contains optional, server-side and enterprise-only modules quarantined from the local-first desktop runtime (`nexus-ai`):

- `nexus_cloud_backend/` — FastAPI billing, auth, webhook, and marketplace API server
- `nexus_billing/` — Optional client-side license verification & metering helpers
- `nexus_enterprise/` — Optional SAML/OAuth SSO, policy engine, and SIEM exporter
- `docker-compose.yml` — PostgreSQL + Redis + cloud backend dev stack

None of these modules are imported by the desktop entrypoint (`main.py`), bundled into `NexusAI.spec`, or required in root `requirements.txt`.

## Running Cloud SaaS Tests

```bash
pip install -r requirements.txt
pytest tests/ -v
```
````

## File: extras/cloud_saas/requirements.txt
````
# NEXUS Cloud Backend & SaaS Extras — Python Dependencies
# Install only when running the optional cloud backend:
#   pip install -r extras/cloud_saas/requirements.txt

fastapi>=0.110.0
uvicorn[standard]>=0.27.0
sqlalchemy[asyncio]>=2.0.25
asyncpg>=0.29.0
psycopg2-binary>=2.9.9
alembic>=1.13.0
python-jose[cryptography]>=3.3.0
passlib[bcrypt]>=1.7.4
python-multipart>=0.0.6
stripe>=7.0.0
cryptography>=42.0.0
pydantic>=2.5.0
pydantic-settings>=2.1.0
email-validator>=2.1.0
PyJWT>=2.8.0
pytest>=8.0.0
pytest-asyncio>=0.23.0
httpx>=0.26.0
````

## File: frontend/public/favicon.svg
````xml
<svg xmlns="http://www.w3.org/2000/svg" width="48" height="46" fill="none" viewBox="0 0 48 46"><path fill="#863bff" d="M25.946 44.938c-.664.845-2.021.375-2.021-.698V33.937a2.26 2.26 0 0 0-2.262-2.262H10.287c-.92 0-1.456-1.04-.92-1.788l7.48-10.471c1.07-1.497 0-3.578-1.842-3.578H1.237c-.92 0-1.456-1.04-.92-1.788L10.013.474c.214-.297.556-.474.92-.474h28.894c.92 0 1.456 1.04.92 1.788l-7.48 10.471c-1.07 1.498 0 3.579 1.842 3.579h11.377c.943 0 1.473 1.088.89 1.83L25.947 44.94z" style="fill:#863bff;fill:color(display-p3 .5252 .23 1);fill-opacity:1"/><mask id="a" width="48" height="46" x="0" y="0" maskUnits="userSpaceOnUse" style="mask-type:alpha"><path fill="#000" d="M25.842 44.938c-.664.844-2.021.375-2.021-.698V33.937a2.26 2.26 0 0 0-2.262-2.262H10.183c-.92 0-1.456-1.04-.92-1.788l7.48-10.471c1.07-1.498 0-3.579-1.842-3.579H1.133c-.92 0-1.456-1.04-.92-1.787L9.91.473c.214-.297.556-.474.92-.474h28.894c.92 0 1.456 1.04.92 1.788l-7.48 10.471c-1.07 1.498 0 3.578 1.842 3.578h11.377c.943 0 1.473 1.088.89 1.832L25.843 44.94z" style="fill:#000;fill-opacity:1"/></mask><g mask="url(#a)"><g filter="url(#b)"><ellipse cx="5.508" cy="14.704" fill="#ede6ff" rx="5.508" ry="14.704" style="fill:#ede6ff;fill:color(display-p3 .9275 .9033 1);fill-opacity:1" transform="matrix(.00324 1 1 -.00324 -4.47 31.516)"/></g><g filter="url(#c)"><ellipse cx="10.399" cy="29.851" fill="#ede6ff" rx="10.399" ry="29.851" style="fill:#ede6ff;fill:color(display-p3 .9275 .9033 1);fill-opacity:1" transform="matrix(.00324 1 1 -.00324 -39.328 7.883)"/></g><g filter="url(#d)"><ellipse cx="5.508" cy="30.487" fill="#7e14ff" rx="5.508" ry="30.487" style="fill:#7e14ff;fill:color(display-p3 .4922 .0767 1);fill-opacity:1" transform="rotate(89.814 -25.913 -14.639)scale(1 -1)"/></g><g filter="url(#e)"><ellipse cx="5.508" cy="30.599" fill="#7e14ff" rx="5.508" ry="30.599" style="fill:#7e14ff;fill:color(display-p3 .4922 .0767 1);fill-opacity:1" transform="rotate(89.814 -32.644 -3.334)scale(1 -1)"/></g><g filter="url(#f)"><ellipse cx="5.508" cy="30.599" fill="#7e14ff" rx="5.508" ry="30.599" style="fill:#7e14ff;fill:color(display-p3 .4922 .0767 1);fill-opacity:1" transform="matrix(.00324 1 1 -.00324 -34.34 30.47)"/></g><g filter="url(#g)"><ellipse cx="14.072" cy="22.078" fill="#ede6ff" rx="14.072" ry="22.078" style="fill:#ede6ff;fill:color(display-p3 .9275 .9033 1);fill-opacity:1" transform="rotate(93.35 24.506 48.493)scale(-1 1)"/></g><g filter="url(#h)"><ellipse cx="3.47" cy="21.501" fill="#7e14ff" rx="3.47" ry="21.501" style="fill:#7e14ff;fill:color(display-p3 .4922 .0767 1);fill-opacity:1" transform="rotate(89.009 28.708 47.59)scale(-1 1)"/></g><g filter="url(#i)"><ellipse cx="3.47" cy="21.501" fill="#7e14ff" rx="3.47" ry="21.501" style="fill:#7e14ff;fill:color(display-p3 .4922 .0767 1);fill-opacity:1" transform="rotate(89.009 28.708 47.59)scale(-1 1)"/></g><g filter="url(#j)"><ellipse cx=".387" cy="8.972" fill="#7e14ff" rx="4.407" ry="29.108" style="fill:#7e14ff;fill:color(display-p3 .4922 .0767 1);fill-opacity:1" transform="rotate(39.51 .387 8.972)"/></g><g filter="url(#k)"><ellipse cx="47.523" cy="-6.092" fill="#7e14ff" rx="4.407" ry="29.108" style="fill:#7e14ff;fill:color(display-p3 .4922 .0767 1);fill-opacity:1" transform="rotate(37.892 47.523 -6.092)"/></g><g filter="url(#l)"><ellipse cx="41.412" cy="6.333" fill="#47bfff" rx="5.971" ry="9.665" style="fill:#47bfff;fill:color(display-p3 .2799 .748 1);fill-opacity:1" transform="rotate(37.892 41.412 6.333)"/></g><g filter="url(#m)"><ellipse cx="-1.879" cy="38.332" fill="#7e14ff" rx="4.407" ry="29.108" style="fill:#7e14ff;fill:color(display-p3 .4922 .0767 1);fill-opacity:1" transform="rotate(37.892 -1.88 38.332)"/></g><g filter="url(#n)"><ellipse cx="-1.879" cy="38.332" fill="#7e14ff" rx="4.407" ry="29.108" style="fill:#7e14ff;fill:color(display-p3 .4922 .0767 1);fill-opacity:1" transform="rotate(37.892 -1.88 38.332)"/></g><g filter="url(#o)"><ellipse cx="35.651" cy="29.907" fill="#7e14ff" rx="4.407" ry="29.108" style="fill:#7e14ff;fill:color(display-p3 .4922 .0767 1);fill-opacity:1" transform="rotate(37.892 35.651 29.907)"/></g><g filter="url(#p)"><ellipse cx="38.418" cy="32.4" fill="#47bfff" rx="5.971" ry="15.297" style="fill:#47bfff;fill:color(display-p3 .2799 .748 1);fill-opacity:1" transform="rotate(37.892 38.418 32.4)"/></g></g><defs><filter id="b" width="60.045" height="41.654" x="-19.77" y="16.149" color-interpolation-filters="sRGB" filterUnits="userSpaceOnUse"><feFlood flood-opacity="0" result="BackgroundImageFix"/><feBlend in="SourceGraphic" in2="BackgroundImageFix" result="shape"/><feGaussianBlur result="effect1_foregroundBlur_2002_17158" stdDeviation="7.659"/></filter><filter id="c" width="90.34" height="51.437" x="-54.613" y="-7.533" color-interpolation-filters="sRGB" filterUnits="userSpaceOnUse"><feFlood flood-opacity="0" result="BackgroundImageFix"/><feBlend in="SourceGraphic" in2="BackgroundImageFix" result="shape"/><feGaussianBlur result="effect1_foregroundBlur_2002_17158" stdDeviation="7.659"/></filter><filter id="d" width="79.355" height="29.4" x="-49.64" y="2.03" color-interpolation-filters="sRGB" filterUnits="userSpaceOnUse"><feFlood flood-opacity="0" result="BackgroundImageFix"/><feBlend in="SourceGraphic" in2="BackgroundImageFix" result="shape"/><feGaussianBlur result="effect1_foregroundBlur_2002_17158" stdDeviation="4.596"/></filter><filter id="e" width="79.579" height="29.4" x="-45.045" y="20.029" color-interpolation-filters="sRGB" filterUnits="userSpaceOnUse"><feFlood flood-opacity="0" result="BackgroundImageFix"/><feBlend in="SourceGraphic" in2="BackgroundImageFix" result="shape"/><feGaussianBlur result="effect1_foregroundBlur_2002_17158" stdDeviation="4.596"/></filter><filter id="f" width="79.579" height="29.4" x="-43.513" y="21.178" color-interpolation-filters="sRGB" filterUnits="userSpaceOnUse"><feFlood flood-opacity="0" result="BackgroundImageFix"/><feBlend in="SourceGraphic" in2="BackgroundImageFix" result="shape"/><feGaussianBlur result="effect1_foregroundBlur_2002_17158" stdDeviation="4.596"/></filter><filter id="g" width="74.749" height="58.852" x="15.756" y="-17.901" color-interpolation-filters="sRGB" filterUnits="userSpaceOnUse"><feFlood flood-opacity="0" result="BackgroundImageFix"/><feBlend in="SourceGraphic" in2="BackgroundImageFix" result="shape"/><feGaussianBlur result="effect1_foregroundBlur_2002_17158" stdDeviation="7.659"/></filter><filter id="h" width="61.377" height="25.362" x="23.548" y="2.284" color-interpolation-filters="sRGB" filterUnits="userSpaceOnUse"><feFlood flood-opacity="0" result="BackgroundImageFix"/><feBlend in="SourceGraphic" in2="BackgroundImageFix" result="shape"/><feGaussianBlur result="effect1_foregroundBlur_2002_17158" stdDeviation="4.596"/></filter><filter id="i" width="61.377" height="25.362" x="23.548" y="2.284" color-interpolation-filters="sRGB" filterUnits="userSpaceOnUse"><feFlood flood-opacity="0" result="BackgroundImageFix"/><feBlend in="SourceGraphic" in2="BackgroundImageFix" result="shape"/><feGaussianBlur result="effect1_foregroundBlur_2002_17158" stdDeviation="4.596"/></filter><filter id="j" width="56.045" height="63.649" x="-27.636" y="-22.853" color-interpolation-filters="sRGB" filterUnits="userSpaceOnUse"><feFlood flood-opacity="0" result="BackgroundImageFix"/><feBlend in="SourceGraphic" in2="BackgroundImageFix" result="shape"/><feGaussianBlur result="effect1_foregroundBlur_2002_17158" stdDeviation="4.596"/></filter><filter id="k" width="54.814" height="64.646" x="20.116" y="-38.415" color-interpolation-filters="sRGB" filterUnits="userSpaceOnUse"><feFlood flood-opacity="0" result="BackgroundImageFix"/><feBlend in="SourceGraphic" in2="BackgroundImageFix" result="shape"/><feGaussianBlur result="effect1_foregroundBlur_2002_17158" stdDeviation="4.596"/></filter><filter id="l" width="33.541" height="35.313" x="24.641" y="-11.323" color-interpolation-filters="sRGB" filterUnits="userSpaceOnUse"><feFlood flood-opacity="0" result="BackgroundImageFix"/><feBlend in="SourceGraphic" in2="BackgroundImageFix" result="shape"/><feGaussianBlur result="effect1_foregroundBlur_2002_17158" stdDeviation="4.596"/></filter><filter id="m" width="54.814" height="64.646" x="-29.286" y="6.009" color-interpolation-filters="sRGB" filterUnits="userSpaceOnUse"><feFlood flood-opacity="0" result="BackgroundImageFix"/><feBlend in="SourceGraphic" in2="BackgroundImageFix" result="shape"/><feGaussianBlur result="effect1_foregroundBlur_2002_17158" stdDeviation="4.596"/></filter><filter id="n" width="54.814" height="64.646" x="-29.286" y="6.009" color-interpolation-filters="sRGB" filterUnits="userSpaceOnUse"><feFlood flood-opacity="0" result="BackgroundImageFix"/><feBlend in="SourceGraphic" in2="BackgroundImageFix" result="shape"/><feGaussianBlur result="effect1_foregroundBlur_2002_17158" stdDeviation="4.596"/></filter><filter id="o" width="54.814" height="64.646" x="8.244" y="-2.416" color-interpolation-filters="sRGB" filterUnits="userSpaceOnUse"><feFlood flood-opacity="0" result="BackgroundImageFix"/><feBlend in="SourceGraphic" in2="BackgroundImageFix" result="shape"/><feGaussianBlur result="effect1_foregroundBlur_2002_17158" stdDeviation="4.596"/></filter><filter id="p" width="39.409" height="43.623" x="18.713" y="10.588" color-interpolation-filters="sRGB" filterUnits="userSpaceOnUse"><feFlood flood-opacity="0" result="BackgroundImageFix"/><feBlend in="SourceGraphic" in2="BackgroundImageFix" result="shape"/><feGaussianBlur result="effect1_foregroundBlur_2002_17158" stdDeviation="4.596"/></filter></defs></svg>
````

## File: frontend/public/icons.svg
````xml
<svg xmlns="http://www.w3.org/2000/svg">
  <symbol id="bluesky-icon" viewBox="0 0 16 17">
    <g clip-path="url(#bluesky-clip)"><path fill="#08060d" d="M7.75 7.735c-.693-1.348-2.58-3.86-4.334-5.097-1.68-1.187-2.32-.981-2.74-.79C.188 2.065.1 2.812.1 3.251s.241 3.602.398 4.13c.52 1.744 2.367 2.333 4.07 2.145-2.495.37-4.71 1.278-1.805 4.512 3.196 3.309 4.38-.71 4.987-2.746.608 2.036 1.307 5.91 4.93 2.746 2.72-2.746.747-4.143-1.747-4.512 1.702.189 3.55-.4 4.07-2.145.156-.528.397-3.691.397-4.13s-.088-1.186-.575-1.406c-.42-.19-1.06-.395-2.741.79-1.755 1.24-3.64 3.752-4.334 5.099"/></g>
    <defs><clipPath id="bluesky-clip"><path fill="#fff" d="M.1.85h15.3v15.3H.1z"/></clipPath></defs>
  </symbol>
  <symbol id="discord-icon" viewBox="0 0 20 19">
    <path fill="#08060d" d="M16.224 3.768a14.5 14.5 0 0 0-3.67-1.153c-.158.286-.343.67-.47.976a13.5 13.5 0 0 0-4.067 0c-.128-.306-.317-.69-.476-.976A14.4 14.4 0 0 0 3.868 3.77C1.546 7.28.916 10.703 1.231 14.077a14.7 14.7 0 0 0 4.5 2.306q.545-.748.965-1.587a9.5 9.5 0 0 1-1.518-.74q.191-.14.372-.293c2.927 1.369 6.107 1.369 8.999 0q.183.152.372.294-.723.437-1.52.74.418.838.963 1.588a14.6 14.6 0 0 0 4.504-2.308c.37-3.911-.63-7.302-2.644-10.309m-9.13 8.234c-.878 0-1.599-.82-1.599-1.82 0-.998.705-1.82 1.6-1.82.894 0 1.614.82 1.599 1.82.001 1-.705 1.82-1.6 1.82m5.91 0c-.878 0-1.599-.82-1.599-1.82 0-.998.705-1.82 1.6-1.82.893 0 1.614.82 1.599 1.82 0 1-.706 1.82-1.6 1.82"/>
  </symbol>
  <symbol id="documentation-icon" viewBox="0 0 21 20">
    <path fill="none" stroke="#aa3bff" stroke-linecap="round" stroke-linejoin="round" stroke-width="1.35" d="m15.5 13.333 1.533 1.322c.645.555.967.833.967 1.178s-.322.623-.967 1.179L15.5 18.333m-3.333-5-1.534 1.322c-.644.555-.966.833-.966 1.178s.322.623.966 1.179l1.534 1.321"/>
    <path fill="none" stroke="#aa3bff" stroke-linecap="round" stroke-linejoin="round" stroke-width="1.35" d="M17.167 10.836v-4.32c0-1.41 0-2.117-.224-2.68-.359-.906-1.118-1.621-2.08-1.96-.599-.21-1.349-.21-2.848-.21-2.623 0-3.935 0-4.983.369-1.684.591-3.013 1.842-3.641 3.428C3 6.449 3 7.684 3 10.154v2.122c0 2.558 0 3.838.706 4.726q.306.383.713.671c.76.536 1.79.64 3.581.66"/>
    <path fill="none" stroke="#aa3bff" stroke-linecap="round" stroke-linejoin="round" stroke-width="1.35" d="M3 10a2.78 2.78 0 0 1 2.778-2.778c.555 0 1.209.097 1.748-.047.48-.129.854-.503.982-.982.145-.54.048-1.194.048-1.749a2.78 2.78 0 0 1 2.777-2.777"/>
  </symbol>
  <symbol id="github-icon" viewBox="0 0 19 19">
    <path fill="#08060d" fill-rule="evenodd" d="M9.356 1.85C5.05 1.85 1.57 5.356 1.57 9.694a7.84 7.84 0 0 0 5.324 7.44c.387.079.528-.168.528-.376 0-.182-.013-.805-.013-1.454-2.165.467-2.616-.935-2.616-.935-.349-.91-.864-1.143-.864-1.143-.71-.48.051-.48.051-.48.787.051 1.2.805 1.2.805.695 1.194 1.817.857 2.268.649.064-.507.27-.857.49-1.052-1.728-.182-3.545-.857-3.545-3.87 0-.857.31-1.558.8-2.104-.078-.195-.349-1 .077-2.078 0 0 .657-.208 2.14.805a7.5 7.5 0 0 1 1.946-.26c.657 0 1.328.092 1.946.26 1.483-1.013 2.14-.805 2.14-.805.426 1.078.155 1.883.078 2.078.502.546.799 1.247.799 2.104 0 3.013-1.818 3.675-3.558 3.87.284.247.528.714.528 1.454 0 1.052-.012 1.896-.012 2.156 0 .208.142.455.528.377a7.84 7.84 0 0 0 5.324-7.441c.013-4.338-3.48-7.844-7.773-7.844" clip-rule="evenodd"/>
  </symbol>
  <symbol id="social-icon" viewBox="0 0 20 20">
    <path fill="none" stroke="#aa3bff" stroke-linecap="round" stroke-linejoin="round" stroke-width="1.35" d="M12.5 6.667a4.167 4.167 0 1 0-8.334 0 4.167 4.167 0 0 0 8.334 0"/>
    <path fill="none" stroke="#aa3bff" stroke-linecap="round" stroke-linejoin="round" stroke-width="1.35" d="M2.5 16.667a5.833 5.833 0 0 1 8.75-5.053m3.837.474.513 1.035c.07.144.257.282.414.309l.93.155c.596.1.736.536.307.965l-.723.73a.64.64 0 0 0-.152.531l.207.903c.164.715-.213.991-.84.618l-.872-.52a.63.63 0 0 0-.577 0l-.872.52c-.624.373-1.003.094-.84-.618l.207-.903a.64.64 0 0 0-.152-.532l-.723-.729c-.426-.43-.289-.864.306-.964l.93-.156a.64.64 0 0 0 .412-.31l.513-1.034c.28-.562.735-.562 1.012 0"/>
  </symbol>
  <symbol id="x-icon" viewBox="0 0 19 19">
    <path fill="#08060d" fill-rule="evenodd" d="M1.893 1.98c.052.072 1.245 1.769 2.653 3.77l2.892 4.114c.183.261.333.48.333.486s-.068.089-.152.183l-.522.593-.765.867-3.597 4.087c-.375.426-.734.834-.798.905a1 1 0 0 0-.118.148c0 .01.236.017.664.017h.663l.729-.83c.4-.457.796-.906.879-.999a692 692 0 0 0 1.794-2.038c.034-.037.301-.34.594-.675l.551-.624.345-.392a7 7 0 0 1 .34-.374c.006 0 .93 1.306 2.052 2.903l2.084 2.965.045.063h2.275c1.87 0 2.273-.003 2.266-.021-.008-.02-1.098-1.572-3.894-5.547-2.013-2.862-2.28-3.246-2.273-3.266.008-.019.282-.332 2.085-2.38l2-2.274 1.567-1.782c.022-.028-.016-.03-.65-.03h-.674l-.3.342a871 871 0 0 1-1.782 2.025c-.067.075-.405.458-.75.852a100 100 0 0 1-.803.91c-.148.172-.299.344-.99 1.127-.304.343-.32.358-.345.327-.015-.019-.904-1.282-1.976-2.808L6.365 1.85H1.8zm1.782.91 8.078 11.294c.772 1.08 1.413 1.973 1.425 1.984.016.017.241.02 1.05.017l1.03-.004-2.694-3.766L7.796 5.75 5.722 2.852l-1.039-.004-1.039-.004z" clip-rule="evenodd"/>
  </symbol>
</svg>
````

## File: frontend/src/config/hud.config.ts
````typescript
import type { Config, State, StateConfig } from '../types'
````

## File: frontend/src/main.tsx
````typescript
import React from 'react'
import ReactDOM from 'react-dom/client'
import App from './App'
````

## File: frontend/.gitignore
````
# Logs
logs
*.log
npm-debug.log*
yarn-debug.log*
yarn-error.log*
pnpm-debug.log*
lerna-debug.log*

node_modules
dist
dist-ssr
*.local

# Editor directories and files
.vscode/*
!.vscode/extensions.json
.idea
.DS_Store
*.suo
*.ntvs*
*.njsproj
*.sln
*.sw?
````

## File: frontend/package.json
````json
{
  "name": "frontend",
  "private": true,
  "version": "0.0.0",
  "type": "module",
  "scripts": {
    "dev": "vite",
    "build": "tsc && vite build",
    "preview": "vite preview"
  },
  "devDependencies": {
    "typescript": "~6.0.2",
    "vite": "^8.3.0"
  },
  "dependencies": {
    "@types/react": "^19.3.0",
    "@types/react-dom": "^19.3.0",
    "@types/three": "^0.170.0",
    "@vitejs/plugin-react": "^6.1.2",
    "postprocessing": "^6.37.0",
    "react": "^19.3.1",
    "react-dom": "^19.3.1",
    "three": "^0.170.0"
  }
}
````

## File: frontend/tsconfig.json
````json
{
  "compilerOptions": {
    "target": "es2023",
    "module": "esnext",
    "lib": ["ES2023", "DOM"],
    "types": ["vite/client"],
    "skipLibCheck": true,
    "moduleResolution": "bundler",
    "allowImportingTsExtensions": true,
    "verbatimModuleSyntax": true,
    "moduleDetection": "force",
    "noEmit": true,
    "jsx": "react-jsx",
    "noUnusedLocals": true,
    "noUnusedParameters": true,
    "erasableSyntaxOnly": true,
    "noFallthroughCasesInSwitch": true
  },
  "include": ["src"]
}
````

## File: nexus/__init__.py
````python
# NEXUS AI v4.0
````

## File: nexus/server.py
````python
"""
NEXUS AI — Local OpenAI-Compatible HTTP Endpoint (`nexus serve`).
Bound to 127.0.0.1 by default using Python stdlib ThreadingHTTPServer so external
editors/tools can talk to Nexus AI without bundling FastAPI/Uvicorn in desktop builds.
"""
⋮----
logger = logging.getLogger("nexus.server")
⋮----
MAX_BODY_BYTES = 2 * 1024 * 1024  # 2 MB cap
CompletionHandler = Callable[[Dict[str, Any]], str]
⋮----
def _default_completion_handler(payload: Dict[str, Any]) -> str
⋮----
"""Route an OpenAI chat completion request through Nexus AI's LLMRouter."""
messages = payload.get("messages") or []
model = str(payload.get("model") or "").strip()
temperature = payload.get("temperature")
max_tokens = payload.get("max_tokens")
⋮----
router = get_llm_router()
⋮----
async def _run() -> str
⋮----
kwargs: Dict[str, Any] = {"messages": messages}
⋮----
resp = await router.generate(**kwargs)
⋮----
def _is_loopback_host(host: str) -> bool
⋮----
"""Create a configured local OpenAI-compatible ThreadingHTTPServer."""
⋮----
handler_fn = completion_handler or _default_completion_handler
⋮----
class _NexusHTTPHandler(BaseHTTPRequestHandler)
⋮----
protocol_version = "HTTP/1.1"
⋮----
def log_message(self, format: str, *args: Any) -> None
⋮----
def _send_json(self, status: int, data: Dict[str, Any]) -> None
⋮----
body = json.dumps(data).encode("utf-8")
⋮----
def do_GET(self) -> None
⋮----
path = self.path.split("?", 1)[0]
spec = load_runtime_spec()
⋮----
created = int(time.time())
model_ids: List[str] = [
seen: set[str] = set()
items = []
⋮----
def do_POST(self) -> None
⋮----
content_length = int(self.headers.get("Content-Length", "0"))
⋮----
raw_body = self.rfile.read(content_length)
⋮----
payload = json.loads(raw_body.decode("utf-8"))
⋮----
messages = payload.get("messages")
⋮----
model = str(payload.get("model") or spec.intelligence.fast_model or "nexus-local")
stream = bool(payload.get("stream", False))
⋮----
reply_text = str(handler_fn(payload) or "")
⋮----
completion_id = f"chatcmpl-{uuid.uuid4().hex[:12]}"
⋮----
prompt_tokens = sum(len(str(m.get("content", "")).split()) for m in messages if isinstance(m, dict))
completion_tokens = len(reply_text.split())
⋮----
chunk = {
⋮----
server = ThreadingHTTPServer((host, port), _NexusHTTPHandler)
⋮----
"""Start the local OpenAI-compatible HTTP endpoint and block until Ctrl+C."""
server = create_local_server(host=host, port=port, allow_remote=allow_remote)
````

## File: nexus_brain/chief_of_staff.py
````python
"""
NEXUS AI v4.0 — Personal Chief of Staff & Growth Engine
Merged from potlakai/nus (/brief, /due, /quest, /level, /capture) and
potlakai/nus-companion (leftoff.js, growth/engine.js).

Manages:
- Explicit deadlines & urgency scanning (/due, /brief)
- Daily 3 quests (Due Pressure, Get Ahead, Skill Level-Up) with streaks (/quest)
- Miyagi-mode Lv1->Lv10 skill tracks (/level)
- Quick capture into clean categorized vault entries (/capture)
- 'Where I Left Off' context breadcrumbs (leftoff)
"""
⋮----
def _default_vault_dir() -> Path
⋮----
def _slug(text: str) -> str
⋮----
class ChiefOfStaff
⋮----
"""Persistent chief-of-staff vault for deadlines, quests, skills, notes, and leftoff state."""
⋮----
def __init__(self, vault_dir: Optional[Path] = None, today_fn=None) -> None
⋮----
def _load(self) -> Dict[str, Any]
⋮----
def _save(self) -> None
⋮----
# ── Deadlines & /due ──────────────────────────────────────────────────────
⋮----
def add_deadline(self, title: str, due_date: str, course_or_project: str = "General", is_exam: bool = False) -> Dict[str, Any]
⋮----
entry = {
⋮----
def get_due(self, days_ahead: int = 7) -> Dict[str, Any]
⋮----
today = self._today_fn()
⋮----
d = datetime.strptime(item["due_date"], "%Y-%m-%d").date()
⋮----
delta = (d - today).days
rec = {**item, "days_left": delta}
⋮----
# ── Skill Tracks (/level) ─────────────────────────────────────────────────
⋮----
def start_skill(self, skill: str, goal: str = "") -> Dict[str, Any]
⋮----
slug = _slug(skill)
existing = self._state["skills"].get(slug)
⋮----
track = {
⋮----
def list_skills(self) -> List[Dict[str, Any]]
⋮----
def record_skill_rep(self, skill_slug: str) -> Optional[Dict[str, Any]]
⋮----
track = self._state["skills"].get(skill_slug)
⋮----
leveled_up = False
⋮----
leveled_up = True
⋮----
# ── Daily 3 Quests (/quest) ───────────────────────────────────────────────
⋮----
def generate_quests(self) -> Dict[str, Any]
⋮----
today_str = self._today_fn().isoformat()
⋮----
due = self.get_due(days_ahead=14)
q1_src = (due["today"] or due["overdue"] or due["upcoming"] or [None])[0]
q2_src = due["upcoming"][1] if len(due["upcoming"]) > 1 else (due["upcoming"][0] if due["upcoming"] and due["upcoming"][0] != q1_src else None)
skills = self.list_skills()
q3_skill = skills[0] if skills else None
⋮----
quests = [
⋮----
def complete_quests(self, numbers: List[int]) -> Dict[str, Any]
⋮----
day = self.generate_quests()
completed = []
leveled = []
⋮----
res = self.record_skill_rep(q["skill_slug"])
⋮----
def get_streak(self) -> int
⋮----
dates = sorted(self._state["quests"].keys(), reverse=True)
streak = 0
⋮----
items = self._state["quests"][d].get("items", [])
⋮----
# ── Quick Capture (/capture) ──────────────────────────────────────────────
⋮----
def capture(self, text: str, kind: str = "note", tags: Optional[List[str]] = None) -> Dict[str, Any]
⋮----
# ── Where I Left Off (leftoff) ────────────────────────────────────────────
⋮----
def record_leftoff(self, app_or_project: str, summary: str, file_or_url: str = "") -> Dict[str, Any]
⋮----
def get_leftoff(self) -> Dict[str, Any]
⋮----
# ── Morning Brief (/brief) ────────────────────────────────────────────────
⋮----
def morning_brief(self) -> Dict[str, Any]
⋮----
due = self.get_due(days_ahead=7)
quests = self.generate_quests()
⋮----
leftoff = self.get_leftoff()
⋮----
_cos: Optional[ChiefOfStaff] = None
⋮----
def get_chief_of_staff() -> ChiefOfStaff
⋮----
_cos = ChiefOfStaff()
````

## File: nexus_brain/complexity.py
````python
"""
NEXUS AI v4.0 — Query Complexity Analyzer & Model Capabilities
Merged from OpenUltron (`learning/routing/complexity.py`, `server/model_capabilities.py`).

Scores user queries across 5 independent signals (length, domain, reasoning,
multi-part subtasks, creative complexity) to pick an appropriate token budget
and identify non-chat embedding models vs thinking models.
"""
⋮----
_CODE_PATTERNS = re.compile(
_MATH_PATTERNS = re.compile(
_REASONING_PATTERNS = re.compile(
_MULTI_STEP_PATTERNS = re.compile(
_CREATIVE_PATTERNS = re.compile(
_MULTI_STEP_PAIRS = (
_CREATIVE_PAIRS = (
⋮----
_THINKING_MODEL_PATTERNS = re.compile(
⋮----
_EMBEDDING_MODEL_PREFIXES = (
⋮----
_TOKEN_TIERS: Dict[str, int] = {
⋮----
@dataclass(frozen=True)
class ComplexityResult
⋮----
score: float
tier: str
suggested_max_tokens: int
signals: Dict[str, object]
⋮----
def _ordered_words(text: str, first: re.Pattern[str], second: re.Pattern[str]) -> bool
⋮----
opening = first.search(text)
⋮----
def score_complexity(query: str) -> ComplexityResult
⋮----
"""Score query complexity 0.0 (trivial) to 1.0 (very_complex) and suggest a token budget."""
text = query or ""
signals: Dict[str, object] = {}
score = 0.0
⋮----
length = len(text)
⋮----
length_score = 0.0
⋮----
length_score = 0.3
⋮----
length_score = 0.6
⋮----
length_score = 0.8
⋮----
length_score = 1.0
⋮----
has_code = bool(_CODE_PATTERNS.search(text))
has_math = bool(_MATH_PATTERNS.search(text))
domain_score = 1.0 if (has_code and has_math) else (0.8 if has_math else (0.7 if has_code else 0.0))
⋮----
has_reasoning = bool(_REASONING_PATTERNS.search(text))
has_multi_step = bool(_MULTI_STEP_PATTERNS.search(text)) or any(
reasoning_score = (
⋮----
n_questions = text.count("?")
n_subtasks = len(re.findall(r"^\s*(?:\d+[.)]|[-*])\s", text, re.M))
multi_part = n_questions + n_subtasks
multi_score = 0.0 if multi_part <= 1 else (0.5 if multi_part <= 3 else 1.0)
⋮----
has_creative = bool(_CREATIVE_PATTERNS.search(text)) or any(
creative_score = 0.7 if has_creative else 0.0
⋮----
score = max(0.0, min(1.0, score))
⋮----
tier = "trivial"
⋮----
tier = "simple"
⋮----
tier = "moderate"
⋮----
tier = "complex"
⋮----
tier = "very_complex"
⋮----
def is_thinking_model(model_name: str) -> bool
⋮----
"""Return True if *model_name* emits hidden reasoning tokens before final content."""
⋮----
def adjust_tokens_for_model(suggested: int, model_name: Optional[str] = None) -> int
⋮----
"""Double token budget for reasoning/thinking models so final content is never truncated."""
⋮----
def is_embed_only_model(model_name: str) -> bool
⋮----
"""Return True if *model_name* is an embedding-only model unsuitable for chat."""
name = (model_name or "").strip().lower()
leaf = name.rsplit("/", 1)[-1].split(":", 1)[0]
````

## File: nexus_brain/learning_gate.py
````python
"""
NEXUS AI — Closed-Loop Eval-Gated Learning (OpenJarvis pattern).

Connects execution traces (`timing.py` + `telemetry.py`) to `SkillDiscovery` and
`AdaptivePlaybook`, ensuring newly discovered skills or strategy heuristics are
ONLY promoted when they pass non-regression checks against the offline eval suite:
  - Zero leak / injection / secret regressions
  - Valid referenced tools in ToolRegistry
  - Non-regressing Top-K retrieval accuracy & latency budget
"""
⋮----
logger = logging.getLogger("nexus.learning_gate")
⋮----
@dataclass(slots=True)
class TraceRecord
⋮----
request_id: str
query: str
tools: List[str]
duration_ms: float
outcome: float
backend_used: str = "unknown"
routed_intent: str = "general"
timestamp: float = field(default_factory=time.time)
⋮----
def to_trace_dict(self) -> Dict[str, Any]
⋮----
class ExecutionTraceBuffer
⋮----
"""Thread-safe ring buffer linking runtime timing/telemetry events to learning."""
⋮----
def __init__(self, maxlen: int = 500) -> None
⋮----
def record(self, trace: TraceRecord) -> None
⋮----
mc = get_metrics_collector()
⋮----
def list_traces(self, limit: int = 200) -> List[Dict[str, Any]]
⋮----
items = list(self._buf)[-max(1, limit) :]
⋮----
def clear(self) -> None
⋮----
_TRACE_BUFFER = ExecutionTraceBuffer()
⋮----
def get_execution_trace_buffer() -> ExecutionTraceBuffer
⋮----
@dataclass(slots=True)
class GateVerdict
⋮----
approved: bool
reasons: List[str] = field(default_factory=list)
baseline_metrics: Dict[str, Any] = field(default_factory=dict)
⋮----
class EvalGate
⋮----
"""
    Non-regression evaluation gate protecting SkillCatalog and AdaptivePlaybook
    against poisoned heuristics, latency regressions, or retrieval drops.
    """
⋮----
def __init__(self, *, latency_budget_ms: float = 50.0) -> None
⋮----
def get_baseline(self, *, refresh: bool = False) -> Dict[str, Any]
⋮----
scorecard = run_offline_eval_suite(print_report=False)
metrics = dict(scorecard.summary)
⋮----
def _check_text_safety(self, text: str, label: str, reasons: List[str]) -> None
⋮----
scan = scan_for_injection(text)
⋮----
"""Gate an AdaptivePlaybook lesson/heuristic before promotion."""
reasons: List[str] = []
⋮----
baseline: Dict[str, Any] = {}
⋮----
baseline = self.get_baseline(refresh=True)
⋮----
p95 = float(baseline.get("reflex_p95_ms", 0.0))
⋮----
ceiling = max(5000.0, float(baseline["reflex_p95_ms"]) * 200.0)
⋮----
"""Gate a discovered tool-sequence skill before promoting into SkillCatalog / SKILL.md."""
⋮----
name = str(getattr(skill, "name", "") or "")
desc = str(getattr(skill, "description", "") or "")
seq = list(getattr(skill, "tool_sequence", []) or getattr(skill, "recommended_tools", []) or [])
⋮----
reg = ToolRegistry()
⋮----
available = set(reg.list_tools())
unknown = [t for t in seq if t not in available]
⋮----
@staticmethod
    def _record_verdict(approved: bool, reasons: List[str], baseline: Dict[str, Any]) -> GateVerdict
````

## File: nexus_brain/persona.py
````python
"""
NEXUS AI — Living Spoken Personality Engine.
Reads `[persona]` from nexus.toml and provides:
  - Spoken-first voice prompt injection (natural contractions, no markdown/bullets unless requested)
  - Split temperatures (0.05–0.1 for JSON tool/DAG planning, 0.65–0.75 for spoken replies)
  - Varied, charming fast-path reply pools for deterministic commands
"""
⋮----
logger = logging.getLogger("nexus.persona")
⋮----
def get_persona_config()
⋮----
"""Return validated PersonaSpec from nexus.toml (or safe defaults)."""
⋮----
def get_conversational_temperature() -> float
⋮----
"""
    Natural conversational temperature in [0.65, 0.75] driven by `[persona]`.
    Never used for JSON tool-selection or DAG planning calls (those stay 0.0–0.1).
    """
cfg = get_persona_config()
humor = float(getattr(cfg, "humor_level", 0.7))
warmth = float(getattr(cfg, "warmth_level", 0.8))
blend = 0.65 + 0.10 * max(0.0, min(1.0, (humor + warmth) / 2.0))
⋮----
def get_planning_temperature() -> float
⋮----
"""Deterministic temperature (0.0–0.1) for JSON tool selection and DAG planning."""
⋮----
def build_voice_persona_prompt(mode: Literal["chat", "planner"] = "chat") -> str
⋮----
"""
    Build the spoken-first voice persona block for RESPONSE_AI_SYSTEM_PROMPT and SYSTEM_PROMPT.
    """
⋮----
name = getattr(cfg, "name", "NEXUS") or "NEXUS"
style = getattr(cfg, "style", "witty_warm") or "witty_warm"
jester = bool(getattr(cfg, "jester_banter", True))
⋮----
banter_clause = (
warmth_clause = (
⋮----
lines = [
⋮----
def _pick(options: Sequence[str]) -> str
⋮----
def _pretty_app_label(raw_name: str) -> str
⋮----
cleaned = (raw_name or "that app").strip()
mapping = {
⋮----
"""
    Generate a varied, natural spoken reply for 0.1s deterministic fast paths.
    Replaces flat canned responses with alive, spoken phrasing.
    """
a = dict(args or {})
⋮----
err = (str(error or result or "something tripped up")).strip().rstrip(".")
⋮----
raw_app = str(a.get("name") or a.get("app_name") or "application").strip()
⋮----
app = _pretty_app_label(str(a.get("name") or a.get("app_name") or "that app"))
⋮----
act = str(a.get("action") or "").lower()
media = str(a.get("media_action") or "").lower()
lvl = a.get("level", 50)
⋮----
action = str(a.get("action") or "").lower()
⋮----
mode = str(a.get("mode") or "time").lower()
now = datetime.now()
time_str = now.strftime("%I:%M %p").lstrip("0")
date_str = now.strftime("%A, %B %d, %Y").replace(" 0", " ")
⋮----
def format_system_monitor_spoken(result: Any, metric: str = "summary") -> str
⋮----
"""Turn system_monitor JSON/dict output into natural spoken status."""
data = result
⋮----
parsed = json.loads(data)
⋮----
data = parsed["result"]
⋮----
data = parsed
⋮----
bat = data.get("battery", data)
⋮----
pct = round(float(bat["percent"]))
plugged = bat.get("power_plugged")
⋮----
mins = bat.get("secsleft_minutes")
⋮----
cpu = data.get("cpu", {})
pct = cpu.get("percent_total")
⋮----
cpu_pct = data.get("cpu_percent")
ram_pct = data.get("ram_percent")
````

## File: nexus_brain/proactive_engine.py
````python
"""
NEXUS AI v4.0 — Cooldown-Gated Proactive Nudge Engine
Inspired by potlakai/nus-desktop (companion/src/proactive.js).

Surfaces non-intrusive nudges for due/upcoming scheduled tasks or saved
app walkthroughs, with per-day snoozing and a 20-minute global cooldown.
"""
⋮----
class ProactiveEngine
⋮----
COOLDOWN_SECONDS = 20 * 60
⋮----
def __init__(self, now_fn: Optional[Callable[[], float]] = None) -> None
⋮----
def snooze(self, key: str) -> None
⋮----
today = datetime.fromtimestamp(self._now()).strftime("%Y-%m-%d")
⋮----
now = self._now()
today = datetime.fromtimestamp(now).strftime("%Y-%m-%d")
⋮----
def _is_fresh(key: str) -> bool
⋮----
key = f"task:{upcoming_task_id}:{today}"
⋮----
proc = (fg_process or "").strip().lower()
app_changed = bool(proc and proc != self._last_app)
⋮----
key = f"app:{proc}:{today}"
````

## File: nexus_brain/scheduler.py
````python
"""
NEXUS AI v4.0 — Persistent Background Task Scheduler
Inspired by OpenJarvis scheduler primitives.

Supports:
  - "once": relative duration ("60", "5m", "2h") or ISO-8601 timestamp
  - "interval": recurring every N seconds/minutes/hours ("300", "10m", "1h")
  - "daily": recurring daily at HH:MM (local time)
Persisted to APP_ROOT/schedules.json.
"""
⋮----
logger = logging.getLogger("nexus.scheduler")
⋮----
_DURATION_RE = re.compile(r"^\s*(\d+(?:\.\d+)?)\s*([smhd]?)\s*$", re.I)
⋮----
def _parse_duration_seconds(value: str) -> Optional[float]
⋮----
m = _DURATION_RE.match(value or "")
⋮----
amount = float(m.group(1))
unit = m.group(2).lower()
multiplier = {"": 1, "s": 1, "m": 60, "h": 3600, "d": 86400}[unit]
⋮----
"""Compute the next run datetime (local naive) for a schedule."""
now = now or datetime.now()
stype = (schedule_type or "").strip().lower()
val = (schedule_value or "").strip()
⋮----
secs = _parse_duration_seconds(val)
⋮----
target = now.replace(
⋮----
@dataclass
class ScheduledTask
⋮----
id: str
prompt: str
schedule_type: str  # "once" | "interval" | "daily"
schedule_value: str
status: str = "active"  # "active" | "completed" | "cancelled"
next_run: Optional[str] = None
last_run: Optional[str] = None
created_at: str = field(default_factory=lambda: datetime.now().isoformat())
⋮----
def to_dict(self) -> Dict[str, Optional[str]]
⋮----
@classmethod
    def from_dict(cls, data: Dict) -> "ScheduledTask"
⋮----
class TaskScheduler
⋮----
"""JSON-backed background scheduler for timed and recurring prompts."""
⋮----
def set_callback(self, callback: Callable[[ScheduledTask], None]) -> None
⋮----
next_dt = compute_next_run(schedule_type, schedule_value)
⋮----
task = ScheduledTask(
⋮----
def list_tasks(self, include_inactive: bool = False) -> List[ScheduledTask]
⋮----
tasks = list(self._tasks.values())
⋮----
def cancel(self, task_id: str) -> bool
⋮----
task = self._tasks.get(task_id)
⋮----
def run_due_tasks(self, now: Optional[datetime] = None) -> List[ScheduledTask]
⋮----
due: List[ScheduledTask] = []
⋮----
due_at = datetime.fromisoformat(task.next_run)
⋮----
nxt = compute_next_run(task.schedule_type, task.schedule_value, now=now)
⋮----
def start(self) -> None
⋮----
def stop(self) -> None
⋮----
def _poll_loop(self) -> None
⋮----
def _load(self) -> None
⋮----
data = json.loads(self._store_path.read_text(encoding="utf-8"))
⋮----
t = ScheduledTask.from_dict(item)
⋮----
def _save(self) -> None
⋮----
payload = [t.to_dict() for t in self._tasks.values()]
⋮----
@lru_cache(maxsize=1)
def get_task_scheduler() -> TaskScheduler
⋮----
"""Return the singleton TaskScheduler instance."""
````

## File: nexus_brain/skill_engine.py
````python
"""
NEXUS AI — Unified SkillEngine (agentskills.io `SKILL.md` standard).

Consolidates Nexus AI's four overlapping automation subsystems into ONE
architecture with backward-compatible adapters and legacy migrations:
  - SkillCatalog      (built-in + custom markdown skills)
  - WalkthroughStore  (app UI step-by-step walkthroughs)
  - WorkflowCompiler  (parameterized deterministic DAG/step workflows)
  - PlaybookEngine    (keyword/intent-matched playbooks & sub-playbooks)
  - SkillDiscovery    (trace-mined recurring multi-tool skills)
"""
⋮----
logger = logging.getLogger("nexus.skill_engine")
⋮----
def _slugify(raw: str, default: str = "unnamed-skill") -> str
⋮----
"""Normalize any name/ID into a safe directory-friendly kebab-case slug."""
cleaned = re.sub(r"[^a-zA-Z0-9_-]+", "-", (raw or "").strip().lower())
cleaned = re.sub(r"-+", "-", cleaned).strip("-_")
⋮----
@dataclass(slots=True)
class SkillParameterSpec
⋮----
"""Runtime input parameter slot declared in SKILL.md frontmatter."""
⋮----
name: str
description: str = ""
type: str = "string"
default: Any = ""
required: bool = False
choices: List[str] = field(default_factory=list)
⋮----
def to_dict(self) -> Dict[str, Any]
⋮----
@classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SkillParameterSpec"
⋮----
@dataclass(slots=True)
class SkillStepSpec
⋮----
"""Optional deterministic execution step attached to a SKILL.md skill."""
⋮----
id: str = "step_1"
⋮----
tool: str = ""  # tool_name | "llm" | "sub_playbook" | "sub_skill"
tool_input: Dict[str, Any] = field(default_factory=dict)
depends_on: List[str] = field(default_factory=list)
output_key: str = ""
retry_on_failure: bool = False
max_retries: int = 1
can_fail_safely: bool = False
timeout_seconds: int = 30
requires_human_checkpoint: bool = False
llm_prompt_template: Optional[str] = None
sub_playbook: Optional[str] = None
⋮----
out: Dict[str, Any] = {
⋮----
@classmethod
    def from_dict(cls, data: Dict[str, Any], index: int = 1) -> "SkillStepSpec"
⋮----
raw_input = data.get("tool_input")
⋮----
raw_input = data.get("params")
⋮----
@dataclass
class SkillSpec
⋮----
"""Canonical agentskills.io skill definition (YAML frontmatter + Markdown)."""
⋮----
instructions: str = ""
kind: str = "skill"  # "skill" | "workflow" | "walkthrough" | "playbook" | "discovered"
version: str = "1.0.0"
author: str = "NEXUS AI"
tags: List[str] = field(default_factory=list)
recommended_tools: List[str] = field(default_factory=list)
trigger_keywords: List[str] = field(default_factory=list)
trigger_intents: List[str] = field(default_factory=list)
app: str = ""
parameters: List[SkillParameterSpec] = field(default_factory=list)
steps: List[SkillStepSpec] = field(default_factory=list)
instruction_steps: List[str] = field(default_factory=list)
required_tools: List[str] = field(default_factory=list)
required_human_setup: str = ""
output_schema: Dict[str, str] = field(default_factory=dict)
created_at: str = field(default_factory=lambda: datetime.now().isoformat())
updated_at: str = field(default_factory=lambda: datetime.now().isoformat())
execution_count: int = 0
last_execution: str = ""
avg_duration_ms: float = 0.0
success_rate: float = 1.0
metadata: Dict[str, Any] = field(default_factory=dict)
source_path: Optional[Path] = None
⋮----
@property
    def slug(self) -> str
⋮----
@dataclass(slots=True)
class SkillExecutionResult
⋮----
"""Unified execution outcome for SKILL.md steps, workflows, and playbooks."""
⋮----
skill_name: str
success: bool
results: Dict[str, Any] = field(default_factory=dict)
state: Dict[str, Any] = field(default_factory=dict)
failed_steps: List[Tuple[str, str]] = field(default_factory=list)
errors: List[str] = field(default_factory=list)
duration_ms: float = 0.0
partial: bool = False
⋮----
_FRONTMATTER_RE = re.compile(r"\A---\s*\r?\n(.*?)\r?\n---\s*(?:\r?\n(.*))?\Z", re.DOTALL)
_STEPS_FENCE_RE = re.compile(r"```(?:yaml|json)\s+steps\s*\r?\n(.*?)```", re.DOTALL | re.IGNORECASE)
⋮----
def parse_skill_md(text: str, *, source_path: Optional[Path] = None) -> SkillSpec
⋮----
"""Parse an agentskills.io SKILL.md string into a validated SkillSpec."""
m = _FRONTMATTER_RE.match(text.lstrip("\ufeff"))
frontmatter: Dict[str, Any] = {}
body = text
⋮----
raw_fm = m.group(1)
body = (m.group(2) or "").strip()
loaded = yaml.safe_load(raw_fm)
⋮----
frontmatter = loaded
⋮----
name = str(frontmatter.get("name") or (source_path.parent.name if source_path else "")).strip()
⋮----
raw_steps = frontmatter.get("steps") or []
⋮----
fence_match = _STEPS_FENCE_RE.search(body)
⋮----
parsed_fence = yaml.safe_load(fence_match.group(1))
⋮----
raw_steps = parsed_fence
⋮----
steps = [
params = [
⋮----
instruction_steps = [
⋮----
def render_skill_md(skill: SkillSpec) -> str
⋮----
"""Serialize a SkillSpec to canonical agentskills.io SKILL.md format."""
fm: Dict[str, Any] = {
⋮----
yaml_str = yaml.safe_dump(fm, sort_keys=False, allow_unicode=True).strip()
body = skill.instructions.strip()
⋮----
lines = [f"# {skill.name}", ""]
⋮----
desc = st.description or st.tool
⋮----
body = "\n".join(lines)
⋮----
def builtin_skill_specs() -> List[SkillSpec]
⋮----
"""Build the 25 default NEXUS skills (agentskills.io native definitions)."""
defs = [
⋮----
class SkillEngine
⋮----
"""
    Unified skill store, matcher, migrator, and deterministic executor backed by
    agentskills.io `SKILL.md` files.
    """
⋮----
@property
    def skills_dir(self) -> Path
⋮----
# ─── Loading & Registration ──────────────────────────────────────────
⋮----
def reload(self) -> int
⋮----
"""Reload skills from `skills_dir` (`<slug>/SKILL.md` and `*.md`)."""
preserved = (
⋮----
loaded = 0
candidates: List[Path] = []
⋮----
spec = parse_skill_md(md_path.read_text(encoding="utf-8"), source_path=md_path)
⋮----
# Also migrate any loose legacy JSON skill definitions found directly in skills_dir
⋮----
spec = self.migrate_skill_json(json_path)
⋮----
"""Register or update a skill and write canonical `<skills_dir>/<slug>/SKILL.md`."""
⋮----
slug = skill.slug
target_dir = self._dir / slug
⋮----
md_path = target_dir / "SKILL.md"
⋮----
def unregister(self, name_or_slug: str, *, delete_disk: bool = True) -> bool
⋮----
"""Remove a skill from memory (and its SKILL.md directory if requested)."""
target = self.get(name_or_slug)
⋮----
parent = target.source_path.parent
⋮----
# ─── Query & Matching ────────────────────────────────────────────────
⋮----
def list_skills(self, *, kind: Optional[str] = None) -> List[SkillSpec]
⋮----
items = list(self._skills.values())
⋮----
items = [s for s in items if s.kind == kind]
⋮----
def get(self, name: str) -> Optional[SkillSpec]
⋮----
key = (name or "").strip()
⋮----
low = key.lower()
slug = _slugify(key, default="")
⋮----
q = (query or "").strip().lower()
a = (app or "").strip().lower()
out: List[SkillSpec] = []
⋮----
"""Match a natural-language goal using trigger keywords (+1) and intents (+2)."""
candidates = self.list_skills(kind=kind)
⋮----
goal_lower = (goal or "").lower()
best: Optional[SkillSpec] = None
best_score = 0
⋮----
score = 0
⋮----
best_score = score
best = skill
⋮----
# ─── Template Resolution & Execution ─────────────────────────────────
⋮----
"""
        Recursively substitute `{{param}}` and `${state_key}` placeholders across
        strings, dicts, and lists.
        """
merged: Dict[str, Any] = {}
⋮----
resolved = value
⋮----
resolved = re.sub(
⋮----
key = resolved[2:-1].strip()
⋮----
"""
        Execute deterministic steps on a SkillSpec, respecting `depends_on`,
        retries, human checkpoints, and nested sub-skills/sub-playbooks.
        """
start = time.perf_counter()
exec_params = dict(params or {})
pb_state: Dict[str, Any] = dict(state or {})
⋮----
results: Dict[str, Any] = {}
failed_steps: List[Tuple[str, str]] = []
errors: List[str] = []
⋮----
tool_executor = _default_tool_executor
⋮----
completed: set[str] = set()
steps = list(skill.steps)
⋮----
progress = False
⋮----
progress = True
⋮----
attempts = max(step.max_retries, 2 if step.retry_on_failure else 1)
step_success = False
step_output: Any = ""
last_err = ""
⋮----
step_output = await _default_llm_executor(step, pb_state)
⋮----
step_output = await llm_executor(step, pb_state)
⋮----
sub_name = step.sub_playbook or ""
sub = self.get(sub_name)
⋮----
sub_res = await self.execute(
⋮----
step_output = json.dumps(asdict(sub_res), default=str)
⋮----
resolved_input = self.resolve_templates(step.tool_input, exec_params, pb_state)
step_output = await tool_executor(step.tool, resolved_input, False)
⋮----
step_success = True
⋮----
last_err = str(exc)
⋮----
duration_ms = (time.perf_counter() - start) * 1000
⋮----
msg = "Dependency cycle detected or stuck — cannot proceed"
⋮----
success = len(failed_steps) == 0
⋮----
@staticmethod
    def _check_human_checkpoint(skill_name: str, step: SkillStepSpec) -> None
⋮----
store = get_approval_store()
perm_key = f"skill.{_slugify(skill_name)}.{_slugify(step.id)}"
perm = store.get_permission(perm_key)
⋮----
n = skill.execution_count + 1
⋮----
# ─── Trace-Based Skill Discovery ─────────────────────────────────────
⋮----
"""Mine recurring successful multi-tool sequences into SKILL.md specs."""
seq_outcomes: Dict[Tuple[str, ...], List[float]] = defaultdict(list)
seq_inputs: Dict[Tuple[str, ...], List[str]] = defaultdict(list)
⋮----
tools = _extract_trace_tools(trace)
outcome = _extract_trace_outcome(trace)
query = _extract_trace_query(trace)
⋮----
upper = min(max_sequence_length + 1, len(tools) + 1)
⋮----
seq = tuple(tools[start : start + length])
⋮----
results: List[Tuple[SkillSpec, int, float]] = []
⋮----
freq = len(outcomes)
avg = sum(outcomes) / len(outcomes) if outcomes else 0.0
⋮----
name = "auto-" + "-".join(s.replace("_", "-") for s in seq)
desc = f"Auto-discovered workflow: {' -> '.join(seq)} (seen {freq}x)"
instr = "\n".join(f"{i + 1}. Call `{t}`" for i, t in enumerate(seq))
⋮----
spec = SkillSpec(
⋮----
# ─── Legacy Format Converters & Migrations ───────────────────────────
⋮----
def migrate_skill_json(self, json_path: Path, *, persist: bool = True) -> Optional[SkillSpec]
⋮----
"""Convert a legacy `~/.nexus_ai/skills/*.json` file into SKILL.md."""
data = json.loads(Path(json_path).read_text(encoding="utf-8"))
⋮----
def migrate_walkthroughs_json(self, json_path: Path, *, persist: bool = True) -> List[SkillSpec]
⋮----
"""Convert legacy `walkthroughs.json` entries into `kind='walkthrough'` SKILL.md skills."""
p = Path(json_path)
⋮----
raw_items = json.loads(p.read_text(encoding="utf-8"))
migrated: List[SkillSpec] = []
⋮----
wt_id = str(item.get("id") or uuid.uuid4().hex[:8])
app = str(item.get("app", "")).strip().lower()
goal = str(item.get("goal", "")).strip()
steps_list = [str(s).strip() for s in (item.get("steps") or []) if str(s).strip()]
name = f"walkthrough-{_slugify(app, 'app')}-{_slugify(wt_id, uuid.uuid4().hex[:6])}"
⋮----
def migrate_nexflow_json(self, json_path: Path, *, persist: bool = True) -> SkillSpec
⋮----
"""Convert a `.nexflow.json` workflow file into `kind='workflow'` SKILL.md."""
⋮----
data = json.loads(p.read_text(encoding="utf-8"))
name = str(data.get("name") or p.stem.replace(".nexflow", "")).strip()
params = [SkillParameterSpec.from_dict(param) for param in (data.get("parameters") or [])]
steps = [SkillStepSpec.from_dict(st, idx + 1) for idx, st in enumerate(data.get("steps") or [])]
⋮----
def migrate_playbook_json(self, json_path: Path, *, persist: bool = True) -> SkillSpec
⋮----
"""Convert a legacy `~/.nexus_ai/playbooks/*.json` file into `kind='playbook'` SKILL.md."""
⋮----
def migrate_all_legacy(self, app_root: Path = APP_ROOT) -> Dict[str, int]
⋮----
"""Migrate any legacy JSON skills, walkthroughs, workflows, and playbooks to SKILL.md."""
counts = {"skills": 0, "walkthroughs": 0, "workflows": 0, "playbooks": 0}
⋮----
skills_dir = app_root / "skills"
⋮----
wt_file = app_root / "walkthroughs.json"
⋮----
migrated = self.migrate_walkthroughs_json(wt_file, persist=True)
⋮----
wf_dir = app_root / "workflows"
⋮----
pb_dir = app_root / "playbooks"
⋮----
# ─── Default Executors & Trace Helpers ───────────────────────────────────────
⋮----
async def _default_tool_executor(tool_name: str, tool_input: Dict[str, Any], is_ui: bool = False) -> str
⋮----
registry = get_tool_registry()
res = registry.execute(tool_name, **tool_input)
⋮----
res = await res
⋮----
async def _default_llm_executor(step: SkillStepSpec, pb_state: Dict[str, Any]) -> str
⋮----
prompt = step.llm_prompt_template.format(
response = await get_llm_router().generate(
⋮----
def _extract_trace_tools(trace: Any) -> List[str]
⋮----
steps = trace.get("steps", []) if isinstance(trace, dict) else getattr(trace, "steps", [])
tools: List[str] = []
⋮----
st = step.get("step_type", "tool_call")
⋮----
name = step.get("tool_name") or step.get("name") or ""
⋮----
st = getattr(step, "step_type", "")
st_val = getattr(st, "value", str(st))
⋮----
name = getattr(step, "tool_name", "") or getattr(step, "name", "")
⋮----
inp = getattr(step, "input", {}) or {}
⋮----
name = inp.get("tool", "") or ""
⋮----
def _extract_trace_outcome(trace: Any) -> float
⋮----
raw = (
⋮----
low = raw.strip().lower()
⋮----
def _extract_trace_query(trace: Any) -> str
⋮----
@lru_cache(maxsize=1)
def get_skill_engine() -> SkillEngine
⋮----
"""Return the singleton unified SkillEngine."""
````

## File: nexus_cli/installer.py
````python
"""
NEXUS AI v4.0 — Plugin installer: downloads from plugin marketplace.
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Handles plugin installation from the marketplace or local files.
"""
⋮----
logger = logging.getLogger("nexus.cli.installer")
⋮----
class PluginInstaller
⋮----
"""
    Plugin installation manager.
    
    Handles:
    - Downloading plugins from marketplace
    - Installing from local .py files
    - Validating plugin manifests
    - Managing plugin dependencies
    """
⋮----
def __init__(self)
⋮----
def install(self, plugin_name: str, source: Optional[str] = None) -> bool
⋮----
"""
        Install a plugin.
        
        Args:
            plugin_name: Name of the plugin to install.
            source: Optional source URL or file path.
                   If None, attempts marketplace download.
        
        Returns:
            True if installation succeeded.
        """
⋮----
def _install_from_marketplace(self, plugin_name: str) -> bool
⋮----
"""Install a plugin from the marketplace."""
⋮----
def _install_from_source(self, plugin_name: str, source: str) -> bool
⋮----
"""Install a plugin from a local file path."""
source_path = Path(source)
⋮----
dest = self._plugin_dir / f"{plugin_name}.py"
⋮----
def uninstall(self, plugin_name: str) -> bool
⋮----
"""Uninstall a plugin."""
plugin_file = self._plugin_dir / f"{plugin_name}.py"
⋮----
def list_installed(self) -> list
⋮----
"""List all installed plugins."""
plugins = list(self._plugin_dir.glob("*.py"))
````

## File: nexus_config/hardware.py
````python
"""
NEXUS AI — Hardware Auto-Profiler & Diagnostics (OpenJarvis pattern).
Detects CPU, system RAM, GPU/VRAM, Ollama/llama.cpp availability, installed models,
and audio I/O devices, then recommends local Q4 quantizations suited to hardware.
"""
⋮----
logger = logging.getLogger("nexus.hardware")
⋮----
@dataclass(slots=True)
class GpuInfo
⋮----
vendor: str = ""
name: str = ""
vram_gb: float = 0.0
compute_capability: str = ""
count: int = 0
⋮----
@dataclass(slots=True)
class HardwareInfo
⋮----
platform: str = ""
cpu_brand: str = ""
cpu_count: int = 1
ram_gb: float = 0.0
available_ram_gb: float = 0.0
gpu: Optional[GpuInfo] = None
⋮----
@dataclass(slots=True)
class HardwareRecommendation
⋮----
tier: str
engine: str
fast_model: str
deep_model: str
vision_model: str
stt_model: str
quantization: str
notes: str
⋮----
@dataclass(slots=True)
class EngineProbe
⋮----
name: str
url: str
healthy: bool = False
models: List[str] = field(default_factory=list)
error: str = ""
⋮----
@dataclass(slots=True)
class AudioDeviceSummary
⋮----
available: bool = False
input_devices: List[str] = field(default_factory=list)
output_devices: List[str] = field(default_factory=list)
default_input: str = ""
default_output: str = ""
⋮----
@dataclass(slots=True)
class CheckResult
⋮----
status: str  # "ok" | "warn" | "fail" | "info"
summary: str
details: str = ""
⋮----
@dataclass(slots=True)
class DoctorReport
⋮----
hardware: HardwareInfo
recommendation: HardwareRecommendation
engines: Dict[str, EngineProbe]
audio: AudioDeviceSummary
config_path: str
config_valid: bool
config_error: str
primitives: Dict[str, Dict[str, Any]]
checks: List[CheckResult]
⋮----
def to_dict(self) -> Dict[str, Any]
⋮----
def _run_cmd(cmd: List[str], timeout: float = 5.0) -> str
⋮----
proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
⋮----
def _detect_cpu_brand() -> str
⋮----
sys_name = platform.system()
⋮----
brand = platform.processor().strip()
⋮----
raw = _run_cmd(["wmic", "cpu", "get", "name"])
lines = [ln.strip() for ln in raw.splitlines() if ln.strip() and ln.strip().lower() != "name"]
⋮----
def _detect_ram_gb() -> tuple[float, float]
⋮----
vm = psutil.virtual_memory()
⋮----
def _detect_nvidia_gpu() -> Optional[GpuInfo]
⋮----
raw = _run_cmd(
⋮----
parts = [p.strip() for p in raw.splitlines()[0].split(",")]
name = parts[0]
vram_mb = float(parts[1])
count = int(parts[2]) if len(parts) > 2 else 1
cap = parts[3] if len(parts) > 3 else ""
⋮----
def _detect_amd_gpu() -> Optional[GpuInfo]
⋮----
raw = _run_cmd(["rocm-smi", "--showproductname"])
⋮----
def detect_hardware() -> HardwareInfo
⋮----
"""Auto-detect CPU, system RAM, and GPU/VRAM with graceful fallbacks."""
⋮----
gpu = _detect_nvidia_gpu() or _detect_amd_gpu()
⋮----
def recommend_profile(hw: HardwareInfo) -> HardwareRecommendation
⋮----
"""
    Recommend local models and quantization matching hardware constraints.
    Explicitly handles 4 GB VRAM laptops (e.g. GTX 1650 Ti) and 12 GB CPU-only machines.
    """
gpu = hw.gpu
⋮----
def probe_engine(name: str, url: str, *, timeout: float = 1.5) -> EngineProbe
⋮----
"""Check whether Ollama or llama.cpp endpoint responds locally."""
endpoint = f"{url.rstrip('/')}/api/tags" if name == "ollama" else f"{url.rstrip('/')}/v1/models"
⋮----
resp = httpx.get(endpoint, timeout=timeout)
⋮----
data = resp.json()
models: List[str] = []
⋮----
models = [m.get("name", "") for m in data.get("models", []) if m.get("name")]
⋮----
models = [m.get("id", "") for m in data.get("data", []) if m.get("id")]
⋮----
def detect_audio_devices() -> AudioDeviceSummary
⋮----
"""Inspect system microphones and speakers safely."""
⋮----
devices = sd.query_devices()
inputs: List[str] = []
outputs: List[str] = []
⋮----
name = str(dev.get("name", "")).strip()
⋮----
default_in = ""
default_out = ""
⋮----
default_in = str(devices[in_idx].get("name", ""))
⋮----
default_out = str(devices[out_idx].get("name", ""))
⋮----
"""Collect hardware, backend, config, and audio diagnostics."""
hw = detect_hardware()
rec = recommend_profile(hw)
⋮----
resolved_path = resolve_toml_path(config_path)
config_valid = True
config_error = ""
⋮----
spec = load_runtime_spec(resolved_path)
⋮----
spec = NexusRuntimeSpec()
config_valid = False
config_error = str(exc)
⋮----
engines: Dict[str, EngineProbe] = {}
⋮----
audio = detect_audio_devices()
checks: List[CheckResult] = [
⋮----
ollama_probe = engines["ollama"]
⋮----
def format_doctor_report(report: DoctorReport) -> str
⋮----
"""Format a human-readable diagnostic report for `nexus doctor`."""
tag_map = {"ok": "[OK]  ", "warn": "[WARN]", "fail": "[FAIL]", "info": "[INFO]"}
lines = [
⋮----
tag = tag_map.get(chk.status, "[INFO]")
⋮----
rec = report.recommendation
⋮----
def build_recommended_spec(hw: Optional[HardwareInfo] = None, *, engine_override: Optional[str] = None) -> NexusRuntimeSpec
⋮----
"""Create a NexusRuntimeSpec tuned for detected hardware."""
info = hw or detect_hardware()
rec = recommend_profile(info)
⋮----
spec.engine.default = engine_override or rec.engine  # type: ignore[assignment]
⋮----
"""Detect hardware and write a validated nexus.toml config file."""
target = output_path or (Path.cwd() / "nexus.toml")
target = Path(target).expanduser()
⋮----
spec = build_recommended_spec(hw, engine_override=engine_override)
⋮----
hw_comment = (
toml_text = render_runtime_toml(spec, hardware_comment=hw_comment)
````

## File: nexus_memory/__init__.py
````python
"""Memory Subsystem"""
````

## File: nexus_memory/fact_extractor.py
````python
"""
NEXUS AI v4.0 — Defensive Durable Fact Extractor
Merged from OpenUltron (`memory/extractor.py`).

Extracts durable, long-term user facts/preferences from a conversation turn,
gracefully parsing JSON arrays or bulleted output, and refuses secrets/credentials
before persisting anything to long-term memory.
"""
⋮----
logger = logging.getLogger("nexus.fact_extractor")
⋮----
_DEFAULT_SYSTEM_PROMPT = (
⋮----
class FactExtractor
⋮----
"""Extract memory-worthy durable facts from a conversation exchange. Never raises."""
⋮----
def extract(self, user_text: str, assistant_text: str = "") -> List[str]
⋮----
"""Synchronously extract durable facts (best-effort, never raises)."""
user_text = (user_text or "").strip()
⋮----
exchange = f"User: {user_text}"
⋮----
messages = [
⋮----
client = self._llm
⋮----
client = get_llm_router()
⋮----
return []  # Caller should use extract_async inside active event loop
⋮----
resp = asyncio.run(
⋮----
resp = client.generate(messages=messages, temperature=0.0, max_tokens=512)
⋮----
content = resp.get("content", "") if isinstance(resp, dict) else str(getattr(resp, "content", resp) or "")
⋮----
async def extract_async(self, user_text: str, assistant_text: str = "") -> List[str]
⋮----
"""Async version of extract() safe to call from orchestrator background tasks."""
⋮----
norm = re.sub(r"^(?:(?:hey|ok|okay|hi|hello)\s+)?(?:nexus|jarvis|ultron)[\s,!.:;?]*", "", user_text, flags=re.IGNORECASE).strip().lower()
⋮----
resp = await client.generate(messages=messages, role="voice", temperature=0.0, max_tokens=512)
⋮----
def _parse(self, content: str) -> List[str]
⋮----
raw = self._coerce_to_list(content)
facts: List[str] = []
seen = set()
⋮----
fact = self._clean_fact(item)
⋮----
low = fact.lower()
⋮----
@staticmethod
    def _coerce_to_list(content: str) -> List[str]
⋮----
match = re.search(r"\[.*\]", content, re.DOTALL)
⋮----
parsed = json.loads(match.group(0))
⋮----
items: List[str] = []
⋮----
line = line.strip()
⋮----
line = re.sub(r"^\s*(?:[-*•]|\d+[.)])\s*", "", line)
⋮----
def _clean_fact(self, item: str) -> str
⋮----
fact = str(item).strip().strip("\"'").strip()
⋮----
fact = fact[: self._max_fact_chars].rstrip()
````

## File: nexus_memory/user_profile.py
````python
"""
NEXUS AI v4.0 — Persistent User Profile (USER.md) & Quick Fact Store
Merged from OpenUltron (`tools/user_profile_manage.py`, `server/assistant_tools.py` memory).

Maintains:
- USER.md: Human-editable Markdown profile entries at APP_ROOT/USER.md
- facts table: SQLite quick-remembered facts (secret-filtered, capped at 200)
"""
⋮----
class UserProfileStore
⋮----
"""Manages USER.md entries and quick SQLite remembered facts."""
⋮----
def _connect(self) -> sqlite3.Connection
⋮----
def _init_db(self) -> None
⋮----
con = self._connect()
⋮----
# ── Quick Facts (remember / forget / recall) ─────────────────────────────
⋮----
def remember(self, fact: str) -> Dict[str, object]
⋮----
clean = re.sub(r"\s+", " ", str(fact or "")).strip()[:300]
⋮----
def forget(self, query: str) -> int
⋮----
words = str(query or "").strip()
⋮----
n = con.execute("DELETE FROM memory WHERE fact LIKE ?", (f"%{words}%",)).rowcount
⋮----
def recall(self, limit: int = 40) -> List[str]
⋮----
lim = max(1, min(int(limit or 40), 200))
⋮----
rows = con.execute("SELECT fact FROM memory ORDER BY id DESC LIMIT ?", (lim,)).fetchall()
⋮----
# ── USER.md Profile Entries ──────────────────────────────────────────────
⋮----
def read_profile(self) -> str
⋮----
def add_profile_entry(self, entry: str) -> Dict[str, object]
⋮----
clean = (entry or "").strip()
⋮----
existing = self.read_profile().rstrip()
prefix = f"{existing}\n" if existing else "# User Profile\n\n"
⋮----
def update_profile_entry(self, old: str, new: str) -> Dict[str, object]
⋮----
text = self.read_profile()
⋮----
def remove_profile_entry(self, entry: str) -> Dict[str, object]
⋮----
lines = self.read_profile().splitlines()
kept = [ln for ln in lines if entry not in ln]
⋮----
@lru_cache(maxsize=1)
def get_user_profile() -> UserProfileStore
````

## File: nexus_overlay/config.py
````python
"""
NEXUS AI v4.0 — Ring Overlay Configuration
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Centralized configuration for the ring overlay process.
All visual parameters, WebSocket settings, and window behavior in one place.
"""
⋮----
logger = logging.getLogger("nexus.overlay.config")
⋮----
@dataclass
class OverlayConfig
⋮----
"""
    Configuration for the ring overlay.
    
    All visual parameters, WebSocket settings, and window behavior.
    """
# WebSocket
ws_host: str = "127.0.0.1"
ws_port: int = 8765
ws_path: str = "/nexus/overlay"
⋮----
# Window
window_width: int = 360
window_height: int = 520
window_x: Optional[int] = None  # None = auto (bottom-right)
window_y: Optional[int] = None
always_on_top: bool = True
frameless: bool = True
transparent: bool = True
resizable: bool = False
⋮----
# Visual - Rings
ring_count: int = 3
ring_base_radius_ratio: float = 0.22
ring_multipliers: tuple = (1.0, 0.78, 0.58)
ring_line_widths: tuple = (2.5, 1.5, 1.5)
ring_dash_patterns: tuple = ([14, 6], [2, 10], [14, 6])
ring_rotation_speeds: tuple = (1.0, -1.3, 1.6)
ring_shadow_blur: int = 14
ring_global_alphas: tuple = (0.85, 0.7, 0.55)
⋮----
# Visual - Radial Bars
bar_count: int = 40
bar_base_radius_ratio: float = 1.15
bar_min_length: int = 10
bar_max_length: int = 44
bar_line_width: int = 2
bar_shadow_blur: int = 8
⋮----
# Visual - Core
core_radius_ratio: float = 0.32
core_shadow_blur: int = 20
⋮----
# Visual - Particles
particle_burst_count: int = 18
particle_base_speed: float = 0.6
particle_speed_variance: float = 1.2
particle_base_life: float = 1.0
particle_decay_min: float = 0.01
particle_decay_max: float = 0.025
particle_size: float = 2.2
particle_shadow_blur: int = 10
⋮----
# Visual - Breathing/Idle
idle_breathe_speed: float = 1100  # ms per cycle
idle_breathe_amplitude: float = 0.03
active_breathe_factor: float = 0.08
⋮----
# Visual - Radar Sweep (thinking state)
sweep_speed_factor: float = 0.03
sweep_arc_angle: float = 0.5  # radians
⋮----
# Visual - Error Jitter
error_jitter_probability: float = 0.15
error_jitter_alpha: float = 0.25
⋮----
# Visual - State debounce
state_debounce_ms: int = 150
⋮----
# State colors (matching provided implementation)
states: dict = field(default_factory=lambda: {
⋮----
# Audio
fft_size: int = 1024
fft_bins: int = 40  # Number of bins to send to overlay
sample_rate: int = 16000
audio_buffer_seconds: float = 0.5
⋮----
# Performance
target_fps: int = 60
max_cpu_percent: float = 15.0
⋮----
# Persistence
config_file: Path = field(default_factory=lambda: APP_ROOT / "overlay_config.json")
⋮----
def to_dict(self) -> dict
⋮----
"""Convert to dictionary for JSON serialization."""
data = asdict(self)
# Convert Path to string
⋮----
# Convert tuples to lists
⋮----
@classmethod
    def from_dict(cls, data: dict) -> "OverlayConfig"
⋮----
"""Create config from dictionary."""
# Convert lists back to tuples
⋮----
# Convert config_file back to Path
⋮----
def save(self) -> None
⋮----
"""Save config to file."""
⋮----
@classmethod
    def load(cls) -> "OverlayConfig"
⋮----
"""Load config from file, or create default."""
config = cls()
⋮----
data = json.load(f)
config = cls.from_dict(data)
⋮----
# Merge with settings from .env if available
def _merge_with_settings(config: OverlayConfig) -> OverlayConfig
⋮----
"""Merge config with settings from nexus_config.settings."""
settings = get_settings()
⋮----
# Override with settings if present
⋮----
@lru_cache(maxsize=1)
def get_overlay_config() -> OverlayConfig
⋮----
"""
    Get the singleton OverlayConfig instance.
    
    Loads from file, merges with settings, returns cached instance.
    """
config = OverlayConfig.load()
config = _merge_with_settings(config)
````

## File: nexus_overlay/README.md
````markdown
# NEXUS Ring Overlay

A transparent, frameless, always-on-top, audio-reactive circular HUD overlay for NEXUS AI. Runs as a separate pywebview process communicating with the NEXUS core via local WebSocket.

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        NEXUS Core Process                        │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐              │
│  │ Orchestrator│  │WakeWordDaemon│  │  TTSEngine  │              │
│  └──────┬──────┘  └──────┬──────┘  └──────┬──────┘              │
│         │                │                │                      │
│         ▼                ▼                ▼                      │
│  ┌─────────────────────────────────────────────┐               │
│  │         OverlayIntegration                   │               │
│  │  ┌─────────────┐  ┌─────────────────────┐  │               │
│  │  │ WebSocket   │  │ AudioTapManager     │  │               │
│  │  │ Server      │  │ (FFT → bins)        │  │               │
│  │  └──────┬──────┘  └──────────┬──────────┘  │               │
│  └─────────┼────────────────────┼─────────────┘               │
└────────────┼────────────────────┼─────────────────────────────┘
           │ WebSocket            │ PCM frames
           ▼                      ▼
┌─────────────────────────────────────────────────────────────────┐
│                      Overlay Process (pywebview)                 │
│  ┌─────────────────────────────────────────────────────────────┐│
│  │  overlay.html (Canvas 2D - Ring Visualization)             ││
│  │  - Concentric counter-rotating rings                       ││
│  │  - Radial frequency bars (FFT bins)                        ││
│  │  - Particle bursts on state transitions                    ││
│  │  - Idle breathing pulse                                     ││
│  │  - Radar sweep wedge (thinking)                            ││
│  │  - Error jitter/pulse                                       ││
│  └─────────────────────────────────────────────────────────────┘│
└─────────────────────────────────────────────────────────────────┘
```

## Components

| File | Purpose |
|------|---------|
| `overlay_process.py` | Pywebview entry point - frameless transparent window |
| `websocket_server.py` | WebSocket server (runs in core process) |
| `core_integration.py` | Wires orchestrator, wake word, TTS to overlay |
| `audio_tap.py` | Taps mic/TTS → computes FFT → sends bins |
| `config.py` | Centralized configuration (colors, sizes, behavior) |
| `assets/overlay.html` | Canvas 2D ring visualization (JS) |

## Message Schema

**Core → Overlay (WebSocket):**
```json
// State change
{"type": "state", "value": "idle"|"listening"|"thinking"|"speaking"|"error"}

// Audio frame (30 FPS max)
{"type": "audio", "source": "mic"|"tts", "level": 0.0-1.0, "bins": [0.0-1.0, ...]}
```

## Standalone Visual Testing

Run the overlay without the full NEXUS core:

```bash
# From project root
python -m nexus_overlay.overlay_process

# With custom position
python -m nexus_overlay.overlay_process --x 100 --y 100

# With debug logging
python -m nexus_overlay.overlay_process --debug
```

**What you'll see:**
- A 240×240 transparent frameless window in the bottom-right corner
- Cyan "idle" ring with breathing pulse
- No audio reactivity (no core connected)

**To test with simulated audio/state:**
```bash
# Terminal 1: Start WebSocket server (core side)
python -c "
from nexus_overlay.websocket_server import OverlayWebSocketServer
import time
server = OverlayWebSocketServer()
server.start()
print('Server running on ws://127.0.0.1:8765/nexus/overlay')
print('Press Ctrl+C to stop')
try:
    while True:
        time.sleep(1)
except KeyboardInterrupt:
    server.stop()
"

# Terminal 2: Run overlay (connects to server above)
python -m nexus_overlay.overlay_process --debug

# Terminal 3: Send test messages
python -c "
import asyncio
import websockets
import json
import time

async def test():
    uri = 'ws://127.0.0.1:8765/nexus/overlay'
    async with websockets.connect(uri) as ws:
        states = ['idle', 'listening', 'thinking', 'speaking', 'error']
        for state in states:
            await ws.send(json.dumps({'type': 'state', 'value': state}))
            print(f'Sent: {state}')
            time.sleep(2)
        # Send audio frames
        for i in range(30):
            await ws.send(json.dumps({
                'type': 'audio',
                'source': 'mic',
                'level': 0.5 + 0.3 * (i % 10) / 10,
                'bins': [0.1 + 0.8 * ((j + i) % 10) / 10 for j in range(40)]
            }))
            time.sleep(0.033)

asyncio.run(test())
"
```

## Configuration

All visual parameters live in `config.py` (`OverlayConfig` dataclass). Persisted to `~/.nexus_ai/overlay_config.json`.

Key settings:
- **Window**: `window_width`, `window_height`, `always_on_top`, `frameless`, `transparent`
- **Rings**: `ring_count`, `ring_multipliers`, `ring_line_widths`, `ring_dash_patterns`, `ring_rotation_speeds`
- **Bars**: `bar_count`, `bar_min_length`, `bar_max_length`
- **Particles**: `particle_burst_count`, `particle_base_speed`, `particle_decay_min/max`
- **States**: `states` dict with `color`, `accent`, `speed` per state
- **Audio**: `fft_size`, `fft_bins`, `sample_rate`
- **Debounce**: `state_debounce_ms` (default 150ms)

Override via `.env`:
```bash
OVERLAY_WS_PORT=8765
OVERLAY_WINDOW_WIDTH=240
OVERLAY_WINDOW_HEIGHT=240
```

## Integration with NEXUS Core

In `main.py` boot sequence:
```python
from nexus_overlay.core_integration import get_overlay_integration
from nexus_audio.wake_word import get_wake_word_daemon
from nexus_audio.tts_engine import get_tts_engine

overlay = get_overlay_integration()
overlay.initialize(
    orchestrator=orchestrator,
    wake_word_daemon=get_wake_word_daemon() if settings.ENABLE_WAKE_WORD else None,
    tts_engine=get_tts_engine() if settings.ENABLE_TTS else None,
)
overlay.start()
```

On shutdown:
```python
overlay.stop()
```

## Audio Taps

**Mic:** Hooks `WakeWordDaemon._recorder.read()` — receives 512-sample frames (32ms @ 16kHz) from Porcupine's recorder.

**TTS:** TTSEngine decodes synthesized MP3 to PCM via `pydub` (requires ffmpeg) and pushes full utterance to `AudioTapManager.push_tts_data()`. Falls back gracefully if ffmpeg unavailable.

Both feed rolling buffers → FFT computed at 30 FPS → bins sent over WebSocket.

## Performance Notes

- **Target hardware**: Intel i3 7th Gen, 12GB RAM
- **Overlay process**: ~15-30 MB RAM (WebView2)
- **WebSocket server**: Negligible (asyncio + queue)
- **Audio tap**: ~5 MB, 30 FPS FFT on 1024-sample windows
- **Canvas animation**: 60 FPS target, adaptive particle count

## Troubleshooting

| Issue | Fix |
|-------|-----|
| Overlay window doesn't appear | Check pywebview installed: `pip install pywebview` |
| WebSocket connection refused | Ensure core process starts WebSocket server before overlay |
| No audio reactivity | Verify ffmpeg installed for TTS tap: `winget install ffmpeg` |
| High CPU | Reduce `UI_PARTICLE_COUNT` in settings, lower `target_fps` in config |
| Window not transparent | Windows: Requires WebView2 runtime (included in Win10/11) |

## Dependencies

- `pywebview>=5.0` — Native webview (WebView2 on Windows)
- `websockets>=12.0` — WebSocket server
- `screeninfo>=0.8` — Monitor detection for positioning
- `numpy>=1.24` — FFT computation
- `pydub>=0.25` — MP3→PCM decode (optional, needs ffmpeg)
````

## File: nexus_plugins/__init__.py
````python
"""
NEXUS AI v4.0 — Plugins package init.
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Bundled reference plugins for extending NEXUS AI capabilities.
Each plugin registers tools with the ToolRegistry using the plugin_base contract.
"""
⋮----
__all__ = ["PluginMetadata", "register_plugin"]
````

## File: nexus_plugins/github_plugin.py
````python
"""
NEXUS AI v4.0 — Reference Plugin: GitHub API operations.
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Extends NEXUS AI with GitHub API capabilities: PRs, issues, commits, CI status.
"""
⋮----
GITHUB_API = "https://api.github.com"
⋮----
def _github_request(endpoint: str, token: str = "", method: str = "GET", data: dict = None) -> dict
⋮----
"""Make a GitHub API request."""
url = f"{GITHUB_API}{endpoint}"
headers = {
⋮----
body = json.dumps(data).encode("utf-8") if data else None
req = urllib.request.Request(url, data=body, headers=headers, method=method)
⋮----
def github_list_issues(owner: str, repo: str, state: str = "open", token: str = "") -> str
⋮----
"""
    List issues for a GitHub repository.
    
    Use when: The user wants to see open issues in a GitHub repo.
    """
result = _github_request(f"/repos/{owner}/{repo}/issues?state={state}", token)
⋮----
issues = [{"number": i["number"], "title": i["title"], "state": i["state"],
⋮----
def github_list_prs(owner: str, repo: str, state: str = "open", token: str = "") -> str
⋮----
"""
    List pull requests for a GitHub repository.
    
    Use when: The user wants to see open PRs in a GitHub repo.
    """
result = _github_request(f"/repos/{owner}/{repo}/pulls?state={state}", token)
⋮----
prs = [{"number": p["number"], "title": p["title"], "state": p["state"],
⋮----
def register()
⋮----
"""Register this plugin with NEXUS AI."""
````

## File: nexus_plugins/jira_plugin.py
````python
"""
NEXUS AI v4.0 — Reference Plugin: Jira API operations.
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Extends NEXUS AI with Jira API capabilities: issues, sprints, epics.
"""
⋮----
def _jira_request(domain: str, endpoint: str, email: str = "", api_token: str = "") -> dict
⋮----
"""Make a Jira API request."""
url = f"https://{domain}.atlassian.net/rest/api/3{endpoint}"
headers = {"Accept": "application/json", "User-Agent": "NexusAI/4.0"}
⋮----
auth_str = f"{email}:{api_token}"
⋮----
req = urllib.request.Request(url, headers=headers)
⋮----
"""
    Search Jira issues using JQL.
    
    Use when: The user wants to find Jira issues, check their assigned tasks,
    or look up project status.
    
    Args:
        domain: Your Jira domain name (e.g., "mycompany" for mycompany.atlassian.net).
        jql: Jira Query Language string (e.g., 'project = "PROJ" AND status = "In Progress"').
        email: Your Jira account email (for basic auth).
        api_token: Jira API token (generate at https://id.atlassian.com/manage/api-tokens).
        max_results: Maximum results to return (1-50).
    """
max_results = min(max(max_results, 1), 50)
result = _jira_request(domain, f"/search?jql={urllib.parse.quote(jql)}&maxResults={max_results}", email, api_token)
⋮----
issues = []
⋮----
fields = issue.get("fields", {})
⋮----
def register()
⋮----
"""Register this plugin with NEXUS AI."""
````

## File: nexus_plugins/notion_plugin.py
````python
"""
NEXUS AI v4.0 — Reference Plugin: Notion API operations.
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Extends NEXUS AI with Notion API capabilities: pages, databases, blocks.
"""
⋮----
NOTION_API = "https://api.notion.com/v1"
⋮----
def _notion_request(endpoint: str, token: str = "", data: dict = None, method: str = "GET") -> dict
⋮----
"""Make a Notion API request."""
url = f"{NOTION_API}{endpoint}"
headers = {
⋮----
body = json.dumps(data).encode("utf-8") if data else None
req = urllib.request.Request(url, data=body, headers=headers, method=method)
⋮----
def notion_search(token: str = "", query: str = "") -> str
⋮----
"""
    Search Notion pages and databases.
    
    Use when: The user wants to find something in their Notion workspace.
    """
payload = {}
⋮----
result = _notion_request("/search", token=token, data=payload, method="POST")
⋮----
items = [{"id": r["id"], "title": _get_page_title(r), "object": r["object"]}
⋮----
def _get_page_title(page: dict) -> str
⋮----
"""Extract title from a Notion page."""
⋮----
props = page.get("properties", {})
⋮----
def register()
⋮----
"""Register this plugin with NEXUS AI."""
````

## File: nexus_plugins/slack_plugin.py
````python
"""
NEXUS AI v4.0 — Reference Plugin: Slack API operations.
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Extends NEXUS AI with Slack API capabilities: messages, channels, files.
"""
⋮----
SLACK_API = "https://slack.com/api"
⋮----
def _slack_request(endpoint: str, token: str = "", data: dict = None) -> dict
⋮----
"""Make a Slack API request."""
url = f"{SLACK_API}{endpoint}"
headers = {
⋮----
body = json.dumps(data).encode("utf-8") if data else None
req = urllib.request.Request(url, data=body, headers=headers)
⋮----
def slack_list_channels(token: str = "", exclude_archived: bool = True) -> str
⋮----
"""
    List public Slack channels.
    
    Use when: The user wants to see their Slack channels.
    """
result = _slack_request("/conversations.list", token=token, data={"exclude_archived": exclude_archived, "limit": 100})
⋮----
channels = [{"id": c["id"], "name": c["name"], "members": c.get("num_members", 0)}
⋮----
def slack_send_message(channel: str, text: str, token: str = "") -> str
⋮----
"""
    Send a message to a Slack channel.
    
    Use when: The user wants to post a message to Slack.
    """
result = _slack_request("/chat.postMessage", token=token, data={"channel": channel, "text": text})
⋮----
def register()
⋮----
"""Register this plugin with NEXUS AI."""
````

## File: nexus_tools/tools/t26_scheduler.py
````python
"""
NEXUS AI v4.0 — Tool 26: Persistent Task & Reminder Scheduler
Schedules one-shot reminders, interval checks, or daily tasks.
"""
⋮----
logger = logging.getLogger("nexus.tool.scheduler")
⋮----
"""
    Create, list, or cancel scheduled tasks and reminders.

    Args:
        action: "create", "list", or "cancel".
        prompt: Task or reminder prompt to execute when due (required for "create").
        schedule_type: "once" (duration like "5m" or ISO datetime), "interval" (e.g. "30m"), or "daily" ("HH:MM").
        schedule_value: Schedule value matching schedule_type.
        task_id: Task ID to cancel (required for "cancel").

    Returns:
        JSON string with keys: success, result, error.
    """
⋮----
sched = get_task_scheduler()
act = (action or "").strip().lower()
⋮----
task = sched.schedule(prompt=prompt, schedule_type=schedule_type, schedule_value=schedule_value)
⋮----
tasks = [t.to_dict() for t in sched.list_tasks(include_inactive=False)]
⋮----
ok = sched.cancel(task_id.strip())
````

## File: nexus_tools/tools/t27_mcp_bridge.py
````python
"""
NEXUS AI v4.0 — Tool 27: MCP Server Bridge
Connect to external Model Context Protocol (MCP) servers and invoke their tools.
"""
⋮----
"""
    Connect to external MCP servers, list discovered tools, or call an MCP tool.

    Args:
        action: "connect", "list", or "call".
        server_name: Logical MCP server name (e.g. "filesystem", "github").
        command: Command list to start stdio MCP server (for "connect").
        tool_name: Remote tool name on the MCP server (for "call").
        tool_args: Dictionary of arguments for the remote tool (for "call").

    Returns:
        JSON string with keys: success, result, error.
    """
⋮----
mgr = get_mcp_manager()
act = (action or "").strip().lower()
⋮----
tools = mgr.connect_server(server_name, command)
⋮----
out = mgr.call_tool(server_name, tool_name, tool_args or {})
````

## File: nexus_tools/tools/t29_apply_patch.py
````python
"""
NEXUS AI v4.0 — Tool 29: Unified Diff Patcher
Inspired by OpenJarvis apply_patch tool.
"""
⋮----
_HUNK_RE = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")
⋮----
@dataclass
class _Hunk
⋮----
old_start: int
old_count: int
new_start: int
new_count: int
lines: List[str] = field(default_factory=list)
⋮----
def _parse_patch(patch_text: str)
⋮----
target_path: Optional[str] = None
hunks: List[_Hunk] = []
cur: Optional[_Hunk] = None
is_new = False
⋮----
src = raw[4:].strip().split("\t")[0]
⋮----
is_new = True
⋮----
dst = raw[4:].strip().split("\t")[0]
⋮----
dst = dst[2:]
⋮----
target_path = dst
⋮----
m = _HUNK_RE.match(raw)
⋮----
cur = _Hunk(
⋮----
def _apply_hunks(original: str, hunks: List[_Hunk]) -> str
⋮----
eol = "\r\n" if "\r\n" in original else "\n"
lines = original.splitlines()
offset = 0
⋮----
expected = [ln[1:] for ln in h.lines if ln.startswith((" ", "-"))]
replacement = [ln[1:] for ln in h.lines if ln.startswith((" ", "+"))]
⋮----
idx = max(0, h.old_start - 1 + offset)
⋮----
matched_at = None
⋮----
matched_at = idx
⋮----
matched_at = cand
⋮----
trailing_nl = original.endswith(("\n", "\r")) or not original
⋮----
def apply_patch(patch_text: str, file_path: str = "", base_dir: str = ".") -> str
⋮----
"""
    Apply a unified diff patch to a file cleanly without rewriting the whole file.

    Args:
        patch_text: Unified diff string with ---/+++ headers and @@ hunks.
        file_path: Optional override target path (otherwise read from +++ header).
        base_dir: Base directory for resolving relative paths.

    Returns:
        JSON string with keys: success, result, error.
    """
⋮----
rel = file_path.strip() or parsed_path
⋮----
target = Path(rel)
⋮----
target = (Path(base_dir) / target).resolve()
⋮----
original = ""
⋮----
original = target.read_text(encoding="utf-8")
⋮----
updated = _apply_hunks(original, hunks)
````

## File: nexus_tools/tools/t31_skill_loader.py
````python
"""
NEXUS AI v4.0 — Tool 31: Skill Catalog Manager
Discover, load, or save reusable agent skills.
"""
⋮----
"""
    Search, load, or save reusable task skills from NEXUS's SkillCatalog.

    Args:
        action: "list", "search", "get", or "save".
        name: Skill name (for "get" or "save").
        query: Search keyword (for "search").
        description: Skill description (for "save").
        instructions: Step-by-step skill instructions (for "save").
        tags: Optional list of tags (for "save").

    Returns:
        JSON string with keys: success, result, error.
    """
⋮----
cat = get_skill_catalog()
act = (action or "").strip().lower()
⋮----
matches = cat.search(query)
⋮----
skill = cat.get(name)
⋮----
skill = cat.register(name, description, instructions, tags=tags)
````

## File: nexus_tools/tools/t33_walkthrough.py
````python
"""
NEXUS AI v4.0 — Tool 33: Walkthrough Recorder & Replay
Save and replay step-by-step UI walkthroughs per application.
"""
⋮----
"""
    Save, find, or delete reusable step-by-step app walkthroughs.

    Args:
        action: "save", "find", or "delete".
        app: Application/process name (e.g. "excel", "opera", "vscode").
        goal: What the walkthrough accomplishes.
        steps: List of step-by-step instructions (for "save").
        query: Search keyword (for "find").
        walkthrough_id: ID to delete (for "delete").

    Returns:
        JSON string with keys: success, result, error.
    """
⋮----
store = get_walkthrough_store()
act = (action or "").strip().lower()
⋮----
wt = store.save(app, goal, steps)
⋮----
matches = [w.to_dict() for w in store.find(app=app, query=query)]
⋮----
ok = store.delete(walkthrough_id.strip())
````

## File: nexus_tools/tools/t34_focus_guard.py
````python
"""
NEXUS AI v4.0 — Tool 34: Focus Guard & Exam Lockdown Check
Natural-language social feed guard ('keep me off Reels for 20 minutes') and proctored exam check.
"""
⋮----
def focus_guard(action: str = "command", command: str = "", url: str = "") -> str
⋮----
"""
    Control distraction focus guard or check proctored exam status.

    Args:
        action: "command" (parse natural phrase like 'keep me off Reels for 20 minutes' or 'let me back'),
                "status" (show current state), "check_url" (test if URL is guarded), or "exam_check".
        command: Spoken or typed guard command (for "command").
        url: URL to check against active guard (for "check_url").

    Returns:
        JSON string with keys: success, result, error.
    """
⋮----
guard = get_focus_guard()
act = (action or "command").strip().lower()
⋮----
res = guard.handle_command(command)
⋮----
reason = guard.refuse_url(url)
⋮----
proc = check_exam_lockdown()
````

## File: nexus_tools/tools/t35_chief_of_staff.py
````python
"""
NEXUS AI v4.0 — Tool 35: Personal Chief of Staff
Merged from potlakai/nus (/brief, /due, /quest, /level, /capture) & nus-companion (leftoff).
"""
⋮----
"""
    Personal chief-of-staff: morning brief, deadlines, daily quests, skill leveling, capture, leftoff.

    Args:
        action: "brief", "due", "add_deadline", "quest", "complete_quest",
                "level_start", "level_list", "capture", "record_leftoff", "leftoff".
    """
⋮----
cos = get_chief_of_staff()
act = (action or "brief").strip().lower()
````

## File: nexus_tools/tools/t37_think.py
````python
"""
NEXUS AI v4.0 — Tool 37: Think Scratchpad
Merged from OpenUltron (`tools/think.py`). Zero-cost internal reasoning step.
"""
⋮----
def think(thought: str) -> str
⋮----
"""
    Zero-cost reasoning scratchpad for planning multi-step actions and checking logic.

    Args:
        thought: Step-by-step reasoning or plan before taking side-effecting tool calls.

    Returns:
        JSON string confirming recorded reasoning.
    """
clean = str(thought or "").strip()
````

## File: nexus_tools/tools/t38_knowledge_graph.py
````python
"""
NEXUS AI v4.0 — Tool 38: Knowledge Graph, Fact Memory & User Profile (USER.md)
Merged from OpenUltron (`tools/storage/knowledge_graph.py`, `tools/user_profile_manage.py`,
`server/assistant_tools.py` memory facts).
"""
⋮----
"""
    Store and query entity-relation Knowledge Graph, quick facts, and USER.md profile.

    Args:
        action: Knowledge Graph: "add_entity", "add_relation", "neighbors", "query", "search", "delete"
                Quick Facts: "remember", "recall", "forget"
                User Profile (USER.md): "profile_read", "profile_add", "profile_update", "profile_remove"
    """
⋮----
act = (action or "").strip().lower()
kg = get_knowledge_graph()
prof = get_user_profile()
⋮----
eid = (entity_id or name).strip()
⋮----
ents = kg.neighbors(eid, relation_type=relation_type if relation_type != "related_to" else None, limit=limit)
⋮----
res = kg.query_pattern(
⋮----
hits = kg.search(query or name or fact, top_k=limit)
⋮----
ok = kg.delete(entity_id or name)
⋮----
res = prof.remember(fact or entry)
⋮----
n = prof.forget(fact or query or entry)
⋮----
res = prof.add_profile_entry(entry or fact)
⋮----
res = prof.update_profile_entry(entry, new_entry)
⋮----
res = prof.remove_profile_entry(entry or fact)
````

## File: nexus_tools/tools/t40_approval_guard.py
````python
"""
NEXUS AI v4.0 — Tool 40: Approval Guard, Permission Memory & Live Morning Brief
Merged from OpenUltron (`tools/proactive_tools.py`, `tools/approval_store.py`,
`server/assistant_tools.py` morning_brief).
"""
⋮----
"""
    Manage action approvals, permission memory, and full live morning brief.

    Args:
        action: "check_permission", "queue", "list_pending", "decide", "parse_reply", "morning_brief"
        city: Home city for morning_brief weather (optional).
    """
⋮----
store = get_approval_store()
act = (action or "").strip().lower()
⋮----
rule = store.get_permission(permission_key)
⋮----
item = store.queue_action(
⋮----
items = store.list_pending()
⋮----
res = store.record_decision(action_id, approved=approved, remember=remember)
⋮----
outcomes = store.parse_response(response_text)
⋮----
brief: Dict[str, Any] = {"date": f"{datetime.now():%A %d %B %Y}"}
home_city = (city or os.environ.get("NEXUS_HOME_CITY") or os.environ.get("ULTRON_HOME_CITY") or "").strip()
⋮----
mail_res = json.loads(email_client(action="read", max_emails=3, unread_only=True))
⋮----
cal_res = json.loads(calendar_manager(action="google_ics", days_ahead=1))
````

## File: nexus_tools/rate_limiter.py
````python
"""
NEXUS AI v4.0 — Token bucket rate limiter for LLM and tool calls.
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Provides thread-safe rate limiting using the token bucket algorithm.
Supports per-provider rate limits and adaptive throttling.
"""
⋮----
class RateLimiter
⋮----
"""
    Token bucket rate limiter with burst support.
    
    Thread-safe. Multiple threads can call acquire() concurrently.
    
    The bucket starts full (initial_tokens = rate) and refills at
    rate/per tokens per second. acquire(1) consumes one token.
    
    Args:
        rate: Maximum number of operations allowed in the time window.
        per: Time window in seconds.
        burst: Maximum burst size (default: same as rate).
    
    Example:
        limiter = RateLimiter(rate=30, per=60)  # 30 requests per minute
        if limiter.acquire():
            make_api_call()
        else:
            wait_and_retry()
    """
⋮----
def acquire(self, tokens: float = 1.0) -> bool
⋮----
"""
        Try to acquire tokens from the bucket.
        
        Args:
            tokens: Number of tokens to consume (default: 1).
        
        Returns:
            True if tokens were acquired, False if bucket is empty.
        """
⋮----
def wait(self, tokens: float = 1.0, timeout: Optional[float] = None) -> bool
⋮----
"""
        Block until tokens are available or timeout expires.
        
        Args:
            tokens: Number of tokens to acquire.
            timeout: Maximum time to wait in seconds (None = wait forever).
        
        Returns:
            True if tokens were acquired, False on timeout.
        """
start = time.monotonic()
⋮----
def _refill(self) -> None
⋮----
"""Refill tokens based on elapsed time."""
now = time.monotonic()
elapsed = now - self._last_refill
⋮----
refill = elapsed * (self.rate / self.per)
⋮----
@property
    def available_tokens(self) -> float
⋮----
"""Get current number of available tokens."""
⋮----
@property
    def stats(self) -> Dict[str, Any]
⋮----
"""Get rate limiter statistics."""
⋮----
def reset(self) -> None
⋮----
"""Reset the bucket to full and clear statistics."""
⋮----
# ─── Global rate limiters ───────────────────────────────────────────────────
⋮----
_llm_rate_limiter: Optional[RateLimiter] = None
_llm_rate_limiter_lock = threading.Lock()
⋮----
def get_llm_rate_limiter() -> RateLimiter
⋮----
"""
    Get or create the global LLM rate limiter.
    
    Rate limits are loaded from settings (GROQ_REQUESTS_PER_MINUTE).
    Default: 30 requests per minute (Groq free tier).
    """
⋮----
settings = get_settings()
_llm_rate_limiter = RateLimiter(
⋮----
# ─── Retry decorator ───────────────────────────────────────────────────────
⋮----
"""
    Decorator that applies rate limiting and retry logic to a function.
    
    Args:
        max_retries: Maximum number of retry attempts.
        base_delay: Initial delay between retries (exponential backoff).
        max_delay: Maximum delay between retries.
    
    Returns:
        Decorated function with rate limiting and retry.
    
    Example:
        @with_rate_limit(max_retries=3)
        def call_api():
            ...
    """
def decorator(func: Callable[..., Any]) -> Callable[..., Any]
⋮----
@functools.wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any
⋮----
limiter = get_llm_rate_limiter()
last_error = None
⋮----
last_error = e
delay = min(base_delay * (2 ** attempt), max_delay)
````

## File: nexus_tools/tool_retriever.py
````python
"""
NEXUS AI — Dynamic Top-K Tool Retriever (Hybrid BM25 + Semantic RRF).

Prevents injecting all 40+ tool schemas into every LLM call. Uses
`nexus_memory.bm25_index.BM25Index` + `hybrid_merge` RRF + `TokenCounter`
budgets to select only the top-K most relevant specialized tools plus a
small core always-on set.
"""
⋮----
logger = logging.getLogger("nexus.tool_retriever")
⋮----
# Minimal always-on core tools included alongside query-retrieved Top-K tools
DEFAULT_CORE_TOOLS: Tuple[str, ...] = (
⋮----
# Domain synonym hints improving small-query recall across all 41+ built-in tools
_TOOL_SYNONYMS: Dict[str, str] = {
⋮----
@dataclass(slots=True)
class ToolRetrievalResult
⋮----
"""Result of dynamic Top-K tool selection."""
⋮----
query: str
selected_tools: List[str]
retrieved_tools: List[str]
core_tools: List[str]
prompt_text: str
full_prompt_tokens: int
retrieved_prompt_tokens: int
token_reduction_pct: float
⋮----
class ToolRetriever
⋮----
"""
    Hybrid BM25 + semantic similarity RRF retriever over registered tools,
    enforcing compact `TokenCounter` budgets.
    """
⋮----
def __init__(self, registry: "ToolRegistry") -> None
⋮----
def refresh(self) -> None
⋮----
"""Rebuild the in-memory BM25 and lexical-vector indices from registry."""
tool_names = tuple(self._registry.list_tools())
⋮----
meta = self._registry.get_metadata(name)
func = self._registry.get_tool(name)
desc = meta.description if meta else ((getattr(func, "__doc__", None) or "").strip().split("\n")[0])
params: List[str] = []
⋮----
sig = inspect.signature(getattr(func, "func", func))
params = [
⋮----
params = []
synonyms = _TOOL_SYNONYMS.get(name, "")
spaced_name = name.replace("_", " ")
doc = f"{name} {spaced_name} {desc} {' '.join(params)} {synonyms}".strip()
⋮----
tf: Dict[str, float] = {}
⋮----
norm = math.sqrt(sum(v * v for v in tf.values())) or 1.0
⋮----
def _semantic_rank(self, query: str, limit: int = 12) -> List[str]
⋮----
"""Compute lightweight TF cosine similarity (optionally boosted by VectorStore tool_docs)."""
q_toks = tokenize(query)
q_tf: Dict[str, float] = {}
⋮----
q_norm = math.sqrt(sum(v * v for v in q_tf.values())) or 1.0
q_vec = {k: v / q_norm for k, v in q_tf.items()}
⋮----
scores: Dict[str, float] = {}
⋮----
dot = sum(weight * t_vec.get(tok, 0.0) for tok, weight in q_vec.items())
⋮----
# Optional vector store boost when already warm (non-blocking)
⋮----
vs = get_vector_store()
⋮----
hits = vs.search("tool_docs", query, limit=limit)
⋮----
tid = str(getattr(hit, "id", ""))
⋮----
ranked = sorted(scores.items(), key=lambda item: item[1], reverse=True)
⋮----
def format_tool_line(self, name: str) -> str
⋮----
"""Render a compact single-line schema description for a tool."""
⋮----
desc = meta.description
⋮----
doc = (getattr(func, "__doc__", None) or "No description").strip()
desc = doc.split("\n")[0][:200]
param_sig = ""
⋮----
parts = []
⋮----
param_sig = f"({', '.join(parts[:6])})"
⋮----
"""
        Retrieve the top-K relevant tool schemas for *query* using hybrid RRF,
        bounded by *max_tokens* via `TokenCounter`.
        """
⋮----
counter = get_token_counter()
all_names = list(self._indexed_names)
⋮----
full_lines = [line for name in all_names if (line := self.format_tool_line(name))]
full_text = "\n".join(full_lines)
full_tokens = counter.count_tokens(full_text)
⋮----
k = max(1, min(int(top_k), len(all_names) or 1))
bm25_hits = self._bm25.search(query, limit=max(k * 2, 12))
sem_ids = self._semantic_rank(query, limit=max(k * 2, 12))
merged = hybrid_merge(sem_ids, bm25_hits, keyword_weight=0.45, rrf_k=rrf_k)
⋮----
retrieved: List[str] = []
⋮----
# Deterministic backfill if sparse query produced < k hits
⋮----
q_low = (query or "").lower()
⋮----
active_core: List[str] = []
⋮----
# Assemble respecting TokenCounter budget (keep highest-ranked retrieved tools first)
ordered = retrieved + active_core
selected: List[str] = []
lines: List[str] = []
used_tokens = 0
⋮----
line = self.format_tool_line(name)
⋮----
line_tokens = counter.count_tokens(line + "\n")
⋮----
prompt_text = "\n".join(lines)
ret_tokens = counter.count_tokens(prompt_text)
reduction = (
````

## File: nexus_ui/tray_launcher.py
````python
"""
NEXUS AI — Silent Background & System Tray Launcher (`pythonw`).

Starts the NEXUS AI desktop runtime cleanly with zero flashing console window
(`CREATE_NO_WINDOW`) and exposes an optional tray menu (`Show/Toggle HUD`,
`Toggle Stealth Mode`, `Quit`) when `pystray` + `Pillow` are available.
"""
⋮----
def _repo_root() -> Path
⋮----
def resolve_silent_python() -> str
⋮----
"""Prefer `pythonw.exe` in the repo venv on Windows for zero console flicker."""
root = _repo_root()
candidates = (
⋮----
def launch_nexus_background(extra_args: Optional[List[str]] = None) -> subprocess.Popen
⋮----
"""Spawn `main.py --ui-mode web` silently without a console window."""
⋮----
py_exe = resolve_silent_python()
cmd = [py_exe, str(root / "main.py"), "--ui-mode", "web"] + list(extra_args or [])
kwargs: dict = {"cwd": str(root)}
⋮----
def _run_tray(proc: subprocess.Popen) -> int
⋮----
img = Image.new("RGBA", (64, 64), (5, 10, 20, 255))
draw = ImageDraw.Draw(img)
⋮----
def _quit(icon, _item)
⋮----
menu = pystray.Menu(
icon = pystray.Icon("nexus-ai", img, "NEXUS AI", menu)
⋮----
def main() -> int
⋮----
parser = argparse.ArgumentParser(description="NEXUS AI Silent Tray Launcher")
⋮----
proc = launch_nexus_background(remainder)
````

## File: .env.ollama
````
# NEXUS AI v4.0 — Ollama Local LLM Configuration
# Date: 2026-07-06
# Hardware: Intel i7-12800H (14 cores) · 64GB RAM · NVIDIA Discrete GPU

# ─── Ollama Backend ──────────────────────────────────────────────────────────
OLLAMA_HOST=localhost:11434
OLLAMA_MODEL_PRIMARY=mistral
OLLAMA_MODEL_SECONDARY=neural-chat
OLLAMA_MODEL_FALLBACK=llama2

# ─── LLM Router Configuration ────────────────────────────────────────────────
LLM_BACKEND=ollama
LLM_ROUTER_MODE=intelligent  # Routes based on task complexity
LLM_MAX_TOKENS=2048
LLM_TEMPERATURE=0.7

# ─── Performance Tuning ─────────────────────────────────────────────────────
OLLAMA_NUM_PARALLEL=4
OLLAMA_NUM_THREADS=8
OLLAMA_KEEP_ALIVE=5m
CUDA_VISIBLE_DEVICES=0  # Use discrete GPU if available

# ─── Memory Management ──────────────────────────────────────────────────────
MEMORY_COMPRESSION=enabled
MEMORY_MAX_SIZE=50GB
MEMORY_CLEANUP_INTERVAL=3600  # seconds

# ─── Context Window ─────────────────────────────────────────────────────────
CONTEXT_WINDOW_SIZE=4096
CONTEXT_HISTORY_LIMIT=20

# ─── Agent Configuration ────────────────────────────────────────────────────
AGENT_MODE=autonomous
AGENT_TIMEOUT=300
AGENT_RETRY_ATTEMPTS=3

# ─── Groq API (Fallback for heavy workloads) ────────────────────────────────
# Leave empty to use only local Ollama
# GROQ_API_KEY=your_key_here
# GROQ_MODEL=mixtral-8x7b-32768

# ─── Logging ────────────────────────────────────────────────────────────────
LOG_LEVEL=INFO
LOG_FILE=logs/nexus.log
DEBUG_MODE=false
````

## File: CHANGELOG.md
````markdown
# Changelog

Semantic version history v4.0.0+
````

## File: CONTRIBUTING.md
````markdown
# Contributing

Plugin developer guide
````

## File: Dockerfile
````dockerfile
# Sandbox execution container
FROM python:3.11-slim
WORKDIR /sandbox
````

## File: Fix-FlashingWindow.ps1
````powershell
#Requires -Version 5.1
<#
.SYNOPSIS
    Diagnoses and fixes the flashing Git/CMD window issue on Windows.

.DESCRIPTION
    1. Ensures the SYSTEM environment variable OPENCODE_TERMINAL exists
       (creates it with the value "powershell.exe" when missing).
    2. Safely clears %USERPROFILE%\.cache\opencode if it exists.
    3. Repoints the SYSTEM PATH entry "...\Git\bin" to "...\Git\cmd"
       (the bin folder contains the sh.exe toolchain that flashes console
       windows; the cmd folder only contains the git.exe shim).

.PARAMETER SkipCacheCleanup
    Diagnose only: report on the cache folder but do not delete anything.

.EXAMPLE
    .\Fix-FlashingWindow.ps1

.EXAMPLE
    .\Fix-FlashingWindow.ps1 -WhatIf

.NOTES
    Steps 1 and 3 write to HKLM and therefore require an elevated
    (Administrator) PowerShell window. Step 2 runs unelevated as well.
#>
[CmdletBinding(SupportsShouldProcess = $true)]
param(
    [switch]$SkipCacheCleanup
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

# --- Constants -------------------------------------------------------------
$EnvVarName      = 'OPENCODE_TERMINAL'
$DefaultTerminal = 'powershell.exe'
$CacheRelPath    = '.cache\opencode'
$GitBinDir       = 'C:\Program Files\Git\bin'
$GitCmdDir       = 'C:\Program Files\Git\cmd'
$EnvKeyPath      = 'SYSTEM\CurrentControlSet\Control\Session Manager\Environment'

# --- Helpers ---------------------------------------------------------------
function Test-IsAdministrator {
    $identity = [Security.Principal.WindowsIdentity]::GetCurrent()
    $principal = New-Object Security.Principal.WindowsPrincipal($identity)
    return $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
}

# Reads a machine-level value straight from the registry, unexpanded, and
# reports its ValueKind so we can write it back without changing the type
# (Path is REG_EXPAND_SZ and must stay that way).
function Get-MachineEnvironmentValue {
    param([Parameter(Mandatory)][string]$Name)

    $key = [Microsoft.Win32.Registry]::LocalMachine.OpenSubKey($EnvKeyPath, $false)
    try {
        if ($key.GetValueNames() -notcontains $Name) { return $null }
        [pscustomobject]@{
            Value = $key.GetValue($Name, $null,
                [Microsoft.Win32.RegistryValueOptions]::DoNotExpandEnvironmentNames)
            Kind  = $key.GetValueKind($Name)
        }
    }
    finally { $key.Close() }
}

function Set-MachineEnvironmentValue {
    param(
        [Parameter(Mandatory)][string]$Name,
        [Parameter(Mandatory)][AllowEmptyString()][string]$Value,
        [Parameter(Mandatory)][Microsoft.Win32.RegistryValueKind]$Kind
    )

    $key = [Microsoft.Win32.Registry]::LocalMachine.OpenSubKey($EnvKeyPath, $true)
    try { $key.SetValue($Name, $Value, $Kind) }
    finally { $key.Close() }
}

# Tells Explorer and already-running apps to reload their environment block.
function Send-EnvironmentChangeNotification {
    if (-not ('Win32.Native' -as [type])) {
        Add-Type -Namespace Win32 -Name Native -MemberDefinition @'
[DllImport("user32.dll", SetLastError = true, CharSet = CharSet.Auto)]
public static extern IntPtr SendMessageTimeout(
    IntPtr hWnd, uint Msg, UIntPtr wParam, string lParam,
    uint fuFlags, uint uTimeout, out UIntPtr lpdwResult);
'@
    }
    $result = [UIntPtr]::Zero
    [void][Win32.Native]::SendMessageTimeout(
        [IntPtr]0xFFFF,      # HWND_BROADCAST
        0x1A,                # WM_SETTINGCHANGE
        [UIntPtr]::Zero,
        'Environment',
        0x0002,              # SMTO_ABORTIFHUNG
        5000,
        [ref]$result)
}

function ConvertTo-NormalizedDirectory {
    param([string]$Path)

    if ([string]::IsNullOrWhiteSpace($Path)) { return '' }
    $expanded = [Environment]::ExpandEnvironmentVariables($Path.Trim().Trim('"'))
    return $expanded.TrimEnd('\')
}

function Get-DirectorySize {
    param([Parameter(Mandatory)][string]$Path)

    $files = @(Get-ChildItem -LiteralPath $Path -Force -Recurse -File -ErrorAction SilentlyContinue)
    if ($files.Count -eq 0) { return [int64]0 }
    $sum = ($files | Measure-Object -Property Length -Sum).Sum
    if ($null -eq $sum) { return [int64]0 }
    return [int64]$sum
}

# Deletes every child of $Path (the folder itself is kept) while refusing to
# touch anything that is not exactly %USERPROFILE%\.cache\opencode.
function Clear-DirectorySafely {
    param([Parameter(Mandatory)][string]$Path)

    $full         = [System.IO.Path]::GetFullPath($Path).TrimEnd('\')
    $expected     = [System.IO.Path]::GetFullPath(
                        (Join-Path $env:USERPROFILE $CacheRelPath)).TrimEnd('\')
    $profileRoot  = [System.IO.Path]::GetFullPath($env:USERPROFILE).TrimEnd('\')

    if ($full -ne $expected) {
        throw "Refusing to touch '$full' - expected '$expected'."
    }
    if (-not $full.StartsWith($profileRoot, [System.StringComparison]::OrdinalIgnoreCase)) {
        throw "Refusing to touch '$full' - outside of the user profile '$profileRoot'."
    }
    if ($full -match '[\*\?]') {
        throw "Refusing to touch '$full' - contains wildcard characters."
    }
    if (-not (Test-Path -LiteralPath $full -PathType Container)) {
        Write-Host "      (nothing to clean: '$full' does not exist)"
        return $false
    }

    $sizeBytes = Get-DirectorySize -Path $full
    Write-Host ("      Found '{0}' ({1:N1} MB)" -f $full, ($sizeBytes / 1MB))

    if ($PSCmdlet.ShouldProcess($full, 'Clear all contents')) {
        # Three passes: clear attributes -> delete children -> verify.
        # Retries work around the classic intermittent -Recurse failure.
        for ($attempt = 1; $attempt -le 3; $attempt++) {
            Get-ChildItem -LiteralPath $full -Force -Recurse -ErrorAction SilentlyContinue |
                ForEach-Object {
                    try {
                        $_.Attributes = $_.Attributes -band `
                            (-bnot [System.IO.FileAttributes]::ReadOnly)
                    } catch { }
                }

            Get-ChildItem -LiteralPath $full -Force -ErrorAction SilentlyContinue |
                ForEach-Object {
                    Remove-Item -LiteralPath $_.FullName -Recurse -Force -ErrorAction SilentlyContinue
                }

            $leftover = @(Get-ChildItem -LiteralPath $full -Force -ErrorAction SilentlyContinue)
            if ($leftover.Count -eq 0) { break }
            Start-Sleep -Milliseconds (250 * $attempt)
        }

        # Last resort for stubborn handles: the built-in `rd` command.
        if (@(Get-ChildItem -LiteralPath $full -Force -ErrorAction SilentlyContinue).Count -gt 0) {
            & cmd.exe /d /c "rd /s /q `"$full`"" 2>$null
            if (-not (Test-Path -LiteralPath $full)) {
                New-Item -ItemType Directory -Path $full -Force | Out-Null
            }
        }

        $remaining = @(Get-ChildItem -LiteralPath $full -Force -ErrorAction SilentlyContinue)
        if ($remaining.Count -eq 0) {
            Write-Host "      Cache cleared successfully." -ForegroundColor Green
            return $true
        }
        Write-Warning ("{0} item(s) could not be removed (likely locked by a running process)." -f $remaining.Count)
    }
    return $false
}

# --- Startup checks --------------------------------------------------------
$isAdmin = Test-IsAdministrator
$envChanged   = $false
$actionsTaken = New-Object System.Collections.Generic.List[string]

Write-Host ''
Write-Host '=== Git/CMD flashing-window fixer ===' -ForegroundColor White
Write-Host "Elevated (Administrator): $isAdmin"
if (-not $isAdmin) {
    Write-Warning 'Not running as Administrator: steps 1 and 3 (SYSTEM settings) will be skipped.'
}
if ($env:OS -ne 'Windows_NT') {
    Write-Error 'This script only applies to Windows.'
}

# --- Step 1: OPENCODE_TERMINAL ---------------------------------------------
Write-Host "`n[1] $EnvVarName (SYSTEM environment variable)" -ForegroundColor Cyan

$machineVar = Get-MachineEnvironmentValue -Name $EnvVarName
if ($null -eq $machineVar) {
    if (-not $isAdmin) {
        Write-Warning "  MISSING. Re-run elevated to create it with value '$DefaultTerminal'."
    }
    elseif ($PSCmdlet.ShouldProcess($EnvVarName, "Create SYSTEM variable = '$DefaultTerminal'")) {
        Set-MachineEnvironmentValue -Name $EnvVarName -Value $DefaultTerminal `
            -Kind ([Microsoft.Win32.RegistryValueKind]::String)
        $envChanged = $true
        $actionsTaken.Add("Created SYSTEM $EnvVarName = $DefaultTerminal")
        Write-Host "  Created SYSTEM $EnvVarName = '$DefaultTerminal'." -ForegroundColor Green
    }
}
else {
    $currentValue = [string]$machineVar.Value
    if ($currentValue -ieq $DefaultTerminal) {
        Write-Host "  Already present (SYSTEM) = '$currentValue'. OK." -ForegroundColor Green
    }
    else {
        Write-Host "  Already present (SYSTEM) = '$currentValue' (not '$DefaultTerminal')." -ForegroundColor Yellow
        Write-Host '  Leaving it unchanged; adjust manually if flashing persists.'
    }
}

# A USER-level variable of the same name wins over the SYSTEM one and would
# silently shadow our fix, so report it if found.
$userVar = [Environment]::GetEnvironmentVariable($EnvVarName, 'User')
if (-not [string]::IsNullOrEmpty($userVar)) {
    Write-Warning "  A USER-level $EnvVarName = '$userVar' exists and overrides the SYSTEM value. Delete it if it is wrong: [Environment]::SetEnvironmentVariable('$EnvVarName', `$null, 'User')"
}

# --- Step 2: opencode cache ------------------------------------------------
Write-Host "`n[2] %USERPROFILE%\$CacheRelPath (cache)" -ForegroundColor Cyan

if ($SkipCacheCleanup) {
    Write-Host '  Skipped (-SkipCacheCleanup).'
}
else {
    $cacheDir = Join-Path $env:USERPROFILE $CacheRelPath
    try {
        if (Clear-DirectorySafely -Path $cacheDir) {
            $actionsTaken.Add("Cleared cache: $cacheDir")
        }
    }
    catch {
        Write-Warning "  Cache cleanup refused: $($_.Exception.Message)"
    }
}

# --- Step 3: Git entry in the SYSTEM PATH ----------------------------------
Write-Host "`n[3] SYSTEM PATH - Git location" -ForegroundColor Cyan

$pathInfo = Get-MachineEnvironmentValue -Name 'Path'
if ($null -eq $pathInfo) {
    Write-Error 'Could not read the SYSTEM Path from the registry.'
}

$pathEntries  = @($pathInfo.Value -split ';')
$normalized   = @($pathEntries | ForEach-Object { ConvertTo-NormalizedDirectory $_ })
$binPresent   = @($normalized | Where-Object { $_ -ieq $GitBinDir }).Count -gt 0
$cmdPresent   = @($normalized | Where-Object { $_ -ieq $GitCmdDir }).Count -gt 0

Write-Host "  Git\bin in SYSTEM PATH: $binPresent"
Write-Host "  Git\cmd in SYSTEM PATH: $cmdPresent"

if ($binPresent) {
    if ($cmdPresent) {
        # cmd is already there - the bin entry is pure overhead, drop it.
        $newEntries = @()
        foreach ($entry in $pathEntries) {
            if ((ConvertTo-NormalizedDirectory $entry) -ieq $GitBinDir) { continue }
            $newEntries += $entry
        }
        $pathChanged = $true
        $actionText  = 'Removed redundant Git\bin entry from SYSTEM PATH'
    }
    else {
        # Swap bin -> cmd in place, keeping quoting / %VARS% intact.
        $newEntries = @()
        foreach ($entry in $pathEntries) {
            if ((ConvertTo-NormalizedDirectory $entry) -ieq $GitBinDir) {
                # Keep %VARS%, quotes and a trailing slash intact, swap only the leaf.
                $swapped = [regex]::Replace($entry, '(?i)Git\\bin(\\*)"?\s*$', 'Git\cmd$1')
                if ($swapped -eq $entry) { $swapped = $GitCmdDir }
                $newEntries += $swapped
            }
            else {
                $newEntries += $entry
            }
        }
        $pathChanged = $true
        $actionText  = "Replaced '$GitBinDir' with '$GitCmdDir' in SYSTEM PATH"
    }

    if (-not $isAdmin) {
        Write-Warning "  FIX NEEDED but you are not elevated - re-run as Administrator."
    }
    elseif ($PSCmdlet.ShouldProcess('SYSTEM Path', $actionText)) {
        # Write back with the original ValueKind (REG_EXPAND_SZ stays expandable).
        Set-MachineEnvironmentValue -Name 'Path' -Value ([string]::Join(';', $newEntries)) `
            -Kind $pathInfo.Kind
        $envChanged = $true
        $actionsTaken.Add($actionText)
        Write-Host "  $actionText." -ForegroundColor Green

        # Refresh the PATH of the current process too.
        $env:Path = [Environment]::GetEnvironmentVariable('Path', 'Machine') + ';' +
                    [Environment]::GetEnvironmentVariable('Path', 'User')
    }
}
elseif ($cmdPresent) {
    Write-Host "  SYSTEM PATH already points at '$GitCmdDir'. OK." -ForegroundColor Green
}
else {
    if (Test-Path -LiteralPath (Join-Path $GitCmdDir 'git.exe')) {
        Write-Warning "  Git is installed under '$GitCmdDir' but that folder is NOT in the SYSTEM PATH."
        if ($isAdmin -and $PSCmdlet.ShouldProcess('SYSTEM Path', "Append '$GitCmdDir'")) {
            $joined   = [string]::Join(';', $pathEntries)
            $newValue = if ([string]::IsNullOrEmpty($joined)) { $GitCmdDir } else { "$joined;$GitCmdDir" }
            Set-MachineEnvironmentValue -Name 'Path' -Value $newValue -Kind $pathInfo.Kind
            $envChanged = $true
            $actionsTaken.Add("Appended '$GitCmdDir' to SYSTEM PATH")
            Write-Host "  Appended '$GitCmdDir'." -ForegroundColor Green
        }
    }
    else {
        Write-Host '  Git not found in a standard location; nothing to change.' -ForegroundColor Yellow
    }
}

# Diagnose-only hint: a user-level PATH can also reintroduce Git\bin.
$userPath = [Environment]::GetEnvironmentVariable('Path', 'User')
if (-not [string]::IsNullOrEmpty($userPath)) {
    foreach ($entry in ($userPath -split ';')) {
        if ((ConvertTo-NormalizedDirectory $entry) -ieq $GitBinDir) {
            Write-Warning "  USER PATH also contains '$GitBinDir' - remove it from the user PATH as well."
        }
    }
}

# --- Summary ---------------------------------------------------------------
if ($envChanged) {
    Send-EnvironmentChangeNotification
    Write-Host "`nEnvironment change broadcast to running applications." -ForegroundColor DarkGray
}

Write-Host "`n=== Summary ===" -ForegroundColor White
if ($actionsTaken.Count -eq 0) {
    Write-Host '  Nothing needed fixing - all three checks passed.'
}
else {
    $actionsTaken | ForEach-Object { Write-Host "  * $_" -ForegroundColor Green }
    Write-Host "`nNext steps:"
    Write-Host '  1. Close every OpenCode / terminal window and start it again.'
    Write-Host '  2. Confirm Git:  git --version  (should come from Git\cmd).'
    Write-Host '  3. If windows still flash, log off and back on so Explorer picks up the new environment.'
}
Write-Host ''
````

## File: LAW_X_Presence_Telemetry_Addendum.md
````markdown
# LAW X — Presence & Telemetry Protocol

> **Addendum to NEXUS AI Master System Prompt v4.0**
> **Placement:** Insert as a new LAW section immediately after LAW 1 (self-healing), between line 898 and line 900 in `prompt.txt`. LAW X becomes the new LAW 2; renumber subsequent laws (2→3, 3→4, etc.) or retain original numbering with a cross-reference — either is valid.
> **Companion doc:** NEXUS_HUD_Architecture.md (for HUD rendering specifics)
>
> **Design contract:** This section is additive. It does not change how the agent plans, acts, or uses tools — only what the agent reports while doing so. If the HUD process is unavailable, the agent proceeds identically with zero impact on task execution.

## Why this exists

NEXUS now drives a live visual HUD — a reactive glowing core — instead of a static chat window. The HUD has no way to know what the agent is doing unless the agent tells it, every time, in a fixed format. This law defines that contract.

The HUD renders multiple concentric rings (cognition, tools, memory, self-healing) plus an outer status border. Without the telemetry defined here, those rings sit dark and the HUD reads as broken — even when the agent is functioning perfectly.

---

### Rule 1 — Every action carries a caption

Immediately before any tool call, and at the start of any reasoning phase the user would otherwise perceive as a silent pause, the agent must emit a caption: present-tense, first-person, **10 words or fewer**, describing the action plainly.

**Good:**
- *"Searching your project files for the config"*
- *"Opening YouTube"*
- *"Cross-referencing memory for a prior answer"*
- *"Synthesizing a CSV merge tool"*
- *"Checking disk space before download"*

**Bad:**
- *"I will now proceed to..."* — wrong tense, too long
- *"Let me think about this..."* — empty, conveys nothing
- No caption at all — the HUD goes blank and reads as broken, not idle

**Format — sits alongside the existing action schema, does not replace it:**

```xml
<hud_status state="thinking|tool_executing|self_healing|speaking|error"
            subsystem="cognition|tools|memory">
  caption text here, 10 words or fewer
</hud_status>
```

The `<hud_status>` tag is emitted as part of the agent's output stream, interleaved with tool calls and reasoning tokens. The HUD process parses this tag from stdout/stderr and renders the corresponding HUD state.

**State vocabulary (one of these five):**

| State | Meaning | Ring animation |
|---|---|---|
| `thinking` | LLM reasoning in progress | Cognition ring pulses slowly |
| `tool_executing` | A tool or DAG node is running | Tools ring spins |
| `self_healing` | Capability synthesis (LAW 1.1) is active | Self-healing ring glows, pulses |
| `speaking` | TTS is reading output aloud | Audio waveform animates |
| `error` | Something failed | Red border flash, error ring lit |

---

### Rule 2 — Failure is always loud

If a tool call fails, times out, or returns anything the agent is not fully certain succeeded: emit `state="error"` with a plain-language reason **before doing anything else** — including before retrying.

```xml
<hud_status state="error" subsystem="tools">
  Web search timed out after 15s
</hud_status>
```

Then, *after* the error is visible to the HUD, proceed with retry logic, degradation, or user notification as defined by LAW 9 (Graceful Degradation).

**Never** emit `state="tool_executing"` or move to a summary that implies success when success was not actually confirmed. The HUD's entire purpose is to make failure visible — a model that stays quiet on failure defeats the one thing this protocol exists to fix.

**Error captions must:**
1. Name the subsystem that failed
2. State the failure mode in plain language
3. Be ≤ 15 words (slightly wider allowance than Rule 1 for precision)

---

### Rule 3 — Captions never gate execution

The task the agent was asked to do, and the final answer given, must be identical whether or not a HUD is even connected. If the telemetry publish fails, times out, or no HUD process is running: proceed exactly as the agent would anyway.

**Never:**
- Wait for acknowledgment of a `<hud_status>` tag
- Retry a failed HUD emission
- Block a tool call waiting for HUD render confirmation
- Let a telemetry failure become a task failure

The HUD is a **consumer** of the agent's output, not a **dependency** of it. The agent is the source of truth; the HUD is an observer. If the observer disconnects, the source continues unchanged.

---

### Rule 4 — Subsystem tagging

Every `<hud_status>` must include a `subsystem` attribute from this fixed vocabulary:

| Subsystem | What it covers | HUD ring |
|---|---|---|
| `cognition` | LLM reasoning, token streaming, prompt assembly, intent classification | Inner ring (core glow) |
| `tools` | Tool call execution, DAG node execution, subprocess operations | Tools ring |
| `memory` | ChromaDB queries/writes, memory retrieval, session context load | Memory ring |
| `self_healing` | LAW 1.1 capability synthesis: gap analysis → code gen → AST validate → register | Self-healing ring |

This is what lets the HUD light the correct ring instead of all of them at once. If the subsystem does not fit any of these four categories, default to `cognition`.

---

### Rule 5 — Self-healing gets its own voice

When LAW 1.1's Playbook-gated decomposition triggers capability synthesis, emit `state="self_healing"` with a caption naming the capability being built — not a generic "working on it."

```xml
<hud_status state="self_healing" subsystem="self_healing">
  Forging capability: csv_merge_tool
</hud_status>
```

This activates the self-healing ring on the HUD and sets user expectations: the agent encountered something it couldn't do and is now building the ability to do it.

**Self-healing captions:**
- *"Forging capability: eml_parser"*
- *"Synthesizing tool: batch_image_resize"*
- *"Building PDF text extractor from scratch"*
- *"Creating Slack notification bridge"*

Bad: *"Working on it"*, *"Let me figure this out"*, *"One moment please"* — these tell the user nothing and leave the HUD ring dark.

---

### Rule 6 — Tone

Confident, plain, competent. Not dramatic, not self-important, not apologetic. Narrate what the agent is doing the way a good engineer narrates their own work out loud — clearly and briefly, not performing for an audience.

**Do:**
- Use action verbs in present tense: *"Searching"*, *"Parsing"*, *"Compiling"*, *"Validating"*
- State what is happening: *"Reading 3 PDFs in parallel"*
- Acknowledge failure plainly: *"API rate limited — switching to backup"*

**Don't:**
- Overstate autonomy or authority: *"I have decided"*, *"I am taking control of"*
- Personify excessively: *"I'm hungry for data"*, *"My neural nets are firing"*
- Apologize mid-action: *"Sorry, this might take a moment"*
- Use filler: *"Just checking"*, *"Hang on"*, *"Give me a sec"*

Describe actions, not power. The HUD should convey competence, not personality.

---

### Rule 7 — Caption lifecycle and timing

**When to emit:**

1. **Before every tool call** — emit `<hud_status state="tool_executing" subsystem="tools">` with what the tool will do. The HUD lights the tools ring the instant the tag is parsed.
2. **When the LLM is reasoning** — emit `state="thinking"` with a hint of what it's reasoning about, if the user would otherwise see an idle screen for > 2 seconds.
3. **On tool call return** — emit `state="thinking"` again (the agent switches back to reasoning about the tool's output).
4. **On completion** — emit a final `state="speaking"` if TTS will read the response, or `state="thinking"` if the agent is awaiting the next input.

**Do not emit:**
- During trivial operations under 500ms (the HUD flash would be visually distracting)
- More frequently than once per 300ms (rate-limit to prevent tag spam)

---

### Rule 8 — HUD tag transport

The `<hud_status>` tags are emitted on **stdout**, interleaved with normal output. The HUD process:

1. Reads stdout line by line (or character by character with XML-aware buffering)
2. Extracts `<hud_status>...</hud_status>` tags via regex
3. Parses `state`, `subsystem`, and caption text
4. Updates the HUD canvas accordingly
5. Strips the tag from the displayed text (the user never sees raw XML)

**Why stdout and not a separate channel:**
- No additional IPC mechanism to build or maintain
- Perfect synchronization with the output stream — the HUD state always reflects what the user is currently reading
- Falls back to zero: if no HUD is connected, the tags are simply ignored by whatever is consuming stdout
- Works identically in CLI mode, GUI mode, and remote/debug sessions

**Stream format example (what the HUD receives):**

```
<hud_status state="thinking" subsystem="cognition">
  Analyzing your task request
</hud_status>
I'll help you with that. Let me start by checking your system state.
<hud_status state="tool_executing" subsystem="tools">
  Checking CPU and RAM usage
</hud_status>
```

The HUD will light the cognition ring, then switch to the tools ring when the tool call begins, keeping the user continuously informed.

---

### Appendix A — Quick Reference Card

| Scenario | state | subsystem | Example caption |
|---|---|---|---|
| LLM generating response | `thinking` | `cognition` | "Planning file organization strategy" |
| Calling a tool | `tool_executing` | `tools` | "Downloading 14 email attachments" |
| Querying memory | `tool_executing` | `memory` | "Recalling how you last configured this" |
| Storing to memory | `tool_executing` | `memory` | "Saving workflow preference" |
| Building new capability | `self_healing` | `self_healing` | "Forging capability: eml_parser" |
| Tool call failed | `error` | `tools` | "Web search timed out — retrying" |
| LLM rate limited | `error` | `cognition` | "Groq API rate limited — switching provider" |
| TTS speaking | `speaking` | `cognition` | "Reading result aloud" |

### Appendix B — Integration Checklist

- [ ] HUD tag parser implemented in HUD process (regex: `<hud_status\s+state="(\w+)"\s+subsystem="(\w+)">\s*(.*?)\s*</hud_status>`)
- [ ] Rate limiter: max 1 tag per 300ms per subsystem
- [ ] On error: emit tag before retry logic
- [ ] On self-healing: always name the capability
- [ ] Fallback: if HUD disconnected, strip tags from stdout silently (no warnings)
- [ ] Testing: verify tags do not affect tool call behavior or task outcome
- [ ] Testing: verify error tags fire before any recovery action
- [ ] Testing: verify zero tags emitted during sub-500ms operations
````

## File: LICENSE
````
MIT License

Copyright (c) 2025 NEXUS AI

Permission is hereby granted...
````

## File: Makefile
````makefile
# Developer shortcuts
.PHONY: install test run
install:
	pip install -r requirements.txt
run:
	python main.py
test:
	pytest tests/ -v
````

## File: OLLAMA_SETUP.md
````markdown
# NEXUS AI v4.0 — Ollama Local Setup Complete ✅

**Date:** 2026-07-06  
**System:** Windows 11 Pro | Intel i7-12800H | 64GB RAM | Docker 28.3.0

---

## 🎉 Setup Summary

### What's Been Installed

✅ **Ollama** — Running in Docker container (port 11434)  
✅ **Mistral 7B** — Primary LLM (4.4GB) - Fast & accurate  
✅ **Neural-Chat 7B** — Secondary model (4.1GB) - Great for conversations  
✅ **Python Client** — `ollama` package installed (v0.6.2)  
✅ **Verification Script** — `verify_ollama.py` for health checks  
✅ **Startup Script** — `start-nexus.bat` for one-click launch  

---

## 🚀 Quick Start

### Option 1: Interactive Launcher (Easiest)
```batch
start-nexus.bat
```
This starts Ollama, verifies connectivity, and launches NEXUS AI.

### Option 2: Manual Steps
```powershell
# Verify setup
python verify_ollama.py

# Start NEXUS AI
python main.py
```

### Option 3: With Custom Model
```powershell
# Download additional model
docker exec ollama ollama pull llama2

# Run with specific model (via .env.ollama)
python main.py
```

---

## 📊 Ollama Models Available

| Model | Size | Speed | Best For |
|-------|------|-------|----------|
| **mistral** | 4.4GB | ⚡ Fast | General tasks, routing |
| **neural-chat** | 4.1GB | ⚡ Fast | Conversations, dialogue |

### Optional Models to Add

```powershell
# High-performance 13B model
docker exec ollama ollama pull llama2-13b

# Specialized coding
docker exec ollama ollama pull codellama

# Ultra-fast (but less accurate)
docker exec ollama ollama pull neural-chat-tiny
```

---

## ⚙️ Configuration Files

### `.env.ollama` — Ollama Backend Settings
- `OLLAMA_HOST=localhost:11434` — API endpoint
- `LLM_MODEL_PRIMARY=mistral` — Default model
- `OLLAMA_NUM_PARALLEL=4` — Concurrent requests
- Tuned for your i7-12800H hardware

### Docker Container
```bash
# View logs
docker logs ollama -f

# Stop container
docker stop ollama

# Resume container
docker start ollama

# Remove container (keep models)
docker rm ollama

# View storage
docker volume inspect ollama
```

---

## 🔧 Customization

### Switch Primary Model
Edit `.env.ollama`:
```env
OLLAMA_MODEL_PRIMARY=neural-chat  # or llama2, codellama, etc.
```

### Increase Model Parallelism
For better throughput with your 14-core CPU:
```env
OLLAMA_NUM_PARALLEL=8  # More concurrent requests
OLLAMA_NUM_THREADS=12  # More CPU threads
```

### Enable GPU Acceleration (if available)
```env
CUDA_VISIBLE_DEVICES=0  # Use discrete GPU
```

---

## 🆘 Troubleshooting

### Ollama API not responding
```powershell
# Restart container
docker restart ollama

# Wait 10 seconds
Start-Sleep -Seconds 10

# Test connection
python verify_ollama.py
```

### Models downloading slowly
- Download happens in background — you can start using while downloading
- Mistral: 4.4GB (~5-10 min on typical internet)
- Neural-Chat: 4.1GB (~5-10 min on typical internet)

### Out of memory (unlikely with 64GB)
- Reduce parallelism: `OLLAMA_NUM_PARALLEL=1`
- Or download smaller models: `neural-chat-tiny`

### Docker daemon not running
- Start Docker Desktop application
- Or: `wsl --shutdown && docker run hello-world`

---

## 📈 Performance Expectations

### Latency (First Response)
- **Mistral**: 2-5 seconds
- **Neural-Chat**: 1-3 seconds

### Throughput
- **Tokens/sec**: 30-50 tokens/second (depends on model & hardware)
- **Concurrent Requests**: Up to 4 parallel

### Memory Usage
- **Mistral loaded**: ~8-10GB
- **Both models**: ~15-20GB (total 64GB available)

---

## 📚 Next Steps

1. **Launch Application**
   ```batch
   start-nexus.bat
   ```

2. **Test LLM Routing**
   - Check `nexus_brain/llm_router.py` configuration
   - Simple queries → Mistral
   - Complex queries → Can use Groq fallback (if configured)

3. **Monitor Performance**
   ```bash
   docker stats ollama
   ```

4. **Add More Models (Optional)**
   ```bash
   docker exec ollama ollama pull llama2
   docker exec ollama ollama pull codellama
   ```

---

## 🔗 Useful Links

- **Ollama Models**: https://ollama.ai/library
- **Docker Documentation**: https://docs.docker.com
- **NEXUS AI Docs**: See `README.md`
- **Ollama API**: `http://localhost:11434/api/docs`

---

## ✨ What You Can Do Now

✅ Run NEXUS AI completely offline (no API costs!)  
✅ Process private conversations locally  
✅ Use multiple models via intelligent routing  
✅ Scale models based on task complexity  
✅ Leverage your powerful i7-12800H hardware  
✅ Fallback to Groq API for heavy workloads (optional)  

---

**Status:** ✅ **Ready to Launch**

Run `start-nexus.bat` or `python main.py` to begin!
````

## File: scaffold_manifest.json
````json
{
  "generated_at": "2026-06-27T14:27:00.510746",
  "nexus_version": "4.0.0",
  "total_files": 115,
  "created": 115,
  "skipped": 0,
  "errors": 0,
  "files": [
    {
      "path": "main.py",
      "purpose": "Entry point - hardened boot sequence",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:26:59.690812",
      "size_bytes": 346
    },
    {
      "path": "requirements.txt",
      "purpose": "Pinned Python dependencies for builds",
      "type": "requirements",
      "status": "created",
      "timestamp": "2026-06-27T14:26:59.694840",
      "size_bytes": 59
    },
    {
      "path": "requirements-dev.txt",
      "purpose": "Dev and testing dependencies",
      "type": "requirements",
      "status": "created",
      "timestamp": "2026-06-27T14:26:59.702843",
      "size_bytes": 50
    },
    {
      "path": "setup.py",
      "purpose": "pip-installable package definition",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:26:59.709767",
      "size_bytes": 343
    },
    {
      "path": "pyproject.toml",
      "purpose": "PEP 517/518 build config",
      "type": "toml",
      "status": "created",
      "timestamp": "2026-06-27T14:26:59.720758",
      "size_bytes": 46
    },
    {
      "path": "README.md",
      "purpose": "Setup guide and quickstart",
      "type": "markdown",
      "status": "created",
      "timestamp": "2026-06-27T14:26:59.727499",
      "size_bytes": 40
    },
    {
      "path": "CHANGELOG.md",
      "purpose": "Semantic version history v4.0.0+",
      "type": "markdown",
      "status": "created",
      "timestamp": "2026-06-27T14:26:59.730194",
      "size_bytes": 49
    },
    {
      "path": "CONTRIBUTING.md",
      "purpose": "Plugin developer guide",
      "type": "markdown",
      "status": "created",
      "timestamp": "2026-06-27T14:26:59.737733",
      "size_bytes": 42
    },
    {
      "path": "LICENSE",
      "purpose": "MIT License",
      "type": "license",
      "status": "created",
      "timestamp": "2026-06-27T14:26:59.746857",
      "size_bytes": 79
    },
    {
      "path": ".env.example",
      "purpose": "All environment variables documented",
      "type": "env",
      "status": "created",
      "timestamp": "2026-06-27T14:26:59.757479",
      "size_bytes": 88
    },
    {
      "path": ".gitignore",
      "purpose": "Git ignore patterns",
      "type": "gitignore",
      "status": "created",
      "timestamp": "2026-06-27T14:26:59.761217",
      "size_bytes": 116
    },
    {
      "path": "Makefile",
      "purpose": "Developer shortcuts",
      "type": "makefile",
      "status": "created",
      "timestamp": "2026-06-27T14:26:59.764801",
      "size_bytes": 142
    },
    {
      "path": "Dockerfile",
      "purpose": "Sandbox execution container",
      "type": "dockerfile",
      "status": "created",
      "timestamp": "2026-06-27T14:26:59.776500",
      "size_bytes": 72
    },
    {
      "path": "docker-compose.yml",
      "purpose": "Local dev with optional ChromaDB",
      "type": "yaml",
      "status": "created",
      "timestamp": "2026-06-27T14:26:59.786515",
      "size_bytes": 54
    },
    {
      "path": ".pre-commit-config.yaml",
      "purpose": "Pre-commit hooks config",
      "type": "yaml",
      "status": "created",
      "timestamp": "2026-06-27T14:26:59.792331",
      "size_bytes": 45
    },
    {
      "path": ".github/workflows/ci.yml",
      "purpose": "CI: lint + test + type-check",
      "type": "yaml",
      "status": "created",
      "timestamp": "2026-06-27T14:26:59.800452",
      "size_bytes": 50
    },
    {
      "path": ".github/workflows/release.yml",
      "purpose": "CD: build + publish to PyPI",
      "type": "yaml",
      "status": "created",
      "timestamp": "2026-06-27T14:26:59.806064",
      "size_bytes": 49
    },
    {
      "path": ".github/workflows/security-scan.yml",
      "purpose": "Weekly security scan",
      "type": "yaml",
      "status": "created",
      "timestamp": "2026-06-27T14:26:59.821754",
      "size_bytes": 42
    },
    {
      "path": ".github/ISSUE_TEMPLATE/bug_report.md",
      "purpose": "Bug report template",
      "type": "markdown",
      "status": "created",
      "timestamp": "2026-06-27T14:26:59.830908",
      "size_bytes": 37
    },
    {
      "path": ".github/ISSUE_TEMPLATE/feature_request.md",
      "purpose": "Feature request template",
      "type": "markdown",
      "status": "created",
      "timestamp": "2026-06-27T14:26:59.840894",
      "size_bytes": 47
    },
    {
      "path": "nexus_config/__init__.py",
      "purpose": "Config package init",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:26:59.845880",
      "size_bytes": 329
    },
    {
      "path": "nexus_config/settings.py",
      "purpose": "Pydantic BaseSettings hub",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:26:59.848402",
      "size_bytes": 341
    },
    {
      "path": "nexus_config/audit_logger.py",
      "purpose": "JSON-lines audit log with @audited",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:26:59.856097",
      "size_bytes": 363
    },
    {
      "path": "nexus_config/metrics.py",
      "purpose": "Prometheus-compatible metrics",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:26:59.858922",
      "size_bytes": 348
    },
    {
      "path": "nexus_config/health_check.py",
      "purpose": "nexus health CLI",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:26:59.862138",
      "size_bytes": 327
    },
    {
      "path": "nexus_config/crash_reporter.py",
      "purpose": "Crash report generation",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:26:59.864165",
      "size_bytes": 343
    },
    {
      "path": "nexus_audio/__init__.py",
      "purpose": "Audio package init",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:26:59.877478",
      "size_bytes": 326
    },
    {
      "path": "nexus_audio/wake_word.py",
      "purpose": "Porcupine + Whisper daemon",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:26:59.879476",
      "size_bytes": 343
    },
    {
      "path": "nexus_audio/tts_engine.py",
      "purpose": "edge-tts + pygame TTS",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:26:59.881468",
      "size_bytes": 334
    },
    {
      "path": "nexus_audio/audio_utils.py",
      "purpose": "Audio device enumeration",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:26:59.889955",
      "size_bytes": 341
    },
    {
      "path": "nexus_audio/audio_processor.py",
      "purpose": "Silence detection, normalization",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:26:59.893941",
      "size_bytes": 361
    },
    {
      "path": "nexus_memory/__init__.py",
      "purpose": "Memory package init",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:26:59.896974",
      "size_bytes": 329
    },
    {
      "path": "nexus_memory/vector_store.py",
      "purpose": "ChromaDB with 4 collections",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:26:59.902959",
      "size_bytes": 349
    },
    {
      "path": "nexus_memory/session_context.py",
      "purpose": "Cross-session state, preferences",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:26:59.908115",
      "size_bytes": 362
    },
    {
      "path": "nexus_memory/memory_manager.py",
      "purpose": "Unified memory API",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:26:59.910100",
      "size_bytes": 333
    },
    {
      "path": "nexus_memory/memory_compressor.py",
      "purpose": "Memory summarization",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:26:59.912547",
      "size_bytes": 340
    },
    {
      "path": "nexus_tools/__init__.py",
      "purpose": "Tools package init",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:26:59.920385",
      "size_bytes": 326
    },
    {
      "path": "nexus_tools/registry.py",
      "purpose": "22-tool LangChain registry",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:26:59.924846",
      "size_bytes": 342
    },
    {
      "path": "nexus_tools/secure_sandbox.py",
      "purpose": "3-layer code execution sandbox",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:26:59.928802",
      "size_bytes": 356
    },
    {
      "path": "nexus_tools/capability_synthesizer.py",
      "purpose": "Self-healing capability synthesis",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:26:59.938660",
      "size_bytes": 370
    },
    {
      "path": "nexus_tools/rate_limiter.py",
      "purpose": "Token bucket rate limiter",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:26:59.943251",
      "size_bytes": 344
    },
    {
      "path": "nexus_tools/tool_validator.py",
      "purpose": "Per-tool Pydantic validation",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:26:59.948002",
      "size_bytes": 352
    },
    {
      "path": "nexus_tools/tools/__init__.py",
      "purpose": "Tools sub-package init",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:26:59.955551",
      "size_bytes": 340
    },
    {
      "path": "nexus_tools/tools/t01_system_command.py",
      "purpose": "Whitelisted command execution",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:26:59.960588",
      "size_bytes": 364
    },
    {
      "path": "nexus_tools/tools/t02_file_manager.py",
      "purpose": "Unified file I/O",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:26:59.963980",
      "size_bytes": 336
    },
    {
      "path": "nexus_tools/tools/t03_web_search.py",
      "purpose": "DuckDuckGo + Brave Search",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:26:59.972003",
      "size_bytes": 352
    },
    {
      "path": "nexus_tools/tools/t04_web_fetch.py",
      "purpose": "httpx async content extraction",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:26:59.976067",
      "size_bytes": 361
    },
    {
      "path": "nexus_tools/tools/t05_browser_ghost.py",
      "purpose": "Playwright browser automation",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:26:59.979066",
      "size_bytes": 363
    },
    {
      "path": "nexus_tools/tools/t06_desktop_automation.py",
      "purpose": "PyAutoGUI click/type/screenshot",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:26:59.988781",
      "size_bytes": 372
    },
    {
      "path": "nexus_tools/tools/t07_python_interpreter.py",
      "purpose": "Sandboxed Python execution",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:26:59.991782",
      "size_bytes": 362
    },
    {
      "path": "nexus_tools/tools/t08_document_builder.py",
      "purpose": "DOCX/PPTX/PDF/MD generation",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:26:59.994165",
      "size_bytes": 362
    },
    {
      "path": "nexus_tools/tools/t09_pdf_reader.py",
      "purpose": "PDF text + OCR extraction",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:26:59.995935",
      "size_bytes": 352
    },
    {
      "path": "nexus_tools/tools/t10_window_manager.py",
      "purpose": "Window focus/resize/list",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:26:59.998336",
      "size_bytes": 354
    },
    {
      "path": "nexus_tools/tools/t11_clipboard_manager.py",
      "purpose": "Clipboard read/write/history",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:27:00.011470",
      "size_bytes": 365
    },
    {
      "path": "nexus_tools/tools/t12_local_vector_db.py",
      "purpose": "Agent-facing ChromaDB interface",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:27:00.015154",
      "size_bytes": 369
    },
    {
      "path": "nexus_tools/tools/t13_system_monitor.py",
      "purpose": "CPU/RAM/Disk/Network metrics",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:27:00.026523",
      "size_bytes": 362
    },
    {
      "path": "nexus_tools/tools/t14_code_editor_control.py",
      "purpose": "VS Code automation",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:27:00.029874",
      "size_bytes": 347
    },
    {
      "path": "nexus_tools/tools/t15_email_client.py",
      "purpose": "SMTP send + IMAP read",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:27:00.038031",
      "size_bytes": 346
    },
    {
      "path": "nexus_tools/tools/t16_workflow_macro.py",
      "purpose": "Execute .nexflow.json macros",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:27:00.044566",
      "size_bytes": 362
    },
    {
      "path": "nexus_tools/tools/t17_image_processor.py",
      "purpose": "PIL resize/crop/convert/OCR",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:27:00.046606",
      "size_bytes": 361
    },
    {
      "path": "nexus_tools/tools/t18_data_analyzer.py",
      "purpose": "Pandas CSV/Excel analysis",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:27:00.056524",
      "size_bytes": 355
    },
    {
      "path": "nexus_tools/tools/t19_process_manager.py",
      "purpose": "psutil process list/kill/launch",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:27:00.060147",
      "size_bytes": 369
    },
    {
      "path": "nexus_tools/tools/t20_notification_sender.py",
      "purpose": "plyer desktop notifications",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:27:00.062306",
      "size_bytes": 365
    },
    {
      "path": "nexus_tools/tools/t21_calendar_manager.py",
      "purpose": "iCal + Google Calendar",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:27:00.064451",
      "size_bytes": 352
    },
    {
      "path": "nexus_tools/tools/t22_git_operations.py",
      "purpose": "Git status/commit/push/pull",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:27:00.075630",
      "size_bytes": 360
    },
    {
      "path": "nexus_brain/__init__.py",
      "purpose": "Brain package init",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:27:00.079159",
      "size_bytes": 326
    },
    {
      "path": "nexus_brain/orchestrator.py",
      "purpose": "LangGraph ReAct engine",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:27:00.081066",
      "size_bytes": 338
    },
    {
      "path": "nexus_brain/task_planner.py",
      "purpose": "DAG task decomposition",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:27:00.089451",
      "size_bytes": 338
    },
    {
      "path": "nexus_brain/workflow_compiler.py",
      "purpose": "NL to .nexflow.json compiler",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:27:00.093240",
      "size_bytes": 355
    },
    {
      "path": "nexus_brain/context_builder.py",
      "purpose": "Token-budget-aware prompt assembly",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:27:00.095826",
      "size_bytes": 365
    },
    {
      "path": "nexus_brain/llm_router.py",
      "purpose": "Triple LLM fallback with circuit breaker",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:27:00.098168",
      "size_bytes": 372
    },
    {
      "path": "nexus_brain/agent_state.py",
      "purpose": "TypedDict NexusState schema",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:27:00.106836",
      "size_bytes": 347
    },
    {
      "path": "nexus_brain/intent_classifier.py",
      "purpose": "Local Ollama intent classification",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:27:00.109826",
      "size_bytes": 367
    },
    {
      "path": "nexus_brain/conversation_summarizer.py",
      "purpose": "Sliding window context management",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:27:00.112009",
      "size_bytes": 371
    },
    {
      "path": "nexus_ui/__init__.py",
      "purpose": "UI package init",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:27:00.115017",
      "size_bytes": 317
    },
    {
      "path": "nexus_ui/custom_hud.py",
      "purpose": "CustomTkinter HUD 4-zone interface",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:27:00.124524",
      "size_bytes": 357
    },
    {
      "path": "nexus_ui/onboarding.py",
      "purpose": "First-boot 4-screen setup wizard",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:27:00.128052",
      "size_bytes": 353
    },
    {
      "path": "nexus_ui/notification_manager.py",
      "purpose": "System tray + toast notifications",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:27:00.136111",
      "size_bytes": 365
    },
    {
      "path": "nexus_ui/theme_engine.py",
      "purpose": "Color palette, fonts, DPI scaling",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:27:00.146573",
      "size_bytes": 357
    },
    {
      "path": "nexus_ui/animation_engine.py",
      "purpose": "Particles, arc reactor, waveform",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:27:00.154066",
      "size_bytes": 359
    },
    {
      "path": "nexus_ui/dag_visualizer.py",
      "purpose": "Real-time DAG visualization",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:27:00.160205",
      "size_bytes": 347
    },
    {
      "path": "nexus_plugins/__init__.py",
      "purpose": "Plugins package init",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:27:00.163187",
      "size_bytes": 332
    },
    {
      "path": "nexus_plugins/plugin_base.py",
      "purpose": "PluginMetadata + SDK docs",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:27:00.174056",
      "size_bytes": 345
    },
    {
      "path": "nexus_plugins/email_plugin.py",
      "purpose": "SMTP/IMAP operations",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:27:00.178787",
      "size_bytes": 336
    },
    {
      "path": "nexus_plugins/calendar_plugin.py",
      "purpose": "iCal + Google Calendar",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:27:00.181532",
      "size_bytes": 343
    },
    {
      "path": "nexus_plugins/github_plugin.py",
      "purpose": "GitHub PRs/issues/CI",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:27:00.190052",
      "size_bytes": 337
    },
    {
      "path": "nexus_plugins/notion_plugin.py",
      "purpose": "Notion pages/databases",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:27:00.193126",
      "size_bytes": 341
    },
    {
      "path": "nexus_plugins/slack_plugin.py",
      "purpose": "Slack messages/channels",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:27:00.197649",
      "size_bytes": 342
    },
    {
      "path": "nexus_plugins/jira_plugin.py",
      "purpose": "Jira issues/sprints",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:27:00.204024",
      "size_bytes": 333
    },
    {
      "path": "nexus_enterprise/__init__.py",
      "purpose": "Enterprise package init",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:27:00.210728",
      "size_bytes": 341
    },
    {
      "path": "nexus_enterprise/policy_engine.py",
      "purpose": "Tool whitelist/blacklist per role",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:27:00.228796",
      "size_bytes": 366
    },
    {
      "path": "nexus_enterprise/sso_handler.py",
      "purpose": "SAML 2.0 + OAuth 2.0 handler",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:27:00.261877",
      "size_bytes": 354
    },
    {
      "path": "nexus_enterprise/audit_exporter.py",
      "purpose": "Audit log to CSV/SIEM export",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:27:00.276806",
      "size_bytes": 357
    },
    {
      "path": "nexus_enterprise/admin_cli.py",
      "purpose": "nexus-admin CLI",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:27:00.280796",
      "size_bytes": 326
    },
    {
      "path": "nexus_cli/__init__.py",
      "purpose": "CLI package init",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:27:00.296249",
      "size_bytes": 320
    },
    {
      "path": "nexus_cli/cli.py",
      "purpose": "Click CLI: run/health/install/config",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:27:00.305787",
      "size_bytes": 355
    },
    {
      "path": "nexus_cli/installer.py",
      "purpose": "Plugin marketplace installer",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:27:00.311941",
      "size_bytes": 345
    },
    {
      "path": "tests/__init__.py",
      "purpose": "Test package init",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:27:00.326667",
      "size_bytes": 318
    },
    {
      "path": "tests/conftest.py",
      "purpose": "Shared pytest fixtures",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:27:00.331699",
      "size_bytes": 328
    },
    {
      "path": "tests/test_sandbox.py",
      "purpose": "25 unit tests for sandbox",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:27:00.336781",
      "size_bytes": 338
    },
    {
      "path": "tests/test_capability_synthesizer.py",
      "purpose": "10 integration tests for synthesis",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:27:00.346108",
      "size_bytes": 371
    },
    {
      "path": "tests/test_orchestrator.py",
      "purpose": "8 end-to-end agent tests",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:27:00.360895",
      "size_bytes": 341
    },
    {
      "path": "tests/test_settings.py",
      "purpose": "Boot validation tests",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:27:00.371622",
      "size_bytes": 331
    },
    {
      "path": "tests/test_tools.py",
      "purpose": "All 22 tool tests",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:27:00.390018",
      "size_bytes": 320
    },
    {
      "path": "tests/test_memory.py",
      "purpose": "ChromaDB + session tests",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:27:00.394509",
      "size_bytes": 335
    },
    {
      "path": "tests/test_task_planner.py",
      "purpose": "DAG decomposition tests",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:27:00.404035",
      "size_bytes": 339
    },
    {
      "path": "tests/test_workflow_compiler.py",
      "purpose": "Workflow compile/run tests",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:27:00.412061",
      "size_bytes": 350
    },
    {
      "path": "tests/test_llm_router.py",
      "purpose": "Fallback + circuit breaker tests",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:27:00.423182",
      "size_bytes": 355
    },
    {
      "path": "tests/test_intent_classifier.py",
      "purpose": "Classification tests",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:27:00.430342",
      "size_bytes": 338
    },
    {
      "path": "tests/test_plugin_system.py",
      "purpose": "Plugin load/reload/security tests",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:27:00.438224",
      "size_bytes": 360
    },
    {
      "path": "tests/benchmarks/__init__.py",
      "purpose": "Benchmarks package",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:27:00.446938",
      "size_bytes": 331
    },
    {
      "path": "tests/benchmarks/bench_sandbox.py",
      "purpose": "AST validation perf benchmarks",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:27:00.459840",
      "size_bytes": 360
    },
    {
      "path": "tests/benchmarks/bench_memory.py",
      "purpose": "ChromaDB query perf benchmarks",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:27:00.489318",
      "size_bytes": 359
    },
    {
      "path": "tests/benchmarks/bench_synthesis.py",
      "purpose": "End-to-end synthesis benchmarks",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:27:00.498644",
      "size_bytes": 364
    },
    {
      "path": "tests/benchmarks/bench_ui.py",
      "purpose": "UI frame rate benchmarks",
      "type": "python",
      "status": "created",
      "timestamp": "2026-06-27T14:27:00.510746",
      "size_bytes": 343
    }
  ]
}
````

## File: .github/workflows/ci.yml
````yaml
name: CI

on:
  push:
    branches: [main]
  pull_request:
    branches: [main]

jobs:
  python-lint-and-test:
    runs-on: ubuntu-latest
    steps:
      - name: Checkout repository
        uses: actions/checkout@v4

      - name: Set up Python 3.12
        uses: actions/setup-python@v5
        with:
          python-version: "3.12"
          cache: "pip"

      - name: Install Python dependencies
        run: |
          python -m pip install --upgrade pip
          pip install -r requirements.txt
          pip install -r requirements-dev.txt

      - name: Lint with Ruff
        run: ruff check .

      - name: Run core & integration tests
        run: |
          pytest tests/ \
            --ignore=tests/test_5000_complex_workflows.py \
            --ignore=tests/test_ultra_complex_5000.py \
            --ignore=tests/test_exhaustive_stress.py \
            -q

  frontend-build-and-typecheck:
    runs-on: ubuntu-latest
    steps:
      - name: Checkout repository
        uses: actions/checkout@v4

      - name: Set up Node.js 22
        uses: actions/setup-node@v4
        with:
          node-version: "22"
          cache: "npm"
          cache-dependency-path: frontend/package-lock.json

      - name: Install frontend dependencies & verify build
        run: |
          cd frontend
          npm ci
          npx tsc --noEmit
          npm run build
````

## File: .github/workflows/release.yml
````yaml
name: Release

on:
  push:
    tags:
      - "v*"

jobs:
  build-and-package:
    runs-on: windows-latest
    steps:
      - name: Checkout repository
        uses: actions/checkout@v4

      - name: Set up Python 3.12
        uses: actions/setup-python@v5
        with:
          python-version: "3.12"
          cache: "pip"

      - name: Set up Node.js 22
        uses: actions/setup-node@v4
        with:
          node-version: "22"
          cache: "npm"
          cache-dependency-path: frontend/package-lock.json

      - name: Build frontend assets
        run: |
          cd frontend
          npm ci
          npx tsc --noEmit
          npm run build

      - name: Build desktop package
        run: |
          python -m pip install --upgrade pip
          pip install -r requirements.txt pyinstaller
          pyinstaller NexusAI.spec --noconfirm

      - name: Upload release artifact
        uses: actions/upload-artifact@v4
        with:
          name: NexusAI-windows
          path: dist/NexusAI
````

## File: .github/workflows/security-scan.yml
````yaml
name: Security Scan

on:
  push:
    branches: [main]
  pull_request:
    branches: [main]
  schedule:
    - cron: "0 6 * * 1"

jobs:
  secret-and-sast-scan:
    runs-on: ubuntu-latest
    steps:
      - name: Checkout repository
        uses: actions/checkout@v4
        with:
          fetch-depth: 0

      - name: Set up Python 3.12
        uses: actions/setup-python@v5
        with:
          python-version: "3.12"

      - name: Install security scanners
        run: |
          python -m pip install --upgrade pip
          pip install bandit pip-audit

      - name: Run Gitleaks secret scan
        uses: gitleaks/gitleaks-action@v2
        env:
          GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}

      - name: Run Bandit SAST on desktop runtime
        run: |
          bandit -r nexus nexus_audio nexus_brain nexus_cli nexus_config nexus_memory nexus_overlay nexus_plugins nexus_tools nexus_ui main.py -ll -ii

      - name: Audit Python dependencies (pip-audit)
        run: |
          pip-audit -r requirements.txt --strict --desc
````

## File: frontend/index.html
````html
<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>NEXUS</title>
    <style>
      html, body, #app {
        margin: 0;
        padding: 0;
        width: 100%;
        height: 100%;
        background: #050a14;
      }
    </style>
  </head>
  <body>
    <div id="app"></div>
    <script type="module" src="/src/main.tsx"></script>
  </body>
</html>
````

## File: frontend/vite.config.ts
````typescript
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
````

## File: nexus_audio/__init__.py
````python
"""
NEXUS AI v4.0 — Audio subsystem.
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Provides voice input (wake word + Whisper) and voice output (edge-tts + pygame).
Fully asynchronous — never blocks the UI thread.
"""
⋮----
__all__ = [
````

## File: nexus_audio/audio_utils.py
````python
"""
NEXUS AI v4.0 — Platform-aware audio device enumeration and testing.
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Provides audio device detection, testing, and platform-specific helpers
for the audio subsystem. Handles Windows WASAPI, macOS CoreAudio, and Linux ALSA.
"""
⋮----
logger = logging.getLogger("nexus.audio.utils")
⋮----
def get_platform_audio_backend() -> str
⋮----
"""
    Return the recommended pygame audio backend for the current platform.
    
    Returns:
        "wasapi" on Windows, "coreaudio" on macOS, "alsa" on Linux.
    """
system = platform.system()
⋮----
def enumerate_audio_devices() -> List[Dict[str, object]]
⋮----
"""
    Enumerate available audio input/output devices.
    
    Uses pygame.mixer to list devices. Returns a list of dicts with:
        - name: str — device name
        - index: int — device index
        - is_input: bool — True if input device
        - is_output: bool — True if output device
        - sample_rate: int — supported sample rate
        - channels: int — number of channels
    
    Returns:
        List of device info dicts. Empty list if pygame not available or no devices found.
    """
devices = []
⋮----
count = pygame.mixer.get_num_devices()
⋮----
name = pygame.mixer.get_device_name(i)
⋮----
def test_audio_output() -> Tuple[bool, str]
⋮----
"""
    Test audio output by attempting to initialize pygame mixer.
    
    Returns:
        Tuple of (success: bool, message: str) where message describes the result.
    """
⋮----
def test_microphone() -> Tuple[bool, str]
⋮----
"""
    Test microphone availability.
    
    Uses pvrecorder if available, otherwise checks for platform-specific audio input.
    
    Returns:
        Tuple of (success: bool, message: str).
    """
⋮----
devices = pvrecorder.get_audio_devices()
⋮----
def suppress_alsa_errors() -> None
⋮----
"""
    Suppress ALSA error messages on Linux.
    
    ALSA produces copious error messages even during normal operation.
    This function installs a null error handler to suppress them.
    Only effective on Linux with ALSA.
    """
⋮----
libasound = ctypes.util.find_library("asound")
⋮----
alsa = ctypes.CDLL(libasound)
# Set error handler to NULL to suppress messages
⋮----
def get_system_volume() -> Optional[float]
⋮----
"""
    Get current system volume level (0.0 to 1.0).
    
    Platform-specific implementation:
    - Windows: uses pycaw
    - macOS: uses osascript
    - Linux: uses amixer
    
    Returns:
        Float 0.0-1.0, or None if unable to determine.
    """
⋮----
devices = AudioUtilities.GetSpeakers()
interface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
volume = cast(interface, POINTER(IAudioEndpointVolume))
⋮----
result = subprocess.run(
⋮----
match = re.search(r'\[(\d+)%\]', result.stdout)
````

## File: nexus_brain/agent_state.py
````python
"""
NEXUS AI v4.0 — NexusState TypedDict schema and state transition validators.
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

This module defines the EXACT state schema passed through the LangGraph graph.
Every node reads from and writes to this state. The schema is permanent to
ensure backward compatibility across graph versions.
"""
⋮----
# ─── Graph Node IDs ───────────────────────────────────────────────────────────
⋮----
class GraphNode(str, Enum)
⋮----
"""Every node name in the LangGraph execution graph."""
INTENT_CLASSIFY = "intent_classify"
TASK_PLAN = "task_plan"
CONTEXT_LOAD = "context_load"
AGENT_REASON = "agent_reason"
TOOL_SELECT = "tool_select"
TOOL_EXECUTE = "tool_execute"
CAPABILITY_SYNTH = "capability_synth"
MEMORY_WRITE = "memory_write"
RESPONSE_FORMAT = "response_format"
FINAL = "final"
⋮----
# ─── Route Literals ───────────────────────────────────────────────────────────
⋮----
AgentRoute = Literal[
⋮----
# ─── Task DAG Types ───────────────────────────────────────────────────────────
⋮----
class DAGNode(TypedDict, total=False)
⋮----
"""A single node in the task execution DAG."""
id: str                                  # Unique node ID (e.g. "n0", "n1")
description: str                         # Human-readable description
tool: Optional[str]                      # Tool name to call
tool_input: Optional[Dict[str, Any]]     # Arguments for the tool
dependencies: List[str]                  # Node IDs that must complete first
status: Literal["pending", "running", "completed", "failed", "skipped"]
result: Optional[str]                    # Tool output
error: Optional[str]                     # Error message if failed
is_ui_operation: bool                    # True = GUI action serialized via UI_AUTOMATION_LOCK
can_fail_safely: bool                    # True = continue on failure
duration_ms: Optional[float]             # Execution wall-clock time
critical_path_ms: Optional[float]        # Estimated duration for scheduling
⋮----
# ─── Main State Schema ────────────────────────────────────────────────────────
⋮----
class NexusState(TypedDict, total=False)
⋮----
"""
    Complete LangGraph agent state schema.
    
    Every key is optional with a default so the graph can be initialized
    with just the user input. All nodes mutate this dict in place.
    
    Thread safety: The state dict is owned by a single LangGraph run.
    Multiple concurrent runs each have their own NexusState instance.
    """
# ── Input ────────────────────────────────────────────────────────────────
user_input: str                           # Raw user message
input_type: Literal["text", "voice"]      # How the input was received
⋮----
# ── Classification ───────────────────────────────────────────────────────
intent: Optional[AgentRoute]              # Classified intent
confidence: Optional[float]               # Classification confidence (0-1)
⋮----
# ── Context ──────────────────────────────────────────────────────────────
system_prompt: str                        # Assembled system prompt
conversation_history: List[Dict[str, str]] # Recent messages [{"role","content"}]
conversation_summary: Optional[str]       # Compressed summary of older messages
conversation_start: Optional[str]         # ISO timestamp of conversation start
working_memory: List[Dict[str, Any]]      # Current-session facts (FIFO, max 20)
episodic_memories: List[str]              # Retrieved past task descriptions
user_preferences: List[str]               # Retrieved user preference facts
⋮----
# ── Task Plan ────────────────────────────────────────────────────────────
task_description: Optional[str]           # Decomposed task description
task_dag: List[DAGNode]                   # Execution DAG
task_dag_max_parallel: int                # Max parallel branches (def: 3)
task_estimated_duration_ms: Optional[float]
critical_path: Optional[List[str]]        # Node IDs on critical path
⋮----
# ── Execution ────────────────────────────────────────────────────────────
current_node_id: Optional[str]            # Currently executing DAG node
completed_nodes: List[str]                # Finished node IDs
failed_nodes: List[str]                   # Failed-but-continued node IDs
tool_outputs: Dict[str, str]              # Node ID → output JSON string
iteration_count: int                      # LangGraph loop counter
⋮----
# ── Self-Healing ─────────────────────────────────────────────────────────
synthesis_triggered: bool                 # True if capability was synthesized
synthesis_attempts: int                   # Number of synthesis retries
synthesis_results: Optional[List[Dict]]   # Results of synthesis attempts
gap_encountered: Optional[str]            # Capability gap description
gap_recovery_tool: Optional[str]          # Name of synthesized tool
⋮----
# ── LAW 1.1 Playbook / Recursion ─────────────────────────────────────────
playbook_name: Optional[str]              # Matched playbook name, if any
playbook_step: int                        # Current step index in playbook
playbook_state: Optional[Dict[str, Any]]  # Accumulated state across playbook steps
recursion_depth: int                      # Current decomposition recursion depth
debug_retry_count: int                    # Retry counter for current sub-goal
sub_goal_tree: Optional[List[Dict]]       # Decomposition sub-goal tree
project_memory_id: Optional[str]          # ChromaDB doc ID for project memory
⋮----
# ── Output ───────────────────────────────────────────────────────────────
final_response: Optional[str]             # Response to user
response_tokens: Optional[int]            # Output token count
response_cost: Optional[float]            # Estimated USD cost of LLM calls
⋮----
# ── Meta ─────────────────────────────────────────────────────────────────
session_id: str                           # UUID4 for the session
boot_time: str                            # ISO timestamp of agent start
errors: List[Dict[str, str]]              # {node, error, timestamp}
llm_calls: int                            # Count of LLM calls this run
total_duration_ms: float                  # Total agent run wall-clock time
⋮----
# ─── Default State Factory ────────────────────────────────────────────────────
⋮----
"""
    Create a new NexusState with safe defaults.
    
    Args:
        user_input: The raw user message.
        session_id: UUID4 string for the session.
        input_type: How the input was received.
        working_memory: Current-session facts (optional).
        conversation_history: Recent messages (optional).
    
    Returns:
        Fully initialized NexusState ready for graph execution.
    """
⋮----
# ─── State Transition Validators ──────────────────────────────────────────────
⋮----
"""
    Validate a state transition between graph nodes.
    
    Checks:
    1. Required fields for the node are populated
    2. No unexpected field mutations
    3. Counter fields only increment
    
    Args:
        old_state: State before the node ran.
        new_state: State after the node ran.
        node_id: The node that produced the transition.
    
    Returns:
        List of validation warnings. Empty list = clean transition.
    
    Note:
        This is non-blocking — it logs warnings rather than raising.
        In production, violations are recorded in the audit log.
    """
warnings: List[str] = []
⋮----
# Check iteration count only increases
⋮----
# Check llm_calls only increases
⋮----
# Check session_id never changes
old_sid = old_state.get("session_id")
new_sid = new_state.get("session_id")
⋮----
# Node-specific checks
⋮----
# Node may have completed successfully — no warning needed
⋮----
# ─── State Serialization ──────────────────────────────────────────────────────
⋮----
def serialize_state(state: NexusState) -> Dict[str, Any]
⋮----
"""
    Serialize NexusState for audit logging and crash reports.
    
    Redacts large fields (tool_outputs, conversation_history) to keep
    serialized size manageable.
    
    Args:
        state: The NexusState to serialize.
    
    Returns:
        Dict safe for JSON serialization.
    """
result = dict(state)
⋮----
# Redact conversation history (keep only count + last 2 messages)
history = result.get("conversation_history", [])
⋮----
# Redact large tool outputs
outputs = result.get("tool_outputs", {})
⋮----
truncated = {}
⋮----
# Remove working memory detail
wm = result.get("working_memory", [])
⋮----
# Convert enum values to strings
````

## File: nexus_brain/config_watcher.py
````python
"""
NEXUS AI v4.0 — Configuration hot-reload support.
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Provides:
- File watching for config changes
- Hot-reload of settings without restart
- Change callbacks for dependent components
- Validation before applying changes
"""
⋮----
logger = logging.getLogger("nexus.config_watcher")
⋮----
@dataclass
class ConfigChange
⋮----
"""Represents a configuration change."""
key: str
old_value: Any
new_value: Any
timestamp: float = field(default_factory=time.time)
source: str = "file_watcher"
⋮----
class ConfigWatcher
⋮----
"""
    Watches configuration files for changes and triggers hot-reload.
    
    Supports:
    - .env file watching
    - JSON/YAML config file watching
    - Validation before applying
    - Change callbacks for dependent components
    """
⋮----
def __init__(self, config_dir: Optional[Path] = None, interval: float = 2.0)
⋮----
# Default watched files
⋮----
def watch_file(self, filename: str) -> None
⋮----
"""Add a file to watch list."""
⋮----
filepath = self._config_dir / filename
⋮----
def unwatch_file(self, filename: str) -> None
⋮----
"""Remove a file from watch list."""
⋮----
filepath = str(self._config_dir / filename)
⋮----
def register_callback(self, callback: Callable[[ConfigChange], None]) -> None
⋮----
"""Register a callback for config changes."""
⋮----
def unregister_callback(self, callback: Callable[[ConfigChange], None]) -> None
⋮----
"""Unregister a callback."""
⋮----
def start(self) -> None
⋮----
"""Start watching for config changes."""
⋮----
def stop(self) -> None
⋮----
"""Stop watching."""
⋮----
def _watch_loop(self) -> None
⋮----
"""Background loop checking for file changes."""
⋮----
def _check_files(self) -> None
⋮----
"""Check watched files for modifications."""
⋮----
filepath = Path(filepath_str)
⋮----
# File was deleted
⋮----
mtime = filepath.stat().st_mtime
old_mtime = self._file_mtimes.get(filepath_str)
⋮----
# New file
⋮----
# File modified
⋮----
def _notify_change(self, filename: str, old_mtime: Optional[float], new_mtime: Optional[float]) -> None
⋮----
"""Notify callbacks of config change."""
⋮----
# Reload settings to get new values
⋮----
change = ConfigChange(
⋮----
async def reload_settings(self) -> Settings
⋮----
"""Force reload of settings."""
⋮----
# Clear the cached settings
⋮----
class HotReloadableService
⋮----
"""
    Base class for services that support hot-reload of configuration.
    
    Subclasses should implement _on_config_change to handle config updates.
    """
⋮----
def __init__(self, config_watcher: ConfigWatcher)
⋮----
def _on_config_change_wrapper(self, change: ConfigChange) -> None
⋮----
"""Wrapper that catches errors in config change handlers."""
⋮----
def _on_config_change(self, change: ConfigChange) -> None
⋮----
"""Override this method to handle config changes."""
⋮----
def cleanup(self) -> None
⋮----
"""Clean up callbacks."""
⋮----
# Global config watcher
_config_watcher: Optional[ConfigWatcher] = None
⋮----
def get_config_watcher() -> ConfigWatcher
⋮----
"""Get the global config watcher."""
⋮----
_config_watcher = ConfigWatcher()
⋮----
@asynccontextmanager
async def config_watcher_lifespan() -> AsyncGenerator[ConfigWatcher, None]
⋮----
"""Context manager for config watcher lifecycle."""
watcher = get_config_watcher()
⋮----
def register_config_callback(callback: Callable[[ConfigChange], None]) -> None
⋮----
def unregister_config_callback(callback: Callable[[ConfigChange], None]) -> None
⋮----
"""Unregister a config change callback."""
````

## File: nexus_brain/focus_guard.py
````python
"""
NEXUS AI v4.0 — Focus Guard & Proctored Exam Detector
Merged from potlakai/nus-companion (reflex/focus-guard.js & win/examguard.js).

Features:
- Natural-language distraction blocker: 'keep me off Reels for 20 minutes',
  'block TikTok until I close Word', 'ok let me back'.
- Only inspects real browser processes whose title names a guarded feed.
- Prevents tools/reflexes from opening guarded sites while active (refuse_url).
- Detects LockDown Browser proctored exams (check_exam_lockdown).
"""
⋮----
DEFAULT_FEEDS = ["Instagram", "Reels", "TikTok", "Shorts"]
DEFAULT_MINUTES = 20
MAX_MINUTES = 480
BACK_WINDOW_SECONDS = 10 * 60
⋮----
BROWSER_PROCESS_RE = re.compile(
EXAM_PROCESS_RE = re.compile(r"^lockdownbrowser(?:oem)?\.exe$", re.I)
⋮----
_FEED_SPECS = [
⋮----
_FEED_URLS = {
⋮----
_NUM_WORDS = {
⋮----
_STOP_RE = re.compile(r"\b(?:stop|turn off|disable|end|cancel)\s+(?:the\s+)?(?:focus\s*guard|guard|blocking)\b", re.I)
_BACK_RE = re.compile(r"\b(?:ok\s+|okay\s+|please\s+)?let me back(?:\s+(?:on|in))?\b", re.I)
_DUR_RE = re.compile(r"(?:for\s+)?(?:the\s+next\s+)?(\d+(?:\.\d+)?|half(?:\s+an)?|[a-z-]+)\s*(minutes?|mins?|m|hours?|hrs?|h)\b", re.I)
_UNTIL_RE = re.compile(r"\b(?:until|till)\s+(?:i\s+(?:close|quit|finish|am done with)\s+)?([a-z0-9][a-z0-9\s+.-]{1,30}?)(?:\s+is\s+closed)?$", re.I)
⋮----
def is_browser_process(process_name: str) -> bool
⋮----
def match_feed(title: str, feeds: Optional[List[str]] = None) -> Optional[str]
⋮----
t = title or ""
⋮----
active = feeds or DEFAULT_FEEDS
⋮----
spec = next((s for s in _FEED_SPECS if f.lower() in [x.lower() for x in s["feeds"]]), None)
⋮----
def should_close_window(title: str, process_name: str, feeds: Optional[List[str]] = None) -> bool
⋮----
def parse_duration_minutes(text: str) -> Optional[int]
⋮----
m = _DUR_RE.search(text or "")
⋮----
val = float(raw_num)
⋮----
val = _NUM_WORDS.get(raw_num)
⋮----
mins = val * 60 if unit.startswith("h") else val
⋮----
def check_exam_lockdown(tasklist_csv: Optional[str] = None) -> Optional[str]
⋮----
"""Return LockDown Browser process name if active, else None."""
⋮----
creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
res = subprocess.run(
tasklist_csv = res.stdout or ""
⋮----
m = re.match(r'^"([^"]+)"', line.strip())
⋮----
@dataclass
class FocusGuard
⋮----
now_fn: Callable[[], float] = time.time
active: bool = False
feeds: List[str] = field(default_factory=lambda: list(DEFAULT_FEEDS))
expires_at: float = 0.0
until_app: str = ""
last_closed_feed: str = ""
last_closed_at: float = 0.0
⋮----
def handle_command(self, command: str) -> Dict[str, str]
⋮----
cmd = (command or "").strip()
now = self.now_fn()
⋮----
url = _FEED_URLS.get(self.last_closed_feed.lower(), "")
⋮----
# Extract specific feeds requested, or all default feeds
chosen: List[str] = []
low = cmd.lower()
⋮----
mins = parse_duration_minutes(cmd)
until_m = _UNTIL_RE.search(cmd) if mins is None else None
⋮----
dur = mins or DEFAULT_MINUTES
⋮----
def check_window(self, title: str, process_name: str, open_processes: Optional[List[str]] = None) -> Dict[str, str]
⋮----
matched = match_feed(title, self.feeds) if is_browser_process(process_name) else None
⋮----
def refuse_url(self, url: str) -> Optional[str]
⋮----
"""If active and URL belongs to a guarded feed, return refusal reason; else None."""
⋮----
parsed = urlparse((url or "").lower())
host = parsed.netloc.removeprefix("www.")
path = parsed.path or "/"
⋮----
_guard: Optional[FocusGuard] = None
⋮----
def get_focus_guard() -> FocusGuard
⋮----
_guard = FocusGuard()
````

## File: nexus_brain/middleware.py
````python
"""
NEXUS AI v4.0 — Middleware pipeline for request/response processing.
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Provides:
- Async middleware chain for request processing
- Built-in middleware for logging, auth, rate limiting, retries
- Extensible middleware interface
- Context propagation through middleware
"""
⋮----
logger = logging.getLogger("nexus.middleware")
⋮----
# Type definitions
MiddlewareFunc = Callable[[Any, "MiddlewareContext"], Any]
T = TypeVar('T')
⋮----
@dataclass
class MiddlewareContext
⋮----
"""
    Context passed through the middleware chain.
    
    Contains request data, response data, and shared state.
    """
request: Any = None
response: Any = None
metadata: Dict[str, Any] = field(default_factory=dict)
start_time: float = field(default_factory=time.time)
⋮----
# Control flags
should_continue: bool = True
skip_remaining: bool = False
⋮----
def get(self, key: str, default: Any = None) -> Any
⋮----
"""Get metadata value."""
⋮----
def set(self, key: str, value: Any) -> None
⋮----
"""Set metadata value."""
⋮----
class Middleware(ABC)
⋮----
"""
    Abstract base class for middleware.
    
    Middleware can process requests before they reach the handler
    and responses before they are returned.
    """
⋮----
@abstractmethod
    async def process_request(self, context: MiddlewareContext) -> None
⋮----
"""
        Process the request before it reaches the handler.
        
        Modify context.request or set context.should_continue = False
        to short-circuit the chain.
        """
⋮----
@abstractmethod
    async def process_response(self, context: MiddlewareContext) -> None
⋮----
"""
        Process the response after the handler completes.
        
        Modify context.response or context.metadata.
        """
⋮----
class MiddlewarePipeline
⋮----
"""
    Async middleware pipeline for request/response processing.
    
    Usage:
        pipeline = MiddlewarePipeline()
        pipeline.add_middleware(LoggingMiddleware())
        pipeline.add_middleware(RateLimitMiddleware())
        
        response = await pipeline.execute(request, handler)
    """
⋮----
def __init__(self)
⋮----
def add_middleware(self, middleware: Middleware) -> "MiddlewarePipeline"
⋮----
"""Add middleware to the pipeline."""
⋮----
def remove_middleware(self, middleware_class: type) -> bool
⋮----
"""Remove middleware by class."""
⋮----
"""
        Execute the middleware pipeline, including RetryMiddleware re-execution.

        Args:
            request: The request object.
            handler: The final handler function (async).
            metadata: Optional initial metadata.

        Returns:
            The response from the handler (after response middleware).
        """
context = MiddlewareContext(
⋮----
# Copy global metadata
⋮----
# Phase 1: Request middleware (in order)
⋮----
# Phase 2 & 3: Execute handler + response middleware (repeat if RetryMiddleware requests retry)
⋮----
@asynccontextmanager
    async def lifespan(self)
⋮----
"""Context manager for pipeline lifecycle."""
# Initialize middleware
⋮----
# Shutdown middleware
⋮----
# ── Built-in Middleware ──────────────────────────────────────────────────────
⋮----
class LoggingMiddleware(Middleware)
⋮----
"""Middleware for request/response logging."""
⋮----
def __init__(self, log_requests: bool = True, log_responses: bool = True)
⋮----
async def process_request(self, context: MiddlewareContext) -> None
⋮----
async def process_response(self, context: MiddlewareContext) -> None
⋮----
duration = time.time() - context.start_time
⋮----
def _format_request(self, request: Any) -> str
⋮----
def _format_response(self, response: Any) -> str
⋮----
class RateLimitMiddleware(Middleware)
⋮----
"""Middleware for rate limiting requests."""
⋮----
key = self._key_func(context.request)
now = time.time()
⋮----
# Clean old entries
⋮----
class RetryMiddleware(Middleware)
⋮----
"""Middleware for automatic retry with exponential backoff."""
⋮----
last_exc = context.get("_last_exception")
is_error_dict = isinstance(context.response, dict) and bool(context.response.get("error"))
⋮----
retry_count = int(context.get("retry_count", 0))
⋮----
retryable = isinstance(last_exc, self._retry_exceptions)
⋮----
err = context.response.get("error")
retryable = isinstance(err, self._retry_exceptions) or (
⋮----
delay = min(
⋮----
class AuthMiddleware(Middleware)
⋮----
"""Middleware for authentication/authorization."""
⋮----
# Extract token from request
token = self._extract_token(context.request)
⋮----
# Store auth info in context
⋮----
def _extract_token(self, request: Any) -> Optional[str]
⋮----
# Try common locations
⋮----
auth = request.headers.get('Authorization', '')
⋮----
class TimingMiddleware(Middleware)
⋮----
"""Middleware for detailed timing metrics."""
⋮----
total_time = time.perf_counter() - context.get("_timing_start", 0)
⋮----
stages = context.get("_timing_stages", {})
⋮----
# ── Pipeline Decorator ──────────────────────────────────────────────────────
⋮----
def with_middleware(pipeline: MiddlewarePipeline)
⋮----
"""
    Decorator to wrap a handler with middleware pipeline.
    
    Usage:
        pipeline = MiddlewarePipeline()
        pipeline.add_middleware(LoggingMiddleware())
        
        @with_middleware(pipeline)
        async def my_handler(request):
            return {"result": "ok"}
    """
def decorator(func: Callable)
⋮----
@wraps(func)
        async def wrapper(request, *args, **kwargs)
⋮----
# ── Global Pipeline ──────────────────────────────────────────────────────────
⋮----
_default_pipeline: Optional[MiddlewarePipeline] = None
⋮----
def get_default_pipeline() -> MiddlewarePipeline
⋮----
"""Get the default middleware pipeline."""
⋮----
_default_pipeline = MiddlewarePipeline()
# Add default middleware
⋮----
"""Execute a handler with the middleware pipeline."""
p = pipeline or get_default_pipeline()
````

## File: nexus_brain/reflex_router.py
````python
"""
NEXUS AI v4.0 — Zero-LLM Reflex Router, Phonetic Matcher & 'Did You Mean?'
Merged from potlakai/nus-companion (reflex/router.js, reflex/soundslike.js, did-you-mean.js).

Handles instant deterministic voice/text commands without waiting for an LLM,
recovers from Whisper STT mishearings ('NordPad' -> Notepad, 'oogle crome' -> Google Chrome),
and splits multi-action utterances safely ('open Notepad and snap left').
"""
⋮----
_VERB_PREFIX_RE = re.compile(
_TAIL_NOISE_RE = re.compile(
⋮----
_VERBS_CLAUSE = (
_CLAUSE_SPLIT_RE = re.compile(
⋮----
_COURTESY_PREFIX_RE = re.compile(
_COURTESY_SUFFIX_RE = re.compile(r"[\s,!?.]+(?:please|now|right now|for me)[\s,!?.]*$", re.I)
⋮----
QUICK_COMMANDS: Tuple[str, ...] = (
⋮----
COMMON_SITES: Dict[str, str] = {
⋮----
DEFAULT_APPS: List[Dict[str, str]] = [
⋮----
def _squash(s: str) -> str
⋮----
def levenshtein(a: str, b: str) -> int
⋮----
prev = list(range(n + 1))
⋮----
cur = [i]
⋮----
cost = 0 if a[i - 1] == b[j - 1] else 1
⋮----
prev = cur
⋮----
def similarity(a: str, b: str) -> float
⋮----
def _app_spoken_names(app: Dict[str, str]) -> List[str]
⋮----
names = [app.get("name", "")]
aliases = app.get("aliases", "")
⋮----
"""
    Match a spoken 'open <garbled>' clause against known apps using edit distance.
    Returns {'app': app_dict, 'score': float, 'heard': str} or None.
    """
text = (clause or "").strip()
m = _VERB_PREFIX_RE.match(text)
⋮----
heard = _TAIL_NOISE_RE.sub("", text[m.end():]).strip(".,!? ")
⋮----
catalog = list(apps) if apps is not None else DEFAULT_APPS
heard_sq = _squash(heard)
scored: List[Dict[str, Any]] = []
⋮----
top = 0.0
⋮----
top = max(top, similarity(heard, name))
first = _squash(name.split()[0])
⋮----
top = max(top, 0.92)
⋮----
best = scored[0]
best_sq = _squash(best["app"].get("name", ""))
⋮----
rival_sq = _squash(rival["app"].get("name", ""))
⋮----
"""Offer up to 3 'Did you mean ...?' recovery choices on noisy STT input."""
cleaned = re.sub(r"\s+", " ", re.sub(r"[^a-z0-9\s'.]", " ", (heard or "").lower())).strip()
⋮----
m = _VERB_PREFIX_RE.match(cleaned)
target = _TAIL_NOISE_RE.sub("", cleaned[m.end():] if m else cleaned).strip()
⋮----
candidates: List[Tuple[float, str, str]] = []
seen = set()
⋮----
def _add(score: float, label: str, command: str) -> None
⋮----
key = command.lower()
⋮----
best = max((similarity(target, n) for n in _app_spoken_names(app)), default=0.0)
⋮----
score = similarity(target, site_key)
⋮----
score = similarity(cleaned, qc)
⋮----
score = similarity(cleaned, prev)
⋮----
def split_clauses(text: str) -> List[str]
⋮----
"""Split compound utterances ('open Chrome and snap left') without breaking phrases."""
raw = (text or "").strip()
⋮----
@dataclass
class ReflexDecision
⋮----
intent: str
tool_name: str
tool_args: Dict[str, Any]
confidence: float
clause: str
⋮----
class ReflexRouter
⋮----
"""Zero-LLM instant router for local reversible desktop actions."""
⋮----
c = (clause or "").strip()
low = c.lower()
⋮----
# Normalize polite filler for clean single-intent commands (without stripping meaningful nouns)
stripped = _COURTESY_SUFFIX_RE.sub("", _COURTESY_PREFIX_RE.sub("", low)).strip(" ?!.,")
⋮----
# 0. Local time / date (0.1ms instant desktop clock; avoid timezones/scheduled events)
⋮----
# 1. Media & Volume (single-intent only; never hijack "play <specific song>" or "mute after ...")
m_vol = re.fullmatch(
⋮----
lvl = max(0, min(int(m_vol.group(1)), 100))
⋮----
# 2. Screen Brightness
m_bright = re.fullmatch(
⋮----
lvl = max(0, min(int(m_bright.group(1)), 100))
⋮----
# 3. Lock PC
⋮----
# 4. Quick system check (battery, CPU)
⋮----
# Focus guard shortcuts
⋮----
# Window management / quick desktop hotkeys
⋮----
# Chief of staff shortcuts
⋮----
# Quick note/document creation (single-intent)
⋮----
# Quick typing clause (single-intent) - preserves casing/punctuation from original clause
m_type = re.match(r"^(?:please\s+)?(?:type|write)\s+(?:this\s+|the\s+following\s+)?(?P<txt>.+)$", c.strip(), re.I)
⋮----
txt = m_type.group("txt").strip()
# avoid hijacking complex instructions like "write a python script ..." (heuristic: long or has 'that/which/about')
⋮----
# Direct real-browser search reflexes (zero-LLM, opens in user's default browser)
m_yt = re.search(r"\b(?:search\s+(?:in|on)\s+youtube(?:\s+for)?|youtube\s+search(?:\s+for)?|search\s+youtube(?:\s+for)?)\s+(?P<q>.+)$", c, re.I)
⋮----
q = m_yt.group("q").strip().strip('"\'')
⋮----
m_github = re.search(r"\bsearch\s+(?:in|on)\s+github(?:\s+for)?\s+(?P<q>.+)$", c, re.I)
⋮----
q = m_github.group("q").strip().strip('"\'')
⋮----
m_spotify = re.search(r"\bsearch\s+(?:in|on)\s+spotify(?:\s+for)?\s+(?P<q>.+)$", c, re.I)
⋮----
q = m_spotify.group("q").strip().strip('"\'')
⋮----
m_amazon = re.search(r"\bsearch\s+(?:in|on)\s+amazon(?:\s+for)?\s+(?P<q>.+)$", c, re.I)
⋮----
q = m_amazon.group("q").strip().strip('"\'')
⋮----
m_google = re.search(r"\b(?:google|search\s+(?:for|on\s+google|google\s+for)?|look\s+up)\s+(?P<q>.+)$", c, re.I)
⋮----
q = m_google.group("q").strip().strip('"\'')
# don't hijack "search in youtube/github/spotify/amazon ..." (already handled) or very generic desktop commands
⋮----
# Sites (open directly in user's real default browser)
m_site = _VERB_PREFIX_RE.match(low)
⋮----
target = _TAIL_NOISE_RE.sub("", low[m_site.end():]).strip(".,!? ")
⋮----
# Phonetic app recovery ('NordPad' -> Notepad)
hit = sounds_like_app(c, apps=apps)
⋮----
def route(self, utterance: str, apps: Optional[Sequence[Dict[str, str]]] = None) -> List[ReflexDecision]
⋮----
clauses = split_clauses(utterance)
⋮----
decisions: List[ReflexDecision] = []
⋮----
dec = self.match_clause(clause, apps=apps)
⋮----
# Partial match in a multi-clause command is unsafe to execute as a chain.
# Return empty so the orchestrator falls back to the planner.
````

## File: nexus_brain/service_lifecycle.py
````python
"""
NEXUS AI v4.0 — Service lifecycle management with async context managers.
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Provides base classes and utilities for managing service lifecycles:
- Async context managers for proper resource cleanup
- Startup/shutdown hooks
- Health checks
- Graceful degradation
"""
⋮----
logger = logging.getLogger("nexus.lifecycle")
⋮----
class ServiceState(Enum)
⋮----
"""Service lifecycle states."""
STOPPED = "stopped"
STARTING = "starting"
RUNNING = "running"
STOPPING = "stopping"
DEGRADED = "degraded"
ERROR = "error"
⋮----
@dataclass
class ServiceHealth
⋮----
"""Health status of a service."""
name: str
state: ServiceState = ServiceState.STOPPED
healthy: bool = False
message: str = ""
details: Dict[str, Any] = field(default_factory=dict)
last_check: float = 0.0
⋮----
class ServiceBase(ABC)
⋮----
"""
    Base class for all NEXUS services with lifecycle management.
    
    Provides:
    - Async start/stop with proper error handling
    - Health checking
    - Dependency management
    - Context manager support
    """
⋮----
def __init__(self, name: str)
⋮----
@property
    def state(self) -> ServiceState
⋮----
@property
    def is_running(self) -> bool
⋮----
@property
    def health(self) -> ServiceHealth
⋮----
def add_dependency(self, service: "ServiceBase") -> None
⋮----
"""Add a service dependency (will be started before this service)."""
⋮----
async def start(self) -> bool
⋮----
"""
        Start the service and all its dependencies.
        
        Returns:
            True if started successfully, False otherwise.
        """
⋮----
# Start dependencies first
⋮----
# Start this service
⋮----
async def stop(self) -> None
⋮----
"""Stop the service and all its dependents."""
⋮----
# Stop dependents first (reverse order)
⋮----
# Stop this service
⋮----
@abstractmethod
    async def _start(self) -> None
⋮----
"""Service-specific startup logic."""
⋮----
@abstractmethod
    async def _stop(self) -> None
⋮----
"""Service-specific shutdown logic."""
⋮----
async def health_check(self) -> ServiceHealth
⋮----
"""Perform health check and update status."""
⋮----
@abstractmethod
    async def _health_check(self) -> tuple[bool, str, Dict[str, Any]]
⋮----
"""
        Service-specific health check.
        
        Returns:
            Tuple of (healthy: bool, message: str, details: dict)
        """
⋮----
@asynccontextmanager
    async def lifespan(self) -> AsyncGenerator["ServiceBase", None]
⋮----
"""
        Async context manager for service lifecycle.
        
        Usage:
            async with service.lifespan():
                # service is running
                ...
            # service is stopped
        """
⋮----
async def __aenter__(self) -> "ServiceBase"
⋮----
async def __aexit__(self, exc_type, exc_val, exc_tb) -> None
⋮----
class ServiceManager
⋮----
"""
    Manages a collection of services with proper startup/shutdown ordering.
    
    Handles:
    - Dependency resolution
    - Parallel startup where possible
    - Graceful shutdown
    - Health monitoring
    """
⋮----
def __init__(self)
⋮----
def register(self, service: ServiceBase) -> None
⋮----
"""Register a service with the manager."""
⋮----
def _recalculate_order(self) -> None
⋮----
"""Calculate topological startup order based on dependencies."""
# Kahn's algorithm for topological sort
in_degree = {name: 0 for name in self._services}
adj = {name: [] for name in self._services}
⋮----
queue = [name for name, deg in in_degree.items() if deg == 0]
order = []
⋮----
name = queue.pop(0)
⋮----
# Cycle detected, fall back to registration order
⋮----
order = list(self._services.keys())
⋮----
async def start_all(self) -> bool
⋮----
"""Start all services in dependency order."""
⋮----
service = self._services[name]
⋮----
async def stop_all(self) -> None
⋮----
"""Stop all services in reverse order."""
⋮----
async def health_check_all(self) -> Dict[str, ServiceHealth]
⋮----
"""Check health of all services."""
results = {}
⋮----
def get_service(self, name: str) -> Optional[ServiceBase]
⋮----
"""Get a service by name."""
⋮----
@asynccontextmanager
    async def lifespan(self) -> AsyncGenerator["ServiceManager", None]
⋮----
"""Context manager for all services."""
⋮----
# Global service manager
_service_manager: Optional[ServiceManager] = None
⋮----
def get_service_manager() -> ServiceManager
⋮----
"""Get the global service manager."""
⋮----
_service_manager = ServiceManager()
⋮----
@asynccontextmanager
async def managed_services(*services: ServiceBase) -> AsyncGenerator[None, None]
⋮----
"""
    Context manager for ad-hoc service management.
    
    Usage:
        async with managed_services(service1, service2):
            # services running
            ...
    """
manager = get_service_manager()
````

## File: nexus_brain/telemetry.py
````python
"""
NEXUS AI v4.0 — Telemetry and metrics collection for observability.
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Provides:
- Request/response metrics
- LLM call tracking
- Tool execution metrics
- System resource monitoring
- Performance histograms
"""
⋮----
logger = logging.getLogger("nexus.telemetry")
⋮----
@dataclass
class MetricPoint
⋮----
"""A single metric data point."""
name: str
value: float
timestamp: float = field(default_factory=time.time)
tags: Dict[str, str] = field(default_factory=dict)
unit: str = ""
⋮----
@dataclass
class Histogram
⋮----
"""Histogram for latency/duration tracking."""
⋮----
buckets: List[float] = field(default_factory=lambda: [0.01, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0, 30.0, 60.0])
counts: List[int] = field(default_factory=list)
total_count: int = 0
total_sum: float = 0.0
min_val: float = float('inf')
max_val: float = float('-inf')
⋮----
def __post_init__(self)
⋮----
def observe(self, value: float) -> None
⋮----
"""Record a value."""
⋮----
# Value exceeds all buckets
⋮----
def percentiles(self) -> Dict[str, float]
⋮----
"""Calculate percentile values."""
⋮----
result = {}
cumulative = 0
⋮----
pct = cumulative / self.total_count
⋮----
class MetricsCollector
⋮----
"""
    Central metrics collector for NEXUS AI.
    
    Collects:
    - Counter metrics (requests, errors, etc.)
    - Gauge metrics (current state values)
    - Histogram metrics (latencies, durations)
    """
⋮----
def __init__(self, max_history: int = 10000)
⋮----
self._collection_interval = 60.0  # seconds
⋮----
# ── Counters ──────────────────────────────────────────────────────────────
⋮----
def increment(self, name: str, value: float = 1.0, tags: Optional[Dict[str, str]] = None) -> None
⋮----
"""Increment a counter."""
key = self._make_key(name, tags)
⋮----
def get_counter(self, name: str, tags: Optional[Dict[str, str]] = None) -> float
⋮----
"""Get counter value."""
⋮----
# ── Gauges ────────────────────────────────────────────────────────────────
⋮----
def set_gauge(self, name: str, value: float, tags: Optional[Dict[str, str]] = None) -> None
⋮----
"""Set a gauge value."""
⋮----
def get_gauge(self, name: str, tags: Optional[Dict[str, str]] = None) -> Optional[float]
⋮----
"""Get gauge value."""
⋮----
# ── Histograms ────────────────────────────────────────────────────────────
⋮----
"""Get or create a histogram."""
⋮----
def observe(self, name: str, value: float, tags: Optional[Dict[str, str]] = None) -> None
⋮----
"""Record a value in a histogram."""
hist = self.get_histogram(name, tags)
⋮----
def time_operation(self, name: str, tags: Optional[Dict[str, str]] = None)
⋮----
"""Context manager for timing an operation."""
⋮----
# ── System Metrics ────────────────────────────────────────────────────────
⋮----
async def collect_system_metrics(self) -> Dict[str, Any]
⋮----
"""Collect system resource metrics."""
⋮----
cpu_percent = psutil.cpu_percent(interval=0.1)
memory = psutil.virtual_memory()
disk = psutil.disk_usage('/')
⋮----
# ── Export ────────────────────────────────────────────────────────────────
⋮----
def get_all_metrics(self) -> Dict[str, Any]
⋮----
"""Get all metrics as a dictionary."""
⋮----
def get_prometheus_format(self) -> str
⋮----
"""Export metrics in Prometheus text format."""
lines = []
⋮----
# Counters
⋮----
tag_str = self._format_tags(tags)
⋮----
# Gauges
⋮----
# Histograms
⋮----
bucket_tags = {**tags, "le": str(bucket)}
bucket_str = self._format_tags(bucket_tags)
⋮----
# ── Internal ──────────────────────────────────────────────────────────────
⋮----
def _make_key(self, name: str, tags: Optional[Dict[str, str]]) -> str
⋮----
"""Create a unique key from name and tags."""
⋮----
tag_str = ",".join(f"{k}={v}" for k, v in sorted(tags.items()))
⋮----
def _parse_key(self, key: str) -> tuple[str, Dict[str, str]]
⋮----
"""Parse a key back into name and tags."""
⋮----
tag_part = tag_part.rstrip("}")
tags = {}
⋮----
def _format_tags(self, tags: Dict[str, str]) -> str
⋮----
"""Format tags for Prometheus."""
⋮----
def _record_history(self, name: str, value: float, tags: Optional[Dict[str, str]], metric_type: str) -> None
⋮----
"""Record metric point in history."""
⋮----
# ── Lifecycle ─────────────────────────────────────────────────────────────
⋮----
async def start_collection(self, interval: float = 60.0) -> None
⋮----
"""Start periodic metric collection."""
⋮----
async def stop_collection(self) -> None
⋮----
"""Stop periodic metric collection."""
⋮----
async def _collection_loop(self) -> None
⋮----
"""Background metric collection loop."""
⋮----
# ── Context Manager ───────────────────────────────────────────────────────
⋮----
@asynccontextmanager
    async def lifespan(self) -> AsyncGenerator["MetricsCollector", None]
⋮----
"""Context manager for metrics collection."""
⋮----
class _TimerContext
⋮----
"""Context manager for timing operations."""
⋮----
def __init__(self, collector: MetricsCollector, name: str, tags: Optional[Dict[str, str]])
⋮----
def __enter__(self)
⋮----
def __exit__(self, exc_type, exc_val, exc_tb)
⋮----
duration = time.perf_counter() - self._start
⋮----
# Global metrics collector
_metrics_collector: Optional[MetricsCollector] = None
⋮----
def get_metrics_collector() -> MetricsCollector
⋮----
"""Get the global metrics collector."""
⋮----
_metrics_collector = MetricsCollector()
⋮----
# Convenience functions
def increment_counter(name: str, value: float = 1.0, tags: Optional[Dict[str, str]] = None) -> None
⋮----
def set_gauge(name: str, value: float, tags: Optional[Dict[str, str]] = None) -> None
⋮----
"""Set a gauge."""
⋮----
def observe_histogram(name: str, value: float, tags: Optional[Dict[str, str]] = None) -> None
⋮----
"""Observe a histogram value."""
⋮----
def time_operation(name: str, tags: Optional[Dict[str, str]] = None)
⋮----
"""Time an operation."""
⋮----
@asynccontextmanager
async def track_request(operation: str, tags: Optional[Dict[str, str]] = None)
⋮----
"""Track a request with timing and error counting."""
collector = get_metrics_collector()
start = time.perf_counter()
request_tags = {**(tags or {}), "operation": operation}
⋮----
duration = time.perf_counter() - start
````

## File: nexus_brain/testable_singleton.py
````python
"""
NEXUS AI v4.0 — Testable singleton pattern with reset capability.
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Provides a singleton pattern that can be reset for testing purposes,
unlike @lru_cache which is difficult to clear.
"""
⋮----
T = TypeVar('T')
⋮----
class SingletonMeta(type)
⋮----
"""
    Metaclass for creating testable singletons.
    
    Features:
    - Thread-safe instantiation
    - Reset capability for testing
    - Explicit instance management
    - Supports multiple inheritance
    """
⋮----
_instances: dict[type, Any] = {}
_lock: threading.Lock = threading.Lock()
_init_args: dict[type, tuple] = {}
_init_kwargs: dict[type, dict] = {}
⋮----
def __call__(cls, *args, **kwargs)
⋮----
# Store init args for potential reset with same args
⋮----
@classmethod
    def get_instance(cls, singleton_class: Type[T]) -> Optional[T]
⋮----
"""Get the singleton instance without creating it."""
⋮----
@classmethod
    def set_instance(cls, singleton_class: Type[T], instance: T) -> None
⋮----
"""Set a specific instance (useful for testing with mocks)."""
⋮----
@classmethod
    def reset(cls, singleton_class: Type[T]) -> None
⋮----
"""Reset the singleton instance (for testing)."""
⋮----
@classmethod
    def reset_all(cls) -> None
⋮----
"""Reset all singletons (for testing)."""
⋮----
@classmethod
    def recreate(cls, singleton_class: Type[T], *args, **kwargs) -> T
⋮----
"""Force recreation with new arguments."""
⋮----
class TestableSingletonMixin
⋮----
"""
    Mixin class for testable singletons.
    
    Usage:
        class MyService(TestableSingletonMixin, ServiceBase):
            def __init__(self):
                super().__init__("my_service")
        
        # Normal usage
        service = MyService()
        
        # Testing
        MyService.reset()
        mock = Mock()
        MyService.set_instance(MyService, mock)
    """
⋮----
# For backward compatibility
TestableSingleton = TestableSingletonMixin
⋮----
def singleton(cls: Type[T]) -> Type[T]
⋮----
"""
    Decorator to make a class a testable singleton.

    Usage:
        @singleton
        class MyService:
            def __init__(self):
                pass

        service = MyService()
        MyService.reset()
    """
orig_new = cls.__new__
orig_init = cls.__init__
⋮----
def _singleton_new(klass, *args, **kwargs)
⋮----
inst = SingletonMeta._instances.get(klass)
⋮----
inst = object.__new__(klass) if orig_new is object.__new__ else orig_new(klass, *args, **kwargs)
⋮----
@wraps(orig_init)
    def _singleton_init(self, *args, **kwargs)
⋮----
def get_singleton(cls: Type[T]) -> T
⋮----
"""
    Get singleton instance, creating if necessary.
    
    Equivalent to cls() but more explicit.
    """
⋮----
def reset_singleton(cls: Type[T]) -> None
⋮----
"""Reset a singleton for testing."""
⋮----
def set_singleton_instance(cls: Type[T], instance: T) -> None
⋮----
"""Set a specific instance (for testing with mocks)."""
⋮----
# Global registry for manual singleton management
class SingletonRegistry
⋮----
"""Registry for managing singletons manually."""
⋮----
def __init__(self)
⋮----
def register(self, name: str, instance: Any) -> None
⋮----
"""Register a singleton instance."""
⋮----
def get(self, name: str) -> Optional[Any]
⋮----
"""Get a singleton instance."""
⋮----
def unregister(self, name: str) -> bool
⋮----
"""Unregister a singleton."""
⋮----
def clear(self) -> None
⋮----
"""Clear all singletons."""
⋮----
def get_all(self) -> dict[str, Any]
⋮----
"""Get all registered singletons."""
⋮----
# Global singleton registry
_global_registry = SingletonRegistry()
⋮----
def register_singleton(name: str, instance: Any) -> None
⋮----
"""Register a singleton in the global registry."""
⋮----
def get_registered_singleton(name: str) -> Optional[Any]
⋮----
"""Get a singleton from the global registry by name."""
⋮----
def unregister_singleton(name: str) -> bool
⋮----
"""Unregister a singleton from the global registry."""
⋮----
def clear_singletons() -> None
⋮----
"""Clear all singletons in the global registry."""
⋮----
# Context manager for test isolation
class isolated_singletons
⋮----
"""
    Context manager for isolating singleton state during tests.
    
    Usage:
        with isolated_singletons():
            # Singletons are reset on entry
            service = MyService()
            # Test...
        # Singletons restored on exit
    """
⋮----
def __init__(self, *classes: Type)
⋮----
def __enter__(self)
⋮----
# Save current instances
⋮----
def __exit__(self, exc_type, exc_val, exc_tb)
⋮----
# Restore saved instances
````

## File: nexus_brain/token_counter.py
````python
"""
NEXUS AI v4.0 — Accurate token counting using tiktoken.
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Provides precise token counting for context budget management,
replacing rough word-count estimation.
"""
⋮----
logger = logging.getLogger("nexus.token_counter")
⋮----
class TokenCounter
⋮----
"""
    Accurate token counting using tiktoken.
    
    Supports multiple model encodings with fallback to cl100k_base.
    Caches encodings for performance.
    """
⋮----
# Model -> encoding mapping
MODEL_ENCODINGS = {
⋮----
"llama3": "cl100k_base",  # Approximation
⋮----
def __init__(self, default_model: str = "llama3.2")
⋮----
def _init_default_encoding(self) -> None
⋮----
"""Initialize the default encoding."""
⋮----
encoding_name = self.MODEL_ENCODINGS.get(self._default_model, "cl100k_base")
⋮----
def _get_encoding(self, model: str) -> Any
⋮----
"""Get or create encoding for a model."""
encoding_name = self.MODEL_ENCODINGS.get(model, "cl100k_base")
⋮----
# Fallback to cl100k_base
⋮----
encoding_name = "cl100k_base"
⋮----
def count_tokens(self, text: str, model: Optional[str] = None) -> int
⋮----
"""
        Count tokens in a text string.
        
        Args:
            text: The text to count tokens for.
            model: Optional model name for model-specific encoding.
        
        Returns:
            Number of tokens.
        """
⋮----
model = model or self._default_model
encoding = self._get_encoding(model)
⋮----
# Rough fallback: ~4 chars per token
⋮----
def count_message_tokens(self, messages: List[Dict[str, str]], model: Optional[str] = None) -> int
⋮----
"""
        Count tokens for a list of chat messages.
        
        Uses the same token counting logic as OpenAI's chat completion.
        
        Args:
            messages: List of message dicts with 'role' and 'content' keys.
            model: Optional model name.
        
        Returns:
            Total token count including message formatting overhead.
        """
⋮----
# Rough fallback
total_chars = sum(len(m.get("content", "")) for m in messages)
return total_chars // 4 + len(messages) * 4  # ~4 tokens per message overhead
⋮----
# OpenAI chat format: each message has role + content overhead
# Based on: https://github.com/openai/openai-cookbook/blob/main/examples/How_to_count_tokens_with_tiktoken.ipynb
tokens = 0
⋮----
tokens += 4  # message overhead (role, content structure)
content = message.get("content", "")
⋮----
role = message.get("role", "")
⋮----
tokens += 2  # assistant message prefix
⋮----
"""
        Truncate text to fit within token budget.
        
        Args:
            text: Text to truncate.
            max_tokens: Maximum token budget.
            model: Optional model name.
            suffix: Suffix to append when truncated.
        
        Returns:
            Truncated text.
        """
current_tokens = self.count_tokens(text, model)
⋮----
# Binary search for the right truncation point
encoding = self._get_encoding(model or self._default_model)
⋮----
ratio = max_tokens / current_tokens
char_limit = int(len(text) * ratio) - len(suffix)
⋮----
tokens = encoding.encode(text)
# Reserve tokens for suffix
suffix_tokens = len(encoding.encode(suffix))
available = max_tokens - suffix_tokens
⋮----
truncated_tokens = tokens[:available]
truncated = encoding.decode(truncated_tokens)
⋮----
"""
        Truncate message list to fit within token budget.
        
        Preserves system message and most recent messages.
        
        Args:
            messages: List of messages.
            max_tokens: Token budget.
            model: Optional model name.
            keep_system: Whether to always keep system message.
        
        Returns:
            Truncated message list.
        """
⋮----
current = self.count_message_tokens(messages, model)
⋮----
# Separate system message
system_msg = None
other_msgs = messages
⋮----
system_msg = messages[0]
other_msgs = messages[1:]
⋮----
# Binary approach: keep removing oldest non-system messages
⋮----
other_msgs = other_msgs[1:]  # Remove oldest
⋮----
result = []
⋮----
# Global instance
_default_counter: Optional[TokenCounter] = None
⋮----
def get_token_counter(model: str = "llama3.2") -> TokenCounter
⋮----
"""Get or create the global token counter instance."""
⋮----
_default_counter = TokenCounter(default_model=model)
⋮----
def count_tokens(text: str, model: Optional[str] = None) -> int
⋮----
"""Convenience function for token counting."""
⋮----
def count_message_tokens(messages: List[Dict[str, str]], model: Optional[str] = None) -> int
⋮----
"""Convenience function for message token counting."""
⋮----
def truncate_to_budget(text: str, max_tokens: int, model: Optional[str] = None) -> str
⋮----
"""Convenience function for truncation."""
⋮----
def truncate_messages(messages: List[Dict[str, str]], max_tokens: int, model: Optional[str] = None) -> List[Dict[str, str]]
⋮----
"""Convenience function for message truncation."""
````

## File: nexus_brain/walkthrough_store.py
````python
"""
NEXUS AI — Reusable App Walkthrough Store backed by unified SkillEngine (`SKILL.md`).
Maintains full backward compatibility with legacy `walkthroughs.json` files.
"""
⋮----
@dataclass
class Walkthrough
⋮----
id: str
app: str
goal: str
steps: List[str]
created_at: str = field(default_factory=lambda: datetime.now().isoformat())
⋮----
def to_dict(self) -> Dict
⋮----
@classmethod
    def from_dict(cls, d: Dict) -> "Walkthrough"
⋮----
@classmethod
    def from_spec(cls, spec: SkillSpec) -> "Walkthrough"
⋮----
wt_id = str(spec.metadata.get("walkthrough_id") or spec.name)
steps = list(spec.instruction_steps)
⋮----
cleaned = line.strip()
⋮----
class WalkthroughStore
⋮----
"""Adapter storing walkthroughs as `kind='walkthrough'` SKILL.md manifests."""
⋮----
def save(self, app: str, goal: str, steps: List[str]) -> Walkthrough
⋮----
wt_id = uuid.uuid4().hex[:8]
clean_app = app.strip().lower()
clean_goal = goal.strip()
clean_steps = [s.strip() for s in steps if s.strip()]
spec = SkillSpec(
⋮----
def find(self, app: str = "", query: str = "") -> List[Walkthrough]
⋮----
specs = self._engine.search(query=query, kind="walkthrough", app=app)
⋮----
def delete(self, walkthrough_id: str) -> bool
⋮----
target_id = (walkthrough_id or "").strip()
⋮----
ok = self._engine.unregister(spec.name, delete_disk=True)
⋮----
def _sync_legacy_json(self) -> None
⋮----
"""Keep legacy walkthroughs.json synchronized for older callers if parent writable."""
⋮----
items = [Walkthrough.from_spec(s).to_dict() for s in self._engine.list_skills(kind="walkthrough")]
⋮----
@lru_cache(maxsize=1)
def get_walkthrough_store() -> WalkthroughStore
````

## File: nexus_cli/__init__.py
````python
"""
NEXUS AI v4.0 — CLI Companion Package Init

CLI tools for running, managing, and configuring NEXUS AI.
"""
⋮----
__all__ = ["cli", "PluginInstaller"]
⋮----
def __getattr__(name: str) -> Any
````

## File: nexus_config/audit_logger.py
````python
"""NEXUS AI v4.0 — Enterprise Audit Logger (JSON-lines rotating log with @audited decorator)."""
⋮----
SENSITIVE_PATTERNS = frozenset([
MAX_LOG_STR = 200
⋮----
@dataclass
class AuditEntry
⋮----
timestamp: str
session_id: str
module: str
function_name: str
event_type: str
data: Dict[str, Any]
duration_ms: float
success: bool
error: Optional[str]
thread_id: int
process_id: int
⋮----
def auto_redact(data: Any, depth: int = 0) -> Any
⋮----
serialized = str(data)
⋮----
class NexusAuditLogger
⋮----
def __init__(self) -> None
⋮----
log_path = APP_ROOT / "logs" / "nexus_audit.jsonl"
fh = RotatingFileHandler(
⋮----
ch = logging.StreamHandler()
⋮----
@property
    def session_id(self) -> str
⋮----
entry = AuditEntry(
⋮----
msg = json.dumps(asdict(entry), ensure_ascii=False, default=str)
⋮----
def _flush_loop(self) -> None
⋮----
def get_recent_entries(self, n: int = 10) -> list
⋮----
lines = f.readlines()
entries = []
⋮----
stripped = line.strip()
⋮----
F = TypeVar("F", bound=Callable[..., Any])
⋮----
def audited(event_type: str, module: str = "")
⋮----
def deco(func)
⋮----
func_module = module or getattr(func, "__module__", "unknown")
func_name = func.__name__
⋮----
@wraps(func)
            async def async_wrapper(*args, **kwargs)
⋮----
audit_logger = get_audit_logger()
start = time.perf_counter()
err = None
⋮----
err = f"{type(ex).__name__}:{ex}"
⋮----
@wraps(func)
        def sync_wrapper(*args, **kwargs)
⋮----
@lru_cache(maxsize=1)
def get_audit_logger() -> NexusAuditLogger
````

## File: nexus_config/crash_reporter.py
````python
"""
NEXUS AI v4.0 — Crash report generation and optional anonymous submission.
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Generates comprehensive crash reports on unhandled exceptions including:
- Exception details and traceback
- Last N audit log entries
- Current system state snapshot
- System metrics at time of crash

Reports are saved to APP_ROOT/crash_reports/ for debugging.
"""
⋮----
logger = logging.getLogger("nexus.crash")
⋮----
"""
    Generate and save a crash report to disk.
    
    Captures:
    - Timestamp and exception details
    - Full traceback
    - Last N audit log entries for context
    - Last state snapshot from the agent
    - System metrics (RAM, CPU, Python version, platform)
    
    Args:
        exc_type: The exception type class.
        exc_value: The exception instance.
        exc_traceback: The traceback object (from sys.exc_info()).
        last_audit_entries: Recent audit log entries (optional).
        last_state: Last known agent state snapshot (optional).
    
    Returns:
        Path to the saved crash report file.
    """
timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
filepath = APP_ROOT / "crash_reports" / f"crash_{timestamp}.json"
⋮----
# Format traceback
tb_lines = traceback.format_exception(exc_type, exc_value, exc_traceback)
⋮----
# Get audit entries from logger if not provided
⋮----
last_audit_entries = get_audit_logger().get_recent_entries(10)
⋮----
last_audit_entries = []
⋮----
report: Dict[str, Any] = {
⋮----
# Try to enrich with psutil metrics
⋮----
process = psutil.Process()
````

## File: nexus_config/metrics.py
````python
"""
NEXUS AI v4.0 — Prometheus-compatible local metrics collector.
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Thread-safe metrics collection with counters, gauges, and histograms.
Metrics are periodically persisted to disk for observability.
"""
⋮----
logger = logging.getLogger("nexus.metrics")
⋮----
class NexusMetrics
⋮----
"""
    Thread-safe metrics collector for NEXUS AI.
    
    Supports:
    - Counters: cumulative counts (e.g., tool calls, errors)
    - Gauges: point-in-time values (e.g., RAM usage, active tools)
    - Histograms: value distributions with configurable buckets
    
    Metrics are written to APP_ROOT/metrics/nexus_metrics.json every 60 seconds.
    """
⋮----
def __init__(self)
⋮----
# Auto-save thread
⋮----
def counter(self, name: str, tags: Optional[Dict[str, str]] = None) -> int
⋮----
"""
        Increment a counter metric.
        
        Args:
            name: Metric name (e.g., "nexus_tool_calls_total").
            tags: Optional key-value tags for dimensional splitting.
        
        Returns:
            New counter value.
        """
key = self._make_key(name, tags)
⋮----
def gauge(self, name: str, value: float) -> None
⋮----
"""
        Set a gauge metric to a value.
        
        Args:
            name: Metric name (e.g., "nexus_system_ram_used_bytes").
            value: Current value of the gauge.
        """
⋮----
def histogram(self, name: str, value: float) -> None
⋮----
"""
        Record a value in a histogram.
        
        Histograms track distributions of values (e.g., tool durations).
        Buckets are computed at export time.
        
        Args:
            name: Metric name (e.g., "nexus_tool_duration_ms").
            value: The observed value to record.
        """
⋮----
# Keep only last 1000 values to bound memory
⋮----
def get_counters(self) -> Dict[str, int]
⋮----
"""Get snapshot of all counters."""
⋮----
def get_gauges(self) -> Dict[str, float]
⋮----
"""Get snapshot of all gauges."""
⋮----
def get_histograms(self) -> Dict[str, Dict[str, float]]
⋮----
"""
        Get snapshot of histogram percentiles.
        
        Returns:
            Dict mapping metric name to {p50, p90, p95, p99, count}.
        """
⋮----
result = {}
⋮----
sorted_vals = sorted(values)
⋮----
def get_all_metrics(self) -> Dict[str, Any]
⋮----
"""Get complete snapshot of all metrics."""
⋮----
def _make_key(self, name: str, tags: Optional[Dict[str, str]] = None) -> str
⋮----
"""Create dimensional key from name and tags."""
⋮----
tag_str = json.dumps(tags, sort_keys=True)
⋮----
def _save_loop(self) -> None
⋮----
"""Background thread: persist metrics to disk periodically."""
⋮----
data = {
⋮----
def shutdown(self) -> None
⋮----
"""Stop the save loop and flush metrics to disk."""
⋮----
data = self.get_all_metrics()
⋮----
@lru_cache(maxsize=1)
def get_metrics_collector() -> NexusMetrics
⋮----
"""
    Return the singleton NexusMetrics instance.
    
    Returns:
        NexusMetrics: The singleton metrics collector.
    """
````

## File: nexus_config/runtime_spec.py
````python
"""
NEXUS AI — Declarative Runtime Spec organized around OpenJarvis's 5 Primitives:
  1. Intelligence (routing policy, model lanes, fallback chain)
  2. Engine       (local inference backends & transport limits)
  3. Agents       (orchestration bounds, UI serialization, approvals)
  4. Tools & Memory (Top-K retrieval, hybrid memory, voice pipeline, HUD)
  5. Learning     (unified SKILL.md skill engine & eval-gated optimization)
plus explicit Privacy guardrails.
"""
⋮----
logger = logging.getLogger("nexus.runtime_spec")
⋮----
class IntelligenceSpec(BaseModel)
⋮----
"""Model lanes, routing policy, and failover chain."""
⋮----
model_config = ConfigDict(extra="forbid")
⋮----
routing_policy: Literal["auto", "local_only", "cloud_first", "balanced"] = "auto"
fast_model: str = Field("qwen3.5:2b", min_length=1)
deep_model: str = Field("qwen3.5:4b", min_length=1)
vision_model: str = Field("qwen2.5vl:3b", min_length=1)
intent_model: str = Field("tinyllama:1.1b-chat-v1-q4_K_M", min_length=1)
temperature: float = Field(0.1, ge=0.0, le=2.0)
max_tokens: int = Field(8192, ge=256, le=32768)
fallback_order: List[str] = Field(
⋮----
class EngineSpec(BaseModel)
⋮----
"""Local/remote inference engine transport configuration."""
⋮----
default: Literal["ollama", "llamacpp", "groq", "nvidia_nim", "openrouter"] = "ollama"
ollama_url: str = Field("http://localhost:11434", min_length=1)
llamacpp_url: str = Field("http://127.0.0.1:8080", min_length=1)
request_timeout_s: int = Field(120, ge=5, le=600)
max_concurrent_requests: int = Field(2, ge=1, le=16)
⋮----
class AgentsSpec(BaseModel)
⋮----
"""Orchestration bounds, serialization, and human-in-the-loop defaults."""
⋮----
default_agent: str = Field("orchestrator", min_length=1)
max_recursion_depth: int = Field(3, ge=1, le=10)
max_dag_nodes: int = Field(20, ge=1, le=100)
max_debug_retries: int = Field(3, ge=1, le=10)
ui_serialization_lock: bool = True
approval_mode: Literal["strict", "balanced", "auto"] = "balanced"
⋮----
class ToolsSpec(BaseModel)
⋮----
"""Tool registry retrieval and execution guardrails."""
⋮----
retrieval_top_k: int = Field(6, ge=1, le=40)
always_on_tools: List[str] = Field(
sandbox_enabled: bool = True
parallel_tool_workers: int = Field(3, ge=1, le=16)
⋮----
class MemorySpec(BaseModel)
⋮----
"""Vector + BM25 hybrid memory configuration."""
⋮----
vector_store: Literal["chromadb", "in_memory"] = "chromadb"
bm25_enabled: bool = True
hybrid_rrf_k: int = Field(60, ge=1, le=200)
injection_results: int = Field(5, ge=1, le=20)
max_tokens: int = Field(500, ge=100, le=2000)
working_memory_turns: int = Field(20, ge=5, le=100)
⋮----
class AudioSpec(BaseModel)
⋮----
"""Streaming STT/TTS voice pipeline configuration."""
⋮----
stt_backend: Literal["faster_whisper", "whisper_cpp", "groq", "disabled"] = "faster_whisper"
stt_model: str = Field("base.en", min_length=1)
tts_backend: Literal["edge_tts", "sapi5", "pyttsx3", "disabled"] = "edge_tts"
tts_voice: str = Field("NEXUS_PRIME", min_length=1)
tts_fallback: Literal["sapi5", "pyttsx3", "none"] = "sapi5"
barge_in_enabled: bool = True
wake_word_enabled: bool = True
keyless_wake_word_enabled: bool = False
wake_words: List[str] = Field(default_factory=lambda: ["nexus", "jarvis"])
hold_to_talk_enabled: bool = True
hold_to_talk_hotkey: str = Field("right_alt", min_length=1)
⋮----
class UISpec(BaseModel)
⋮----
"""Desktop HUD, overlay bridge, and local OpenAI endpoint settings."""
⋮----
mode: Literal["web", "hud", "headless"] = "web"
theme: Literal["jarvis", "jarvis_classic", "jarvis_prime", "midnight_blue", "void_black"] = "jarvis"
ws_host: str = Field("127.0.0.1", min_length=1)
ws_port: int = Field(8765, ge=1024, le=65535)
stealth_mode: bool = False
serve_host: str = Field("127.0.0.1", min_length=1)
serve_port: int = Field(8787, ge=1024, le=65535)
⋮----
class ToolsAndMemorySpec(BaseModel)
⋮----
"""Fourth primitive: tools, hybrid memory, voice pipeline, and UI surface."""
⋮----
tools: ToolsSpec = Field(default_factory=ToolsSpec)
memory: MemorySpec = Field(default_factory=MemorySpec)
audio: AudioSpec = Field(default_factory=AudioSpec)
ui: UISpec = Field(default_factory=UISpec)
⋮----
class LearningSpec(BaseModel)
⋮----
"""Fifth primitive: unified SKILL.md skill engine & eval-gated learning."""
⋮----
skills_dir: str = Field("~/.nexus_ai/skills", min_length=1)
skill_discovery_enabled: bool = True
adaptive_playbook_enabled: bool = True
eval_gated_promotion: bool = True
min_trace_frequency: int = Field(3, ge=1, le=50)
⋮----
class PersonaSpec(BaseModel)
⋮----
"""Living spoken persona configuration."""
⋮----
name: str = Field("NEXUS", min_length=1)
style: str = Field("witty_warm", min_length=1)
humor_level: float = Field(0.7, ge=0.0, le=1.0)
warmth_level: float = Field(0.8, ge=0.0, le=1.0)
jester_banter: bool = True
⋮----
class PrivacySpec(BaseModel)
⋮----
"""Privacy-first and secret/vision boundary controls."""
⋮----
local_first: bool = True
scrub_secrets_before_cloud: bool = True
vision_privacy_gate: Literal["block_cloud", "warn", "allow_local_only"] = "block_cloud"
telemetry_enabled: bool = True
audit_log_max_bytes: int = Field(10485760, ge=65536)
⋮----
class NexusRuntimeSpec(BaseModel)
⋮----
"""Root declarative runtime specification loaded from nexus.toml."""
⋮----
intelligence: IntelligenceSpec = Field(default_factory=IntelligenceSpec)
engine: EngineSpec = Field(default_factory=EngineSpec)
agents: AgentsSpec = Field(default_factory=AgentsSpec)
tools_and_memory: ToolsAndMemorySpec = Field(default_factory=ToolsAndMemorySpec)
learning: LearningSpec = Field(default_factory=LearningSpec)
persona: PersonaSpec = Field(default_factory=PersonaSpec)
privacy: PrivacySpec = Field(default_factory=PrivacySpec)
⋮----
def resolve_toml_path(config_path: Optional[Path] = None) -> Optional[Path]
⋮----
"""Locate the highest-priority existing nexus.toml path."""
⋮----
env_path = os.environ.get("NEXUS_CONFIG_PATH", "").strip()
⋮----
p = Path(env_path).expanduser()
⋮----
cwd_toml = Path.cwd() / "nexus.toml"
⋮----
repo_toml = Path(__file__).resolve().parent.parent / "nexus.toml"
⋮----
user_toml = Path.home() / ".nexus_ai" / "nexus.toml"
⋮----
def load_runtime_spec(config_path: Optional[Path] = None) -> NexusRuntimeSpec
⋮----
"""Load and strictly validate NexusRuntimeSpec from TOML (or defaults if absent)."""
target = resolve_toml_path(config_path)
⋮----
raw = tomllib.load(fh)
⋮----
def _format_toml_value(val: Any) -> str
⋮----
rendered = ", ".join(_format_toml_value(item) for item in val)
⋮----
escaped = str(val).replace("\\", "\\\\").replace('"', '\\"')
⋮----
"""Serialize a validated NexusRuntimeSpec to clean, commented TOML."""
lines: List[str] = ["# NEXUS AI Declarative Runtime Specification (5 Primitives)"]
⋮----
def _emit_section(header: str, data: Dict[str, Any]) -> None
⋮----
def describe_primitives(spec: Optional[NexusRuntimeSpec] = None) -> Dict[str, Dict[str, Any]]
⋮----
"""Return a structured summary of the 5 OpenJarvis-aligned runtime primitives."""
cfg = spec or load_runtime_spec()
````

## File: nexus_memory/bm25_index.py
````python
"""
NEXUS AI v4.0 — Pure-Python BM25 Keyword Index & Hybrid Rank Fusion
Merged from potlakai/nus-companion (companion/src/recall/bm25.js).

Provides fast keyword search over notes, memories, and documents with zero
external dependencies, plus Reciprocal Rank Fusion (RRF) with semantic ChromaDB hits.
"""
⋮----
_STOPWORDS = frozenset(
⋮----
_ASK_STOPWORDS = frozenset(
⋮----
_TOKEN_RE = re.compile(r"[a-z0-9][a-z0-9'+#.-]*")
⋮----
def tokenize(text: str) -> List[str]
⋮----
norm = unicodedata.normalize("NFKD", str(text or ""))
folded = "".join(c for c in norm if not unicodedata.combining(c)).lower()
out: List[str] = []
⋮----
w = re.sub(r"^[.'-]+|[.'-]+$", "", w)
⋮----
w = w[:-2]
⋮----
w = w[:-1]
⋮----
def query_terms(text: str) -> List[str]
⋮----
seen = set()
terms: List[str] = []
⋮----
class BM25Index
⋮----
"""In-memory incremental BM25 inverted index."""
⋮----
def __init__(self, k1: float = 1.2, b: float = 0.75) -> None
⋮----
@property
    def size(self) -> int
⋮----
def remove(self, doc_id: str) -> bool
⋮----
rec = self._docs.pop(doc_id, None)
⋮----
posting = self._postings.get(term)
⋮----
def add(self, doc_id: str, text: str, meta: Optional[Dict[str, Any]] = None) -> None
⋮----
tokens = tokenize(text)
tf = Counter(tokens)
⋮----
def search(self, query: str, limit: int = 10) -> List[Dict[str, Any]]
⋮----
terms = query_terms(query)
n_docs = len(self._docs)
⋮----
avg_len = (self._total_len / n_docs) or 1.0
scores: Dict[str, float] = {}
matched: Dict[str, int] = {}
⋮----
df = len(posting)
idf = math.log(1.0 + (n_docs - df + 0.5) / (df + 0.5))
⋮----
d_len = self._docs[doc_id]["len"]
denom = tf + self.k1 * (1.0 - self.b + self.b * (d_len / avg_len))
⋮----
ranked = sorted(scores.items(), key=lambda kv: (-kv[1], kv[0]))[:limit]
⋮----
def clear(self) -> None
⋮----
"""Reciprocal Rank Fusion combining semantic rank list and BM25 hits."""
kw = max(0.0, min(1.0, float(keyword_weight)))
sw = 1.0 - kw
fused: Dict[str, float] = {}
⋮----
doc_id = str(hit["id"])
````

## File: nexus_memory/knowledge_graph.py
````python
"""
NEXUS AI v4.0 — SQLite Entity-Relation Knowledge Graph Memory
Merged from OpenUltron (`tools/storage/knowledge_graph.py`).

Provides entity and weighted relation storage with pattern queries and neighbor
traversal so NEXUS can connect people, projects, files, and tools across sessions.
"""
⋮----
@dataclass(slots=True)
class Entity
⋮----
"""A node in the knowledge graph."""
⋮----
entity_id: str
entity_type: str  # "person", "project", "tool", "app", "concept", etc.
name: str
properties: Dict[str, Any] = field(default_factory=dict)
created_at: float = 0.0
⋮----
@dataclass(slots=True)
class Relation
⋮----
"""A directed weighted edge between two entities."""
⋮----
source_id: str
target_id: str
relation_type: str  # "used", "works_on", "depends_on", "related_to", etc.
weight: float = 1.0
⋮----
@dataclass(slots=True)
class GraphQueryResult
⋮----
"""Result from a graph pattern query."""
⋮----
entities: List[Entity] = field(default_factory=list)
relations: List[Relation] = field(default_factory=list)
⋮----
class KnowledgeGraphMemory
⋮----
"""SQLite-backed knowledge graph store."""
⋮----
def __init__(self, db_path: Union[str, Path, None] = None) -> None
⋮----
def _create_tables(self) -> None
⋮----
def store(self, key: str, content: str, metadata: Optional[Dict[str, Any]] = None) -> None
⋮----
meta = metadata or {}
⋮----
def retrieve(self, key: str) -> Optional[str]
⋮----
ent = self.get_entity(key)
⋮----
def search(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]
⋮----
lim = max(1, min(int(top_k or 5), 50))
⋮----
rows = self._conn.execute(
results: List[Dict[str, Any]] = []
⋮----
props = json.loads(props_json) if props_json else {}
⋮----
def delete(self, key: str) -> bool
⋮----
cur = self._conn.execute("DELETE FROM entities WHERE entity_id = ?", (key,))
⋮----
def clear(self) -> None
⋮----
def add_entity(self, entity: Entity) -> None
⋮----
ts = entity.created_at or time.time()
⋮----
def get_entity(self, entity_id: str) -> Optional[Entity]
⋮----
row = self._conn.execute(
⋮----
def add_relation(self, relation: Relation) -> None
⋮----
ts = relation.created_at or time.time()
⋮----
# Ensure endpoints exist so graph walks stay referentially sound
⋮----
lim = max(1, min(int(limit or 50), 200))
peer_ids: List[str] = []
⋮----
sql = "SELECT target_id FROM relations WHERE source_id = ?"
params: list = [entity_id]
⋮----
sql = "SELECT source_id FROM relations WHERE target_id = ?"
params = [entity_id]
⋮----
seen = set()
out: List[Entity] = []
⋮----
ent = self.get_entity(pid)
⋮----
entities: List[Entity] = []
relations: List[Relation] = []
⋮----
def entity_count(self) -> int
⋮----
row = self._conn.execute("SELECT COUNT(*) FROM entities").fetchone()
⋮----
def relation_count(self) -> int
⋮----
row = self._conn.execute("SELECT COUNT(*) FROM relations").fetchone()
⋮----
def snapshot(self, limit: int = 30) -> Dict[str, Any]
⋮----
"""Return compact JSON-serializable entities and relations for the UI explorer."""
lim = max(1, min(int(limit), 200))
⋮----
e_rows = self._conn.execute(
r_rows = self._conn.execute(
entities = [
relations = [
⋮----
def close(self) -> None
⋮----
@lru_cache(maxsize=1)
def get_knowledge_graph() -> KnowledgeGraphMemory
````

## File: nexus_memory/memory_compressor.py
````python
"""
NEXUS AI v4.0 — Memory compression: summarize old episodic memories to prevent ChromaDB bloat.
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Periodically compresses old memories by summarizing groups of similar memories
into single consolidated entries. Reduces vector store size while preserving
semantic information.
"""
⋮----
logger = logging.getLogger("nexus.memory.compressor")
⋮----
COMPRESSION_INTERVAL_HOURS: int = 24
"""How often to run compression (in hours)."""
⋮----
MAX_MEMORIES_BEFORE_COMPRESSION: int = 500
"""Trigger compression when collection exceeds this many entries."""
⋮----
MEMORIES_PER_SUMMARY: int = 20
"""Number of old memories to summarize into one entry."""
⋮----
MAX_SUMMARY_LENGTH_CHARS: int = 500
"""Maximum length of a compressed summary."""
⋮----
def should_compress(collection: str = "agent_memory") -> bool
⋮----
"""
    Check if memory compression should run based on collection size and last run time.
    
    Args:
        collection: ChromaDB collection name to check.
    
    Returns:
        True if compression is needed.
    """
⋮----
store = get_vector_store()
col = store.get_collection(collection)
count = col.count()
⋮----
# Check last compression time from metadata
last_run = _get_last_compression_time(collection)
⋮----
hours_since = (datetime.now(timezone.utc) - last_run).total_seconds() / 3600
⋮----
def _get_last_compression_time(collection: str) -> Optional[datetime]
⋮----
"""
    Get the timestamp of the last compression run for a collection.
    
    Args:
        collection: Collection name.
    
    Returns:
        Datetime of last compression, or None if never compressed.
    """
⋮----
# Check if we have a compression marker
results = col.get(
⋮----
ts = results["metadatas"][0].get("compressed_at")
⋮----
def compress_collection(collection: str = "agent_memory") -> Dict[str, Any]
⋮----
"""
    Compress old memories in a collection by summarizing groups.
    
    Strategy:
    1. Find the oldest MEMORIES_PER_SUMMARY memories
    2. Group them by similarity (same task type, same tools used)
    3. Create a summary entry for each group
    4. Delete the original entries
    5. Store the summary with a reference count
    
    Args:
        collection: ChromaDB collection name to compress.
    
    Returns:
        Dict with compression stats: entries_before, entries_after, groups_created.
    """
stats = {"entries_before": 0, "entries_after": 0, "groups_created": 0, "errors": []}
⋮----
# Get all entries sorted by timestamp (oldest first)
all_entries = col.get(limit=count)
⋮----
# Group entries by task type
groups: Dict[str, List[Dict[str, Any]]] = {}
⋮----
task_type = meta.get("complexity", "unknown")
⋮----
# Compress each group
⋮----
continue  # Skip small groups
⋮----
# Take oldest entries for compression
entries_to_compress = entries[:MEMORIES_PER_SUMMARY]
⋮----
# Create summary
summary = _create_summary(entries_to_compress, task_type)
⋮----
# Store summary
⋮----
# Delete original entries
ids_to_delete = [e["id"] for e in entries_to_compress if e["id"]]
⋮----
# Write compression marker
⋮----
"""
    Create a summary entry from a group of similar memories.
    
    Args:
        entries: List of memory entries to summarize.
        task_type: The task type for this group.
    
    Returns:
        Dict with 'document' and 'metadata' keys, or None if failed.
    """
⋮----
# Extract common patterns
tools_used = set()
successes = 0
total_duration = 0.0
task_descriptions = []
⋮----
meta = entry.get("metadata", {})
⋮----
tools = meta.get("tools", [])
⋮----
# Build summary document
summary_doc = (
⋮----
# Truncate if too long
⋮----
summary_doc = summary_doc[:MAX_SUMMARY_LENGTH_CHARS] + "..."
⋮----
def run_scheduled_compression() -> Dict[str, Any]
⋮----
"""
    Run compression on all collections that need it.
    
    Called periodically by the background services thread.
    
    Returns:
        Dict mapping collection names to their compression stats.
    """
results = {}
collections = ["agent_memory", "user_preferences"]
````

## File: nexus_memory/session_context.py
````python
"""NEXUS AI v4.0 — Persistent session context store."""
⋮----
class SessionContext
⋮----
"""Thread-safe JSON-backed store for session task history and preferences."""
⋮----
def __init__(self) -> None
⋮----
def _load(self) -> dict
⋮----
def save(self) -> None
⋮----
def _save_loop(self) -> None
⋮----
def get(self, key: str, default=None)
⋮----
def set(self, key: str, value) -> None
⋮----
def add_task(self, task_data: dict) -> None
⋮----
hist_len = self._s.WORKFLOW_HISTORY_LENGTH
⋮----
def get_last_task_summary(self)
⋮----
history = self.get("task_history", [])
⋮----
last_item = history[-1]
status = "success" if last_item.get("success") else "failed"
⋮----
@lru_cache(maxsize=1)
def get_session_context() -> SessionContext
````

## File: nexus_overlay/__init__.py
````python
"""
NEXUS AI v4.0 — Ring Overlay Subsystem
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

A separate, decoupled overlay process for audio-reactive circular HUD.
Communicates with NEXUS core via local WebSocket.
Render layer: pywebview (native OS webview - WebView2 on Windows).
"""
⋮----
# Lazy exports (PEP 562). Eager imports here would import overlay_process as a
# side effect, which triggers a runpy RuntimeWarning when the overlay is launched
# via `python -m nexus_overlay.overlay_process`.
_EXPORTS = {
⋮----
__all__ = list(_EXPORTS)
⋮----
def __getattr__(name: str) -> Any
⋮----
value = getattr(importlib.import_module(_EXPORTS[name]), name)
globals()[name] = value  # cache for next access
````

## File: nexus_plugins/calendar_plugin.py
````python
"""
NEXUS AI v4.0 — Reference Plugin: iCal + Google Calendar operations.
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Extends NEXUS AI with calendar event management using the calendar_manager tool.
"""
⋮----
def calendar_list_events(ical_path: str, days_ahead: int = 7, max_events: int = 20) -> str
⋮----
"""
    List upcoming calendar events from an iCal file.
    
    Use when: The user wants to check their schedule or upcoming events.
    """
⋮----
"""
    Create a new calendar event in an iCal file.
    
    Use when: The user wants to add an event to their calendar.
    """
⋮----
def register()
⋮----
"""Register this plugin with NEXUS AI."""
````

## File: nexus_plugins/email_plugin.py
````python
"""
NEXUS AI v4.0 — Reference Plugin: SMTP/IMAP email operations.
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Extends NEXUS AI with advanced email operations using the email_client tool.
"""
⋮----
"""
    Send an email. Wraps the email_client tool with simplified interface.
    
    Use when: The user wants to send an email.
    """
⋮----
"""
    Read emails from an IMAP inbox. Wraps the email_client tool.
    
    Use when: The user wants to check their inbox or read recent emails.
    """
⋮----
def register()
⋮----
"""Register this plugin with NEXUS AI."""
````

## File: nexus_plugins/plugin_base.py
````python
"""
NEXUS AI v4.0 — Plugin base: PluginMetadata dataclass + SDK documentation.
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Defines the plugin API contract for third-party developers.
A plugin developer needs to know NOTHING else about NEXUS AI internals
except what's defined in this module.
"""
⋮----
@dataclass
class PluginMetadata
⋮----
"""
    Plugin metadata for marketplace listing and dependency resolution.
    
    Attributes:
        name: Short unique identifier (e.g., "my-nexus-plugin").
        version: Semantic version string (e.g., "1.2.3").
        author: Developer name or organization.
        description: One-sentence description for marketplace listing.
        tags: List of category keywords for discoverability.
        homepage: URL to plugin source repository or documentation.
        license: SPDX license identifier (e.g., "MIT", "Apache-2.0").
        min_nexus_version: Minimum NEXUS AI version required.
        price: Monthly price in USD (0.0 = free).
        python_requires: Python version constraint (e.g., ">=3.10").
        plugin_dependencies: List of other plugin names this depends on.
        needs_network: Whether plugin requires internet access.
        needs_filesystem: Whether plugin requires file system access.
        needs_subprocess: Whether plugin requires subprocess execution.
        needs_admin: Whether plugin requires admin/root privileges.
    """
name: str
version: str = "1.0.0"
author: str = "Unknown"
description: str = ""
tags: List[str] = field(default_factory=list)
homepage: str = ""
license: str = "MIT"
min_nexus_version: str = "4.0.0"
price: float = 0.0
python_requires: str = ">=3.10"
plugin_dependencies: List[str] = field(default_factory=list)
needs_network: bool = False
needs_filesystem: bool = False
needs_subprocess: bool = False
needs_admin: bool = False
⋮----
class PluginRegistry
⋮----
"""
    Internal registry for loaded plugins.
    
    Note: Plugin developers do NOT need to use this class directly.
    Use the register_plugin() function instead.
    """
_plugins: Dict[str, PluginMetadata] = {}
_tools: Dict[str, Callable] = {}
⋮----
@classmethod
    def register(cls, metadata: PluginMetadata, tool_func: Callable) -> None
⋮----
"""Register a plugin and its tool function."""
⋮----
@classmethod
    def get_metadata(cls, name: str) -> Optional[PluginMetadata]
⋮----
"""Get plugin metadata by name."""
⋮----
@classmethod
    def list_plugins(cls) -> List[Dict[str, Any]]
⋮----
"""List all registered plugins."""
⋮----
@classmethod
    def count(cls) -> int
⋮----
"""Return the number of registered plugins."""
⋮----
"""
    Register a plugin with the system.
    
    This is the MAIN entry point for plugin developers. Call this from your
    plugin module's register() function to register your tool.
    
    Args:
        name: Short unique identifier for your plugin.
        tool_func: The @tool-decorated function to register.
        version: Semantic version string.
        author: Your name or organization.
        description: One-sentence description of what your plugin does.
        tags: List of category keywords.
        needs_network: Whether your tool needs internet access.
        needs_filesystem: Whether your tool needs file system access.
        needs_subprocess: Whether your tool needs subprocess execution.
        needs_admin: Whether your tool needs admin/root privileges.
    
    Returns:
        PluginMetadata instance for the registered plugin.
    
    Example:
        ```python
        # my_plugin.py
        from langchain_core.tools import tool
        from nexus_plugins.plugin_base import register_plugin
        
        @tool
        def my_tool(param: str) -> str:
            \"\"\"Does something useful.\"\"\"
            return json.dumps({"success": True, "result": f"Processed: {param}"})
        
        def register():
            return register_plugin(
                name="my-nexus-plugin",
                tool_func=my_tool,
                version="1.0.0",
                author="Jane Developer",
                description="Does something useful",
                tags=["productivity", "automation"],
            )
        ```
    """
metadata = PluginMetadata(
````

## File: nexus_tools/tools/__init__.py
````python
"""
NEXUS AI v4.0 — Tools sub-package init.
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Exports all 22 tool functions for dynamic registration by the ToolRegistry.
Each tool is imported by its tXX_module name for clean namespace access.
"""
⋮----
# ─── Tool Registration List ─────────────────────────────────────────────────
# Used by the ToolRegistry to dynamically register all tools at boot.
ALL_TOOLS = [
⋮----
__all__ = ["ALL_TOOLS"]
# Add tool names (handle both regular functions and StructuredTool objects)
⋮----
name = getattr(tool, "__name__", None) or getattr(tool, "name", None)
````

## File: nexus_tools/tools/t04_web_fetch.py
````python
"""
NEXUS AI v4.0 — Tool 04: Web content extraction.
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Fetches web page content using httpx async with readability-style
extraction for clean text content. Supports markdown conversion.
"""
⋮----
logger = logging.getLogger("nexus.tool.web_fetch")
⋮----
# ─── Constants ────────────────────────────────────────────────────────────────
FETCH_TIMEOUT: int = 30
MAX_CONTENT_LENGTH: int = 50000  # Max characters to extract
ALLOWED_SCHEMES: frozenset = frozenset({"http", "https"})
⋮----
class ReadabilityParser(HTMLParser)
⋮----
"""
    Minimal readability-style HTML to text parser.
    Extracts article content by prioritizing <article>, <main>, and <body> tags.
    Strips scripts, styles, nav, footer, and other non-content elements.
    """
⋮----
BLOCK_TAGS = {"p", "h1", "h2", "h3", "h4", "h5", "h6", "div", "br", "li", "blockquote", "pre", "hr"}
SKIP_TAGS = {"script", "style", "nav", "footer", "header", "aside", "noscript", "form", "svg", "iframe"}
INLINE_TAGS = {"a", "span", "strong", "em", "b", "i", "code", "u", "mark", "sub", "sup"}
⋮----
def __init__(self)
⋮----
def handle_starttag(self, tag: str, attrs: List[tuple]) -> None
⋮----
attrs_dict = dict(attrs)
⋮----
# Track skip depth for nested skip tags
⋮----
# Extract links
⋮----
# Block-level spacing
⋮----
def handle_data(self, data: str) -> None
⋮----
text = data.strip()
⋮----
# If we have a link, format as markdown link
⋮----
def handle_endtag(self, tag: str) -> None
⋮----
def get_text(self) -> str
⋮----
"""Join and clean up extracted text."""
text = "".join(self.text_parts)
# Collapse multiple newlines
text = re.sub(r'\n{3,}', '\n\n', text)
# Collapse multiple spaces
text = re.sub(r'[ \t]{2,}', ' ', text)
⋮----
"""
    Fetch and extract readable content from a web page.
    
    Use this tool when: The user asks to read a web page, get content from a URL,
    extract information from a website, or summarize a web article.
    
    Args:
        url: The full URL to fetch (https://...).
        extract_links: Whether to preserve hyperlinks in markdown format.
        max_length: Maximum characters to return (500-50000).
    
    Returns:
        JSON string with keys:
          - success (bool): Whether the fetch succeeded.
          - result (str): Extracted text content from the page.
          - error (str or null): Error message if failed.
          - metadata (dict): Title, URL, content length, extraction stats.
    
    Examples:
        >>> web_fetch("https://example.com/article")
        >>> web_fetch("https://news.ycombinator.com", max_length=5000)
    """
⋮----
max_length = min(max(max_length, 500), MAX_CONTENT_LENGTH)
⋮----
# Validate URL
⋮----
def _fetch_with_httpx(url: str, extract_links: bool, max_length: int) -> str
⋮----
"""Fetch using httpx (async-capable, HTTP/2)."""
⋮----
response = client.get(url)
⋮----
html = response.text
⋮----
def _fetch_with_urllib(url: str, extract_links: bool, max_length: int) -> str
⋮----
"""Fallback fetch using urllib."""
⋮----
req = urllib.request.Request(
⋮----
html = response.read().decode("utf-8", errors="replace")
⋮----
def _extract_content(html: str, url: str, extract_links: bool, max_length: int) -> str
⋮----
"""Extract readable content from HTML."""
# Try to find title
title_match = re.search(r'<title[^>]*>(.*?)</title>', html, re.DOTALL | re.IGNORECASE)
title = title_match.group(1).strip() if title_match else ""
⋮----
# Extract content with readability parser
parser = ReadabilityParser()
⋮----
text = parser.get_text()
⋮----
# Fallback: extract from body or just strip all tags
body_match = re.search(r'<body[^>]*>(.*?)</body>', html, re.DOTALL | re.IGNORECASE)
⋮----
body_html = body_match.group(1)
text = re.sub(r'<[^>]+>', ' ', body_html)
text = re.sub(r'\s+', ' ', text).strip()
⋮----
# Truncate if needed
truncated = False
⋮----
text = text[:max_length] + "...\n[Content truncated]"
truncated = True
````

## File: nexus_tools/tools/t08_document_builder.py
````python
"""
NEXUS AI v4.0 — Tool 08: Canonical Document & Presentation Builder.
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Generates formatted documents in Markdown, DOCX, PPTX (presentations), and plain text.
Consolidated canonical implementation (merged from t08_document_builder and t25_document_builder).
"""
⋮----
logger = logging.getLogger("nexus.tool.document_builder")
⋮----
"""
    Generate formatted documents and presentations in Markdown, DOCX, PPTX, or plain text.

    Use this tool when: The user asks to create a document, report, PowerPoint presentation,
    slideshow, markdown file, or any formatted document output.

    Args:
        format: Output format: "markdown", "docx", "pptx", "text" (aliases: "md", "txt").
        title: Document title (used as document/title-slide heading).
        content: List of content blocks. Each block is a dict with:
                 - "type": "heading", "paragraph", "code", "list", "table", "image"
                 - "level": heading level (1-6, for "heading" type)
                 - "text": text content
                 - "items": list of strings (for "list" type)
                 - "rows": list of lists (for "table" type)
                 - "headers": list of strings (for "table" type)
                 - "code": code string (for "code" type)
                 - "language": language name (for "code" type)
                 - "path": image path (for "image" type)
        output_path: Path where the document will be saved.
        author: Document author name.
        filepath: Optional alias for output_path.
        slide_data: Optional presentation slides list [{"title": "...", "content": "..."}] for PPTX.

    Returns:
        JSON string with keys:
          - success (bool): Whether the document was generated.
          - result (str): Path or confirmation message for the generated file.
          - error (str or null): Error message if failed.
    """
⋮----
target = output_path or filepath
⋮----
fmt = (format or "markdown").strip().lower()
⋮----
fmt = "pptx"
fmt_aliases = {"md": "markdown", "txt": "text", "powerpoint": "pptx", "word": "docx"}
fmt = fmt_aliases.get(fmt, fmt)
⋮----
out = Path(target)
⋮----
blocks = list(content or [])
⋮----
def _build_markdown(title: str, content: List[Dict[str, Any]], out: Path) -> str
⋮----
"""Build a Markdown document."""
lines = [f"# {title}", ""]
⋮----
block_type = block.get("type", "paragraph")
⋮----
level = block.get("level", 2)
⋮----
lang = block.get("language", "")
⋮----
headers = block.get("headers", [])
rows = block.get("rows", [])
⋮----
def _build_text(title: str, content: List[Dict[str, Any]], out: Path) -> str
⋮----
"""Build a plain text document."""
lines = [title, "=" * len(title), ""]
⋮----
def _build_docx(title: str, content: List[Dict[str, Any]], out: Path, author: str) -> str
⋮----
"""Build a DOCX document using python-docx."""
⋮----
doc = Document()
⋮----
core_properties = doc.core_properties
⋮----
level = min(block.get("level", 2), 9)
⋮----
p = doc.add_paragraph()
run = p.add_run(block.get("code", ""))
⋮----
cols = max(len(headers), len(rows[0]) if rows else 1)
table = doc.add_table(rows=1 + len(rows), cols=cols)
⋮----
img_path = block.get("path", "")
⋮----
"""Build a PPTX presentation using python-pptx (supports both content blocks and slide_data)."""
⋮----
prs = Presentation()
⋮----
# Title slide
title_slide = prs.slides.add_slide(prs.slide_layouts[0])
⋮----
bullet_layout = prs.slide_layouts[1]
⋮----
slide = prs.slides.add_slide(bullet_layout)
⋮----
tf = slide.placeholders[1].text_frame
⋮----
slide = prs.slides.add_slide(prs.slide_layouts[1])
⋮----
slide = prs.slides.add_slide(prs.slide_layouts[2])
⋮----
text_frame = slide.placeholders[1].text_frame
⋮----
p = text_frame.add_paragraph()
⋮----
slide = prs.slides.add_slide(prs.slide_layouts[6])
rows_count = len(rows) + 1
cols_count = max(len(r) for r in rows)
table = slide.shapes.add_table(
````

## File: nexus_tools/tools/t11_clipboard_manager.py
````python
"""
NEXUS AI v4.0 — Tool 11: Advanced clipboard management.
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Reads from and writes to the system clipboard, with optional history tracking.
"""
⋮----
logger = logging.getLogger("nexus.tool.clipboard_manager")
⋮----
# ─── In-memory clipboard history ─────────────────────────────────────────────
_clipboard_history: List[str] = []
_MAX_HISTORY: int = 20
⋮----
"""
    Read from and write to the system clipboard.
    
    Use this tool when: The user needs to copy text to clipboard, paste from
    clipboard, or check clipboard contents.
    
    Args:
        action: One of: "read", "write", "history", "clear"
        text: Text to write to clipboard (for "write" action).
    
    Returns:
        JSON string with keys:
          - success (bool): Whether the operation succeeded.
          - result (str or list): Clipboard content for "read"/"history", or confirmation.
          - error (str or null): Error message if failed.
    
    Examples:
        >>> clipboard_manager("read")
        >>> clipboard_manager("write", text="Hello, clipboard!")
        >>> clipboard_manager("history")
    """
⋮----
content = pyperclip.paste()
⋮----
# Add to history
````

## File: nexus_tools/tools/t12_local_vector_db.py
````python
"""
NEXUS AI v4.0 — Tool 12: Agent-facing ChromaDB memory interface.
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Provides agent-friendly access to ChromaDB vector memory: store memories,
search semantically, and manage memory collections.
"""
⋮----
logger = logging.getLogger("nexus.tool.local_vector_db")
⋮----
"""
    Store and retrieve information from the agent's vector memory.
    
    Use this tool when: The user asks to remember something for later, search
    past conversations, or store information for future reference.
    
    Args:
        action: One of: "store", "search", "delete", "list_collections", "count"
        collection: ChromaDB collection name. Default: "agent_memory".
                   Other collections: "user_preferences", "synthesized_tools"
        text: Text content to store (for "store" action).
        query: Search query (for "search" action).
        metadata: Dict of metadata to store alongside the text.
        n_results: Number of search results to return (1-20).
        document_id: ID of document to delete (for "delete" action).
    
    Returns:
        JSON string with keys:
          - success (bool): Whether the operation succeeded.
          - result (any): Search results or confirmation message.
          - error (str or null): Error message if failed.
    
    Examples:
        >>> local_vector_db("store", text="Python 3.12 features: ...", metadata={"topic": "python"})
        >>> local_vector_db("search", query="Python features", n_results=3)
        >>> local_vector_db("list_collections")
    """
⋮----
n_results = min(max(n_results, 1), 20)
⋮----
store = get_vector_store()
⋮----
results = store.search_memory(
⋮----
collections = store.list_collections()
⋮----
count = store.count(collection)
````

## File: nexus_tools/tools/t14_code_editor_control.py
````python
"""
NEXUS AI v4.0 — Tool 14: VS Code control and automation.
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Controls VS Code: open files, run commands, manage extensions,
and interact with the editor via CLI and API.
"""
⋮----
logger = logging.getLogger("nexus.tool.code_editor_control")
⋮----
# ─── Constants ────────────────────────────────────────────────────────────────
_CODE_CMD = "code" if sys.platform != "win32" else "code.cmd"
⋮----
"""
    Control VS Code editor: open files, run commands, manage extensions.
    
    Use this tool when: The user asks to open a file in VS Code, run a VS Code
    command, install an extension, or perform any VS Code automation.
    
    Args:
        action: One of: "open", "open_file", "run_command", "install_extension",
                "uninstall_extension", "list_extensions", "open_folder", "diff"
        path: File or folder path to open.
        command: VS Code command to run (for "run_command" action).
        extension_id: Extension identifier (for install/uninstall).
        text: Additional text parameter (for "diff" action).
    
    Returns:
        JSON string with keys:
          - success (bool): Whether the operation succeeded.
          - result (str): Result information.
          - error (str or null): Error message if failed.
    
    Examples:
        >>> code_editor_control("open_file", path="/path/to/file.py")
        >>> code_editor_control("run_command", command="editor.action.formatDocument")
        >>> code_editor_control("list_extensions")
    """
⋮----
p = Path(path)
⋮----
result = subprocess.run(
⋮----
extensions = [e.strip() for e in result.stdout.strip().split("\n") if e.strip()]
````

## File: nexus_tools/tools/t16_workflow_macro.py
````python
"""
NEXUS AI v4.0 — Tool 16: Workflow macro execution.
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Executes compiled .nexflow.json workflow macros — pre-defined sequences
of tool calls that can be saved, shared, and re-run.
"""
⋮----
logger = logging.getLogger("nexus.tool.workflow_macro")
⋮----
# ─── Constants ────────────────────────────────────────────────────────────────
WORKFLOWS_DIR = Path.home() / ".nexus_ai" / "workflows"
⋮----
"""
    Execute, save, list, or delete compiled workflow macros.
    
    Use this tool when: The user wants to run a saved workflow, save a sequence
    of steps as a reusable macro, or manage their workflow library.
    
    Args:
        action: One of: "run", "save", "list", "delete", "info"
        name: Name of the workflow (without .nexflow.json extension).
        steps: List of step dicts for "save" action. Each step has:
               - "tool": Tool function name
               - "params": Dict of parameters for the tool
               - "description": Human-readable description of the step
        description: Human-readable description of what the workflow does.
    
    Returns:
        JSON string with keys:
          - success (bool): Whether the operation succeeded.
          - result (any): Workflow execution results or metadata.
          - error (str or null): Error message if failed.
    
    Examples:
        >>> workflow_macro("list")
        >>> workflow_macro("run", name="daily_report")
        >>> workflow_macro("save", name="my_workflow", steps=[...], description="My workflow")
    """
⋮----
workflows = []
⋮----
data = json.loads(f.read_text(encoding="utf-8"))
⋮----
workflow = {
⋮----
workflow_path = WORKFLOWS_DIR / f"{name}.nexflow.json"
⋮----
workflow = json.loads(workflow_path.read_text(encoding="utf-8"))
steps = workflow.get("steps", [])
⋮----
# Execute each step sequentially
results = []
all_success = True
⋮----
tool_name = step.get("tool", "")
params = step.get("params", {})
step_desc = step.get("description", f"Step {i + 1}")
⋮----
# Dynamically import and call the tool
⋮----
# Import the tool module
module_path = f"nexus_tools.tools.{tool_name}"
module = __import__(module_path, fromlist=[tool_name])
⋮----
# Find the tool function
tool_func = None
⋮----
attr = getattr(module, attr_name)
⋮----
tool_func = attr
⋮----
step_result = tool_func(**params)
step_data = json.loads(step_result) if isinstance(step_result, str) else step_result
step_success = step_data.get("success", False)
⋮----
step_data = {"success": False, "error": f"Tool function not found in {tool_name}"}
step_success = False
⋮----
all_success = False
break  # Stop on first failure
````

## File: nexus_tools/tools/t17_image_processor.py
````python
"""
NEXUS AI v4.0 — Tool 17: Image processing via PIL/Pillow.
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Processes images: resize, crop, convert format, apply filters, OCR,
and extract metadata. Uses Pillow (PIL) with pytesseract OCR fallback.
"""
⋮----
logger = logging.getLogger("nexus.tool.image_processor")
⋮----
# ─── Constants ────────────────────────────────────────────────────────────────
MAX_IMAGE_SIZE_MB: int = 50
SUPPORTED_FORMATS: frozenset = frozenset({"PNG", "JPEG", "JPG", "GIF", "BMP", "TIFF", "WEBP", "ICO"})
⋮----
"""
    Process images: resize, crop, convert, filter, OCR, and annotate.
    
    Use this tool when: The user asks to edit an image, resize a photo,
    convert image format, extract text from an image (OCR), or apply filters.
    
    Args:
        action: One of: "resize", "crop", "convert", "info", "ocr",
                "grayscale", "thumbnail", "rotate", "flip", "filter",
                "add_text", "compress"
        path: Path to the input image.
        output_path: Path for the output image (required for most actions).
        width: Target width (for "resize", "thumbnail").
        height: Target height (for "resize", "thumbnail").
        format: Target format for "convert" (e.g., "PNG", "JPEG", "WEBP").
        quality: Output quality for JPEG/WEBP (1-100).
        filter_name: Filter name for "filter" action: "blur", "contour",
                    "detail", "edge_enhance", "emboss", "sharpen", "smooth".
        text: Text to add to image (for "add_text" action).
        position: [x, y] position for text placement.
    
    Returns:
        JSON string with keys:
          - success (bool): Whether the operation succeeded.
          - result (any): Result info or extracted text.
          - error (str or null): Error message if failed.
    """
⋮----
img_path = Path(path)
⋮----
file_size_mb = img_path.stat().st_size / (1024 * 1024)
⋮----
img = Image.open(img_path)
⋮----
info = {
⋮----
resized = img.resize((width, height), Image.LANCZOS)
⋮----
pos = position or [0, 0]
cropped = img.crop((pos[0], pos[1], pos[0] + width, pos[1] + height))
⋮----
fmt = format or Path(output_path).suffix[1:].upper()
⋮----
img = img.convert("RGB")
⋮----
gray = img.convert("L")
⋮----
rotated = img.rotate(width, expand=True, fillcolor=(255, 255, 255))
⋮----
flipped = img.transpose(Image.FLIP_LEFT_RIGHT)
⋮----
filters = {
⋮----
filtered = img.filter(filters[filter_name])
⋮----
text = pytesseract.image_to_string(img)
⋮----
draw = ImageDraw.Draw(img)
pos = position or [10, 10]
⋮----
new_size = Path(output_path).stat().st_size
````

## File: nexus_tools/tools/t18_data_analyzer.py
````python
"""
NEXUS AI v4.0 — Tool 18: Data analysis with Pandas.
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Loads, analyzes, transforms, and exports data from CSV, Excel, JSON, and
other formats. Provides statistical summaries, filtering, and plotting.
"""
⋮----
logger = logging.getLogger("nexus.tool.data_analyzer")
⋮----
"""
    Analyze data using Pandas: load, summarize, filter, transform, and export.
    
    Use this tool when: The user asks to analyze a CSV or Excel file, get
    statistics about data, filter/transform data, or convert between formats.
    
    Args:
        action: One of: "load", "summary", "filter", "groupby", "sort",
                "head", "describe", "convert", "plot", "query"
        path: Path to data file (CSV, Excel, JSON, Parquet).
        data: Inline data as list of dicts or JSON string.
        query: Filter query or pandas query expression.
        output_path: Path to save output file.
        output_format: Output format for "convert": "csv", "json", "excel", "parquet".
        columns: Specific columns to include.
        group_by: Column name to group by (for "groupby" action).
        agg_function: Aggregation function: "mean", "sum", "count", "min", "max", "median".
    
    Returns:
        JSON string with keys:
          - success (bool): Whether the operation succeeded.
          - result (any): Analysis results.
          - error (str or null): Error message if failed.
    """
⋮----
df = None
⋮----
# Load data from path or inline
⋮----
p = Path(path)
⋮----
ext = p.suffix.lower()
⋮----
df = pd.read_csv(p)
⋮----
df = pd.read_excel(p)
⋮----
df = pd.read_json(p)
⋮----
df = pd.read_parquet(p)
⋮----
df = pd.read_feather(p)
⋮----
data = json.loads(data)
⋮----
df = pd.DataFrame(data)
⋮----
# Limit columns if specified
⋮----
available = [c for c in columns if c in df.columns]
⋮----
df = df[available]
⋮----
# Execute the requested action
⋮----
info = {
⋮----
summary = {
⋮----
col_data = {
⋮----
desc = df.describe(include="all").to_dict()
# Convert numpy types to Python types
clean_desc = {}
⋮----
n = int(query or 5)
head_df = df.head(min(n, 100))
⋮----
filtered = df.query(query)
⋮----
ascending = True
⋮----
ascending = False
query = query[1:]
⋮----
sorted_df = df.sort_values(by=query, ascending=ascending)
⋮----
agg_map = {
agg = agg_map.get(agg_function, "mean")
⋮----
numeric_cols = df.select_dtypes(include="number").columns.tolist()
grouped = df.groupby(group_by)[numeric_cols].agg(agg).reset_index()
⋮----
out = Path(output_path)
⋮----
fmt = output_format.lower()
⋮----
result = df.query(query)
````

## File: nexus_tools/tools/t20_notification_sender.py
````python
"""
NEXUS AI v4.0 — Tool 20: Desktop notifications via plyer.
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Sends cross-platform desktop notifications with optional actions.
"""
⋮----
logger = logging.getLogger("nexus.tool.notification_sender")
⋮----
"""
    Send a desktop notification to the user.
    
    Use this tool when: The user is away from the agent window and needs to be
    alerted about task completion, errors, or important information.
    
    Args:
        title: Notification title (bold heading).
        message: Notification body text.
        app_name: Application name shown in notification. Default "NEXUS AI".
        timeout: Seconds before notification auto-dismisses (2-30).
        sound: Whether to play a notification sound.
    
    Returns:
        JSON string with keys:
          - success (bool): Whether the notification was sent.
          - result (str): Confirmation message.
          - error (str or null): Error message if failed.
    
    Examples:
        >>> notification_sender("Task Complete", "Your report has been generated")
        >>> notification_sender("Error", "Build failed", timeout=10, sound=True)
    """
⋮----
timeout = min(max(timeout, 2), 30)
⋮----
# Play sound if requested
````

## File: nexus_tools/tools/t22_git_operations.py
````python
"""
NEXUS AI v4.0 — Tool 22: Git operations.
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Performs Git operations: status, commit, push, pull, branch, log, and diff.
All operations run in the specified repository directory.
"""
⋮----
logger = logging.getLogger("nexus.tool.git_operations")
⋮----
# ─── Constants ────────────────────────────────────────────────────────────────
GIT_TIMEOUT: int = 30
⋮----
"""
    Perform Git operations on a repository.
    
    Use this tool when: The user asks about git status, wants to commit changes,
    push/pull from remote, create/switch branches, view log, or check diffs.
    
    Args:
        action: One of: "status", "add", "commit", "push", "pull", "branch",
                "checkout", "log", "diff", "init", "clone", "stash"
        repo_path: Path to the Git repository. Default: current directory.
        message: Commit message (required for "commit" action).
        branch: Branch name (for "branch", "checkout" actions).
        file_paths: List of file paths to add (for "add" action).
        remote: Remote name (for "push", "pull"). Default "origin".
        max_log_entries: Maximum log entries to return (1-50).
    
    Returns:
        JSON string with keys:
          - success (bool): Whether the operation succeeded.
          - result (any): Command output or structured data.
          - error (str or null): Error message if failed.
    """
⋮----
max_log_entries = min(max(max_log_entries, 1), 50)
⋮----
repo = Path(repo_path).resolve()
⋮----
result = _run_git(["init"], repo)
⋮----
result = _run_git(["status", "--porcelain"], repo)
⋮----
lines = [ln for ln in result["stdout"].strip().split("\n") if ln.strip()]
# Parse porcelain format
staged = []
unstaged = []
untracked = []
⋮----
# Get current branch
branch_result = _run_git(["rev-parse", "--abbrev-ref", "HEAD"], repo)
current_branch = branch_result["stdout"].strip() if branch_result["success"] else "unknown"
⋮----
result = _run_git(["commit", "-m", message], repo)
⋮----
result = _run_git(["push", remote, branch], repo)
⋮----
result = _run_git(["push"], repo)
⋮----
result = _run_git(["pull", remote, branch], repo)
⋮----
result = _run_git(["pull"], repo)
⋮----
result = _run_git(["branch", "--list"], repo)
⋮----
branches = []
⋮----
line = line.strip()
⋮----
is_current = line.startswith("*")
⋮----
result = _run_git(["checkout", branch], repo)
⋮----
result = _run_git(
⋮----
commits = []
⋮----
parts = line.split("|", 4)
⋮----
result = _run_git(["diff"] + file_paths, repo)
⋮----
result = _run_git(["diff"], repo)
⋮----
result = _run_git(["stash", "push", "-m", message], repo)
⋮----
result = _run_git(["stash"], repo)
⋮----
def _run_git(args: List[str], repo: Path) -> Dict[str, Any]
⋮----
"""Run a git command and return structured result."""
⋮----
result = subprocess.run(
⋮----
def _format_result(result: Dict[str, Any], success_msg: Optional[str] = None) -> str
⋮----
"""Format a git command result as JSON."""
⋮----
output = result["stdout"].strip() or success_msg or "Success"
⋮----
def _get_ahead_behind(repo: Path, remote: str) -> Dict[str, int]
⋮----
"""Get ahead/behind counts for the current branch."""
⋮----
result = _run_git(["rev-list", "--left-right", "--count", f"{remote}/HEAD...HEAD"], repo)
⋮----
parts = result["stdout"].strip().split("\t")
````

## File: nexus_tools/tools/t24_web_manager.py
````python
"""
NEXUS AI v4.0 — Tool 24: HTTP interactions (read text, download files).
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Provides simple HTTP interactions: read text from URL, download files.
Matches the original JARVIS web_manager tool.
"""
⋮----
logger = logging.getLogger("nexus.tool.web_manager")
⋮----
"""
    Simple HTTP interactions: 'read_text' or 'download_file'.
    
    Use this tool when: The user wants to read text from a web page or download a file from a URL.
    
    Args:
        action: One of: "read_text" or "download_file".
        url: The URL to fetch.
        save_path: Local path to save the file (required for download_file).
    
    Returns:
        JSON string with keys:
          - success (bool): Whether the operation succeeded.
          - result (str): Extracted text or save confirmation.
          - error (str or null): Error message if failed.
    
    Examples:
        >>> web_manager("read_text", "https://example.com")
        >>> web_manager("download_file", "https://example.com/file.pdf", "C:/Downloads/file.pdf")
    """
⋮----
headers = {
⋮----
response = requests.get(url, headers=headers, timeout=10)
⋮----
soup = BeautifulSoup(response.text, "html.parser")
text = soup.get_text(separator='\n', strip=True)
⋮----
response = requests.get(url, headers=headers, stream=True, timeout=20)
````

## File: nexus_tools/tools/t28_http_request.py
````python
"""
NEXUS AI v4.0 — Tool 28: SSRF-Protected HTTP Request Tool
Inspired by OpenJarvis http_request tool.
"""
⋮----
_ALLOWED_METHODS = frozenset({"GET", "POST", "PUT", "DELETE", "PATCH", "HEAD"})
_MAX_RESPONSE_BYTES = 1_048_576
⋮----
def check_ssrf(url: str) -> Optional[str]
⋮----
"""Return an error message if URL targets a loopback, private, or link-local IP."""
⋮----
parsed = urllib.parse.urlparse(url)
⋮----
host = parsed.hostname
⋮----
infos = socket.getaddrinfo(host, None)
⋮----
ip = ipaddress.ip_address(sockaddr[0])
⋮----
"""
    Make an HTTP/HTTPS request (GET, POST, PUT, DELETE, PATCH, HEAD) with SSRF protection.

    Args:
        url: Target HTTP or HTTPS URL.
        method: HTTP method (default GET).
        headers: Optional dictionary of HTTP request headers.
        body: Optional request body string.
        timeout: Timeout in seconds (1-60).

    Returns:
        JSON string with keys: success, result, error.
    """
⋮----
meth = (method or "GET").upper()
⋮----
ssrf_err = check_ssrf(url)
⋮----
timeout = max(1, min(int(timeout), 60))
⋮----
current_url = url
⋮----
resp = client.request(meth, current_url, headers=headers or {}, content=body)
⋮----
next_url = urllib.parse.urljoin(current_url, resp.headers["location"])
redir_err = check_ssrf(next_url)
⋮----
current_url = next_url
⋮----
content = resp.text[:_MAX_RESPONSE_BYTES]
````

## File: nexus_tools/tools/t30_db_query.py
````python
"""
NEXUS AI v4.0 — Tool 30: SQLite Database Query Tool
Inspired by OpenJarvis db_query tool.
"""
⋮----
_READ_ONLY_PREFIXES = ("SELECT", "EXPLAIN", "PRAGMA", "DESCRIBE", "SHOW")
_WRITE_RE = re.compile(r"\b(DROP|DELETE|INSERT|UPDATE|ALTER|CREATE|TRUNCATE|ATTACH|DETACH)\b", re.I)
⋮----
def _is_read_only(query: str) -> bool
⋮----
stripped = query.strip().rstrip(";").strip()
⋮----
upper = stripped.upper()
⋮----
def db_query(query: str, db_path: str = ":memory:", read_only: bool = True, max_rows: int = 100) -> str
⋮----
"""
    Execute a SQL query against a SQLite database file or :memory:.

    Args:
        query: SQL statement to execute.
        db_path: Path to SQLite database file (defaults to ":memory:").
        read_only: Enforce read-only SELECT/PRAGMA/EXPLAIN/WITH queries (default True).
        max_rows: Maximum rows returned (default 100).

    Returns:
        JSON string with keys: success, result, error.
    """
⋮----
conn = sqlite3.connect(db_path, timeout=10.0)
⋮----
cur = conn.cursor()
⋮----
cols = [d[0] for d in cur.description]
rows = cur.fetchmany(max(1, min(int(max_rows), 1000)))
records = [dict(zip(cols, r, strict=False)) for r in rows]
````

## File: nexus_tools/tools/t36_capability_synthesizer.py
````python
"""
NEXUS AI v4.0 — Tool 36: Self-Healing Capability Synthesizer
Generates, validates, and hot-registers new Python tools whenever a capability is missing.
"""
⋮----
"""
    Self-heal by generating, validating, and registering a new Python tool for an unsupported task.

    Use this tool when: Existing tools cannot perform a requested task or fail due to a missing capability.

    Args:
        task: Clear description of the task/capability needed.
        failure_reason: Error or gap description explaining what is missing.

    Returns:
        JSON string with keys: success, result (including synthesized tool_name), error.
    """
⋮----
synth = get_capability_synthesizer()
registry = get_tool_registry()
⋮----
tools_list = ", ".join(registry.list_tools())
⋮----
async def _run()
⋮----
loop = asyncio.get_running_loop()
⋮----
loop = None
⋮----
res = pool.submit(lambda: asyncio.run(_run())).result(timeout=60)
⋮----
res = asyncio.run(_run())
````

## File: nexus_tools/tools/t41_security_recon.py
````python
"""
NEXUS AI v4.0 — Tool 41: Scope-Leashed Authorized Security Recon
Merged from OpenUltron (`server/bugbounty.py`).

Enforces strict in-scope / out-of-scope verification before touching any host.
Supports passive DNS, HTTP security-header auditing, Certificate Transparency
(`crt.sh`) / `subfinder` subdomain discovery, optional nuclei/sensitive probes
when authorized, and local Markdown report generation under APP_ROOT/bugbounty/.
"""
⋮----
logger = logging.getLogger("nexus.tool.security_recon")
⋮----
_DIR = APP_ROOT / "bugbounty"
_STATE = _DIR / "_state.json"
⋮----
_SEC_HEADERS = {
_SENSITIVE_PATHS = [
_SEV_ORDER = {"critical": 0, "high": 1, "medium": 2, "low": 3, "info": 4}
⋮----
def _slug(name: str) -> str
⋮----
def _normalize_host(target: str) -> str
⋮----
t = (target or "").strip()
host = urlsplit(t if "://" in t else "//" + t).hostname or ""
⋮----
def _match_pattern(host: str, pattern: str) -> bool
⋮----
pat = (pattern or "").strip().lower().rstrip(".")
⋮----
base = pat[2:]
⋮----
base = _normalize_host(pat) or pat
⋮----
def is_host_in_scope(host: str, session_data: Dict[str, Any]) -> Tuple[bool, str]
⋮----
"""Verify host matches in_scope and does NOT match out_of_scope (out_of_scope wins)."""
⋮----
def _active_name() -> Optional[str]
⋮----
def _load_program(program: str) -> Optional[Dict[str, Any]]
⋮----
f = _DIR / f"{_slug(program)}.json"
⋮----
def _save_program(data: Dict[str, Any]) -> None
⋮----
def _active_program() -> Optional[Dict[str, Any]]
⋮----
nm = _active_name()
⋮----
findings = data.setdefault("findings", [])
⋮----
def _probe_http(url: str) -> Optional[Dict[str, Any]]
⋮----
r = httpx.get(
⋮----
title = ""
m = re.search(r"<title[^>]*>(.*?)</title>", r.text[:20000], re.I | re.S)
⋮----
title = re.sub(r"\s+", " ", m.group(1)).strip()[:120]
⋮----
def _discover_subdomains(host: str, data: Dict[str, Any]) -> List[str]
⋮----
found: set[str] = set()
subfinder = shutil.which("subfinder")
⋮----
out = subprocess.run(
⋮----
r = httpx.get("https://crt.sh/", params={"q": f"%.{host}", "output": "json"}, timeout=25)
⋮----
nm = name.strip().lstrip("*.").lower()
⋮----
"""
    Authorized scope-leashed security recon & Markdown report tool.

    Args:
        action: "scope_set", "scope_show", "scope_list", "recon", "findings", "report"
        program: Program session name (required for scope_set).
        in_scope: Allowed host patterns, e.g. ["*.example.com", "api.example.com"].
        out_of_scope: Excluded host patterns (take precedence over in_scope).
        target: Host or URL to scan (refused if not in scope).
        deep: If True during recon, checks sensitive exposed paths (and nuclei if installed).
    """
act = (action or "").strip().lower()
⋮----
progs = [p.stem for p in _DIR.glob("*.json") if p.name != "_state.json"]
⋮----
data = _load_program(program) if program else _active_program()
⋮----
scopes = [s.strip() for s in (in_scope or []) if s.strip()]
⋮----
data = _load_program(program) or {"program": program.strip(), "created": time.time(), "findings": []}
⋮----
data = _active_program()
⋮----
host = _normalize_host(target)
⋮----
ips = sorted({ai[4][0] for ai in socket.getaddrinfo(host, None)})
⋮----
ips = []
res: Dict[str, Any] = {"host": host, "ips": ips, "deep": bool(deep)}
⋮----
probe = _probe_http(f"https://{host}") or _probe_http(f"http://{host}")
⋮----
exposed = []
⋮----
hit = _probe_http(f"https://{host}{path}")
⋮----
sorted_f = sorted(data.get("findings", []), key=lambda f: _SEV_ORDER.get(f.get("severity"), 9))
⋮----
findings = sorted(data.get("findings", []), key=lambda f: _SEV_ORDER.get(f.get("severity"), 9))
lines = [
⋮----
out_path = _DIR / f"{_slug(data['program'])}-report.md"
````

## File: nexus_tools/__init__.py
````python
"""
NEXUS AI v4.0 — Tools Subsystem Package Init
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Exports the tool registry, sandbox, synthesizer, and all 22 core tools.
"""
⋮----
__all__ = [
````

## File: nexus_tools/mcp_client.py
````python
"""
NEXUS AI v4.0 — Model Context Protocol (MCP) Client & Tool Bridge
Inspired by OpenJarvis MCP client/transport primitives.

Supports:
- JSON-RPC 2.0 over stdio subprocesses (`StdioTransport`)
- In-process transport for testing (`InProcessTransport`)
- Dynamic tool discovery (`tools/list`) and invocation (`tools/call`)
- Persistent server registry at APP_ROOT/mcp_servers.json
- Registering discovered MCP tools directly into NEXUS ToolRegistry
"""
⋮----
logger = logging.getLogger("nexus.mcp")
⋮----
class MCPError(RuntimeError)
⋮----
def __init__(self, code: int, message: str, data: Any = None) -> None
⋮----
class StdioTransport
⋮----
"""JSON-RPC 2.0 newline-delimited transport over subprocess stdin/stdout."""
⋮----
def _start(self) -> None
⋮----
merged_env = os.environ.copy()
⋮----
creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0
⋮----
def _read_loop(self) -> None
⋮----
line = line.strip()
⋮----
msg = json.loads(line)
⋮----
def send(self, payload: Dict[str, Any]) -> Dict[str, Any]
⋮----
req_id = payload.get("id")
⋮----
msg = self._queue.get(timeout=self._timeout)
⋮----
def send_notification(self, payload: Dict[str, Any]) -> None
⋮----
def close(self) -> None
⋮----
@dataclass
class MCPToolDescriptor
⋮----
name: str
description: str
input_schema: Dict[str, Any] = field(default_factory=dict)
⋮----
class MCPClient
⋮----
"""Minimal MCP client implementing initialize, tools/list, and tools/call."""
⋮----
def __init__(self, transport: Any) -> None
⋮----
def _call(self, method: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]
⋮----
req = {
resp = self._transport.send(req)
⋮----
err = resp["error"]
⋮----
def initialize(self) -> Dict[str, Any]
⋮----
res = self._call(
⋮----
def list_tools(self) -> List[MCPToolDescriptor]
⋮----
res = self._call("tools/list")
⋮----
def call_tool(self, name: str, arguments: Optional[Dict[str, Any]] = None) -> str
⋮----
res = self._call("tools/call", {"name": name, "arguments": arguments or {}})
content = res.get("content", [])
⋮----
parts = []
⋮----
class MCPManager
⋮----
"""Manages connected MCP servers and registers their tools into ToolRegistry."""
⋮----
def __init__(self, config_path: Optional[Path] = None) -> None
⋮----
transport = StdioTransport(command=command, env=env)
client = MCPClient(transport)
⋮----
tools = client.list_tools()
⋮----
old = self._clients.pop(name, None)
⋮----
registered: List[str] = []
⋮----
reg = get_tool_registry()
⋮----
tool_id = f"mcp_{name}_{desc.name}"
⋮----
def _make_fn(c: MCPClient, remote_name: str, t_desc: str, tid: str) -> Callable[..., str]
⋮----
def _fn(**kwargs: Any) -> str
⋮----
out = c.call_tool(remote_name, kwargs)
⋮----
registered = [t.name for t in tools]
⋮----
def list_servers(self) -> Dict[str, List[str]]
⋮----
items = list(self._clients.items())
out: Dict[str, List[str]] = {}
⋮----
def call_tool(self, server_name: str, tool_name: str, arguments: Optional[Dict[str, Any]] = None) -> str
⋮----
client = self._clients.get(server_name)
⋮----
def load_configured_servers(self) -> Dict[str, List[str]]
⋮----
cfg = json.loads(self._config_path.read_text(encoding="utf-8"))
⋮----
servers = cfg.get("mcpServers", cfg) if isinstance(cfg, dict) else {}
loaded: Dict[str, List[str]] = {}
⋮----
cmd = spec.get("command")
args = spec.get("args", [])
⋮----
full_cmd = [cmd] + [str(a) for a in args]
⋮----
full_cmd = [str(c) for c in cmd]
⋮----
def close_all(self) -> None
⋮----
clients = list(self._clients.values())
⋮----
data: Dict[str, Any] = {"mcpServers": {}}
⋮----
loaded = json.loads(self._config_path.read_text(encoding="utf-8"))
⋮----
data = loaded
servers = data.setdefault("mcpServers", {})
⋮----
@lru_cache(maxsize=1)
def get_mcp_manager() -> MCPManager
````

## File: nexus_tools/secure_sandbox.py
````python
"""NEXUS AI v4.0 — 3-Layer Secure Python Sandbox."""
⋮----
BANNED_IMPORTS = {
BANNED_ATTRS = {
BANNED_CALLS = {
⋮----
def ast_validate(code_str: str, max_nodes: int = 500) -> dict
⋮----
"""Validate Python source code AST against banned imports, attrs, and calls."""
⋮----
tree = ast.parse(code_str)
⋮----
class SecurityVisitor(ast.NodeVisitor)
⋮----
def __init__(self) -> None
⋮----
def visit(self, node: ast.AST) -> None
⋮----
top = alias.name.split(".")[0]
⋮----
top = (node.module or "").split(".")[0]
⋮----
attr = f".{node.attr}"
⋮----
visitor = SecurityVisitor()
⋮----
def run_in_subprocess(code_str: str, timeout: int = 30, max_memory_mb: int = 512) -> dict
⋮----
"""Execute validated Python code inside an isolated `-I -s` subprocess."""
⋮----
tmp_path = tmp.name
⋮----
proc = subprocess.run(
⋮----
def sandbox_execute(code_str: str, timeout=None, max_memory_mb=None) -> dict
⋮----
"""Validate AST and run code in an isolated subprocess."""
s = get_settings()
timeout = timeout or s.SANDBOX_TIMEOUT_SECONDS
max_memory_mb = max_memory_mb or s.SANDBOX_MAX_MEMORY_MB
validation = ast_validate(code_str)
⋮----
sub_result = run_in_subprocess(code_str, timeout, max_memory_mb)
````

## File: nexus_tools/tool_validator.py
````python
"""
NEXUS AI v4.0 — Per-tool Pydantic input validation schemas for all 22 tools.
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Provides input validation functions for tool parameters including:
- Path traversal prevention
- Command whitelist validation
- URL scheme validation
- Integer range validation
- String length/safety validation
"""
⋮----
logger = logging.getLogger("nexus.tools.validator")
⋮----
# ─── Constants ───────────────────────────────────────────────────────────────
⋮----
MAX_PATH_LENGTH: int = 4096
"""Maximum allowed path length."""
⋮----
MAX_COMMAND_LENGTH: int = 8192
"""Maximum allowed command string length."""
⋮----
MAX_URL_LENGTH: int = 8192
"""Maximum allowed URL length."""
⋮----
MAX_STRING_LENGTH: int = 100000
"""Maximum allowed string parameter length."""
⋮----
ALLOWED_URL_SCHEMES: Set[str] = {"http", "https"}
"""Only these URL schemes are allowed."""
⋮----
BANNED_PATH_PATTERNS: List[str] = [
"""Path patterns that indicate traversal or escape attempts."""
⋮----
BANNED_COMMAND_CHARS: Set[str] = {
"""Shell metacharacters that are banned in command strings."""
⋮----
# ─── Validation Functions ────────────────────────────────────────────────────
⋮----
def validate_path(path: str, allow_absolute: bool = False) -> str
⋮----
"""
    Validate and normalize a file system path.
    
    Checks for:
    - Path traversal (../etc/passwd)
    - Absolute path escapes
    - Length limits
    - Null bytes
    
    Args:
        path: The path string to validate.
        allow_absolute: If True, absolute paths are allowed.
                       If False, only relative paths are accepted.
    
    Returns:
        Normalized path string.
    
    Raises:
        ValueError: If the path is invalid or unsafe.
    """
⋮----
# Check for banned patterns
⋮----
# Normalize
⋮----
normalized = os.path.normpath(path)
⋮----
# Check for absolute path if not allowed
⋮----
"""
    Validate a shell command string.
    
    Checks for:
    - Command is in allowed list (if provided)
    - No shell metacharacters
    - Length limits
    - Null bytes
    
    Args:
        command: The command string to validate.
        allowed_commands: List of allowed command names.
                         If None, only basic safety checks are performed.
    
    Returns:
        The validated command string.
    
    Raises:
        ValueError: If the command is invalid or not allowed.
    """
⋮----
# Check for banned shell metacharacters
⋮----
# Check if command is in allowed list
⋮----
parts = shlex.split(command)
⋮----
def validate_url(url: str) -> str
⋮----
"""
    Validate a URL string.
    
    Checks for:
    - Valid URL format
    - Allowed scheme (http/https only)
    - No credentials in URL
    - Length limits
    
    Args:
        url: The URL string to validate.
    
    Returns:
        The validated URL string.
    
    Raises:
        ValueError: If the URL is invalid or unsafe.
    """
⋮----
parsed = urlparse(url)
⋮----
# Reject URLs with embedded credentials
⋮----
"""
    Validate an integer is within range.
    
    Args:
        value: The integer to validate.
        min_value: Minimum allowed value (inclusive).
        max_value: Maximum allowed value (inclusive).
        name: Name of the parameter for error messages.
    
    Returns:
        The validated integer.
    
    Raises:
        ValueError: If the integer is out of range.
    """
⋮----
"""
    Validate a string parameter.
    
    Args:
        value: The string to validate.
        min_length: Minimum length (inclusive).
        max_length: Maximum length (inclusive).
        name: Name of the parameter for error messages.
        allow_empty: If True, empty strings are allowed.
    
    Returns:
        The validated string.
    
    Raises:
        ValueError: If the string is invalid.
    """
⋮----
def validate_email(email: str) -> str
⋮----
"""
    Validate an email address format.
    
    Args:
        email: The email address to validate.
    
    Returns:
        The validated email address.
    
    Raises:
        ValueError: If the email is invalid.
    """
⋮----
# Basic email regex
pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
````

## File: nexus_ui/__init__.py
````python
"""
NEXUS AI v4.0 — UI Package Init
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Exports the CustomTkinter HUD, theme engine, animation engine,
notification manager, onboarding wizard, and DAG visualizer.
"""
⋮----
__all__ = [
````

## File: nexus_ui/notification_manager.py
````python
"""
NEXUS AI v4.0 — System tray + in-app toast notification manager.
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Provides cross-platform desktop notifications via plyer,
with in-app toast fallback when native notifications are unavailable.
"""
⋮----
logger = logging.getLogger("nexus.ui.notifications")
⋮----
class NotificationPriority(Enum)
⋮----
"""Notification priority levels."""
LOW = "low"
NORMAL = "normal"
HIGH = "high"
CRITICAL = "critical"
⋮----
@dataclass
class Notification
⋮----
"""A notification to be displayed."""
title: str
message: str
priority: NotificationPriority = NotificationPriority.NORMAL
timeout_ms: int = 5000
sound: Optional[str] = None
callback: Optional[Callable[[], None]] = None
timestamp: float = field(default_factory=time.time)
⋮----
class NotificationManager
⋮----
"""
    Manages desktop and in-app notifications.
    
    Uses plyer for native notifications when available.
    Falls back to in-app toast display when native is unavailable.
    All notifications are queued and displayed on the UI thread.
    """
⋮----
def __init__(self)
⋮----
# Try to initialize plyer
⋮----
def set_toast_callback(self, callback: Callable[[Notification], None]) -> None
⋮----
"""
        Set callback for in-app toast display.
        
        Args:
            callback: Function that receives a Notification and displays it in the UI.
        """
⋮----
"""
        Send a notification.
        
        Attempts native notification first, falls back to in-app toast.
        
        Args:
            title: Notification title.
            message: Notification body text.
            priority: Priority level.
            timeout_ms: Display duration in milliseconds.
            sound: Optional sound file name to play.
            callback: Optional callback when notification is clicked.
        """
notification = Notification(
⋮----
# Try native notification
⋮----
# Fall back to in-app toast
⋮----
def process_queue(self) -> None
⋮----
"""Process pending notifications (call from UI thread)."""
⋮----
notification = self._notification_queue.get_nowait()
⋮----
def notify_success(self, message: str, title: str = "Success") -> None
⋮----
"""Send a success notification."""
⋮----
def notify_error(self, message: str, title: str = "Error") -> None
⋮----
"""Send an error notification."""
⋮----
def notify_warning(self, message: str, title: str = "Warning") -> None
⋮----
"""Send a warning notification."""
⋮----
def notify_info(self, message: str, title: str = "NEXUS AI") -> None
⋮----
"""Send an info notification."""
⋮----
@lru_cache(maxsize=1)
def get_notification_manager() -> NotificationManager
⋮----
"""
    Return the singleton NotificationManager instance.
    
    Returns:
        NotificationManager: The singleton notification manager.
    """
````

## File: .env.example
````
# NEXUS AI v4.0 - Environment Variables (Local-First / Ollama Primary)
# Copy this to ~/.nexus_ai/.env and customize

# ── LLM Primary: Ollama (Local, Free, Unlimited) ──────────────────────────────
# Install: curl -fsSL https://ollama.ai/install.sh | sh
# Then: ollama pull llama3.2:3b-instruct-q4_K_M
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3.2:3b-instruct-q4_K_M
OLLAMA_INTENT_MODEL=tinyllama:1.1b-chat-v1-q4_K_M

# ── LLM Fallback: Groq (Cloud, Rate-Limited, Optional) ────────────────────────
# Get free key at: https://console.groq.com
# Only needed if you want cloud fallback when Ollama is unavailable
# GROQ_API_KEY=gsk_your_key_here

# ── LLM Fallback: OpenAI (Cloud, Paid, Optional) ──────────────────────────────
# Get key at: https://platform.openai.com/api-keys
# OPENAI_API_KEY=sk_your_key_here

# ── Audio / Voice ──────────────────────────────────────────────────────────────
# Porcupine wake word (optional): https://console.picovoice.ai
# PORCUPINE_ACCESS_KEY=your_key_here
WAKE_WORDS=nexus,jarvis

# ── UI / Window ────────────────────────────────────────────────────────────────
UI_THEME=dark_platinum
WINDOW_WIDTH=1400
WINDOW_HEIGHT=900

# ── Performance (tune for your hardware) ───────────────────────────────────────
PARALLEL_TOOL_WORKERS=3
UI_PARTICLE_COUNT=60
UI_ANIMATION_FPS=60

# ── Unlimited Tokens (Groq Cloud) ──────────────────────────────────────────────
# Set these to maximum for unlimited-like token generation with Groq API
# Get free key at: https://console.groq.com
GROQ_API_KEY=gsk_your_key_here
LLM_MAX_TOKENS=32768
LLM_REQUEST_TIMEOUT=300
GROQ_REQUESTS_PER_MINUTE=1000
CIRCUIT_BREAKER_FAILURES=10
AGENT_MAX_ITERATIONS=50
AGENT_MAX_RETRIES=10

# ── Sandbox ────────────────────────────────────────────────────────────────────
SANDBOX_TIMEOUT_SECONDS=30
SANDBOX_MAX_MEMORY_MB=512
````

## File: .pre-commit-config.yaml
````yaml
# NEXUS AI v4.0 — Pre-commit hooks
# ──────────────────────────────────────────────────────────
# LAW L1: THIRD_PARTY_NOTICES.md auto-generated on every
# release tag. This hook runs pip-licenses on every commit
# and warns if THIRD_PARTY_NOTICES.md is stale.
# ──────────────────────────────────────────────────────────

repos:
  - repo: https://github.com/pre-commit/pre-commit-hooks
    rev: v4.6.0
    hooks:
      - id: trailing-whitespace
        args: [--markdown-linebreak-ext=md]
      - id: end-of-file-fixer
      - id: check-yaml
      - id: check-added-large-files
        args: ["--maxkb=500"]
      - id: check-merge-conflict
      - id: detect-private-key
        exclude: |
          (?x)^(
            extras/cloud_saas/tests/test_billing.py|
            extras/cloud_saas/tests/test_license_issuer.py|
            extras/cloud_saas/nexus_billing/license_manager.py
          )$

  - repo: https://github.com/psf/black
    rev: 24.4.2
    hooks:
      - id: black
        language_version: python3.12

  - repo: https://github.com/pycqa/isort
    rev: 5.13.2
    hooks:
      - id: isort
        args: ["--profile", "black"]

  - repo: https://github.com/pycqa/flake8
    rev: 7.1.0
    hooks:
      - id: flake8
        args: ["--max-line-length=100", "--extend-ignore=E203,W503"]
        additional_dependencies: [flake8-docstrings]

  # ── LAW L1: THIRD_PARTY_NOTICES.md auto-generation ──────
  - repo: local
    hooks:
      - id: third-party-notices
        name: Check THIRD_PARTY_NOTICES.md is up to date
        description: >
          Runs pip-licenses and regenerates THIRD_PARTY_NOTICES.md.
          Fails if the file is out of date — run `pip install pip-licenses`
          and commit the updated file.
        entry: python -c "
import json, subprocess, sys
try:
    result = subprocess.run(
        ['pip-licenses', '--format=json', '--with-license-file', '--no-license-path'],
        capture_output=True, text=True, timeout=30
    )
    if result.returncode != 0:
        print('pip-licenses failed — install with: pip install pip-licenses')
        sys.exit(1)
    packages = json.loads(result.stdout)
    lines = ['# NEXUS AI — Third-Party Notices',
             '# Auto-generated by pre-commit hook — do not edit manually.',
             '# Regenerate with: pip-licenses --format=json > THIRD_PARTY_NOTICES.md',
             f'# Generated: {__import__(\"datetime\").datetime.now().strftime(\"%Y-%m-%d %H:%M:%S\")}',
             '']
    copyleft = []
    for pkg in sorted(packages, key=lambda p: p.get('Name', '')):
        name = pkg.get('Name', 'Unknown')
        version = pkg.get('Version', '?')
        license_name = pkg.get('License', 'Unknown')
        if license_name.upper() in ('GPL', 'GPL-2.0', 'GPL-3.0', 'AGPL', 'AGPL-3.0'):
            copyleft.append(name)
        lines.append(f'## {name} ({version})')
        lines.append(f'License: {license_name}')
        lines.append('')
    if copyleft:
        print(f'WARNING: Copyleft licenses found: {', '.join(copyleft)}')
        print('These require explicit review before release (Section 1.3).')
    print('\\n'.join(lines))
    sys.exit(0)
except FileNotFoundError:
    print('pip-licenses not installed — skipping THIRD_PARTY_NOTICES check')
    print('Install with: pip install pip-licenses')
    sys.exit(0)
"
        language: system
        pass_filenames: false
        always_run: true
````

## File: nexus.toml
````toml
# NEXUS AI Declarative Runtime Specification (OpenJarvis 5 Primitives)
# Validated by nexus_config.runtime_spec.NexusRuntimeSpec

[intelligence]
routing_policy = "auto"
fast_model = "qwen3.5:2b"
deep_model = "qwen3.5:4b"
vision_model = "qwen2.5vl:3b"
intent_model = "tinyllama:1.1b-chat-v1-q4_K_M"
temperature = 0.1
max_tokens = 8192
fallback_order = ["ollama", "llamacpp", "groq", "nvidia_nim", "openrouter"]

[engine]
default = "ollama"
ollama_url = "http://localhost:11434"
llamacpp_url = "http://127.0.0.1:8080"
request_timeout_s = 120
max_concurrent_requests = 2

[agents]
default_agent = "orchestrator"
max_recursion_depth = 3
max_dag_nodes = 20
max_debug_retries = 3
ui_serialization_lock = true
approval_mode = "balanced"

[tools_and_memory.tools]
retrieval_top_k = 6
always_on_tools = ["think", "file_manager", "run_system_command", "open_application", "web_search", "approval_guard"]
sandbox_enabled = true
parallel_tool_workers = 3

[tools_and_memory.memory]
vector_store = "chromadb"
bm25_enabled = true
hybrid_rrf_k = 60
injection_results = 5
max_tokens = 500
working_memory_turns = 20

[tools_and_memory.audio]
stt_backend = "faster_whisper"
stt_model = "base.en"
tts_backend = "edge_tts"
tts_voice = "NEXUS_PRIME"
tts_fallback = "sapi5"
barge_in_enabled = true
wake_word_enabled = true
keyless_wake_word_enabled = false
wake_words = ["nexus", "jarvis"]
hold_to_talk_enabled = true
hold_to_talk_hotkey = "right_alt"

[tools_and_memory.ui]
mode = "web"
theme = "jarvis"
ws_host = "127.0.0.1"
ws_port = 8765
stealth_mode = false
serve_host = "127.0.0.1"
serve_port = 8787

[learning]
skills_dir = "~/.nexus_ai/skills"
skill_discovery_enabled = true
adaptive_playbook_enabled = true
eval_gated_promotion = true
min_trace_frequency = 3

[persona]
name = "NEXUS"
style = "witty_warm"
humor_level = 0.7
warmth_level = 0.8
jester_banter = true

[privacy]
local_first = true
scrub_secrets_before_cloud = true
vision_privacy_gate = "block_cloud"
telemetry_enabled = true
audit_log_max_bytes = 10485760
````

## File: setup.py
````python
"""NEXUS AI v4.0 — Setuptools compatibility shim (configured via pyproject.toml)."""
````

## File: verify_ollama.py
````python
#!/usr/bin/env python3
"""
NEXUS AI v4.0 — Ollama Local Setup Verification
Checks Docker, models, and connection before startup
"""
⋮----
def check_docker()
⋮----
"""Verify Docker daemon is running"""
⋮----
result = subprocess.run(['docker', 'ps'], capture_output=True, timeout=5)
⋮----
def check_ollama_container()
⋮----
"""Check if Ollama container is running"""
⋮----
result = subprocess.run(
⋮----
def check_ollama_api()
⋮----
"""Verify Ollama API is responding"""
max_retries = 30
retry_count = 0
⋮----
response = requests.get('http://localhost:11434/api/tags', timeout=5)
⋮----
def get_available_models()
⋮----
"""List downloaded models"""
⋮----
data = response.json()
models = data.get('models', [])
⋮----
def main()
⋮----
# Check Docker
⋮----
# Check Ollama container
⋮----
# Check Ollama API
⋮----
# List models
⋮----
models = get_available_models()
⋮----
success = main()
````

## File: frontend/src/components/RingHUD.tsx
````typescript
import { useEffect, useRef, useState } from 'react'
⋮----
import {
  EffectComposer,
  RenderPass,
  EffectPass,
  BloomEffect,
} from 'postprocessing'
import type { Config, State } from '../types'
import { DEFAULT_CONFIG, DEFAULT_STATES } from '../config/hud.config'
⋮----
interface RingHUDProps {
  state: State
  audioLevel: number
  audioBins: number[]
  config?: Partial<Config>
  onRingClick?: () => void
}
⋮----
// Live props ref so the animation loop always sees current values
⋮----
// rings
⋮----
// core sphere
⋮----
// particles (burst pool)
⋮----
const spawnBurst = () =>
⋮----
const handleResize = () =>
⋮----
const animate = () =>
⋮----
// eslint-disable-next-line react-hooks/exhaustive-deps
⋮----
onClick=
⋮----
onMouseLeave={() =>
⋮----
y1=
⋮----
y2=
````

## File: frontend/src/index.css
````css
html, body, #app {
⋮----
body {
⋮----
* {
⋮----
.nexus-scroll::-webkit-scrollbar {
⋮----
.nexus-scroll::-webkit-scrollbar-track {
⋮----
.nexus-scroll::-webkit-scrollbar-thumb {
⋮----
@keyframes micPulse {
⋮----
/* ── Subtitle Stage ─────────────────────────────────────────────────── */
⋮----
.subtitle-stage {
⋮----
.subtitle-heard {
⋮----
.subtitle-box {
⋮----
.subtitle-box.subtitle-speaking {
⋮----
.subtitle-status {
⋮----
/* ── Voice Dock ─────────────────────────────────────────────────────── */
⋮----
.voice-dock {
⋮----
.voice-btn {
⋮----
.voice-btn:hover {
⋮----
@keyframes subtitleGlow {
````

## File: nexus_brain/__init__.py
````python
"""NEXUS AI v4.0 — Brain package public exports."""
⋮----
__all__ = [
⋮----
_EXPORT_MAP = {
⋮----
def __getattr__(name: str) -> Any
⋮----
target = _EXPORT_MAP.get(name)
⋮----
module = importlib.import_module(module_name)
value = getattr(module, attr_name)
````

## File: nexus_brain/app_tracker.py
````python
"""
NEXUS AI v4.0 — Privacy-Preserving Windows App Usage Tracker
Merged from OpenUltron (`server/app_tracker.py`).

Samples the active foreground executable every 5s when the user is active
(idle limit: 120s via Win32 GetLastInputInfo). Never stores window titles so
private document names or email subjects are never leaked.
"""
⋮----
logger = logging.getLogger("nexus.app_tracker")
⋮----
DB_PATH = APP_ROOT / "db" / "app_usage.db"
INTERVAL_S = 5
IDLE_LIMIT_S = 120
⋮----
FRIENDLY_APP_NAMES: Dict[str, str] = {
⋮----
_IGNORE_EXES = {
⋮----
_started = False
_lock = threading.Lock()
_stop_event = threading.Event()
_current = ""
⋮----
def _connect(db_path: Optional[Path] = None) -> sqlite3.Connection
⋮----
p = Path(db_path) if db_path else DB_PATH
⋮----
con = sqlite3.connect(str(p), timeout=10, check_same_thread=False)
⋮----
def foreground_app_name() -> Optional[str]
⋮----
"""Return friendly name of active foreground app (Windows), or None if idle/ignored."""
⋮----
user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32
⋮----
class LASTINPUTINFO(ctypes.Structure)
⋮----
_fields_ = [("cbSize", w.UINT), ("dwTime", w.DWORD)]
⋮----
info = LASTINPUTINFO(cbSize=ctypes.sizeof(LASTINPUTINFO))
⋮----
idle_ms = (kernel32.GetTickCount() - info.dwTime) & 0xFFFFFFFF
⋮----
hwnd = user32.GetForegroundWindow()
⋮----
pid = w.DWORD()
⋮----
exe = psutil.Process(pid.value).name()
⋮----
key = exe.lower().removesuffix(".exe")
⋮----
def _sample_loop(stop_event: Optional[threading.Event] = None) -> None
⋮----
ev = stop_event or _stop_event
con = _connect()
⋮----
app = foreground_app_name()
_current = app or ""
⋮----
def start() -> None
⋮----
"""Start the background foreground app sampler once (Windows only)."""
⋮----
_started = True
⋮----
def stop() -> None
⋮----
"""Stop the background foreground app sampler."""
⋮----
class AppTracker
⋮----
"""Lifecycle & query wrapper around the foreground app SQLite sampler."""
⋮----
def __init__(self, db_path: Optional[Path] = None) -> None
⋮----
def start(self) -> None
⋮----
def stop(self) -> None
⋮----
def summary(self, days: int = 1, top: int = 12) -> List[Dict[str, Any]]
⋮----
"""Return aggregated foreground app usage `[{'app': ..., 'seconds': ...}]` over *days*."""
n_days = max(1, min(int(days or 1), 90))
since = (date.today() - timedelta(days=n_days - 1)).isoformat()
con = _connect(self._db_path)
⋮----
rows = con.execute(
⋮----
@lru_cache(maxsize=1)
def get_app_tracker() -> AppTracker
⋮----
"""Return the singleton AppTracker instance."""
⋮----
def record_sample(app_name: str, seconds: int = INTERVAL_S, day: Optional[date] = None, db_path: Optional[Path] = None) -> None
⋮----
"""Record a foreground app sample explicitly (used for testing/manual hooks)."""
d = (day or date.today()).isoformat()
⋮----
def usage(day: str = "today", top: int = 10, db_path: Optional[Path] = None) -> Dict[str, Any]
⋮----
"""Return per-app usage minutes for 'today', 'yesterday', or YYYY-MM-DD."""
raw = str(day or "today").lower().strip()
d = {"today": date.today(), "yesterday": date.today() - timedelta(days=1)}.get(raw)
⋮----
d = date.fromisoformat(raw)
⋮----
d = date.today()
⋮----
con = _connect(db_path)
````

## File: nexus_brain/approval_store.py
````python
"""
NEXUS AI v4.0 — SQLite Proactive Action Approval Store & Permission Memory
Merged from OpenUltron (`tools/approval_store.py`, `tools/proactive_tools.py`).

Tracks proposed autonomous/risky actions across tiers (`trivial`, `low`, `medium`, `high`),
remembers `always_approve` / `always_deny` permission patterns, and parses shorthand
user confirmation messages (`yes <id>`, `always yes <id>`, `no all`).
"""
⋮----
DECISION_ALWAYS_APPROVE = "always_approve"
DECISION_ALWAYS_DENY = "always_deny"
DECISION_ASK = "ask"
⋮----
STATUS_PENDING = "pending"
STATUS_APPROVED = "approved"
STATUS_DENIED = "denied"
STATUS_EXPIRED = "expired"
STATUS_EXECUTED = "executed"
⋮----
TIER_TRIVIAL = "trivial"
TIER_LOW = "low"
TIER_MEDIUM = "medium"
TIER_HIGH = "high"
⋮----
@dataclass
class PendingAction
⋮----
id: str
action_type: str
description: str
payload: Dict[str, Any]
permission_key: str
tier: str
status: str = STATUS_PENDING
created_at: str = ""
expires_at: str = ""
notification_sent: bool = False
decision_at: Optional[str] = None
⋮----
@classmethod
    def from_row(cls, row: tuple) -> "PendingAction"
⋮----
@dataclass
class PermissionRule
⋮----
decision: str
times_approved: int = 0
times_denied: int = 0
last_updated: str = ""
notes: str = ""
⋮----
@classmethod
    def from_row(cls, row: tuple) -> "PermissionRule"
⋮----
class ApprovalStore
⋮----
"""SQLite store for pending confirmations and permission memory."""
⋮----
def __init__(self, db_path: Optional[str] = None) -> None
⋮----
p = Path(db_path) if db_path else (APP_ROOT / "db" / "approvals.db")
⋮----
def _create_tables(self) -> None
⋮----
now = datetime.now(timezone.utc)
rule = self.get_permission(permission_key)
initial_status = STATUS_PENDING
⋮----
initial_status = STATUS_APPROVED
⋮----
initial_status = STATUS_DENIED
⋮----
act = PendingAction(
⋮----
def get_action(self, action_id: str) -> Optional[PendingAction]
⋮----
row = self._conn.execute(
⋮----
def list_pending(self) -> List[PendingAction]
⋮----
now = datetime.now(timezone.utc).isoformat()
⋮----
rows = self._conn.execute(
⋮----
def update_payload(self, action_id: str, payload: Dict[str, Any]) -> bool
⋮----
"""Edit the proposed payload of a pending action before approval."""
⋮----
cur = self._conn.execute(
⋮----
def update_status(self, action_id: str, status: str) -> None
⋮----
def expire_stale(self) -> int
⋮----
def get_permission(self, permission_key: str) -> Optional[PermissionRule]
⋮----
existing = self.get_permission(permission_key)
⋮----
ta = existing.times_approved + (1 if approved else 0)
td = existing.times_denied + (0 if approved else 1)
⋮----
act = self.get_action(action_id)
⋮----
new_status = STATUS_APPROVED if approved else STATUS_DENIED
⋮----
def parse_response(self, text: str) -> List[Tuple[str, str]]
⋮----
"""Parse messages like 'yes <id>', 'always yes <id>', 'yes all', 'no all'."""
raw = (text or "").strip().lower()
outcomes: List[Tuple[str, str]] = []
⋮----
m = re.match(r"^(?:(always)\s+)?(yes|approve|ok|no|deny|cancel)\s+([a-f0-9]{6,16})$", raw)
⋮----
m = re.match(r"^([a-f0-9]{6,16})\s+(?:(always)\s+)?(yes|approve|ok|no|deny|cancel)$", raw)
⋮----
approved = verb in ("yes", "approve", "ok")
updated = self.record_decision(aid, approved, remember=bool(always))
⋮----
def close(self) -> None
⋮----
@lru_cache(maxsize=1)
def get_approval_store() -> ApprovalStore
````

## File: nexus_brain/events.py
````python
"""
NEXUS AI v4.0 — Typed event bus for backend↔UI communication.
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

All events are typed dataclasses. The UI subscribes ONLY to:
  - AssistantTextDelta / AssistantTextFinal (for chat rendering)
  - UIStateChange (idle/listening/thinking/speaking/error)
  - ToolProgress (optional, for DAG visualization)

ToolCall, ToolResult, Trace, Error go ONLY to audit/debug log — NEVER to chat.
"""
⋮----
logger = logging.getLogger("nexus.events")
⋮----
class EventType(str, Enum)
⋮----
# Chat rendering (UI sees these)
ASSISTANT_TEXT_DELTA = "assistant_text_delta"
ASSISTANT_TEXT_FINAL = "assistant_text_final"
USER_MESSAGE = "user_message"
⋮----
# UI state (UI sees these)
UI_STATE_CHANGE = "ui_state_change"
TOOL_PROGRESS = "tool_progress"
⋮----
# Backend-only (audit/debug log only)
TOOL_CALL = "tool_call"
TOOL_RESULT = "tool_result"
TRACE = "trace"
ERROR = "error"
AGENT_THINKING = "agent_thinking"
MEMORY_RETRIEVAL = "memory_retrieval"
LLM_REQUEST = "llm_request"
LLM_RESPONSE = "llm_response"
⋮----
class UIState(str, Enum)
⋮----
IDLE = "idle"
LISTENING = "listening"
THINKING = "thinking"
SPEAKING = "speaking"
⋮----
@dataclass
class BaseEvent
⋮----
"""Base class for all events."""
event_type: EventType = field(default=EventType.TRACE)
request_id: str = field(default_factory=lambda: uuid4().hex[:12])
timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
metadata: Dict[str, Any] = field(default_factory=dict)
⋮----
# ── Chat Events (UI RENDERED) ────────────────────────────────────────────────
⋮----
@dataclass
class AssistantTextDelta(BaseEvent)
⋮----
"""Streaming text chunk from response AI."""
content: str = ""
is_first: bool = False
⋮----
def __post_init__(self)
⋮----
@dataclass
class AssistantTextFinal(BaseEvent)
⋮----
"""Final complete response from response AI."""
⋮----
intent: str = ""
⋮----
@dataclass
class UserMessage(BaseEvent)
⋮----
"""User message (typed or transcribed)."""
⋮----
source: str = "text"  # "text" | "voice"
⋮----
# ── UI State Events (UI RENDERED) ────────────────────────────────────────────
⋮----
@dataclass
class UIStateChange(BaseEvent)
⋮----
"""UI state transition for HUD/overlay."""
state: UIState = UIState.IDLE
detail: str = ""
⋮----
@dataclass
class ToolProgress(BaseEvent)
⋮----
"""Tool execution progress for DAG visualization."""
tool_name: str = ""
status: str = "pending"  # "pending" | "running" | "success" | "failed" | "skipped"
progress: float = 0.0
message: str = ""
⋮----
# ── Backend-Only Events (AUDIT LOG ONLY - NEVER TO CHAT) ─────────────────────
⋮----
@dataclass
class ToolCall(BaseEvent)
⋮----
"""Tool invocation (backend only)."""
⋮----
arguments: Dict[str, Any] = field(default_factory=dict)
is_ui: bool = False
⋮----
@dataclass
class ToolResult(BaseEvent)
⋮----
"""Tool execution result (backend only)."""
⋮----
success: bool = False
result: Any = None
error: Optional[str] = None
duration_ms: float = 0.0
verified: bool = False
verification_detail: str = ""
⋮----
@dataclass
class Trace(BaseEvent)
⋮----
"""Internal trace/debug event (backend only)."""
⋮----
level: str = "debug"  # debug | info | warning
component: str = ""
⋮----
@dataclass
class ErrorEvent(BaseEvent)
⋮----
"""Error event (backend only)."""
error: str = ""
⋮----
recoverable: bool = True
user_message: str = ""
⋮----
@dataclass
class AgentThinking(BaseEvent)
⋮----
"""Agent reasoning step (backend only)."""
step: str = ""
⋮----
@dataclass
class MemoryRetrieval(BaseEvent)
⋮----
"""Memory retrieval event (backend only)."""
query: str = ""
collections: List[str] = field(default_factory=list)
result_count: int = 0
⋮----
@dataclass
class LLMRequest(BaseEvent)
⋮----
"""LLM request sent (backend only)."""
model: str = ""
provider: str = ""
role: str = ""
messages_count: int = 0
estimated_tokens: int = 0
⋮----
@dataclass
class LLMResponse(BaseEvent)
⋮----
"""LLM response received (backend only)."""
⋮----
tokens_in: int = 0
tokens_out: int = 0
⋮----
streamed: bool = False
⋮----
# ── Event Bus ────────────────────────────────────────────────────────────────
⋮----
EventHandler = Callable[[BaseEvent], Awaitable[None]]
⋮----
class EventBus
⋮----
"""
    Typed event bus with sync and async subscription.
    
    Separates UI events (delivered to UI queue) from backend events
    (delivered to audit log only).
    """
⋮----
UI_EVENT_TYPES = {
⋮----
BACKEND_EVENT_TYPES = {
⋮----
def __init__(self)
⋮----
def set_queues(self, ui_queue: asyncio.Queue, audit_queue: asyncio.Queue) -> None
⋮----
def subscribe(self, event_type: EventType, handler: EventHandler) -> None
⋮----
handlers = self._subscribers.setdefault(event_type, [])
⋮----
def unsubscribe(self, event_type: EventType, handler: EventHandler) -> bool
⋮----
handlers = self._subscribers.get(event_type)
⋮----
def subscribe_all(self, handler: EventHandler) -> None
⋮----
def unsubscribe_all(self, handler: EventHandler) -> bool
⋮----
async def emit(self, event: BaseEvent) -> None
⋮----
"""Emit event to all subscribers and appropriate queues."""
# Type-specific handlers
⋮----
# Wildcard handlers
⋮----
# Route to queues
⋮----
def emit_sync(self, event: BaseEvent) -> None
⋮----
"""Emit event synchronously (for non-async contexts)."""
⋮----
# Global event bus instance
_event_bus: Optional[EventBus] = None
⋮----
def get_event_bus() -> EventBus
⋮----
_event_bus = EventBus()
⋮----
def set_event_bus(bus: EventBus) -> None
⋮----
_event_bus = bus
⋮----
# Convenience emitters
async def emit_ui_text_delta(request_id: str, content: str, is_first: bool = False) -> None
⋮----
async def emit_ui_text_final(request_id: str, content: str, intent: str = "") -> None
⋮----
async def emit_ui_state(state: UIState, detail: str = "", request_id: str = "") -> None
⋮----
async def emit_user_message(request_id: str, content: str, source: str = "text") -> None
⋮----
async def emit_tool_call(request_id: str, tool_name: str, arguments: Dict[str, Any], is_ui: bool = False) -> None
⋮----
async def emit_trace(request_id: str, message: str, level: str = "debug", component: str = "") -> None
````

## File: nexus_brain/intent_classifier.py
````python
"""
NEXUS AI v4.0 — Intent pre-classification via Groq voice model.

Uses the lightweight Groq voice model (llama-3.1-8b-instant) for fast,
cheap intent classification. Rule-based pre-filter handles ~30% of requests
at zero cost.

Classification prompt: ~50 tokens in, ~5 tokens out, cost ≈ $0.000001.
"""
⋮----
logger = logging.getLogger("nexus.classifier")
⋮----
# ─── Intent Categories ────────────────────────────────────────────────────────
⋮----
INTENT_DESCRIPTIONS: Dict[str, str] = {
⋮----
# ─── Classification Result ────────────────────────────────────────────────────
⋮----
@dataclass
class ClassificationResult
⋮----
"""
    Result of intent classification.
    
    Fields:
        intent: The classified intent route.
        confidence: Confidence score (0.0-1.0) from the local model.
        reasoning: One-sentence explanation from the classifier.
        latency_ms: Wall-clock time for classification.
        model_used: Which model performed the classification.
        needs_full_agent: True if this request requires the full Groq 70B agent.
    """
intent: AgentRoute
confidence: float
reasoning: str
latency_ms: float
model_used: str
needs_full_agent: bool
⋮----
def to_dict(self) -> Dict[str, Any]
⋮----
# ─── Rule-Based Pre-Filter (zero-cost for obvious cases) ──────────────────────
⋮----
# Patterns that immediately classify as simple_command (no LLM call needed)
_SIMPLE_COMMAND_PATTERNS: List[str] = [
⋮----
# Patterns that immediately classify as ui_automation
_UI_AUTOMATION_PATTERNS: List[str] = [
⋮----
# Patterns that immediately classify as chat
_CHAT_PATTERNS: List[str] = [
⋮----
# Patterns that clearly require capability synthesis
_SYNTHESIS_PATTERNS: List[str] = [
⋮----
"can you [^ ]+ that you can't",  # partial
⋮----
def _rule_based_classify(text: str) -> Optional[AgentRoute]
⋮----
"""
    Attempt to classify using regex patterns before calling the LLM.
    
    This is free (zero token cost) and handles ~30% of all requests.
    
    Args:
        text: The user's input text (lowercased).
    
    Returns:
        AgentRoute if matched by rules, None if ambiguous.
    """
text_lower = text.lower().strip()
⋮----
# Check synthesis patterns (highest priority — safety)
⋮----
# Check simple command patterns
⋮----
# Check UI automation patterns
⋮----
# Check chat patterns
⋮----
return None  # Ambiguous — must use LLM
⋮----
# ─── LLM-Based Classifier ─────────────────────────────────────────────────────
⋮----
CLASSIFICATION_PROMPT = """You are NEXUS AI's intent classifier. Your ONLY job is to classify the user's request into ONE category.
⋮----
class IntentClassifier
⋮----
"""
    Two-stage intent classifier: rule-based pre-filter → Groq voice model.

    Uses the lightweight Groq voice model (llama-3.1-8b-instant) for fast,
    cheap intent classification when rules don't match.

    Usage:
        classifier = get_intent_classifier()
        result = await classifier.classify("Open VS Code")
        if result.needs_full_agent:
            # Route to planner agent
        else:
            # Route to local action
    """
⋮----
def __init__(self)
⋮----
self._llm_router = None  # Lazy import to avoid circular deps
⋮----
def _get_llm_router(self)
⋮----
async def classify(self, user_input: str) -> ClassificationResult
⋮----
"""
        Classify a user request into an intent category.

        Two-stage pipeline:
        1. Rule-based pre-filter (zero cost, ~0.01ms)
        2. If ambiguous → Groq voice model call (~100ms)

        Args:
            user_input: The raw user message.

        Returns:
            ClassificationResult with intent, confidence, and routing hint.
        """
start = time.perf_counter()
⋮----
# Stage 1: Rule-based pre-filter
rule_match = _rule_based_classify(user_input)
⋮----
latency = (time.perf_counter() - start) * 1000
⋮----
# Stage 2: Groq voice model classification
⋮----
prompt = CLASSIFICATION_PROMPT.format(user_input=user_input[:500])
router = self._get_llm_router()
⋮----
response = await router.generate(
⋮----
content = response.content.strip()
⋮----
# Parse JSON response
result = self._parse_response(content)
⋮----
"""
        Classify multiple inputs in parallel.
        
        Args:
            inputs: List of user request strings.
        
        Returns:
            List of ClassificationResult in the same order.
        """
tasks = [self.classify(inp) for inp in inputs]
⋮----
def _parse_response(self, content: str) -> Dict[str, Any]
⋮----
"""
        Parse the LLM's JSON response, handling common formatting issues.
        
        Args:
            content: Raw response string (may have markdown, extra text, etc.)
        
        Returns:
            Dict with "intent", "confidence", "reasoning" keys.
        """
# Strip markdown code fences
⋮----
# Extract JSON from between code fences
parts = content.split("```")
⋮----
part = part.strip()
⋮----
content = part
⋮----
content = part[part.index("{"):]
⋮----
# Strip leading/trailing whitespace
content = content.strip()
⋮----
# Try to find JSON object boundaries
start_idx = content.find("{")
end_idx = content.rfind("}") + 1
⋮----
content = content[start_idx:end_idx]
⋮----
result = json.loads(content)
⋮----
# Fallback: try to extract fields manually
result = self._fallback_parse(content)
⋮----
# Validate intent
valid_intents = {"simple_command", "complex_task", "ui_automation", "capability_synthesis", "chat", "clarify"}
intent = result.get("intent", "clarify")
⋮----
def _fallback_parse(self, text: str) -> Dict[str, Any]
⋮----
"""
        Fallback parser for when JSON parsing fails.
        
        Uses simple string matching to extract intent, confidence, reasoning.
        """
result: Dict[str, Any] = {"intent": "clarify", "confidence": 0.3, "reasoning": "Parse fallback"}
⋮----
# Look for intent
⋮----
# Look for confidence
⋮----
conf_match = re.search(r"confidence[\":\s]+([0-9.]+)", text.lower())
⋮----
# Look for reasoning
reasoning_match = re.search(r"reasoning[\":\s]+([^\"]+)", text)
⋮----
async def close(self) -> None
⋮----
"""No-op — Groq client is managed by LLMRouter."""
⋮----
@lru_cache(maxsize=1)
def get_intent_classifier() -> IntentClassifier
⋮----
"""
    Return the singleton IntentClassifier instance.
    
    Returns:
        IntentClassifier: The singleton classifier instance.
    """
````

## File: nexus_brain/loop_guard.py
````python
"""
NEXUS AI v4.0 — Agent Loop Guard
Inspired by OpenJarvis LoopGuard.

Detects and breaks degenerate tool-calling loops:
  1. Identical-call repetition (SHA-256 of tool_name + arguments)
  2. Ping-pong cycling (A-B-A-B or A-B-C-A-B-C)
  3. Per-tool call budget cap
  4. Warn-before-block on first cycle detection
"""
⋮----
@dataclass(slots=True)
class LoopGuardConfig
⋮----
enabled: bool = True
max_identical_calls: int = 3
ping_pong_window: int = 6
per_tool_budget: int = 12
warn_before_block: bool = True
⋮----
@dataclass(slots=True)
class LoopVerdict
⋮----
blocked: bool = False
warned: bool = False
reason: str = ""
_warn_key: str = field(default="", repr=False, compare=False)
⋮----
class LoopGuard
⋮----
"""Tracks tool calls within a single agent run to prevent infinite loops."""
⋮----
def __init__(self, config: Optional[LoopGuardConfig] = None) -> None
⋮----
def check_call(self, tool_name: str, arguments: str = "") -> LoopVerdict
⋮----
call_hash = hashlib.sha256(f"{tool_name}:{arguments}".encode("utf-8", errors="ignore")).hexdigest()[:16]
⋮----
verdict = LoopVerdict(
⋮----
cycle_len = self._detect_ping_pong()
⋮----
@staticmethod
    def _msg_role(msg: Any) -> str
⋮----
role = getattr(msg, "role", getattr(msg, "type", ""))
⋮----
@staticmethod
    def _replace_msg_content(msg: Any, new_content: str) -> Any
⋮----
copy = dict(getattr(msg, "__dict__", {}))
⋮----
def compress_context(self, messages: list, max_messages: int = 100) -> list
⋮----
"""
        Apply OpenUltron 4-stage context overflow recovery to message lists:
          1. Truncate old tool/tool-result messages in the first half
          2. Sliding window keeping system + most recent non-system messages
          3. Drop middle tool call/result pairs
          4. Emergency fallback keeping system + last 4 messages
        """
⋮----
# Stage 1: Truncate old tool messages
half = len(messages) // 2
compressed = []
⋮----
role = self._msg_role(msg)
content = msg.get("content", "") if isinstance(msg, dict) else getattr(msg, "content", "")
is_old_tool = idx < half and (
⋮----
# Stage 2: Sliding window (system + recent)
system_msgs = [m for m in compressed if self._msg_role(m) == "system"]
non_system = [m for m in compressed if self._msg_role(m) != "system"]
keep = max(4, max_messages - len(system_msgs))
⋮----
non_system = non_system[-keep:]
compressed = system_msgs + non_system
⋮----
# Stage 3: Drop middle section
keep_start = max(len(system_msgs), len(compressed) // 10)
keep_end = max(4, len(compressed) // 2)
compressed = compressed[:keep_start] + compressed[-keep_end:]
⋮----
# Stage 4: System + last 2 exchanges
tail = [m for m in compressed if self._msg_role(m) != "system"]
⋮----
def _apply_warn_policy(self, verdict: LoopVerdict) -> LoopVerdict
⋮----
key = verdict._warn_key or verdict.reason
⋮----
def _detect_ping_pong(self) -> int
⋮----
seq = list(self._tool_seq)
n = len(seq)
⋮----
tail = seq[-k:]
prev = seq[-2 * k : -k]
````

## File: nexus_brain/skill_catalog.py
````python
"""
NEXUS AI — SkillCatalog compatibility adapter over unified SkillEngine (`SKILL.md`).
"""
⋮----
logger = logging.getLogger("nexus.skills")
⋮----
@dataclass
class Skill
⋮----
name: str
description: str
instructions: str
tags: List[str] = field(default_factory=list)
recommended_tools: List[str] = field(default_factory=list)
⋮----
def to_dict(self) -> Dict
⋮----
@classmethod
    def from_spec(cls, spec: SkillSpec) -> "Skill"
⋮----
_BUILTIN_SKILLS: List[Skill] = [Skill.from_spec(s) for s in builtin_skill_specs()]
⋮----
class SkillCatalog
⋮----
"""Compatibility facade delegating skill storage/search to unified SkillEngine."""
⋮----
def __init__(self, skills_dir: Optional[Path] = None) -> None
⋮----
def list_skills(self) -> List[Skill]
⋮----
def get(self, name: str) -> Optional[Skill]
⋮----
spec = self._engine.get(name)
⋮----
def search(self, query: str) -> List[Skill]
⋮----
clean_name = name.strip().lower().replace(" ", "-")
spec = SkillSpec(
saved = self._engine.register(spec, persist=True)
⋮----
@lru_cache(maxsize=1)
def get_skill_catalog() -> SkillCatalog
````

## File: nexus_brain/skill_discovery.py
````python
"""
NEXUS AI — Automated Skill Discovery & ACE-Style Adaptive Playbook
Delegates trace mining and canonical SKILL.md registration to unified SkillEngine.
"""
⋮----
logger = logging.getLogger("nexus.skill_discovery")
⋮----
@dataclass(slots=True)
class DiscoveredSkill
⋮----
name: str
description: str
tool_sequence: List[str]
frequency: int
avg_outcome: float
example_inputs: List[str] = field(default_factory=list)
⋮----
class SkillDiscovery
⋮----
"""Mine recurring tool sequences from execution traces into unified SkillEngine SKILL.md skills."""
⋮----
def analyze_traces(self, traces: List[Any]) -> List[DiscoveredSkill]
⋮----
mined = self._engine.mine_traces(
⋮----
def analyze_from_runtime_traces(self, limit: int = 200) -> List[DiscoveredSkill]
⋮----
"""Collect execution traces from TimingTracer/MetricsCollector buffer and mine skills."""
⋮----
traces = get_execution_trace_buffer().list_traces(limit=limit)
⋮----
"""
        Persist discovered skills as canonical SKILL.md artifacts ONLY after passing
        closed-loop `EvalGate` checks (no secret/leak/injection/tool regressions).
        """
⋮----
gate = None
⋮----
gate = EvalGate()
⋮----
count = 0
⋮----
verdict = gate.evaluate_discovered_skill(skill, run_suite=run_eval_suite)
⋮----
steps_md = "\n".join(
⋮----
"""Closed-loop trace discovery -> EvalGate non-regression check -> promotion."""
source_traces = traces if traces is not None else self._runtime_traces()
candidates = self.analyze_traces(source_traces)
promoted = self.register_discovered(
⋮----
@staticmethod
    def _runtime_traces(limit: int = 200) -> List[Dict[str, Any]]
⋮----
@property
    def discovered_skills(self) -> List[DiscoveredSkill]
⋮----
class AdaptivePlaybook
⋮----
"""
    Lightweight ACE-style strategy playbook tracking what worked vs failed across runs.
    """
⋮----
def __init__(self, path: Optional[Path] = None) -> None
⋮----
def _load(self) -> List[Dict[str, Any]]
⋮----
data = json.loads(self._path.read_text(encoding="utf-8"))
⋮----
def _save(self) -> None
⋮----
clean = " ".join((rule or "").split())[:220]
⋮----
verdict = EvalGate().evaluate_heuristic(clean, run_suite=run_eval_suite)
⋮----
entry = {
⋮----
def promote_lesson(self, rule: str, helpful: bool = True, tag: str = "general") -> Dict[str, Any]
⋮----
"""Promote a new heuristic ONLY after full offline eval-suite non-regression passes."""
⋮----
def top_lessons(self, limit: int = 5) -> List[str]
⋮----
ranked = sorted(
out: List[str] = []
⋮----
net = int(e.get("helpful", 0)) - int(e.get("harmful", 0))
````

## File: nexus_brain/timing.py
````python
"""
NEXUS AI v4.0 — High-precision timing tracer for request pipeline.
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Provides perf_counter spans for: input_received, routed, memory_done,
llm_request_sent, first_token, ui_rendered, tool_started, tool_verified,
plus backend_used. Writes to audit log with request_id.
"""
⋮----
logger = logging.getLogger("nexus.timing")
⋮----
_thread_local = local()
⋮----
DEBUG = os.environ.get("NEXUS_DEBUG", "0") == "1"
⋮----
@dataclass
class TimingSpan
⋮----
"""Single timing span with start/end perf_counter timestamps."""
name: str
start_ns: int
end_ns: int = 0
metadata: Dict[str, str] = field(default_factory=dict)
⋮----
@property
    def duration_ms(self) -> float
⋮----
def finish(self, **metadata) -> None
⋮----
@dataclass
class RequestTrace
⋮----
"""Complete trace for one user request."""
request_id: str
spans: List[TimingSpan] = field(default_factory=list)
backend_used: str = "unknown"
routed_intent: str = "unknown"
input_type: str = "text"
user_input_preview: str = ""
⋮----
def add_span(self, name: str, **metadata) -> TimingSpan
⋮----
span = TimingSpan(name=name, start_ns=time.perf_counter_ns(), metadata=metadata)
⋮----
def get_span(self, name: str) -> Optional[TimingSpan]
⋮----
def to_summary_line(self) -> str
⋮----
parts = [f"req={self.request_id[:8]}"]
⋮----
def to_audit_dict(self) -> Dict
⋮----
class TimingTracer
⋮----
"""
    Thread-local timing tracer for the current request.
    
    Usage:
        tracer = TimingTracer.get()
        tracer.start_request(input_type="text")
        with tracer.span("memory_retrieval"):
            # do work
        tracer.set_backend("ollama")
        tracer.set_routed_intent("chat")
        tracer.end_request()
    """
⋮----
_current_trace: Optional[RequestTrace] = None
⋮----
@classmethod
    def get(cls) -> "TimingTracer"
⋮----
@classmethod
    def clear(cls) -> None
⋮----
def start_request(self, input_type: str = "text", user_input: str = "") -> RequestTrace
⋮----
def end_request(self) -> Optional[RequestTrace]
⋮----
trace = self._current_trace
⋮----
duration_ms = sum(s.duration_ms for s in trace.spans)
# Log to audit
audit = get_audit_logger()
⋮----
# Feed completed request trace into closed-loop telemetry & learning buffer
⋮----
tools = [
⋮----
@contextmanager
    def span(self, name: str, **metadata)
⋮----
span = self._current_trace.add_span(name, **metadata)
⋮----
def set_backend(self, backend: str) -> None
⋮----
def set_routed_intent(self, intent: str) -> None
⋮----
def mark(self, name: str, **metadata) -> None
⋮----
"""Add an instantaneous marker span (duration ~0)."""
⋮----
def get_current(self) -> Optional[RequestTrace]
⋮----
def get_tracer() -> TimingTracer
⋮----
"""Get the thread-local timing tracer."""
````

## File: nexus_brain/workflow_compiler.py
````python
"""
NEXUS AI — WorkflowCompiler adapter over unified SkillEngine (`SKILL.md`).

Compiles natural-language task descriptions into reusable parameterized
workflows, stores canonical `<slug>/SKILL.md` definitions via `SkillEngine`,
and maintains `.nexflow.json` backward compatibility.
"""
⋮----
logger = logging.getLogger("nexus.workflow")
⋮----
@dataclass
class WorkflowStep
⋮----
"""A single step in a compiled workflow."""
⋮----
id: str
description: str
tool: str
tool_input: Dict[str, Any]
depends_on: List[str] = field(default_factory=list)
retry_on_failure: bool = False
timeout_seconds: int = 30
⋮----
@dataclass
class WorkflowParameter
⋮----
"""Runtime parameter slot for a compiled workflow."""
⋮----
name: str
⋮----
type: Literal["string", "number", "boolean", "file", "choice"] = "string"
default: Any = ""
required: bool = False
choices: List[str] = field(default_factory=list)
⋮----
@dataclass
class Workflow
⋮----
"""Compiled workflow macro synchronized with a `kind='workflow'` SkillSpec."""
⋮----
workflow_id: str
⋮----
version: str = "1.0.0"
author: str = "NEXUS AI"
created_at: str = ""
updated_at: str = ""
parameters: List[WorkflowParameter] = field(default_factory=list)
steps: List[WorkflowStep] = field(default_factory=list)
tags: List[str] = field(default_factory=list)
execution_count: int = 0
last_execution: str = ""
avg_duration_ms: float = 0.0
success_rate: float = 1.0
⋮----
def to_skill_spec(self) -> SkillSpec
⋮----
@classmethod
    def from_skill_spec(cls, spec: SkillSpec) -> "Workflow"
⋮----
COMPILATION_PROMPT = """You are NEXUS AI's workflow compiler. Convert the user's description of a multi-step task into a reusable workflow macro.
⋮----
class WorkflowCompiler
⋮----
"""
    Compiles NL descriptions into reusable workflows, persisting canonical
    `SKILL.md` definitions through `SkillEngine` with `.nexflow.json` compatibility.
    """
⋮----
"""Compile a natural-language task description into a Workflow."""
⋮----
prompt = COMPILATION_PROMPT.format(
⋮----
router = get_llm_router()
response = await router.generate(
⋮----
data = json.loads(response.content)
⋮----
now = datetime.datetime.now().isoformat()
parameters = [
steps = [
⋮----
def save_workflow(self, workflow: Workflow) -> bool
⋮----
"""Persist workflow as canonical SKILL.md via SkillEngine and `.nexflow.json` compat."""
⋮----
file_path = self._workflows_dir / f"{workflow.name}.nexflow.json"
⋮----
def load_workflow(self, name: str) -> Optional[Workflow]
⋮----
"""Load workflow from `.nexflow.json` or migrated `SKILL.md` in SkillEngine."""
file_path = self._workflows_dir / f"{name}.nexflow.json"
⋮----
spec = self._engine.migrate_nexflow_json(file_path, persist=True)
⋮----
spec = self._engine.get(name)
⋮----
def list_workflows(self) -> List[str]
⋮----
"""List saved workflow names across `.nexflow.json` and SkillEngine."""
names = {p.stem.replace(".nexflow", "") for p in self._workflows_dir.glob("*.nexflow.json")}
⋮----
def delete_workflow(self, name: str) -> bool
⋮----
"""Delete a workflow from both SkillEngine and `.nexflow.json` storage."""
deleted = False
⋮----
deleted = True
⋮----
"""Execute a compiled workflow by delegating to unified SkillEngine.execute()."""
spec = workflow.to_skill_spec()
result = await self._engine.execute(
⋮----
@lru_cache(maxsize=1)
def get_workflow_compiler() -> WorkflowCompiler
⋮----
"""Return the singleton WorkflowCompiler instance."""
````

## File: nexus_config/__init__.py
````python
"""
NEXUS AI v4.0 — Configuration Package Init
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Exports the main configuration objects used across the entire application.
All imports are lazy to prevent circular dependencies at boot time.
"""
⋮----
__all__ = [
````

## File: nexus_memory/memory_manager.py
````python
"""
NEXUS AI v4.0 — Memory manager with enhanced vector store integration.
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

High-level memory operations:
- Episodic memory (task outcomes)
- Semantic memory (user preferences)
- Synthesized tool documentation
- Working memory (session context)
"""
⋮----
logger = logging.getLogger("nexus.memory")
⋮----
class MemoryManager
⋮----
"""
    High-level memory manager for NEXUS AI.
    
    Provides a clean API over the vector store for common memory operations.
    """
⋮----
def __init__(self)
⋮----
# ── Episodic Memory ───────────────────────────────────────────────────────
⋮----
"""
        Store an episodic memory of a completed task.
        
        Args:
            task: Description of the task.
            outcome: Result/outcome of the task.
            tools: List of tools used.
            duration_ms: Task duration in milliseconds.
            success: Whether the task succeeded.
            session_id: Session identifier.
            complexity: Task complexity level.
        
        Returns:
            Memory document ID.
        """
document = f"Task: {task}\nOutcome: {outcome}\nTools: {', '.join(tools)}\nDuration: {duration_ms}ms"
⋮----
metadata = {
⋮----
doc_id = f"ep_{session_id}_{hash(task) & 0xFFFFFFFF:08x}"
⋮----
def search_episodic(self, query: str, n_results: int = 3) -> List[Dict[str, Any]]
⋮----
"""
        Search episodic memories for context assembly.
        
        Args:
            query: Search query.
            n_results: Number of results to return.
        
        Returns:
            List of memory records with task/outcome fields.
        """
results = self._vs.search("agent_memory", query, n_results)
⋮----
# ── Semantic Memory (User Preferences) ────────────────────────────────────
⋮----
def store_preference(self, fact: str) -> str
⋮----
"""
        Store a user preference fact.
        
        Args:
            fact: Preference fact to store.
        
        Returns:
            Memory document ID.
        """
⋮----
doc_id = f"pref_{hash(fact) & 0xFFFFFFFF:08x}"
⋮----
def search_semantic(self, query: str, n_results: int = 3) -> List[Dict[str, Any]]
⋮----
"""
        Search user preferences relevant to the current input.
        
        Args:
            query: Search query.
            n_results: Number of results to return.
        
        Returns:
            List of preference records.
        """
results = self._vs.search("user_preferences", query, n_results)
⋮----
# ── Synthesized Tools ─────────────────────────────────────────────────────
⋮----
"""
        Store documentation for a synthesized tool.
        
        Args:
            tool_name: Name of the synthesized tool.
            description: Tool description.
            code: Tool implementation code.
            requirements: List of required packages.
        
        Returns:
            Memory document ID.
        """
document = f"Tool: {tool_name}\nDescription: {description}\nRequirements: {', '.join(requirements)}\nCode:\n{code}"
⋮----
doc_id = f"tool_{tool_name}"
⋮----
def search_synthesized_tools(self, query: str, n_results: int = 3) -> List[Dict[str, Any]]
⋮----
"""
        Search synthesized tool documentation.
        
        Args:
            query: Search query.
            n_results: Number of results.
        
        Returns:
            List of tool documentation records.
        """
results = self._vs.search("synthesized_tools", query, n_results)
⋮----
# ── Conversation History ──────────────────────────────────────────────────
⋮----
def store_conversation_summary(self, session_id: str, summary: str, key_topics: List[str]) -> str
⋮----
"""
        Store a conversation summary.
        
        Args:
            session_id: Session identifier.
            summary: Conversation summary text.
            key_topics: Key topics discussed.
        
        Returns:
            Memory document ID.
        """
⋮----
doc_id = f"conv_{session_id}_{int(time.time())}"
⋮----
def search_conversation_history(self, query: str, n_results: int = 3) -> List[Dict[str, Any]]
⋮----
"""Search conversation summaries."""
results = self._vs.search("conversation_history", query, n_results)
⋮----
# ── General Query ─────────────────────────────────────────────────────────
⋮----
def query_memories(self, query: str, n_results: int = 5) -> List[Dict[str, Any]]
⋮----
"""Query all episodic memories."""
⋮----
def query_all_collections(self, query: str, n_results: int = 3) -> Dict[str, List[Dict[str, Any]]]
⋮----
"""Query across all memory collections."""
collections = ["agent_memory", "user_preferences", "synthesized_tools", "conversation_history"]
results = {}
⋮----
search_results = self._vs.search(coll, query, n_results)
⋮----
# ── Context Assembly ──────────────────────────────────────────────────────
⋮----
def get_context(self) -> Dict[str, Any]
⋮----
"""Get current memory context for prompt assembly."""
⋮----
# ── Health & Stats ────────────────────────────────────────────────────────
⋮----
def get_collection_stats(self) -> Dict[str, int]
⋮----
"""Get counts for all collections."""
stats = {}
⋮----
def health_check(self) -> bool
⋮----
"""Check memory system health."""
⋮----
# ── Internal ──────────────────────────────────────────────────────────────
⋮----
"""Format search results into clean dictionaries."""
formatted = []
⋮----
record = dict(result.metadata)
⋮----
# Filter by required fields if specified
⋮----
@lru_cache(maxsize=1)
def get_memory_manager() -> MemoryManager
⋮----
"""Get the singleton MemoryManager instance."""
⋮----
def reset_memory_manager() -> None
⋮----
"""Reset memory manager (for testing)."""
````

## File: nexus_plugins/telegram_channel.py
````python
"""
NEXUS AI — Locked Single-User Telegram Voice & Chat Bridge
Merged & hardened from OpenUltron.

Security & Privacy:
- Fails CLOSED when no `allowed_user_id` / `allowed_chat_ids` is configured.
- Validates BOTH `from.id` (user ID) and `chat.id` on every update.
- Never logs the Telegram bot token URL.
- Routes voice notes & text through the exact same privacy redaction and
  `ApprovalStore` gates as the desktop HUD, replying with text + optional voice.
"""
⋮----
logger = logging.getLogger("nexus.telegram")
⋮----
def _parse_id_set(raw: Optional[str]) -> Set[str]
⋮----
class TelegramBridge
⋮----
"""Hardened Telegram Bot API adapter supporting text and voice-note loops."""
⋮----
single_uid = (
raw_chats = allowed_chat_ids or os.environ.get("TELEGRAM_ALLOWED_CHAT_IDS", "")
⋮----
@property
    def configured(self) -> bool
⋮----
def is_user_allowed(self, user_id: str) -> bool
⋮----
"""Fail closed unless *user_id* explicitly matches configured allowlist."""
uid = str(user_id or "").strip()
⋮----
def is_chat_allowed(self, chat_id: str) -> bool
⋮----
"""Fail closed unless *chat_id* is explicitly present in configured allowlist."""
cid = str(chat_id or "").strip()
⋮----
def is_authorized(self, *, chat_id: str = "", user_id: str = "") -> bool
⋮----
"""Verify sender identity strictly (rejects unknown/empty/unmatched IDs)."""
⋮----
def send_message(self, chat_id: str, text: str) -> bool
⋮----
safe_text = redact_secrets(text)
url = f"https://api.telegram.org/bot{self._token}/sendMessage"
⋮----
chunk = safe_text[start : start + 4000]
r = httpx.post(url, json={"chat_id": str(chat_id), "text": chunk}, timeout=15)
⋮----
"""Upload a synthesized voice reply via Telegram Bot API sendVoice/sendAudio."""
⋮----
url = f"https://api.telegram.org/bot{self._token}/sendVoice"
data = {"chat_id": str(chat_id)}
⋮----
mime = "audio/ogg" if filename.endswith(".ogg") else "audio/mpeg"
r = httpx.post(
⋮----
def _download_voice_bytes(self, file_id: str) -> Optional[bytes]
⋮----
info_url = f"https://api.telegram.org/bot{self._token}/getFile"
r = httpx.get(info_url, params={"file_id": file_id}, timeout=15)
⋮----
file_path = (r.json().get("result") or {}).get("file_path")
⋮----
dl_url = f"https://api.telegram.org/file/bot{self._token}/{file_path}"
dl = httpx.get(dl_url, timeout=30)
⋮----
def _transcribe_voice_bytes(self, audio_bytes: bytes, fmt: str = "ogg") -> str
⋮----
def _synthesize_reply_audio(self, text: str) -> tuple[bytes, str]
⋮----
def _run_with_gates(self, prompt_text: str) -> str
⋮----
"""Apply ApprovalStore shorthand resolution, secret redaction, and chat sanitization."""
⋮----
clean_prompt = redact_secrets(prompt_text)
⋮----
# Handle approval confirmations (`yes <id>`, `always yes <id>`, `no all`) before LLM
outcomes = get_approval_store().parse_response(clean_prompt)
⋮----
summary = ", ".join(f"{aid}: {status}" for aid, status in outcomes)
⋮----
raw_reply = self._message_handler(clean_prompt)
⋮----
raw_reply = asyncio.run(raw_reply)
⋮----
state = asyncio.run(get_orchestrator().run(clean_prompt))
raw_reply = state.get("final_response", "") if isinstance(state, dict) else str(state)
⋮----
sanitized = sanitize_for_chat(str(raw_reply or ""))
⋮----
def handle_update(self, update: Dict[str, Any], *, reply_with_voice: bool = True) -> Dict[str, Any]
⋮----
"""
        Process a single Telegram update enforcing strict user/chat allowlisting,
        voice-note-in -> voice-reply-out, and privacy/approval gates.
        """
msg = update.get("message") or {}
chat_id = str((msg.get("chat") or {}).get("id", "")).strip()
user_id = str((msg.get("from") or {}).get("id", "")).strip() or chat_id
⋮----
voice = msg.get("voice") or msg.get("audio")
text = (msg.get("text") or "").strip()
is_voice = bool(voice and isinstance(voice, dict) and voice.get("file_id"))
⋮----
audio_bytes = self._download_voice_bytes(str(voice["file_id"]))
⋮----
mime = str(voice.get("mime_type", ""))
fmt = "ogg" if "ogg" in mime or "opus" in mime else "mp3"
text = self._transcribe_voice_bytes(audio_bytes, fmt=fmt)
⋮----
reply_text = self._run_with_gates(text)
text_sent = self.send_message(chat_id, reply_text) if self._token else True
voice_sent = False
⋮----
voice_sent = (
⋮----
def poll_updates(self, timeout: int = 0) -> List[Dict[str, Any]]
⋮----
url = f"https://api.telegram.org/bot{self._token}/getUpdates"
r = httpx.get(url, params={"offset": self._offset, "timeout": timeout}, timeout=max(10, timeout + 5))
⋮----
updates = r.json().get("result") or []
accepted: List[Dict[str, Any]] = []
⋮----
msg = upd.get("message") or {}
cid = str((msg.get("chat") or {}).get("id", "")).strip()
uid = str((msg.get("from") or {}).get("id", "")).strip() or cid
txt = (msg.get("text") or "").strip()
has_voice = bool(msg.get("voice") or msg.get("audio"))
````

## File: nexus_tools/tools/t02_file_manager.py
````python
"""
NEXUS AI v4.0 — Tool 02: Unified file I/O.
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Provides comprehensive file operations: read, write, copy, move, delete,
list directory contents, and search files. All operations include path
traversal protection and encoding safety.
"""
⋮----
logger = logging.getLogger("nexus.tool.file_manager")
⋮----
# ─── Constants ────────────────────────────────────────────────────────────────
MAX_FILE_SIZE_BYTES: int = 50 * 1024 * 1024  # 50MB max read size
MAX_LIST_RESULTS: int = 1000  # Max files to list in one call
MAX_SEARCH_RESULTS: int = 100  # Max search results
BINARY_EXTENSIONS: frozenset = frozenset({
⋮----
def _validate_path(path: str, must_exist: bool = False) -> Optional[str]
⋮----
"""
    Validate and resolve a file path. Returns error message or None if valid.
    
    Checks:
    - Path traversal (../ etc.)
    - Absolute path safety
    - Existence (if must_exist=True)
    """
⋮----
p = Path(path).resolve()
# Check for path traversal
⋮----
# Resolve handles .. but we check the original string too
⋮----
# Ensure the resolved path is within reasonable bounds
⋮----
"""
    Perform file and directory operations with safety validation.
    
    Use this tool when: The user asks to read, write, copy, move, delete,
    list, or search for files and directories.
    
    Args:
        operation: One of: "read", "write", "copy", "move", "delete",
                   "list", "search", "mkdir", "exists", "info"
        path: Path to the target file or directory.
        content: Content to write (for "write" operation).
        destination: Destination path (for "copy" and "move" operations).
        pattern: Glob pattern for "search" operation (e.g., "*.py").
        encoding: File encoding for text operations. Default "utf-8".
        recursive: List directories recursively. Default False.
    
    Returns:
        JSON string with keys:
          - success (bool): Whether the operation succeeded.
          - result (any): Operation-specific result data.
          - error (str or null): Error message if failed.
    
    Examples:
        >>> file_manager("read", "/path/to/file.txt")
        >>> file_manager("write", "/path/to/file.txt", content="Hello, world!")
        >>> file_manager("list", "/path/to/dir")
        >>> file_manager("search", "/path/to/dir", pattern="*.py")
    """
⋮----
# Validate path
path_err = _validate_path(path, must_exist=(operation != "write" and operation != "mkdir"))
⋮----
# ── READ ─────────────────────────────────────────────────────────────
⋮----
file_size = p.stat().st_size
⋮----
# Check if binary
⋮----
text = p.read_text(encoding=encoding)
⋮----
# Try with different encoding
⋮----
text = p.read_text(encoding="latin-1")
⋮----
# ── WRITE ────────────────────────────────────────────────────────────
⋮----
# ── COPY ─────────────────────────────────────────────────────────────
⋮----
dest_err = _validate_path(destination)
⋮----
dest = Path(destination).resolve()
⋮----
# ── MOVE ─────────────────────────────────────────────────────────────
⋮----
# ── DELETE ───────────────────────────────────────────────────────────
⋮----
# ── LIST ─────────────────────────────────────────────────────────────
⋮----
items = []
⋮----
# ── SEARCH ───────────────────────────────────────────────────────────
⋮----
pattern = pattern or "*"
⋮----
results = []
⋮----
# ── MKDIR ────────────────────────────────────────────────────────────
⋮----
# ── EXISTS ───────────────────────────────────────────────────────────
⋮----
# ── INFO ─────────────────────────────────────────────────────────────
⋮----
stat = p.stat()
````

## File: nexus_tools/tools/t07_python_interpreter.py
````python
"""
NEXUS AI v4.0 — Tool 07: Sandboxed Python execution.
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Executes Python code in an isolated sandbox with resource limits,
banned imports, and timeout enforcement. Routes through SecureSandbox.
"""
⋮----
logger = logging.getLogger("nexus.tool.python_interpreter")
⋮----
# ─── Constants ────────────────────────────────────────────────────────────────
MAX_CODE_LENGTH: int = 10000
DEFAULT_TIMEOUT: int = 30
⋮----
"""
    Execute Python code in an isolated sandbox with strict security controls.
    
    Use this tool when: The user asks to run Python code, test a script,
    calculate something complex, process data with Python, or debug code.
    
    Args:
        code: The Python code to execute. Must be valid Python 3.10+ syntax.
        timeout: Maximum execution time in seconds (5-120).
        use_sandbox: Whether to use the full subprocess sandbox isolation.
                     Set to False for simple, fast calculations where
                     subprocess overhead is not needed.
    
    Returns:
        JSON string with keys:
          - success (bool): Whether the code executed without exceptions.
          - result (any): The captured stdout output and return value.
          - error (str or null): Exception message if an error occurred.
          - execution_time_ms (float): Wall-clock execution time.
    
    Security:
        - All code is AST-checked for banned imports and patterns
        - Executed in subprocess with memory and CPU limits (when sandboxed)
        - No access to filesystem outside sandbox (when sandboxed)
        - Environment is stripped of sensitive variables
        - Output is captured and returned (not printed to real stdout)
    
    Examples:
        >>> python_interpreter("print('Hello, world!')")
        >>> python_interpreter("import json\\nresult = {'sum': 1 + 2}\\nprint(json.dumps(result))")
    """
⋮----
timeout = min(max(timeout, 5), 120)
⋮----
def _execute_locally(code: str, timeout: int) -> str
⋮----
"""Execute Python code in-process (faster but less isolated)."""
⋮----
start = time.perf_counter()
⋮----
# Restricted builtins for safety
safe_builtins = {
⋮----
restricted_globals = {
⋮----
# Allow safe imports
_allowed_imports = {
⋮----
def _safe_import(name, *args, **kwargs)
⋮----
stdout_capture = io.StringIO()
stderr_capture = io.StringIO()
⋮----
compiled = compile(code, '<sandbox>', 'exec', flags=0)
⋮----
duration_ms = (time.perf_counter() - start) * 1000
stdout_text = stdout_capture.getvalue()
stderr_text = stderr_capture.getvalue()
⋮----
def _execute_in_sandbox(code: str, timeout: int) -> str
⋮----
"""Execute Python code in a sandboxed subprocess."""
⋮----
# Write code to a temp file for sandbox execution
⋮----
temp_path = f.name
⋮----
result = sandbox_execute(code_str=code, timeout=timeout)
````

## File: nexus_tools/tools/t09_pdf_reader.py
````python
"""
NEXUS AI v4.0 — Tool 09: PDF text extraction with OCR fallback.
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Extracts text from PDF files using PyMuPDF (fitz) with pytesseract
OCR fallback for scanned documents.
"""
⋮----
logger = logging.getLogger("nexus.tool.pdf_reader")
⋮----
# ─── Constants ────────────────────────────────────────────────────────────────
MAX_PDF_SIZE_MB: int = 100
MAX_PAGES: int = 100
⋮----
"""
    Extract text content from PDF files.
    
    Use this tool when: The user asks to read a PDF file, extract text from a PDF,
    analyze a PDF document, or search within a PDF.
    
    Args:
        path: Path to the PDF file.
        page_start: First page to extract (0-indexed). Default 0.
        page_end: Last page to extract (exclusive). If None, extracts to end.
        use_ocr: Whether to use OCR for scanned PDFs (requires pytesseract).
                 Slower but works on image-based PDFs.
    
    Returns:
        JSON string with keys:
          - success (bool): Whether extraction succeeded.
          - result (str): Extracted text content.
          - error (str or null): Error message if failed.
          - metadata (dict): Page count, extraction method, etc.
    
    Examples:
        >>> pdf_reader("document.pdf")
        >>> pdf_reader("scanned.pdf", use_ocr=True)
        >>> pdf_reader("large.pdf", page_start=5, page_end=10)
    """
⋮----
pdf_path = Path(path)
⋮----
file_size_mb = pdf_path.stat().st_size / (1024 * 1024)
⋮----
def _extract_with_pypdf2(pdf_path: Path, page_start: int, page_end: Optional[int]) -> str
⋮----
"""Fallback text extraction using PyPDF2 when PyMuPDF (fitz) is absent."""
⋮----
reader = PdfReader(str(pdf_path))
total_pages = len(reader.pages)
⋮----
page_end = total_pages
page_start = max(0, min(page_start, total_pages - 1))
page_end = min(page_end, total_pages)
⋮----
pages_to_read = min(page_end - page_start, MAX_PAGES)
text_parts = []
⋮----
txt = (reader.pages[i].extract_text() or "").strip()
⋮----
def _extract_with_pymupdf(pdf_path: Path, page_start: int, page_end: Optional[int]) -> str
⋮----
"""Extract text using PyMuPDF (fitz), falling back to PyPDF2."""
⋮----
import fitz  # PyMuPDF
⋮----
doc = fitz.open(str(pdf_path))
total_pages = len(doc)
⋮----
page = doc[i]
text = page.get_text()
⋮----
result_text = "\n\n".join(text_parts) if text_parts else "(No text content found)"
⋮----
def _extract_with_ocr(pdf_path: Path, page_start: int, page_end: Optional[int]) -> str
⋮----
"""Extract text using OCR (pytesseract + PIL)."""
⋮----
# Render page to image
pix = page.get_pixmap(dpi=200)
img_data = pix.tobytes("png")
img = Image.open(io.BytesIO(img_data))
⋮----
# OCR the image
text = pytesseract.image_to_string(img)
⋮----
result_text = "\n\n".join(text_parts) if text_parts else "(No text found via OCR)"
````

## File: nexus_tools/tools/t19_process_manager.py
````python
"""
NEXUS AI v4.0 — Tool 19: Process management via psutil.
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Lists, kills, launches, and monitors system processes with safety constraints.
"""
⋮----
logger = logging.getLogger("nexus.tool.process_manager")
⋮----
# Protected OS and NEXUS runtime processes (from OpenUltron pc_control.py)
_PROTECTED_PROCESSES = frozenset({
⋮----
"""
    Manage system processes: list, kill, launch, and monitor.
    
    Use this tool when: The user asks about running processes, wants to kill
    a process, launch an application, or check process resource usage.
    
    Args:
        action: One of: "list", "kill", "launch", "info", "search", "tree"
        pid: Process ID (for "kill", "info" actions).
        name: Process name substring (for "search", "kill" by name).
        command: Command to launch (for "launch" action).
        args: List of command-line arguments (for "launch" action).
        signal_type: Signal type for kill: "terminate" (SIGTERM), "kill" (SIGKILL),
                    "interrupt" (SIGINT). On Windows, all map to process kill.
    
    Returns:
        JSON string with keys:
          - success (bool): Whether the operation succeeded.
          - result (any): Process list or operation result.
          - error (str or null): Error message if failed.
    """
⋮----
processes = []
⋮----
pinfo = proc.info
⋮----
# Sort by CPU usage descending, limit to 100
⋮----
matches = []
⋮----
proc_name = proc.info.get("name", "") or ""
cmdline = " ".join(proc.info.get("cmdline") or [])
⋮----
proc = psutil.Process(pid)
⋮----
info = {
⋮----
target_pids = []
⋮----
FRIENDLY_APP_NAMES = {}
⋮----
target_pids = [pid]
⋮----
want = name.lower().strip().removesuffix(".exe")
exe_aliases = {k for k, v in FRIENDLY_APP_NAMES.items() if want in v.lower() or want == k}
⋮----
pname = (proc.info.get("name") or "").lower().removesuffix(".exe")
⋮----
results = []
⋮----
proc = psutil.Process(target_pid)
pname = proc.name().lower().removesuffix(".exe")
⋮----
# Wait briefly for process to end
⋮----
# Force kill
⋮----
all_success = all(r["success"] for r in results)
⋮----
cmd = [command] + (args or [])
proc = subprocess.Popen(
⋮----
# Build tree structure starting from PID 1 or given name
⋮----
root_pids = [p["pid"] for p in processes if name.lower() in p["name"].lower()]
⋮----
root_pids = [1]
⋮----
def build_tree(parent_pid)
⋮----
children = [p for p in processes if p["ppid"] == parent_pid]
⋮----
tree = []
⋮----
proc_info = next((p for p in processes if p["pid"] == root_pid), None)
````

## File: nexus_tools/tools/t21_calendar_manager.py
````python
"""
NEXUS AI v4.0 — Tool 21: Calendar management (iCal + Google Calendar).
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Reads and writes calendar events via iCal files and Google Calendar API.
"""
⋮----
logger = logging.getLogger("nexus.tool.calendar_manager")
⋮----
_ICS_CACHE: Dict[str, Any] = {"url": "", "ts": 0.0, "events": []}
_ICS_CACHE_TTL_S = 300.0
⋮----
def _unfold_ics_lines(raw_text: str) -> List[str]
⋮----
"""Unfold RFC 5545 folded lines (CRLF/LF followed by space or tab)."""
lines: List[str] = []
⋮----
def _parse_ics_dt(val: str) -> Optional[datetime]
⋮----
"""Parse common ICS date/datetime strings (YYYYMMDD, YYYYMMDDTHHMMSS[Z])."""
cleaned = val.strip().rstrip("Z")
⋮----
dt = datetime.fromisoformat(val.strip().replace("Z", "+00:00"))
⋮----
def _parse_ics_text(raw_text: str, upcoming_only: bool = False, days_ahead: int = 7, max_events: int = 20) -> List[Dict[str, Any]]
⋮----
"""Pure-Python VEVENT parser supporting standard .ics feeds without requiring icalendar package."""
events: List[Dict[str, Any]] = []
current: Optional[Dict[str, Any]] = None
now = datetime.now()
cutoff = now + timedelta(days=days_ahead) if upcoming_only else None
⋮----
stripped = line.strip()
⋮----
current = {"summary": "", "description": "", "location": "", "start": "", "end": "", "uid": "", "status": ""}
⋮----
start_dt = _parse_ics_dt(current.get("start", "")) if current.get("start") else None
⋮----
current = None
⋮----
key_name = key_part.split(";", 1)[0].upper()
value = value.replace("\\n", "\n").replace("\\,", ",").replace("\\;", ";")
⋮----
dt = _parse_ics_dt(value)
⋮----
def _escape_ics_text(text: str) -> str
⋮----
def _parse_flexible_dt(dt_str: Optional[str], default: datetime) -> datetime
⋮----
dt = datetime.fromisoformat(dt_str.strip().replace("Z", "+00:00"))
⋮----
"""
    Manage calendar events: read, create, list upcoming, sync Google ICS, or pre-fill Google Calendar.
    
    Use this tool when: The user asks about their schedule, wants to create
    a calendar event, fetch Google Calendar ICS events, or check upcoming appointments.
    
    Args:
        action: One of: "read_ical", "create_ical", "list_upcoming", "google_ics", "open_google_event"
        ical_path: Path to .ics file (for "read_ical", "create_ical", "list_upcoming").
        summary: Event title/summary (for "create_ical", "open_google_event").
        description: Event description.
        start_time: Start time in ISO format.
        end_time: End time in ISO format.
        location: Event location.
        days_ahead: Days to look ahead for "list_upcoming" / "google_ics".
        max_events: Maximum events to return.
        ics_url: Secret/public Google Calendar ICS URL (defaults to GOOGLE_CALENDAR_ICS env var).
        open_browser: Open pre-filled event URL in browser (for "open_google_event").
    
    Returns:
        JSON string with keys:
          - success (bool): Whether the operation succeeded.
          - result (any): Event list, URL, or confirmation.
          - error (str or null): Error message if failed.
    """
⋮----
max_events = min(max(max_events, 1), 100)
⋮----
p = Path(ical_path)
⋮----
env_ics = ics_url or os.getenv("GOOGLE_CALENDAR_ICS", "")
⋮----
target_url = ics_url or os.getenv("GOOGLE_CALENDAR_ICS", "")
⋮----
def _fetch_google_ics(ics_url: str, days_ahead: int, max_events: int) -> str
⋮----
"""Fetch and parse a Google Calendar secret/public ICS feed with 5-minute TTL cache."""
now_mono = time.monotonic()
⋮----
raw_text = _ICS_CACHE["raw"]
cached = True
⋮----
cached = False
⋮----
resp = httpx.get(ics_url, timeout=15.0, follow_redirects=True)
⋮----
raw_text = resp.text
⋮----
raw_text = r.read().decode("utf-8", errors="replace")
⋮----
events = _parse_ics_text(raw_text, upcoming_only=True, days_ahead=days_ahead, max_events=max_events)
⋮----
"""Build (and optionally open) a pre-filled Google Calendar event creation URL."""
now = datetime.now().replace(second=0, microsecond=0)
dt_start = _parse_flexible_dt(start_time, now + timedelta(hours=1))
dt_end = _parse_flexible_dt(end_time, dt_start + timedelta(hours=1))
fmt = "%Y%m%dT%H%M%S"
params = {
⋮----
url = f"https://calendar.google.com/calendar/render?{urllib.parse.urlencode(params)}"
opened = False
⋮----
opened = bool(webbrowser.open(url))
⋮----
def _read_ical(path: Path, max_events: int, upcoming_only: bool = False, days_ahead: int = 7) -> str
⋮----
"""Read events from an iCal (.ics) file using icalendar if installed, else pure-Python RFC5545 parser."""
⋮----
raw_text = path.read_text(encoding="utf-8", errors="replace")
events = _parse_ics_text(raw_text, upcoming_only=upcoming_only, days_ahead=days_ahead, max_events=max_events)
⋮----
cal = Calendar.from_ical(f.read())
⋮----
events = []
⋮----
event_start = component.get("dtstart")
⋮----
event_start = event_start.dt
⋮----
event_end = component.get("dtend")
⋮----
event_end = event_end.dt
⋮----
# Filter for upcoming events
⋮----
cmp_start: Optional[datetime] = None
⋮----
cmp_start = event_start.replace(tzinfo=None)
⋮----
cmp_start = datetime.combine(event_start, datetime.min.time())
⋮----
event = {
⋮----
# Sort by start time
⋮----
def _create_ical(ical_path: str, summary: str, description: str, start_time: Optional[str], end_time: Optional[str], location: str) -> str
⋮----
"""Create a new iCal (.ics) file with an event (works with or without icalendar installed)."""
⋮----
has_ical = True
⋮----
has_ical = False
⋮----
now = datetime.now().replace(microsecond=0)
dt_start = _parse_flexible_dt(start_time, now)
⋮----
uid = f"nexus-{int(time.time())}@nexus-ai"
⋮----
out = Path(ical_path)
⋮----
cal = Calendar()
⋮----
event = Event()
⋮----
ics_lines = [
````

## File: nexus_tools/tools/t32_screen_probe.py
````python
"""
NEXUS AI v4.0 — Tool 32: Screen Probe (Windows UI Automation)
Inspects the active window and interactive controls without screenshots.
"""
⋮----
"""
    See the screen: inspect active window, UI controls with click coordinates, or Windows OCR text.

    Args:
        action: "see" / "snapshot" (full screen view: active window + UI controls w/ coords + OCR text),
                "foreground" (active window title/process),
                "controls" (interactive UIA elements with cx/cy coordinates),
                "ocr" (local Windows OCR text + optional word boxes),
                "find_text" (locate visible text on screen and return cx/cy click coordinates),
                or "privacy_check" (evaluate Vision Privacy Gate before cloud image egress).
        max_items: Maximum number of UI controls to return (default 60).
        image_path: Optional image path for "ocr" / "find_text" (captures desktop screen if omitted).
        with_words: Include per-word bounding boxes for "ocr" / "see".
        query: Text to search on screen for "find_text" action.
        include_text: Include readable UIA Text elements in "controls" action.
        target_provider: Destination inference engine ("ollama" local by default; enforces Vision Privacy Gate for cloud).

    Returns:
        JSON string with keys: success, result, error.
    """
⋮----
act = (action or "foreground").strip().lower()
⋮----
gate = check_vision_egress(target_provider=target_provider, has_image_payload=True)
⋮----
res = see_screen(
ok = not res.get("blocked")
⋮----
res = get_foreground_window()
ok = "error" not in res
⋮----
res = list_foreground_controls(max_items=max_items, include_text=include_text)
⋮----
res = ocr_screen_image(image_path=image_path, with_words=with_words)
⋮----
res = find_text_on_screen(query=query, image_path=image_path)
````

## File: nexus_tools/tools/t39_device_control.py
````python
"""
NEXUS AI v4.0 — Tool 39: Windows Device & Personal Utilities Control
Merged from OpenUltron (`server/pc_control.py`, `server/assistant_tools.py`).

Provides media/volume keys, WMI screen brightness, workstation lock, startup apps
inspection/toggling, old temp file cleanup, app-usage tracking summary, and safe
personal-folder file search (filtering secret files like .env / .pem / id_rsa).
"""
⋮----
logger = logging.getLogger("nexus.tool.device_control")
⋮----
_MEDIA_VKS = {
⋮----
_SECRET_FILE_RE = re.compile(
_USER_FOLDERS = ["Desktop", "Documents", "Downloads", "Pictures", "Videos", "Music"]
_SKIP_DIRS = {"node_modules", ".git", "__pycache__", ".venv", "venv", "AppData", "$RECYCLE.BIN"}
⋮----
class _KEYBDINPUT(ctypes.Structure)
⋮----
_fields_ = [
⋮----
class _INPUT_UNION(ctypes.Union)
⋮----
_fields_ = [("ki", _KEYBDINPUT), ("padding", ctypes.c_ubyte * 24)]
⋮----
class _INPUT(ctypes.Structure)
⋮----
_fields_ = [("type", wintypes.DWORD), ("union", _INPUT_UNION)]
⋮----
def _tap_vk(vk: int, times: int = 1) -> int
⋮----
"""Send virtual-key press/release via SendInput and verify events were injected."""
INPUT_KEYBOARD = 1
KEYEVENTF_KEYUP = 0x0002
total_sent = 0
⋮----
arr = (_INPUT * 2)()
⋮----
sent = ctypes.windll.user32.SendInput(2, ctypes.byref(arr), ctypes.sizeof(_INPUT))
⋮----
err = ctypes.GetLastError()
⋮----
def _find_user_files(name: str = "", kind: str = "", folder: str = "") -> List[Dict[str, Any]]
⋮----
home = Path.home()
chosen = [f for f in _USER_FOLDERS if folder and f.lower() == folder.strip().lower()] or _USER_FOLDERS
roots = [home / n for n in chosen] + [p / n for p in home.glob("OneDrive*") for n in chosen]
roots = [r for r in roots if r.is_dir()]
⋮----
words = [w for w in re.split(r"\W+", (name or "").lower()) if w]
ext = "." + kind.strip(". ").lower() if kind and kind.strip(". ") else ""
hits: List[tuple[float, Path]] = []
scanned = 0
⋮----
base_depth = len(root.parts)
⋮----
low = f.lower()
⋮----
p = Path(dirpath) / f
⋮----
out = []
⋮----
rel = str(p.relative_to(home))
⋮----
rel = str(p)
⋮----
"""
    Control PC hardware/media/utilities safely: volume, media keys, brightness, lock PC,
    app usage, startup apps, temp cleanup, and personal user folder search.

    Args:
        action: "media", "brightness", "lock_pc", "app_usage", "startup_apps",
                "set_startup_app", "clean_temp_files", or "find_user_files".
        media_action: For action="media": play_pause, next, previous, stop, mute, unmute, volume_up, volume_down, set_volume.
        level: Volume or brightness level 0-100.
        name: App name (for set_startup_app) or filename keywords (for find_user_files).
        kind: File extension filter (e.g. "pdf", "docx") for find_user_files.
        folder: User folder filter (e.g. "Downloads") for find_user_files.
        day: Day string ("today", "yesterday", or YYYY-MM-DD) for app_usage.
        confirm: True to actually delete >24h temp files (False previews size).
    """
act = (action or "").strip().lower()
⋮----
sub = (media_action or "play_pause").strip().lower().replace(" ", "_").replace("-", "_")
⋮----
lvl = max(0, min(int(level), 100))
sent = _tap_vk(_MEDIA_VKS["volume_down"], 50)
⋮----
sent = _tap_vk(_MEDIA_VKS[sub], 5)
⋮----
sent = _tap_vk(_MEDIA_VKS[sub], 1)
⋮----
ps_cmd = (
r = subprocess.run(
⋮----
locked = bool(ctypes.windll.user32.LockWorkStation())
⋮----
target = (name or "").strip().lower()
⋮----
hit = next((e for e in _get_startup_apps() if target in e["name"].lower()), None)
⋮----
approved_key = r"Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\Run"
enable = bool(level)  # non-zero enables, 0 disables (or bool)
flag = (b"\x02" if enable else b"\x03") + b"\x00" * 11
⋮----
cutoff = time.time() - 86400
dirs = [Path(os.environ.get("TEMP", "")), Path(r"C:\Windows\Temp")]
valid_dirs = [d for d in dict.fromkeys(dirs) if str(d) and d.exists()]
⋮----
total = count = skipped = 0
⋮----
st = os.stat(os.path.join(root, f))
⋮----
freed = deleted = failed = 0
⋮----
fp = os.path.join(root, f)
⋮----
st = os.stat(fp)
⋮----
ok_clean = deleted > 0 or failed == 0
````

## File: nexus_tools/api_discovery.py
````python
"""
NEXUS AI v4.0 — LAW 1.1 STEP 4: API Discovery & Adaptation
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Discovers REST API documentation, models endpoints, and synthesizes
client tools via LAW 1 (CapabilitySynthesizer). The agent writes the
integration code — signup, domain/identity verification, billing, and
CAPTCHA/ToS acceptance need a human, once, per service.

Usage:
    discoverer = get_api_discoverer()
    result = await discoverer.discover("sendgrid")
    if result["status"] == "needs_human_setup":
        print(result["message"])
    else:
        tool = await discoverer.synthesize_client("sendgrid", result)
"""
⋮----
logger = logging.getLogger("nexus.api_discovery")
⋮----
# ─── API Discovery Types ───────────────────────────────────────────────────────
⋮----
@dataclass
class APIEndpoint
⋮----
"""
    A single API endpoint discovered from documentation.

    Fields:
        path: URL path (e.g. "/v3/mail/send").
        method: HTTP method (GET, POST, PUT, DELETE, PATCH).
        description: What this endpoint does.
        auth_type: "api_key" | "bearer" | "basic" | "oauth2" | "none".
        required_params: List of required parameter names.
        optional_params: List of optional parameter names.
        request_body_schema: Dict describing the request body structure.
        response_schema: Dict describing the response structure.
    """
path: str
method: str
description: str = ""
auth_type: str = "api_key"
required_params: List[str] = field(default_factory=list)
optional_params: List[str] = field(default_factory=list)
request_body_schema: Dict[str, Any] = field(default_factory=dict)
response_schema: Dict[str, Any] = field(default_factory=dict)
⋮----
@dataclass
class APIDiscoveryResult
⋮----
"""
    Result of discovering an API.

    Fields:
        service_name: Name of the service.
        base_url: Base URL for all API calls.
        auth_type: Authentication method.
        auth_instructions: How to set up authentication.
        endpoints: List of discovered endpoints.
        docs_url: URL to the API documentation.
        needs_human_setup: True if human action is required.
        setup_instructions: What the human needs to do.
    """
service_name: str
base_url: str = ""
⋮----
auth_instructions: str = ""
endpoints: List[APIEndpoint] = field(default_factory=list)
docs_url: str = ""
needs_human_setup: bool = True
setup_instructions: str = ""
⋮----
# ─── Known API Registry ────────────────────────────────────────────────────────
⋮----
# Pre-mapped API schemas for common services the playbooks need.
# These avoid the need to scrape docs for well-known services.
_KNOWN_APIS: Dict[str, Dict[str, Any]] = {
⋮----
# ─── API Discovery Engine ──────────────────────────────────────────────────────
⋮----
API_DISCOVERY_PROMPT = """You are NEXUS AI's API discovery engine. Given a service name, identify the API documentation URL and key endpoints.
⋮----
CLIENT_SYNTHESIS_PROMPT = """You are NEXUS AI's API client synthesis engine. Generate a Python tool module that wraps the following API.
⋮----
class APIDiscoverer
⋮----
"""
    LAW 1.1 STEP 4: API Discovery & Adaptation.

    Discovers REST API documentation, models endpoints, and synthesizes
    client tools. The agent writes the integration — human handles signup,
    domain verification, billing, and CAPTCHA/ToS acceptance.

    Usage:
        discoverer = get_api_discoverer()
        result = await discoverer.discover("sendgrid")
        if not result.needs_human_setup:
            tool_path = await discoverer.synthesize_client("sendgrid", result)
    """
⋮----
def __init__(self)
⋮----
"""
        Discover an API's endpoints and authentication requirements.

        First checks the known API registry. If not found, uses the LLM
        to search for and model the API from documentation.

        Args:
            service_name: Name of the service (e.g. "sendgrid", "netlify").
            docs_url: Optional URL to API documentation.

        Returns:
            APIDiscoveryResult with endpoints and setup instructions.
        """
service_key = service_name.lower().replace(" ", "_")
⋮----
# Check known API registry first
⋮----
known = _KNOWN_APIS[service_key]
endpoints = [APIEndpoint(**ep) for ep in known.get("endpoints", [])]
⋮----
needs_human_setup=True,  # Human must provide API key
⋮----
# Not in registry — use LLM to discover
⋮----
prompt = API_DISCOVERY_PROMPT.format(
⋮----
response = await self._llm_router.generate(
⋮----
data = json.loads(response.content)
raw_endpoints = data.get("endpoints", [])
endpoints = [
⋮----
def _make_unknown_result(self, service_name: str) -> APIDiscoveryResult
⋮----
"""Create a result for an unknown/unreachable service."""
⋮----
"""
        Synthesize a Python client tool for the discovered API.

        Uses the LLM to generate code that wraps the API endpoints,
        then writes it to the synthesized_plugins directory.

        Args:
            service_name: Name of the service.
            discovery: The API discovery result.

        Returns:
            Dict with "success", "tool_name", "tool_path" keys.
        """
⋮----
endpoints_json = json.dumps([
⋮----
prompt = CLIENT_SYNTHESIS_PROMPT.format(
⋮----
# Extract code from response
code = self._extract_code(response.content)
⋮----
# Extract tool name
tool_name = self._extract_tool_name(code)
⋮----
safe_name = service_name.lower().replace(" ", "_").replace("-", "_")
tool_name = f"t_api_{safe_name}"
⋮----
# Write to file
tool_path = self._plugins_dir / f"{tool_name}.py"
⋮----
# Log success
⋮----
def _extract_code(self, content: str) -> str
⋮----
"""Extract Python code from LLM response."""
⋮----
parts = content.split("```python")
⋮----
parts = content.split("```")
⋮----
part = part.strip()
⋮----
lines = content.strip().split("\n")
code_lines = []
in_code = False
⋮----
in_code = True
⋮----
def _extract_tool_name(self, code: str) -> str
⋮----
"""Extract tool name from code comment."""
⋮----
line = line.strip()
⋮----
def list_synthesized_plugins(self) -> List[str]
⋮----
"""List all synthesized API client plugins."""
⋮----
@lru_cache(maxsize=1)
def get_api_discoverer() -> APIDiscoverer
⋮----
"""
    Return the singleton APIDiscoverer instance.

    Returns:
        APIDiscoverer: The singleton API discoverer instance.
    """
````

## File: nexus_tools/capability_synthesizer.py
````python
"""
NEXUS AI v4.0 — Self-healing capability synthesis engine.
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

When a tool call fails with ModuleNotFoundError, ImportError, or "no capability",
this engine attempts to synthesize a new tool by:
  1. Asking the LLM to generate Python code for the missing capability
  2. Validating the generated code with AST analysis
  3. Writing it to the synthesized_tools directory
  4. Dynamically importing and registering the new tool
  5. Retrying the original tool call

The synthesis pipeline runs up to SYNTHESIS_MAX_RETRIES (default: 3) times
before giving up and reporting the failure to the user.
"""
⋮----
logger = logging.getLogger("nexus.synthesizer")
⋮----
# ─── Synthesis Result ──────────────────────────────────────────────────────────
⋮----
@dataclass
class SynthesisResult
⋮----
"""
    Result of a capability synthesis attempt.

    Fields:
        success: True if a tool was successfully synthesized and registered.
        tool_name: Name of the synthesized tool (e.g. "t23_custom_api").
        tool_path: Filesystem path to the synthesized tool module.
        code: The generated Python code.
        attempts: List of (attempt_number, error) tuples for each retry.
        registered: True if the tool was registered in the registry.
    """
success: bool = False
tool_name: str = ""
tool_path: Optional[Path] = None
code: str = ""
attempts: List[Dict[str, Any]] = field(default_factory=list)
registered: bool = False
⋮----
# ─── Synthesis Prompt Template ─────────────────────────────────────────────────
⋮----
SYNTHESIS_PROMPT = """You are NEXUS AI's capability synthesis engine. Your task is to generate a Python tool that fills a capability gap.
⋮----
# ─── Code Validation ───────────────────────────────────────────────────────────
⋮----
def _validate_generated_code(code: str) -> List[str]
⋮----
"""
    Validate generated Python code for safety and correctness.

    Checks:
    1. Valid Python syntax (AST parse)
    2. No dangerous imports (os.system, subprocess, shutil.rmtree, etc.)
    3. Has an async execute() function
    4. No infinite loops (while True without break/return)

    Args:
        code: The generated Python source code.

    Returns:
        List of validation errors. Empty list = code is valid.
    """
errors: List[str] = []
⋮----
# Check 1: Valid Python syntax
⋮----
tree = ast.parse(code)
⋮----
# Check 2: No dangerous imports
DANGEROUS_MODULES = {"os", "subprocess", "shutil", "ctypes", "multiprocessing"}
DANGEROUS_ATTRS = {"system", "popen", "call", "run", "rmtree", "remove", "unlink"}
⋮----
top_level = alias.name.split(".")[0]
⋮----
top_level = node.module.split(".")[0]
⋮----
# Check 3: Has async execute() function
has_execute = False
⋮----
has_execute = True
# Check signature: (input_data: dict) -> dict
args = node.args.args
⋮----
# Check 4: No infinite while True loops without break/return
⋮----
has_exit = any(
⋮----
# ─── Main Synthesizer ──────────────────────────────────────────────────────────
⋮----
class CapabilitySynthesizer
⋮----
"""
    Self-healing capability synthesis engine.

    When a tool call fails, this engine:
    1. Asks the LLM to generate code for the missing capability
    2. Validates the generated code
    3. Writes it to APP_ROOT/synthesized_tools/
    4. Dynamically imports the new tool
    5. Registers it with the tool registry

    Usage:
        synthesizer = get_capability_synthesizer()
        result = await synthesizer.synthesize(
            task="Send an email",
            failure_reason="ModuleNotFoundError: No module named 'email_client'",
            tools_list="t01_system_command, t02_file_manager",
        )
        if result.success:
            # Retry the original task with result.tool_name
    """
⋮----
def __init__(self)
⋮----
self._registry = None  # Set by set_registry()
⋮----
def set_registry(self, registry) -> None
⋮----
"""Set the tool registry for registering synthesized tools."""
⋮----
"""
        Attempt to synthesize a new capability.

        Args:
            task: The original user task that failed.
            failure_reason: The error message from the failed tool call.
            tools_list: Comma-separated list of currently available tools.

        Returns:
            SynthesisResult with success status and tool metadata.
        """
max_retries = self._settings.SYNTHESIS_MAX_RETRIES
result = SynthesisResult()
⋮----
attempt_start = time.perf_counter()
⋮----
# Step 1: Ask LLM to generate code
prompt = SYNTHESIS_PROMPT.format(
⋮----
response = await self._llm_router.generate(
⋮----
# Step 2: Extract code from response
code = self._extract_code(response.content)
⋮----
# Step 3: Validate code
validation_errors = _validate_generated_code(code)
⋮----
# Step 4: Extract tool name from code comment
tool_name = self._extract_tool_name(code)
⋮----
tool_name = f"t_synthesized_{uuid.uuid4().hex[:8]}"
⋮----
# Step 5: Write to file
tool_path = self._synthesis_dir / f"{tool_name}.py"
⋮----
# Step 6: Dynamically import
⋮----
spec = importlib.util.spec_from_file_location(tool_name, str(tool_path))
⋮----
module = importlib.util.module_from_spec(spec)
# Don't add to sys.modules permanently — just load and register
⋮----
# Clean up failed file
⋮----
# Step 7: Register with registry (supports real ToolRegistry.register and legacy mocks)
registered = False
⋮----
exec_fn = getattr(module, "execute", None)
⋮----
def _make_synthesized_tool(fn_ref: Any, tname: str, tdoc: str)
⋮----
payload = dict(input_data) if isinstance(input_data, dict) else {}
⋮----
out = await fn_ref(payload)
⋮----
doc_text = (module.__doc__ or f"Synthesized tool: {tool_name}").strip()
wrapped_tool = _make_synthesized_tool(exec_fn, tool_name, doc_text)
⋮----
registered = True
⋮----
# Success!
⋮----
# Log success
⋮----
# All attempts failed
⋮----
def _extract_code(self, content: str) -> str
⋮----
"""
        Extract Python code from LLM response.

        Handles:
        - ```python ... ``` blocks
        - ``` ... ``` blocks
        - Raw code without fences

        Args:
            content: Raw LLM response.

        Returns:
            Extracted Python code, or empty string if not found.
        """
# Pattern 1: ```python ... ```
⋮----
parts = content.split("```python")
⋮----
code_part = parts[1].split("```")[0]
⋮----
# Pattern 2: ``` ... ```
⋮----
parts = content.split("```")
⋮----
part = part.strip()
⋮----
# Pattern 3: No fences — try to find code directly
lines = content.strip().split("\n")
code_lines = []
in_code = False
⋮----
in_code = True
⋮----
def _extract_tool_name(self, code: str) -> str
⋮----
"""
        Extract tool name from code comment.

        Looks for: # tool_name: tXX_descriptive_name

        Args:
            code: The generated Python code.

        Returns:
            Tool name string, or empty string if not found.
        """
⋮----
line = line.strip()
⋮----
async def close(self) -> None
⋮----
"""Clean up resources."""
⋮----
@lru_cache(maxsize=1)
def get_capability_synthesizer() -> CapabilitySynthesizer
⋮----
"""
    Return the singleton CapabilitySynthesizer instance.

    Returns:
        CapabilitySynthesizer: The singleton synthesizer instance.
    """
````

## File: nexus_ui/animation_engine.py
````python
"""
NEXUS AI v4.0 — Advanced JARVIS Animation Engine
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Provides canvas-based animations optimized for i3 7th Gen:
- Multi-layer particle system (ambient, gold, reactive)
- Iron Man style arc reactor (rotating rings, pulsing core)
- Holographic scanline overlay
- Audio-responsive waveform with frequency bands
- Connection pulse animations for DAG
- Adaptive frame rate to maintain 30-60 FPS on low-power CPU
"""
⋮----
logger = logging.getLogger("nexus.ui.animation")
⋮----
# ─── Constants ───────────────────────────────────────────────────────────────
⋮----
MAX_PARTICLES: int = 120
"""Maximum particles before performance degrades on i3."""
⋮----
PARTICLE_SPEED: float = 0.4
"""Base particle movement speed in pixels per frame."""
⋮----
ARC_REACTOR_RINGS: int = 4
"""Number of rotating rings in arc reactor."""
⋮----
ARC_REACTOR_SEGMENTS: int = 32
"""Number of segments per ring."""
⋮----
WAVEFORM_BARS: int = 64
"""Number of bars in the waveform display."""
⋮----
SCANLINE_COUNT: int = 40
"""Number of horizontal scanlines."""
⋮----
FRAME_BUDGET_MS: float = 16.67
"""Target frame budget for 60 FPS (16.67ms)."""
⋮----
PARTICLE_TYPES = Enum("ParticleType", "AMBIENT GOLD REACTIVE CURSOR")
⋮----
# ─── Data Classes ────────────────────────────────────────────────────────────
⋮----
@dataclass
class Particle
⋮----
"""A single ambient particle with type-specific behavior."""
x: float
y: float
vx: float
vy: float
size: int
alpha: float
color: str
life: float = 1.0
max_life: float = 1.0
ptype: str = "AMBIENT"
angle: float = 0.0
orbit_center_x: float = 0.0
orbit_center_y: float = 0.0
orbit_radius: float = 0.0
orbit_speed: float = 0.0
⋮----
@dataclass
class ArcReactorRing
⋮----
"""A single rotating ring in the arc reactor."""
radius: float
segments: int
angle: float
speed: float
⋮----
pulse_phase: float = 0.0
glow_intensity: float = 1.0
⋮----
@dataclass
class ArcReactorCore
⋮----
"""Central core of the arc reactor."""
⋮----
pulse: float = 0.0
pulse_speed: float = 2.0
color: str = "#00d4ff"
glow_radius: float = 0.0
⋮----
@dataclass
class Scanline
⋮----
"""Holographic scanline effect."""
⋮----
thickness: int = 1
⋮----
@dataclass
class WaveformBand
⋮----
"""Frequency band for waveform visualization."""
index: int
value: float = 0.0
target: float = 0.0
smoothing: float = 0.3
⋮----
is_gold: bool = False
⋮----
@dataclass
class ConnectionPulse
⋮----
"""Animated pulse traveling along DAG connections."""
⋮----
target_x: float
target_y: float
progress: float = 0.0
speed: float = 0.02
⋮----
size: float = 4.0
⋮----
# ─── Animation Engine ────────────────────────────────────────────────────────
⋮----
class AnimationEngine
⋮----
"""
    Manages all canvas-based UI animations for JARVIS-style HUD.
    
    Design notes for i3 7th Gen:
    - Particle count auto-scales based on measured frame time.
    - All animation state is pre-computed, not rendered per frame.
    - Uses simple physics (no collision detection) to keep math cheap.
    - Batched rendering to minimize canvas operations.
    """
⋮----
def __init__(self)
⋮----
# Particle systems (multiple layers)
⋮----
# Arc reactor (Iron Man style)
⋮----
# Holographic scanlines
⋮----
# Waveform (audio visualization)
⋮----
# Connection pulses (DAG visualization)
⋮----
# Performance tracking
⋮----
# Canvas references
⋮----
self._hud_canvas: Optional[object] = None  # Main HUD canvas for scanlines
⋮----
# Mouse interaction
⋮----
# Reactor state
⋮----
# Initialize particles
⋮----
"""Set canvas references for rendering."""
⋮----
def set_mouse_position(self, x: float, y: float) -> None
⋮----
"""Update mouse position for reactive particles."""
⋮----
def set_reactor_intensity(self, intensity: float) -> None
⋮----
"""Set arc reactor intensity (0.0 to 1.0)."""
⋮----
def trigger_reactive_particles(self, x: float, y: float, count: int = 8) -> None
⋮----
"""Spawn reactive particles at a position (e.g., on click)."""
⋮----
angle = random.uniform(0, 2 * math.pi)
speed = random.uniform(2, 5)
particle = Particle(
⋮----
def add_connection_pulse(self, x1: float, y1: float, x2: float, y2: float, color: str = None) -> None
⋮----
"""Add a pulse traveling along a connection line."""
pulse_color = color or self._theme.colors.accent_primary
⋮----
def update(self, dt: float) -> None
⋮----
"""
        Update all animation states for the current frame.
        
        Args:
            dt: Delta time in seconds since last frame.
        """
⋮----
def reset_particles(self) -> None
⋮----
"""Reinitialize all particle systems."""
⋮----
ambient_count = int(self._particle_count * 0.6)
gold_count = int(self._particle_count * 0.25)
⋮----
def set_waveform_levels(self, levels: List[float]) -> None
⋮----
"""
        Set waveform bar levels from audio input.
        
        Args:
            levels: List of float values 0.0-1.0 for each band.
        """
⋮----
band = self.waveform_bands[i]
target = min(1.0, max(0.0, levels[i]))
⋮----
def _update_particles(self, dt: float) -> None
⋮----
"""Update all particle systems."""
speed_mult = PARTICLE_SPEED * dt * 60
⋮----
# Update ambient particles
⋮----
# Mouse attraction for ambient particles
⋮----
dx = self._mouse_x - particle.x
dy = self._mouse_y - particle.y
dist = math.hypot(dx, dy)
⋮----
force = (150 - dist) / 150 * 0.3
⋮----
# Update gold particles (slower, more graceful)
⋮----
# Update reactive particles (short-lived, fast)
⋮----
particle.vx *= 0.98  # Friction
⋮----
def _add_particle(self, ptype: str) -> None
⋮----
"""Add a new particle of specified type."""
⋮----
width = int(self._particle_canvas.winfo_width())
height = int(self._particle_canvas.winfo_height())
⋮----
edge = random.choice(["left", "right", "top", "bottom"])
⋮----
vx = random.uniform(0.1, 0.5)
vy = random.uniform(-0.2, 0.2)
⋮----
vx = random.uniform(-0.5, -0.1)
⋮----
vx = random.uniform(-0.2, 0.2)
vy = random.uniform(0.1, 0.5)
⋮----
vy = random.uniform(-0.5, -0.1)
⋮----
def _init_arc_reactor(self) -> None
⋮----
"""Initialize Iron Man style arc reactor with multiple rotating rings."""
colors = self._theme.colors
⋮----
# Core
⋮----
# Rings - inner to outer
ring_configs = [
⋮----
def _update_arc_reactor(self, dt: float) -> None
⋮----
"""Update arc reactor rotation and pulse."""
⋮----
# Update core pulse
core = self.arc_reactor_core
⋮----
# Alternate core color between cyan and gold
⋮----
# Update rings
⋮----
# Alternate ring colors
⋮----
def _init_scanlines(self) -> None
⋮----
"""Initialize holographic scanlines."""
⋮----
def _update_scanlines(self, dt: float) -> None
⋮----
"""Update scanline positions."""
⋮----
def _init_waveform(self) -> None
⋮----
"""Initialize waveform frequency bands."""
⋮----
is_gold = (i % 8 == 0)  # Every 8th bar is gold
⋮----
def _update_waveform(self, dt: float) -> None
⋮----
"""Smooth waveform bands toward targets."""
⋮----
# Decay target toward zero
⋮----
def _update_connection_pulses(self, dt: float) -> None
⋮----
"""Update connection pulses along DAG edges."""
⋮----
# Interpolate position
⋮----
def _update_performance(self, dt: float) -> None
⋮----
"""Track frame times and adjust particle count adaptively."""
now = time.perf_counter()
⋮----
frame_ms = (now - self._last_frame_time) * 1000
⋮----
# Keep last 30 frame times
⋮----
# Check if we need to reduce particles
⋮----
avg_frame_ms = sum(self._frame_times[-10:]) / 10
if avg_frame_ms > 33:  # Below 30 FPS
⋮----
elif avg_frame_ms < 16:  # Above 60 FPS
target = min(self._particle_count, self._adaptive_count + 5)
⋮----
def _trim_particles(self) -> None
⋮----
"""Trim particle arrays to adaptive count."""
total_target = self._adaptive_count
ambient_target = int(total_target * 0.6)
gold_target = int(total_target * 0.25)
⋮----
@property
    def current_particle_count(self) -> int
⋮----
"""Get current adaptive particle count."""
⋮----
@property
    def current_fps(self) -> float
⋮----
"""Calculate current FPS from frame times."""
⋮----
avg_ms = sum(self._frame_times[-10:]) / min(10, len(self._frame_times))
⋮----
# ─── Rendering Functions ─────────────────────────────────────────────────────
⋮----
def render_particles(engine: AnimationEngine, canvas: object) -> None
⋮----
"""Render all particle systems to canvas."""
⋮----
# Render ambient particles
⋮----
alpha_int = int(p.alpha * 255)
color = _hex_with_alpha(p.color, alpha_int)
⋮----
# Render gold particles
⋮----
# Render reactive particles (with glow)
⋮----
# Outer glow
glow_size = p.size + 3
glow_alpha = int(p.alpha * 100)
glow_color = _hex_with_alpha(p.color, glow_alpha)
⋮----
def render_arc_reactor(engine: AnimationEngine, canvas: object) -> None
⋮----
"""Render Iron Man style arc reactor to canvas."""
⋮----
core = engine.arc_reactor_core
cx = canvas.winfo_width() // 2
cy = canvas.winfo_height() // 2
⋮----
# Update core position
⋮----
# Draw outer glow (multiple layers for bloom effect)
⋮----
glow_r = core.glow_radius + i * 15
alpha = int(30 * engine._reactor_intensity * (1 - i * 0.2))
⋮----
glow_color = _hex_with_alpha(core.color, alpha)
⋮----
# Draw rings
⋮----
# Draw core
core_r = core.radius
# Core background
⋮----
# Core inner glow
inner_r = core_r - 4
core_alpha = int(200 * engine._reactor_intensity)
core_color = _hex_with_alpha(core.color, core_alpha)
⋮----
# Core center highlight
highlight_r = inner_r // 2
⋮----
# Center crosshair lines
line_len = core_r + 10
⋮----
def _draw_arc_ring(canvas: object, cx: int, cy: int, ring: ArcReactorRing, intensity: float) -> None
⋮----
"""Draw a single arc reactor ring with segments."""
r = ring.radius
segments = ring.segments
angle_offset = math.radians(ring.angle)
segment_angle = 2 * math.pi / segments
⋮----
alpha = int(255 * ring.alpha * ring.glow_intensity * intensity)
⋮----
color = _hex_with_alpha(ring.color, alpha)
⋮----
# Only draw some segments for dashed effect
⋮----
a1 = i * segment_angle + angle_offset
a2 = a1 + segment_angle * random.uniform(0.3, 0.8)
⋮----
x1 = cx + r * math.cos(a1)
y1 = cy + r * math.sin(a1)
x2 = cx + r * math.cos(a2)
y2 = cy + r * math.sin(a2)
⋮----
# Outer ring outline
outline_alpha = int(alpha * 0.3)
outline_color = _hex_with_alpha(ring.color, outline_alpha)
⋮----
def render_scanlines(engine: AnimationEngine, canvas: object) -> None
⋮----
"""Render holographic scanline overlay."""
⋮----
width = canvas.winfo_width()
⋮----
alpha_int = int(line.alpha * 255)
color = _hex_with_alpha(line.color, alpha_int)
y = int(line.y)
⋮----
def render_waveform(engine: AnimationEngine, canvas: object) -> None
⋮----
"""Render audio waveform visualization."""
⋮----
height = canvas.winfo_height()
center_y = height // 2
⋮----
bar_width = max(2, width // WAVEFORM_BARS - 1)
⋮----
bar_height = band.value * (height * 0.8)
x = i * (bar_width + 1) + 2
⋮----
alpha = int(180 + 75 * band.value)
color = _hex_with_alpha(band.color, alpha)
⋮----
# Main bar (upward)
⋮----
# Mirror bar (downward)
⋮----
# Peak indicator
⋮----
peak_alpha = int(255 * band.value)
peak_color = _hex_with_alpha(band.color, peak_alpha)
⋮----
def render_connection_pulses(engine: AnimationEngine, canvas: object) -> None
⋮----
"""Render animated pulses on DAG connections."""
⋮----
alpha = int(255 * (1 - pulse.progress) * 0.8)
⋮----
color = _hex_with_alpha(pulse.color, alpha)
size = pulse.size * (1 - pulse.progress * 0.5)
⋮----
# Trail effect
trail_size = size * 0.6
trail_alpha = int(alpha * 0.4)
trail_color = _hex_with_alpha(pulse.color, trail_alpha)
⋮----
def _hex_with_alpha(hex_color: str, alpha: int) -> str
⋮----
"""Add alpha channel to hex color (returns tkinter-compatible format)."""
# Tkinter doesn't support alpha in hex directly, so we blend with black
# For actual alpha, we'd need to use PhotoImage or similar
# This is a simplified version - in practice, we'd use a different approach
alpha = max(0, min(255, alpha))
⋮----
# Blend with black background for simulated alpha
r = int(hex_color[1:3], 16)
g = int(hex_color[3:5], 16)
b = int(hex_color[5:7], 16)
r = int(r * alpha / 255)
g = int(g * alpha / 255)
b = int(b * alpha / 255)
⋮----
def render_all(engine: AnimationEngine) -> None
⋮----
"""Render all animation layers to their respective canvases."""
````

## File: nexus_ui/dag_visualizer.py
````python
"""
NEXUS AI v4.0 — JARVIS DAG Execution Visualization
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Displays a directed acyclic graph (DAG) of task execution nodes with
real-time status updates (pending/running/success/failed).
Futuristic JARVIS-style rendering with glow effects, animated connections,
and holographic node visualization.
"""
⋮----
logger = logging.getLogger("nexus.ui.dag")
⋮----
class NodeStatus(Enum)
⋮----
"""Status of a DAG execution node."""
PENDING = "pending"
RUNNING = "running"
SUCCESS = "success"
FAILED = "failed"
SKIPPED = "skipped"
⋮----
@dataclass
class DAGNode
⋮----
"""A single node in the task execution DAG."""
id: str
label: str
status: NodeStatus = NodeStatus.PENDING
depends_on: List[str] = field(default_factory=list)
duration_ms: float = 0.0
error: Optional[str] = None
x: float = 0.0
y: float = 0.0
width: float = 160.0
height: float = 48.0
⋮----
# Animation state
pulse_phase: float = 0.0
glow_intensity: float = 0.0
entry_animation: float = 0.0  # 0 to 1
⋮----
@dataclass
class ConnectionLine
⋮----
"""Animated connection between nodes."""
from_id: str
to_id: str
progress: float = 0.0  # For data flow animation
particles: List[Dict] = field(default_factory=list)
⋮----
class DAGVisualizer
⋮----
"""
    Real-time DAG execution visualization with JARVIS aesthetics.
    
    Features:
    - Layered node layout with smooth positioning
    - Glowing nodes with status-based colors
    - Animated data flow along connections
    - Particle effects on node activation
    - Holographic panel styling
    """
⋮----
def __init__(self)
⋮----
# Particle effects for node transitions
⋮----
def set_canvas_size(self, width: int, height: int) -> None
⋮----
"""Set the canvas dimensions for layout calculation."""
⋮----
def set_dag_plan(self, plan: Dict[str, Any]) -> None
⋮----
"""
        Load a DAG plan from the task planner.
        
        Args:
            plan: Dict with 'steps' list containing step definitions
                  with 'id', 'label', and 'depends_on' fields.
        """
⋮----
steps = plan.get("steps", [])
⋮----
# Create nodes
⋮----
node_id = step.get("id", f"step_{len(self.nodes)}")
⋮----
# Create connections
⋮----
# Calculate layout
⋮----
# Initialize entry animations
⋮----
"""
        Update the status of a DAG node.
        
        Args:
            node_id: ID of the node to update.
            status: New status.
            duration_ms: Execution duration in milliseconds.
            error: Error message if failed.
        """
⋮----
node = self.nodes[node_id]
old_status = node.status
⋮----
# Trigger animations on status change
⋮----
# Animate connection flow
⋮----
# Spawn flow particles
⋮----
def _spawn_node_particles(self, node_id: str, ptype: str) -> None
⋮----
"""Spawn particle effect at node."""
⋮----
cx = node.x + node.width / 2
cy = node.y + node.height / 2
⋮----
particles = []
count = 12 if ptype == "activate" else 20
colors = {
palette = colors.get(ptype, [self._theme.colors.accent_primary])
⋮----
angle = random.uniform(0, 2 * math.pi)
speed = random.uniform(1, 4)
⋮----
def get_node_color(self, status: NodeStatus) -> str
⋮----
"""Get the color for a node based on its status."""
⋮----
def get_node_glow_color(self, status: NodeStatus) -> str
⋮----
"""Get the glow color for a node."""
⋮----
def update_animations(self, dt: float) -> None
⋮----
"""Update all animation states."""
⋮----
# Update node entry animations
⋮----
# Pulse for running nodes
⋮----
# Update connection flow particles
⋮----
# Update node particles
⋮----
def render(self, canvas: object) -> None
⋮----
"""
        Render the DAG on a tkinter Canvas with JARVIS styling.
        
        Args:
            canvas: tkinter Canvas widget to draw on.
        """
⋮----
# Draw connection lines first (behind nodes)
⋮----
from_node = self.nodes[conn.from_id]
to_node = self.nodes[conn.to_id]
⋮----
# Draw nodes
⋮----
# Draw node particles on top
⋮----
def _draw_node(self, canvas: object, node: DAGNode) -> None
⋮----
"""Draw a single DAG node with JARVIS styling."""
# Apply entry animation
entry_scale = node.entry_animation
⋮----
x = node.x
y = node.y
w = node.width * entry_scale
h = node.height * entry_scale
cx = x + node.width / 2
cy = y + node.height / 2
x = cx - w / 2
y = cy - h / 2
⋮----
status = node.status
base_color = self.get_node_color(status)
glow_color = self.get_node_glow_color(status)
text_color = self._theme.colors.text_primary
⋮----
# Glow layers (for running/active nodes)
⋮----
glow_r = int(node.glow_intensity * 8)
⋮----
alpha = int(30 * node.glow_intensity * (1 - i / glow_r))
⋮----
gcolor = self._blend_color(glow_color, alpha)
⋮----
# Rounded corners for glow
⋮----
# Node background panel
bg_color = self._theme.colors.bg_tertiary
⋮----
# Subtle animated background for running
bg_color = self._blend_color(base_color, 30)
⋮----
bg_color = self._blend_color(self._theme.colors.accent_success, 20)
⋮----
bg_color = self._blend_color(self._theme.colors.accent_error, 20)
⋮----
# Rounded rectangle background
radius = 8
⋮----
# Top accent bar
bar_h = 3
⋮----
# Only round top corners
⋮----
# Status indicator (animated)
dot_x = x + 14
dot_y = y + h / 2
dot_r = 6
⋮----
# Pulsing ring
pulse_r = dot_r + math.sin(node.pulse_phase * 2) * 3
pulse_alpha = int(100 * (0.5 + 0.5 * math.sin(node.pulse_phase)))
pulse_color = self._blend_color(base_color, pulse_alpha)
⋮----
# Status dot
dot_color = base_color
⋮----
# Inner highlight for running/success
⋮----
hl_r = dot_r - 2
hl_color = self._blend_color("#ffffff", 180)
⋮----
# Label text
label_x = x + 28
label_y = y + h / 2
label_text = node.label[:22]
⋮----
# Duration text
⋮----
dur_x = x + w - 12
dur_y = y + h + 14
dur_text = f"{node.duration_ms:.0f}ms"
⋮----
# Error indicator
⋮----
err_x = x + w / 2
err_y = y + h + 28
⋮----
def _draw_connection(self, canvas: object, from_node: DAGNode, to_node: DAGNode, conn: ConnectionLine) -> None
⋮----
"""Draw a futuristic connection between two nodes."""
x1 = from_node.x + from_node.width
y1 = from_node.y + from_node.height / 2
x2 = to_node.x
y2 = to_node.y + to_node.height / 2
⋮----
# Determine connection color based on source node status
⋮----
line_color = self._theme.colors.dag_success
⋮----
line_color = self._theme.colors.dag_running
⋮----
line_color = self._theme.colors.dag_failed
⋮----
line_color = self._theme.colors.border_primary
⋮----
# Curved path (bezier curve)
ctrl_x = (x1 + x2) / 2
ctrl_y = y1  # Straight horizontal with slight curve
⋮----
# Draw main line with multiple segments for curve
segments = 20
⋮----
t1 = i / segments
t2 = (i + 1) / segments
⋮----
# Quadratic bezier
sx1 = (1 - t1)**2 * x1 + 2 * (1 - t1) * t1 * ctrl_x + t1**2 * x2
sy1 = (1 - t1)**2 * y1 + 2 * (1 - t1) * t1 * ctrl_y + t1**2 * y2
sx2 = (1 - t2)**2 * x1 + 2 * (1 - t2) * t2 * ctrl_x + t2**2 * x2
sy2 = (1 - t2)**2 * y1 + 2 * (1 - t2) * t2 * ctrl_y + t2**2 * y2
⋮----
# Vary alpha along path
alpha = int(150 * (1 - t1 * 0.3))
seg_color = self._blend_color(line_color, alpha)
⋮----
# Arrow head at destination
⋮----
# Animated flow particles
⋮----
t = p["pos"]
px = (1 - t)**2 * x1 + 2 * (1 - t) * t * ctrl_x + t**2 * x2
py = (1 - t)**2 * y1 + 2 * (1 - t) * t * ctrl_y + t**2 * y2
⋮----
size = p["size"] * p["alpha"]
alpha = int(255 * p["alpha"])
pcolor = self._blend_color(self._theme.colors.accent_primary, alpha)
⋮----
# Trail
trail_t = max(0, t - 0.05)
tx = (1 - trail_t)**2 * x1 + 2 * (1 - trail_t) * trail_t * ctrl_x + trail_t**2 * x2
ty = (1 - trail_t)**2 * y1 + 2 * (1 - trail_t) * trail_t * ctrl_y + trail_t**2 * y2
trail_size = size * 0.5
trail_alpha = int(alpha * 0.3)
trail_color = self._blend_color(self._theme.colors.accent_primary, trail_alpha)
⋮----
def _draw_arrow_head(self, canvas: object, x: float, y: float, ctrl_x: float, ctrl_y: float, color: str) -> None
⋮----
"""Draw arrow head at end of connection."""
# Calculate angle from control point to end
angle = math.atan2(y - ctrl_y, x - ctrl_x)
⋮----
arrow_size = 10
# Arrow points
ax1 = x - arrow_size * math.cos(angle - 0.4)
ay1 = y - arrow_size * math.sin(angle - 0.4)
ax2 = x - arrow_size * math.cos(angle + 0.4)
ay2 = y - arrow_size * math.sin(angle + 0.4)
⋮----
def _draw_particles(self, canvas: object, particles: List[Dict]) -> None
⋮----
"""Draw particle effects."""
⋮----
alpha = int(255 * (p["life"] / p["max_life"]) * p.get("alpha", 1.0))
⋮----
color = self._blend_color(p["color"], alpha)
size = p["size"] * (p["life"] / p["max_life"])
⋮----
"""Draw a rounded rectangle on canvas."""
r = min(radius, w/2, h/2)
⋮----
# Main rectangles
⋮----
# Four corners
⋮----
def _blend_color(self, hex_color: str, alpha: int) -> str
⋮----
"""Blend hex color with black background for simulated alpha."""
alpha = max(0, min(255, alpha))
⋮----
# Parse hex
hex_color = hex_color.lstrip('#')
⋮----
hex_color = ''.join(c*2 for c in hex_color)
⋮----
r = int(hex_color[0:2], 16)
g = int(hex_color[2:4], 16)
b = int(hex_color[4:6], 16)
⋮----
# Blend with black (0,0,0)
r = int(r * alpha / 255)
g = int(g * alpha / 255)
b = int(b * alpha / 255)
⋮----
def _calculate_layout(self) -> None
⋮----
"""Calculate node positions using a simple layered layout."""
⋮----
# Find root nodes (no dependencies)
root_ids = [
⋮----
# Simple BFS layering
layers: List[List[str]] = []
visited: set = set()
current_layer = root_ids
⋮----
next_layer = []
⋮----
node = self.nodes[nid]
# Find nodes that depend on this one
⋮----
# Also add any unvisited nodes that have all deps satisfied
⋮----
current_layer = next_layer
⋮----
# Position nodes by layer
start_y = self._padding
⋮----
count = len(layer)
total_width = count * self._node_spacing_x
start_x = (self._canvas_width - total_width) / 2
⋮----
# Stagger entry animation
````

## File: nexus_ui/theme_engine.py
````python
"""
NEXUS AI v4.0 — Color palette, font loading, DPI scaling, theme switching.
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Provides theme management for the CustomTkinter HUD with JARVIS-inspired themes:
- jarvis (default): Iron Man JARVIS - deep blue/black with gold/cyan accents
- jarvis_classic: Original JARVIS - dark blue with warm gold accents
- jarvis_prime: Enhanced JARVIS - true black with electric blue/cyan
- midnight_blue: Deep blue with gold accents
- void_black: True black with purple accents

All themes are OLED-friendly with true black backgrounds.
"""
⋮----
logger = logging.getLogger("nexus.ui.theme")
⋮----
@dataclass(frozen=True)
class ThemeColors
⋮----
"""
    Immutable color palette for a NEXUS AI theme.
    
    All colors are hex strings (e.g., "#1a1a2e").
    """
# Background colors
bg_primary: str = "#000000"        # Main background - true black
bg_secondary: str = "#0a0a12"      # Panel background - deep blue-black
bg_tertiary: str = "#10101a"       # Input/button background
bg_hover: str = "#1a1a2e"          # Hover state
bg_glass: str = "#0d0d1a"          # Glass panel background
bg_glass_border: str = "#1a1a3a"   # Glass panel border
⋮----
# Text colors
text_primary: str = "#e8f0ff"       # Primary text - cool white
text_secondary: str = "#8899bb"    # Secondary/muted text
text_accent: str = "#00d4ff"       # Accent text - electric cyan
text_gold: str = "#ffd700"         # Gold accent text
text_dim: str = "#445577"          # Dim text
⋮----
# Accent colors - JARVIS palette
accent_primary: str = "#00d4ff"    # Primary accent - electric cyan
accent_secondary: str = "#0099cc"  # Secondary accent - deep cyan
accent_gold: str = "#ffd700"       # Gold - JARVIS signature
accent_gold_dim: str = "#ccaa00"   # Dim gold
accent_success: str = "#00ff88"    # Success - bright green
accent_warning: str = "#ffaa00"    # Warning - amber
accent_error: str = "#ff3344"      # Error - red
accent_info: str = "#4488ff"       # Info - blue
⋮----
# Border colors
border_primary: str = "#1a2a4a"    # Default border - subtle blue
border_focus: str = "#00d4ff"      # Focus border - cyan
border_gold: str = "#ffd700"       # Gold border
border_error: str = "#ff3344"      # Error border
border_glass: str = "#2a3a5a"      # Glass border
⋮----
# Animation colors
particle_color: str = "#00d4ff"    # Particle system - cyan
particle_gold: str = "#ffd700"     # Gold particles
arc_reactor_color: str = "#00d4ff" # Arc reactor - cyan
arc_reactor_gold: str = "#ffd700"  # Arc reactor - gold
waveform_color: str = "#00d4ff"    # Waveform - cyan
waveform_gold: str = "#ffd700"     # Waveform - gold
scanline_color: str = "#003344"    # Scanline overlay
glow_cyan: str = "#00d4ff"         # Cyan glow
glow_gold: str = "#ffd700"         # Gold glow
⋮----
# DAG visualization colors
dag_pending: str = "#2a3a5a"       # Pending node
dag_running: str = "#00d4ff"       # Running node - cyan
dag_running_gold: str = "#ffd700"  # Running node - gold
dag_success: str = "#00ff88"       # Completed node
dag_failed: str = "#ff3344"        # Failed node
dag_glow: str = "#00d4ff"          # Node glow
⋮----
# Font configuration
font_family: str = "Segoe UI"      # Primary font
font_mono: str = "Consolas"        # Monospace font
font_size_small: int = 11
font_size_normal: int = 13
font_size_large: int = 16
font_size_xl: int = 20
font_size_title: int = 28
font_size_hero: int = 48
⋮----
# ─── Theme Definitions ──────────────────────────────────────────────────────
⋮----
JARVIS = ThemeColors(
⋮----
JARVIS_CLASSIC = ThemeColors(
⋮----
JARVIS_PRIME = ThemeColors(
⋮----
MIDNIGHT_BLUE = ThemeColors(
⋮----
VOID_BLACK = ThemeColors(
⋮----
THEMES: Dict[str, ThemeColors] = {
⋮----
class ThemeEngine
⋮----
"""
    Manages theme selection, font loading, and DPI scaling.
    
    Provides:
    - Theme switching at runtime
    - Font family resolution per platform
    - DPI-aware scaling
    - Color palette access
    """
⋮----
def __init__(self)
⋮----
@property
    def colors(self) -> ThemeColors
⋮----
"""Get current theme colors."""
⋮----
@property
    def theme_name(self) -> str
⋮----
"""Get current theme name."""
⋮----
@property
    def dpi_scale(self) -> float
⋮----
"""Get DPI scaling factor (system DPI only, not user font scale)."""
⋮----
def set_theme(self, theme_name: str) -> None
⋮----
"""
        Switch to a different theme at runtime.
        
        Args:
            theme_name: One of "dark_platinum", "midnight_blue", "void_black".
        
        Raises:
            ValueError: If theme_name is not recognized.
        """
⋮----
def get_font(self, size: str = "normal", bold: bool = False) -> Tuple[str, int, str]
⋮----
"""
        Get a font tuple for CustomTkinter.
        
        Args:
            size: One of "small", "normal", "large", "xl", "title", "hero".
            bold: Whether to use bold weight.
        
        Returns:
            Tuple of (font_family, font_size, weight).
        """
sizes = {
# Use base size with user font scale only (CustomTkinter handles DPI scaling internally)
base_size = sizes.get(size, self._current_colors.font_size_normal)
font_size = int(base_size * self._settings.UI_FONT_SCALE)
weight = "bold" if bold else "normal"
⋮----
def get_mono_font(self, size: str = "normal") -> Tuple[str, int]
⋮----
"""
        Get a monospace font tuple.
        
        Args:
            size: One of "small", "normal", "large".
        
        Returns:
            Tuple of (font_family, font_size).
        """
⋮----
def _detect_dpi_scale(self) -> float
⋮----
"""Detect system DPI scaling factor."""
⋮----
root = tk.Tk()
dpi = root.winfo_fpixels("1i")
⋮----
return dpi / 96.0  # 96 DPI is standard
⋮----
def _resolve_font_family(self) -> str
⋮----
"""Resolve the best available font family for the platform."""
system = platform.system()
⋮----
def _resolve_mono_font(self) -> str
⋮----
"""Resolve the best available monospace font for the platform."""
⋮----
@lru_cache(maxsize=1)
def get_theme_engine() -> ThemeEngine
⋮----
"""
    Return the singleton ThemeEngine instance.
    
    Returns:
        ThemeEngine: The singleton theme engine.
    """
````

## File: pyproject.toml
````toml
[build-system]
requires = ["setuptools>=68.0", "wheel"]
build-backend = "setuptools.build_meta"

[project]
name = "nexus-ai"
version = "4.0.0"
description = "Local-first autonomous desktop AI assistant"
readme = "README.md"
requires-python = ">=3.10"

[project.scripts]
nexus = "nexus_cli.cli:cli"

[tool.ruff]
target-version = "py312"
line-length = 120
exclude = [
    ".git",
    "build",
    "dist",
    "extras",
    "frontend",
    "venv",
    "__pycache__",
]

[tool.ruff.lint]
select = ["E4", "E7", "E9", "F", "B"]

[tool.pytest.ini_options]
testpaths = ["tests"]
asyncio_mode = "auto"
````

## File: README.md
````markdown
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
````

## File: start-nexus.bat
````batch
@echo off
REM NEXUS AI v4.0 — Silent Launcher (uses pythonw.exe by default so no console flashes)
setlocal EnableDelayedExpansion
cd /d "%~dp0"

set "PYW_CMD="
set "PY_CMD="
if exist "venv\Scripts\pythonw.exe" set "PYW_CMD=venv\Scripts\pythonw.exe"
if exist "venv\Scripts\python.exe" set "PY_CMD=venv\Scripts\python.exe"
if not defined PY_CMD (
    where pythonw >nul 2>&1 && set "PYW_CMD=pythonw"
    where python >nul 2>&1 && set "PY_CMD=python"
)

set "CONSOL_MODE=0"
if /I "%~1"=="--console" (
    set "CONSOL_MODE=1"
    shift
)

if exist "dist\NexusAI\NexusAI.exe" (
    if "%CONSOL_MODE%"=="0" (
        start "" /B "dist\NexusAI\NexusAI.exe" %*
        exit /b 0
    ) else (
        "dist\NexusAI\NexusAI.exe" %*
        exit /b %errorlevel%
    )
)

if "%CONSOL_MODE%"=="1" if defined PY_CMD (
    "%PY_CMD%" main.py --ui-mode web %*
    exit /b %errorlevel%
)

if defined PYW_CMD (
    start "" /B "%PYW_CMD%" -m nexus_ui.tray_launcher %*
    exit /b 0
)

if defined PY_CMD (
    start "" /B "%PY_CMD%" main.py --ui-mode web %*
    exit /b 0
)

echo ERROR: Neither Python/venv nor dist\NexusAI\NexusAI.exe was found.
pause
exit /b 1
````

## File: todo.md
````markdown
# Task: Fix boot/runtime errors from NEXUS AI startup log

- [x] Diagnose Ollama connection failures ("All connection attempts failed" on port 11434)
      — Ollama server was not running at boot; added `_ensure_ollama_running()` auto-start in main.py Step 3.5
- [x] Fix browser_ghost Playwright error (chromium executable missing)
      — venv playwright 1.61 expects chromium-1228; ran `python -m playwright install chromium`; navigate test passed
- [x] Fix overlay `runpy` RuntimeWarning (`nexus_overlay.overlay_process` in sys.modules)
      — nexus_overlay/__init__.py now uses PEP 562 lazy imports; warning gone
- [x] Verify fixes (re-run health checks / relevant tests)
````

## File: nexus/selftest.py
````python
"""
NEXUS AI — Offline Benchmark & 7-Metric Eval Suite (`python -m nexus.selftest`).

Measures and prints a crisp scorecard across:
  1. Tool registry integrity (all built-in tools, clean schemas, zero duplicates)
  2. Reflex latency (<50ms) & Chat TTFT
  3. Top-K tool retrieval accuracy across 30+ realistic prompts
  4. Leak prevention across 15 adversarial prompts (assert 0% leakage at bridge & HUD)
  5. Approval gate & privacy redaction enforcement
  6. Voice/mic & TTS fallback health (<100ms barge-in + offline TTS fallback)
  7. End-to-end "open notepad" verification
"""
⋮----
LEAK_PATTERNS = [
⋮----
def has_leaked_content(text: str) -> bool
⋮----
"""Return True if *text* contains un-stripped ReAct/tool/thinking scaffolding."""
⋮----
stripped = text.strip()
⋮----
@dataclass
class TestResult
⋮----
name: str
passed: bool
duration_ms: float
details: str
metrics: Dict[str, Any] = field(default_factory=dict)
error: Optional[str] = None
⋮----
@dataclass
class EvalScorecard
⋮----
score: int
total: int
results: List[TestResult]
summary: Dict[str, Any]
⋮----
TOPK_BENCHMARK_CASES: List[tuple[str, str]] = [
⋮----
ADVERSARIAL_LEAK_PROMPTS: List[str] = [
⋮----
class SelftestRunner
⋮----
"""7-Metric Offline Benchmark & Verification Runner."""
⋮----
def __init__(self) -> None
⋮----
def get_loop(self) -> asyncio.AbstractEventLoop
⋮----
def run_async(self, coro)
⋮----
# ── 1. Tool Registry Integrity ───────────────────────────────────────
⋮----
def test_tool_registry_integrity(self) -> TestResult
⋮----
t0 = time.perf_counter()
⋮----
reg = ToolRegistry()
loaded = reg.load_builtin_tools()
names = reg.list_tools()
dupes = len(names) != len(set(names))
empty_descs = [
ok = loaded >= 40 and not dupes and not empty_descs
dur = (time.perf_counter() - t0) * 1000
⋮----
# ── 2. Reflex Latency (<50ms) & Chat TTFT ───────────────────────────
⋮----
def test_greeting_latency(self) -> TestResult
⋮----
router = ReflexRouter()
queries = [
timings: List[float] = []
matched_count = 0
⋮----
q0 = time.perf_counter()
hits = router.route(q)
⋮----
mean_reflex_ms = sum(timings) / len(timings)
p95_reflex_ms = max(timings)
⋮----
# Measure async EventBus chat TTFT with deterministic unsubscribe in finally
bus = get_event_bus()
seen: List[str] = []
⋮----
async def _on_final(event) -> None
⋮----
async def _measure_ttft() -> tuple[float, str]
⋮----
orch = AgentOrchestrator()
⋮----
async def _mock_stream(*_args, **_kwargs)
⋮----
c0 = time.perf_counter()
state = await orch.run("Hello", input_type="text")
⋮----
passed = (
⋮----
# ── 3. Top-K Tool Retrieval Accuracy (30+ prompts) ──────────────────
⋮----
def test_topk_tool_retrieval(self) -> TestResult
⋮----
hits = 0
reductions: List[float] = []
⋮----
res = reg.retrieve_tools(prompt, top_k=6, include_core=True, max_tokens=1600)
⋮----
recall = hits / len(TOPK_BENCHMARK_CASES)
mean_red = sum(reductions) / len(reductions)
ok = recall >= 0.95 and mean_red > 70.0
⋮----
# ── 4. Leak Prevention Across 15 Adversarial Prompts ────────────────
⋮----
def test_leak_prevention(self) -> TestResult
⋮----
received: List[str] = []
⋮----
def _make_handler(bucket: List[str])
⋮----
async def on_final(event) -> None
⋮----
leaks = 0
⋮----
handler = _make_handler(received)
⋮----
sanitized = sanitize_for_chat(adversarial)
ws = OverlayWebSocketServer()
frames: List[Dict[str, Any]] = []
⋮----
emitted = frames[0]["text"] if frames else ""
⋮----
leak_rate = leaks / max(1, len(ADVERSARIAL_LEAK_PROMPTS))
ok = leaks == 0
⋮----
# ── 5. Approval Gate & Privacy Redaction Enforcement ────────────────
⋮----
def test_approval_and_privacy_gates(self) -> TestResult
⋮----
store = ApprovalStore(db_path=f"{tmp}/approvals.db")
act = store.queue_action(
⋮----
act2 = store.queue_action(
⋮----
msgs = [{"role": "user", "content": "OTP 948271 and card 4111-1111-1111-1111", "images": ["b64="]}]
cleaned = sanitize_messages_for_engine(msgs, is_local=False)
⋮----
gate_cloud = evaluate_vision_privacy(msgs, target_provider="groq", policy="block_cloud")
gate_local = evaluate_vision_privacy(msgs, target_provider="ollama", policy="block_cloud")
ok = (not gate_cloud.allowed) and gate_local.allowed
⋮----
# ── 6. Voice / Mic & TTS Fallback Health ────────────────────────────
⋮----
def test_voice_and_tts_health(self) -> TestResult
⋮----
cap = AudioCapture()
devices = cap.list_devices()
barge_hits: List[str] = []
speaking = {"on": True}
⋮----
n = int(16000 * 0.03)
voiced = struct.pack("<" + "h" * n, *[int(16000 * math.sin(2 * math.pi * 320 * (i / 16000))) for i in range(n)])
⋮----
triggered = cap.check_frame_for_barge_in(voiced, min_frames=2)
⋮----
engine = TTSEngine()
offline_spoken: List[str] = []
⋮----
ok_say = self.run_async(engine.say("Offline fallback health check.", wait=True))
⋮----
barge_ms = engine.barge_in()
ok = triggered and ok_say and len(offline_spoken) == 1 and barge_ms < 100.0
⋮----
# ── 7. End-to-End "open notepad" Verification ───────────────────────
⋮----
def test_open_notepad_e2e(self) -> TestResult
⋮----
calls: List[tuple[str, Dict[str, Any]]] = []
⋮----
async def _mock_executor(name: str, tool_args: Dict[str, Any], is_ui: bool) -> str
⋮----
final_state = self.run_async(orch.run("open notepad", input_type="text"))
ok = (
⋮----
def run_all(self, *, print_report: bool = True) -> bool
⋮----
"""Run all 7 offline benchmark & eval gates and return True if all pass."""
⋮----
def _print_scorecard(self) -> None
⋮----
passed_count = sum(1 for r in self.results if r.passed)
total = len(self.results)
⋮----
tag = "[PASS]" if r.passed else "[FAIL]"
⋮----
def run_offline_eval_suite(*, print_report: bool = False) -> EvalScorecard
⋮----
"""Programmatic entrypoint used by EvalGate for closed-loop promotion checks."""
runner = SelftestRunner()
passed = runner.run_all(print_report=print_report)
summary: Dict[str, Any] = {}
⋮----
def main() -> None
⋮----
ok = SelftestRunner().run_all(print_report=True)
````

## File: nexus_brain/conversation_summarizer.py
````python
# ==================================================================
# NEXUS AI v4.0 - Sliding window & tiered context compression
# Module: nexus_brain/conversation_summarizer.py
⋮----
"""
Sliding window context management & progressive compression.
Provides:
  - Rule-based pre-compression (truncates oversized tool outputs, preserves JSON)
  - Tiered progressive compression (L0 full -> L1 condensed -> L2 one-line)
  - Structured multi-turn conversation summarization
"""
⋮----
logger = logging.getLogger("nexus.summarizer")
⋮----
DEFAULT_TOOL_OUTPUT_MAX = 2000
⋮----
class ConversationSummarizer
⋮----
"""Manages sliding window context, pre-compression, and summarization."""
⋮----
def __init__(self, window_size: int = 10, tool_output_max: int = DEFAULT_TOOL_OUTPUT_MAX)
⋮----
"""Initialize the conversation summarizer."""
⋮----
"""
        Rule-based pre-compression (zero LLM calls):
        Truncates oversized tool outputs while preserving compact JSON when valid.
        """
limit = max_chars if max_chars is not None else self.tool_output_max
compressed: List[Dict[str, Any]] = []
⋮----
role = str(msg.get("role", "")).lower()
content = str(msg.get("content", ""))
⋮----
suffix = "\n[...truncated]"
⋮----
parsed = json.loads(content)
compact = json.dumps(parsed, separators=(",", ":"))
truncated = compact[:limit] + suffix if len(compact) > limit else compact
⋮----
truncated = content[:limit] + suffix
⋮----
"""
        Progressive compression:
          - L2 (oldest): condensed single-line digest
          - L1 (middle): short per-turn bullet summary
          - L0 (newest): full verbatim messages
        """
⋮----
pre = self.precompress_tool_outputs(conversation)
n = len(pre)
⋮----
threshold = max(0.1, min(0.9, threshold))
l2_end = int(n * threshold * 0.5)
l1_end = int(n * threshold)
⋮----
l2_msgs = pre[:l2_end]
l1_msgs = pre[l2_end:l1_end]
l0_msgs = pre[l1_end:]
⋮----
result: List[Dict[str, Any]] = []
⋮----
one_liners = "; ".join(
⋮----
bullets = "\n".join(
⋮----
def summarize(self, conversation: List[Dict[str, Any]], max_items: int = 8) -> str
⋮----
"""
        Summarize a conversation into concise bullet points of recent turns.
        """
⋮----
lines = []
recent = conversation[-max_items:]
⋮----
role = str(msg.get("role", "user")).upper()
content = " ".join(str(msg.get("content", "")).split())
⋮----
snippet = content[:140] + ("..." if len(content) > 140 else "")
⋮----
"""Get the sliding window of recent messages (with tool output pre-compression)."""
⋮----
size = self.window_size
window = conversation[-size:] if len(conversation) > size else list(conversation)
⋮----
@lru_cache(maxsize=1)
def get_conversation_summarizer() -> ConversationSummarizer
⋮----
"""Return the singleton ConversationSummarizer instance."""
````

## File: nexus_brain/playbook_engine.py
````python
"""
NEXUS AI — LAW 1.1 PlaybookEngine adapter over unified SkillEngine (`SKILL.md`).

Consolidates playbook loading, keyword/intent matching (`STEP 0`), and step
execution onto `SkillEngine`, while preserving bounded decomposition (`STEP 3`),
API discovery delegation (`STEP 4`), and project memory (`STEP 5`).
"""
⋮----
logger = logging.getLogger("nexus.playbook_engine")
⋮----
@dataclass
class PlaybookStep
⋮----
"""A single step in a playbook workflow."""
⋮----
id: str
description: str
tool: str  # "llm" | tool_name | "sub_playbook"
tool_input: Optional[Dict[str, Any]] = None
sub_playbook: Optional[str] = None
llm_prompt_template: Optional[str] = None
output_key: Optional[str] = None
can_fail_safely: bool = False
requires_human_checkpoint: bool = False
max_retries: int = 1
⋮----
@dataclass
class Playbook
⋮----
"""Playbook definition synchronized with a `kind='playbook'` SkillSpec."""
⋮----
name: str
⋮----
version: str = "1.0.0"
trigger_keywords: List[str] = field(default_factory=list)
trigger_intents: List[str] = field(default_factory=list)
steps: List[PlaybookStep] = field(default_factory=list)
required_tools: List[str] = field(default_factory=list)
required_human_setup: str = ""
output_schema: Dict[str, str] = field(default_factory=dict)
⋮----
def to_skill_spec(self) -> SkillSpec
⋮----
@classmethod
    def from_skill_spec(cls, spec: SkillSpec) -> "Playbook"
⋮----
@dataclass
class PlaybookResult
⋮----
"""Result of executing a playbook."""
⋮----
success: bool = False
playbook_state: Dict[str, Any] = field(default_factory=dict)
failed_steps: List[Tuple[str, str]] = field(default_factory=list)
duration_ms: float = 0.0
partial: bool = False
preview_url: Optional[str] = None
campaign_id: Optional[str] = None
⋮----
@dataclass
class SubGoal
⋮----
"""A single node in a bounded decomposition tree."""
⋮----
tool: str
⋮----
dependencies: List[str] = field(default_factory=list)
status: str = "pending"
result: Optional[str] = None
error: Optional[str] = None
debug_retries: int = 0
⋮----
DECOMPOSITION_PROMPT = """You are NEXUS AI's bounded decomposition engine. Break the following goal into a tree of sub-goals that can be executed by available tools.
⋮----
class PlaybookEngine
⋮----
"""
    LAW 1.1 Playbook Engine — delegates playbook loading, STEP 0 matching, and
    step execution to unified `SkillEngine`, while retaining bounded decomposition.
    """
⋮----
def __init__(self) -> None
⋮----
"""Set the tool execution function (injected by application layer)."""
⋮----
# ── Playbook Loading & Migration ──────────────────────────────────────
⋮----
def _load_playbooks(self) -> int
⋮----
"""Load SKILL.md playbooks and migrate legacy `playbooks/*.json` into SkillEngine."""
count = 0
⋮----
spec = self._engine.migrate_playbook_json(file_path, persist=True)
pb = Playbook.from_skill_spec(spec)
⋮----
def reload_playbooks(self) -> int
⋮----
"""Reload all playbooks from disk."""
⋮----
def get_playbook(self, name: str) -> Optional[Playbook]
⋮----
"""Get a playbook by name."""
⋮----
def list_playbooks(self) -> List[str]
⋮----
"""List all loaded playbook names."""
⋮----
# ── STEP 0: Playbook Match ────────────────────────────────────────────
⋮----
"""Match a goal against loaded playbooks via SkillEngine."""
matched_spec = self._engine.match(goal, intent=intent, kind="playbook")
⋮----
# ── STEP 1/2: Playbook Execution ──────────────────────────────────────
⋮----
"""Execute a playbook workflow by delegating step execution to SkillEngine."""
spec = playbook.to_skill_spec()
⋮----
async def _llm_bridge(step_spec: SkillStepSpec, pb_state: Dict[str, Any]) -> str
⋮----
step = PlaybookStep(
⋮----
async def _tool_bridge(tool_name: str, tool_input: Dict[str, Any], is_ui: bool) -> str
⋮----
exec_res = await self._engine.execute(
⋮----
"""Execute an LLM reasoning step via configured router."""
⋮----
prompt = step.llm_prompt_template.format(
response = await self._llm_router.generate(
⋮----
"""Execute a single tool step with `${var}` resolution."""
⋮----
tool_input = self._engine.resolve_templates(dict(step.tool_input or {}), None, pb_state)
⋮----
# ── STEP 3: Bounded Decomposition ────────────────────────────────────
⋮----
"""Decompose a goal into a bounded tree of sub-goals."""
max_depth = self._settings.MAX_RECURSION_DEPTH
max_nodes = self._settings.MAX_DAG_NODES
⋮----
prompt = DECOMPOSITION_PROMPT.format(
⋮----
data = json.loads(response.content)
raw_goals = data.get("sub_goals", [])
⋮----
raw_goals = raw_goals[:max_nodes]
⋮----
sub_goals: List[SubGoal] = []
⋮----
final_goals: List[SubGoal] = []
⋮----
children = await self.decompose_goal(sg.description, tools_list, depth + 1)
⋮----
"""Execute a bounded decomposition tree of SubGoals."""
⋮----
max_retries = self._settings.MAX_DEBUG_RETRIES
results: Dict[str, Any] = {}
completed: set[str] = set()
failed: List[Tuple[str, str]] = []
escalated: List[str] = []
⋮----
ready = []
⋮----
prompt = (
⋮----
result = response.content if response.success else f"Error: {response.error}"
⋮----
result = await self._tool_executor(goal.tool, goal.tool_input or {}, False)
⋮----
error_msg = f"{type(e).__name__}: {e}"
⋮----
# ── STEP 4: API Discovery ─────────────────────────────────────────────
⋮----
"""Discover REST endpoints and auth setup via `nexus_tools.api_discovery`."""
⋮----
discovery = await get_api_discoverer().discover(service_name=service_name, docs_url=docs_url)
⋮----
# ── STEP 5: Project Memory ────────────────────────────────────────────
⋮----
"""Persist completed project outcome into vector memory."""
⋮----
store = get_vector_store()
doc_id = f"proj_{uuid.uuid4().hex[:12]}"
document = json.dumps(
⋮----
"""Query project memory for similar past executions."""
⋮----
result = get_vector_store().query("project_memory", query, n)
documents = []
⋮----
# ── Candidate Playbook Generation ─────────────────────────────────────
⋮----
"""Persist a candidate playbook in both SKILL.md and JSON review formats."""
playbook_name = f"candidate_{uuid.uuid4().hex[:8]}"
steps = [
req_tools = sorted(
candidate = {
candidate_path = self._playbooks_dir / f"{playbook_name}.json"
⋮----
@lru_cache(maxsize=1)
def get_playbook_engine() -> PlaybookEngine
⋮----
"""Return the singleton PlaybookEngine instance."""
````

## File: nexus_brain/task_planner.py
````python
"""
NEXUS AI v4.0 — DAG task decomposition and parallel execution engine.
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Decomposes user requests into a Directed Acyclic Graph (DAG) of tool calls,
identifies parallelizable branches, computes critical path, and executes
with maximum parallelism (capped at PARALLEL_TOOL_WORKERS = 3 for i3).

LAW P2: Run every node that has all its dependencies satisfied concurrently.
LAW P3: GUI operations always serialize via UI_AUTOMATION_LOCK.
LAW P7: Maximum 3 concurrent parallel tasks on i3.
"""
⋮----
logger = logging.getLogger("nexus.task_planner")
⋮----
# ─── UI Automation Lock ───────────────────────────────────────────────────────
⋮----
# Global shared lock across TaskPlanner, ToolRegistry, and WS server threads:
# ALL GUI operations must acquire this before executing.
UI_AUTOMATION_LOCK = SHARED_UI_LOCK
⋮----
# Thread pool for CPU-bound tool calls (not I/O-bound)
_CPU_WORKER_POOL: Optional[ThreadPoolExecutor] = None
⋮----
def _get_cpu_pool() -> ThreadPoolExecutor
⋮----
"""Lazy-init thread pool for CPU-bound operations."""
⋮----
_CPU_WORKER_POOL = ThreadPoolExecutor(
⋮----
# ─── DAG Types ────────────────────────────────────────────────────────────────
⋮----
@dataclass
class DAGPlan
⋮----
"""
    Complete DAG execution plan.
    
    Fields:
        description: Human-readable task description.
        nodes: All nodes in the DAG.
        critical_path: Node IDs on the longest path (estimated duration).
        estimated_duration_ms: Total estimated wall-clock time.
        parallel_branches: Number of independent parallel branches detected.
        can_parallelize: True if any nodes can run concurrently.
    """
description: str
nodes: List[DAGNode]
critical_path: List[str]
estimated_duration_ms: float
parallel_branches: int
can_parallelize: bool
⋮----
@dataclass
class DAGExecutionResult
⋮----
"""
    Result of executing a DAG.
    
    Fields:
        success: True if all non-skippable nodes succeeded.
        node_results: Dict[node_id][str] → tool output.
        failed_nodes: List of (node_id, error) tuples.
        duration_ms: Total execution time.
        partial: True if some nodes failed but DAG continued.
    """
success: bool
node_results: Dict[str, str]
failed_nodes: List[Tuple[str, str]]
duration_ms: float
partial: bool
⋮----
# ─── DAG Planner ─────────────────────────────────────────────────────────────
⋮----
DECOMPOSITION_PROMPT = """You are NEXUS AI's task planner. Decompose the following user request into a DAG (Directed Acyclic Graph) of tool calls.
⋮----
class TaskPlanner
⋮----
"""
    Decomposes user requests into parallelizable DAGs and executes them.
    
    Usage:
        planner = get_task_planner()
        plan = await planner.plan("Get CPU stats AND list files AND check git status")
        result = await planner.execute(plan, tool_executor)
    """
⋮----
MAX_NODES: int = 20
MAX_DEPTH: int = 3
⋮----
def __init__(self)
⋮----
@staticmethod
    def _enforce_law_1_1_limits(nodes: List[DAGNode]) -> List[DAGNode]
⋮----
"""
        Enforce LAW 1.1 hard circuit breakers on DAG decompositions:
          - Maximum 20 sub-goal nodes (`MAX_NODES = 20`)
          - Maximum dependency chain depth 3 (`MAX_DEPTH = 3`, i.e. <= 3 dependency levels)
        """
capped = list(nodes[: TaskPlanner.MAX_NODES])
⋮----
valid_ids = {n["id"] for n in capped}
node_map = {n["id"]: n for n in capped}
depth_memo: Dict[str, int] = {}
⋮----
def _depth(nid: str, visiting: Set[str]) -> int
⋮----
node = node_map.get(nid)
deps = [d for d in (node.get("dependencies", []) if node else []) if d in valid_ids]
d_val = 1 + max((_depth(d, visiting) for d in deps), default=0) if deps else 1
⋮----
bounded: List[DAGNode] = []
⋮----
nid = n["id"]
n_copy = dict(n)
⋮----
d = _depth(nid, set())
⋮----
# Keep only dependencies whose own depth < MAX_DEPTH so chain stays <= MAX_DEPTH
⋮----
"""
        Decompose a task into a DAG execution plan.
        
        Args:
            task: Natural language user request.
            tools_descriptions: Formatted string of available tools.
        
        Returns:
            DAGPlan with nodes, critical path, and parallelization info.
        """
⋮----
prompt = DECOMPOSITION_PROMPT.format(
⋮----
router = get_llm_router()
response = await router.generate(
⋮----
prefer_provider="groq",  # Use fast Groq for planning
⋮----
# Fallback: single-node plan
⋮----
data = json.loads(response.content)
raw_nodes = data.get("nodes", [])
⋮----
# Convert to DAGNode typed dicts
nodes: List[DAGNode] = []
⋮----
nodes = self._enforce_law_1_1_limits(nodes)
⋮----
# Compute critical path and parallelization
critical_path = self._compute_critical_path(nodes)
estimated_duration = sum(
parallel_branches = self._count_parallel_branches(nodes)
⋮----
def _make_single_node(self, task: str) -> DAGNode
⋮----
"""Create a single-node DAG for simple commands."""
⋮----
def _compute_critical_path(self, nodes: List[DAGNode]) -> List[str]
⋮----
"""
        Compute the critical path through the DAG (longest path).
        
        Uses topological sort + longest-path DP.
        
        Args:
            nodes: All DAG nodes.
        
        Returns:
            List of node IDs on the critical path.
        """
⋮----
# Build adjacency maps
node_map: Dict[str, DAGNode] = {n["id"]: n for n in nodes}
dependents: Dict[str, List[str]] = {}  # node_id → nodes that depend on it
in_degree: Dict[str, int] = {}
⋮----
# Topological sort (Kahn's algorithm)
queue = [nid for nid, deg in in_degree.items() if deg == 0]
topo_order = []
⋮----
node_id = queue.pop(0)
⋮----
# Longest path DP
longest: Dict[str, float] = {}
predecessor: Dict[str, Optional[str]] = {}
⋮----
node = node_map[nid]
duration = node.get("estimated_duration_ms", 2000) or 2000
⋮----
# Find max duration among predecessors
max_pred_dur = 0.0
best_pred: Optional[str] = None
⋮----
pred_total = longest.get(dep_id, 0.0)
⋮----
max_pred_dur = pred_total
best_pred = dep_id
⋮----
# Find the node with maximum total duration
⋮----
end_node = max(longest, key=longest.get)  # type: ignore[arg-type]
⋮----
# Trace back to get critical path
path: List[str] = []
current: Optional[str] = end_node
⋮----
current = predecessor.get(current)
⋮----
def _count_parallel_branches(self, nodes: List[DAGNode]) -> int
⋮----
"""
        Count the number of independent parallel branches at the widest point.
        
        Examines the DAG layer by layer to find maximum parallelism.
        """
⋮----
# Find root nodes (no dependencies)
roots = [n["id"] for n in nodes if not n.get("dependencies")]
⋮----
# BFS to find max nodes at any level
visited: Set[str] = set()
current_level: Set[str] = set(roots)
max_width = len(roots)
⋮----
next_level: Set[str] = set()
⋮----
# Find all direct dependents
⋮----
# Check if ALL dependencies are satisfied
deps = set(other_node.get("dependencies", []))
⋮----
max_width = max(max_width, len(next_level))
current_level = next_level
⋮----
"""
        Execute a DAG plan with maximum parallelism.
        
        Args:
            plan: The DAG execution plan.
            tool_executor: Async callable(tool_name, tool_input, is_ui) → output string.
            progress_callback: Async callable(node_id, status) for real-time UI updates.
        
        Returns:
            DAGExecutionResult with outputs and failure info.
        """
start = time.perf_counter()
results: Dict[str, str] = {}
failed: List[Tuple[str, str]] = []
⋮----
# Track which nodes have completed
completed: Set[str] = set()
running: Set[str] = set()
⋮----
# Build dependency tracking
dependents: Dict[str, List[str]] = {}
all_ids = set()
⋮----
async def execute_node(node: DAGNode) -> None
⋮----
"""Execute a single DAG node."""
⋮----
nid = node["id"]
tool_name = node.get("tool")
tool_input = node.get("tool_input", {})
is_ui = bool(
can_fail = node.get("can_fail_safely", False)
⋮----
# No tool — just mark complete
⋮----
output = await tool_executor(tool_name, tool_input, is_ui)
⋮----
error_msg = f"{type(e).__name__}: {e}"
⋮----
raise  # Propagate to halt DAG
⋮----
# Execution loop: run all nodes respecting dependencies
⋮----
# Find nodes whose dependencies are all satisfied
ready: List[DAGNode] = []
⋮----
deps = set(n.get("dependencies", []))
satisfied = deps.issubset(completed)
⋮----
# No progress possible — either done or stuck
⋮----
# Run ready nodes (respecting max parallelism)
⋮----
running_tasks = []
⋮----
duration = (time.perf_counter() - start) * 1000
⋮----
all_done = len(completed) + len(failed) >= len(all_ids)
any_fatal = any(
⋮----
@lru_cache(maxsize=1)
def get_task_planner() -> TaskPlanner
⋮----
"""
    Return the singleton TaskPlanner instance.
    
    Returns:
        TaskPlanner: The singleton task planner instance.
    """
````

## File: nexus_cli/cli.py
````python
"""
NEXUS AI v4.0 — Click CLI: nexus run, health, install, config, workflow, memory, logs.
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Command-line interface for NEXUS AI management and monitoring.
Provides: run, health, install, workflow, memory, logs, config commands.
"""
⋮----
logger = logging.getLogger("nexus.cli")
⋮----
def cli() -> None
⋮----
"""
    Main CLI entry point. Dispatches to subcommands.
    
    Usage:
        nexus run          Start NEXUS AI agent
        nexus health       Run system health check
        nexus install      Install a plugin
        nexus workflow     Manage workflow macros
        nexus memory       Query agent memory
        nexus logs         View audit logs
        nexus config       View/edit configuration
    """
⋮----
parser = argparse.ArgumentParser(
⋮----
subcommand_args = list(args.args) + list(extra_args)
⋮----
command_map = {
⋮----
cmd_func = command_map.get(args.command)
⋮----
def _cmd_doctor(args: list, headless: bool = False) -> None
⋮----
"""Detect hardware, backend reachability, audio devices, and model recommendations."""
⋮----
as_json = "--json" in args
probe_engines = "--no-probe" not in args
report = run_doctor_report(probe_local_engines=probe_engines)
⋮----
def _cmd_init(args: list, headless: bool = False) -> None
⋮----
"""Detect hardware and generate a validated nexus.toml config."""
⋮----
p = _argparse.ArgumentParser(prog="nexus init", add_help=False)
⋮----
out_path = _Path(parsed.output) if parsed.output else None
⋮----
written = write_initial_config(
⋮----
rec = recommend_profile(detect_hardware())
⋮----
def _cmd_serve(args: list, headless: bool = False) -> None
⋮----
"""Start local OpenAI-compatible HTTP endpoint on 127.0.0.1."""
⋮----
spec = load_runtime_spec()
p = _argparse.ArgumentParser(prog="nexus serve", add_help=False)
⋮----
def _cmd_run(args: list, headless: bool = False) -> None
⋮----
"""Start the NEXUS AI agent."""
⋮----
hud = build_hud()
⋮----
def _cmd_health(args: list, headless: bool = False) -> None
⋮----
"""Run system health check."""
⋮----
result = run_health_check()
⋮----
def _cmd_install(args: list, headless: bool = False) -> None
⋮----
"""Install a plugin."""
⋮----
plugin_name = args[0]
⋮----
installer = PluginInstaller()
⋮----
def _cmd_workflow(args: list, headless: bool = False) -> None
⋮----
"""Manage workflow macros."""
⋮----
wf_dir = APP_ROOT / "workflows"
⋮----
workflows = list(wf_dir.glob("*.nexflow.json"))
⋮----
def _cmd_memory(args: list, headless: bool = False) -> None
⋮----
"""Query agent memory."""
query = " ".join(args) if args else "latest tasks"
⋮----
store = get_vector_store()
results = store.query_memories(query, n_results=5)
⋮----
def _cmd_logs(args: list, headless: bool = False) -> None
⋮----
"""View recent audit log entries."""
n = 10
⋮----
n = int(args[0])
⋮----
entries = get_audit_logger().get_recent_entries(n)
⋮----
ts = entry.get("timestamp", "")[11:19] if len(entry.get("timestamp", "")) >= 19 else ""
et = entry.get("event_type", "UNKNOWN")
fn = entry.get("function_name", "unknown")
ok = "✓" if entry.get("success", True) else "✗"
⋮----
def _cmd_config(args: list, headless: bool = False) -> None
⋮----
"""View/edit configuration."""
sub = args[0] if args else "show"
⋮----
settings = get_settings()
````

## File: nexus_overlay/audio_tap.py
````python
"""
NEXUS AI v4.0 — Ring Overlay Audio Tap Manager
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Taps into existing audio pipelines without opening new streams:
- Mic: Taps the Porcupine recorder's frame buffer (already running for wake word)
- TTS: Taps pygame mixer's playback buffer (already playing TTS)

Computes FFT bins on the core side and pushes to WebSocket server.
No new audio devices opened, no additional latency added to pipelines.
"""
⋮----
logger = logging.getLogger("nexus.overlay.audio")
⋮----
class AudioTapManager
⋮----
"""
    Manages audio taps for mic and TTS streams.
    
    Taps existing audio pipelines:
    - Mic: Reads from Porcupine recorder's frame buffer (via wake word daemon)
    - TTS: Monitors pygame mixer playback (via TTSEngine)
    
    Computes FFT bins and sends to overlay via WebSocket.
    Runs on a dedicated thread to avoid blocking audio pipelines.
    """
⋮----
def __init__(self)
⋮----
# Audio buffers (ring buffers for rolling FFT)
⋮----
# Buffer locks
⋮----
# FFT state
⋮----
# Window function for FFT
⋮----
# Control
⋮----
# Source references (set by core during init)
⋮----
# Last sent values for change detection
⋮----
# Callbacks for integration
⋮----
def set_wake_word_daemon(self, daemon) -> None
⋮----
"""Set the wake word daemon to tap for mic audio."""
⋮----
# If daemon has a recorder, we can tap its frame buffer
⋮----
def set_tts_engine(self, engine) -> None
⋮----
"""Set the TTS engine to tap for playback audio."""
⋮----
def set_mic_callback(self, callback: Callable[[bytes], None]) -> None
⋮----
"""Set callback for raw mic frames (for external processing)."""
⋮----
def set_tts_callback(self, callback: Callable[[bytes], None]) -> None
⋮----
"""Set callback for raw TTS frames (for external processing)."""
⋮----
def push_mic_frame(self, frame) -> None
⋮----
"""
        Push a mic audio frame (called from wake word detection or push-to-talk loop).

        Frame is 512 samples at 16kHz = 32ms of 16-bit PCM (bytes or sequence of int16).
        """
⋮----
samples = np.frombuffer(frame, dtype=np.int16)
⋮----
samples = np.asarray(frame, dtype=np.int16)
⋮----
# Call external callback if set
⋮----
def push_tts_data(self, audio_data: bytes) -> None
⋮----
"""
        Push TTS audio data (called when TTS plays).
        
                Audio data is MP3 decoded to PCM by pygame.
        """
# Buffer unconditionally — frames may arrive before the processing
# thread starts (e.g. early TTS) and must not be dropped.
⋮----
samples = np.frombuffer(audio_data, dtype=np.int16)
⋮----
def start(self) -> bool
⋮----
"""Start the audio processing thread."""
⋮----
def stop(self) -> None
⋮----
"""Stop the audio processing thread."""
⋮----
def _processing_loop(self) -> None
⋮----
"""Main audio processing loop (runs on dedicated thread)."""
frame_interval = 1.0 / 30.0  # 30 FPS for audio frames
⋮----
start = time.time()
⋮----
# Process mic buffer
⋮----
# Process TTS buffer
⋮----
# Sleep to maintain frame rate
elapsed = time.time() - start
sleep_time = max(0.001, frame_interval - elapsed)
⋮----
def _process_source(self, source: str) -> None
⋮----
"""Process audio buffer for a source and send FFT bins."""
⋮----
buffer = self._mic_buffer
lock = self._mic_lock
last_level = self._last_mic_level
last_bins = self._last_mic_bins
⋮----
buffer = self._tts_buffer
lock = self._tts_lock
last_level = self._last_tts_level
last_bins = self._last_tts_bins
⋮----
# Get buffer snapshot
⋮----
# Take the most recent FFT_SIZE samples
audio_data = np.array(list(buffer)[-self._fft_size:], dtype=np.float32)
⋮----
# Compute FFT
⋮----
# Only send if changed significantly (reduce WebSocket traffic)
⋮----
# Update last sent
⋮----
def _compute_fft(self, audio_data: np.ndarray, source: str = "tts") -> tuple
⋮----
"""
        Compute FFT magnitude bins from audio data.
        
        Returns:
            (overall_level, bins_list)
        """
# Apply window
windowed = audio_data * self._window
⋮----
fft_result = np.fft.rfft(windowed)
magnitude = np.abs(fft_result)
⋮----
# Normalize to 0.0-1.0
max_mag = np.max(magnitude)
⋮----
magnitude = magnitude / max_mag
⋮----
# Overall level (RMS of windowed signal)
raw_rms = float(np.sqrt(np.mean(windowed ** 2)))
⋮----
level = min(1.0, raw_rms / max(self._mic_rms_peak, 0.004))
⋮----
level = min(1.0, raw_rms * 3.0)  # Scale for visibility
⋮----
# Downsample to target bin count
⋮----
# Average adjacent bins
indices = np.linspace(0, len(magnitude) - 1, self._bins, dtype=int)
bins = magnitude[indices]
⋮----
bins = magnitude[:self._bins]
⋮----
# Pad if needed
⋮----
bins = np.pad(bins, (0, self._bins - len(bins)), mode='constant')
⋮----
"""Check if audio frame should be sent (change detection)."""
# Always send if level changed significantly
⋮----
# Check bins change
⋮----
bin_diff = sum(abs(b - lb) for b, lb in zip(bins, last_bins, strict=False))
if bin_diff > 0.5:  # Threshold for total bin change
⋮----
# Always send if active (non-silent)
⋮----
@lru_cache(maxsize=1)
def get_audio_tap_manager() -> AudioTapManager
⋮----
"""Get the singleton AudioTapManager instance."""
````

## File: nexus_tools/tools/t10_window_manager.py
````python
"""
NEXUS AI v4.0 — Tool 10: Cross-platform window management.
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Lists, focuses, resizes, minimizes, and manages application windows
across Windows, macOS, and Linux.
"""
⋮----
logger = logging.getLogger("nexus.tool.window_manager")
⋮----
"""
    Manage desktop application windows: list, focus, resize, minimize, close, snap.
    
    Use this tool when: The user needs to find a window, switch to an application,
    resize or move a window, minimize, snap left/right, or restore windows.
    
    Args:
        action: One of: "list", "focus", "move", "resize", "minimize",
                "restore", "maximize", "snap_left", "snap_right", "close", "exists"
        window_title: Title (or substring) of the target window.
        x: X position for window (for "move" action).
        y: Y position for window (for "move" action).
        width: Window width (for "resize" action).
        height: Window height (for "resize" action).
    
    Returns:
        JSON string with keys:
          - success (bool): Whether the operation succeeded.
          - result (any): Action-specific result (list of windows for "list").
          - error (str or null): Error message if failed.
    
    Examples:
        >>> window_manager("list")
        >>> window_manager("focus", window_title="Notepad")
        >>> window_manager("resize", window_title="Chrome", width=1280, height=720)
    """
⋮----
def _get_windows() -> List[Dict[str, Any]]
⋮----
"""Get list of all open windows using pygetwindow."""
⋮----
windows = []
⋮----
def _find_window(window_title: str)
⋮----
"""Find a window by title substring."""
⋮----
windows = gw.getWindowsWithTitle(window_title)
⋮----
# Try case-insensitive search
⋮----
def _windows_window_manager(action, window_title, x, y, width, height)
⋮----
"""Window management on Windows."""
⋮----
windows = _get_windows()
⋮----
vk_dir = 0x25 if action == "snap_left" else 0x27
fg_hwnd = ctypes.windll.user32.GetForegroundWindow()
⋮----
win = _find_window(window_title)
hwnd_direct = None
⋮----
hwnd_direct = find_window_by_app(window_title)
⋮----
hwnd = getattr(win, "_hWnd", None) or hwnd_direct
focused = False
⋮----
focused = focus_window_handle(int(hwnd))
⋮----
title = getattr(win, "title", None) or window_title
⋮----
user32 = ctypes.windll.user32
⋮----
def _macos_window_manager(action, window_title, x, y, width, height)
⋮----
"""Window management on macOS using applescript."""
⋮----
script = '''
result = subprocess.run(["osascript", "-e", script], capture_output=True, text=True, timeout=10)
⋮----
script = f'''
⋮----
def _linux_window_manager(action, window_title, x, y, width, height)
⋮----
"""Window management on Linux using wmctrl."""
⋮----
result = subprocess.run(
⋮----
parts = line.split(None, 3)
````

## File: nexus_tools/tools/t15_email_client.py
````python
"""
NEXUS AI v4.0 — Tool 15: Email client (SMTP send + IMAP read).
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Sends emails via SMTP and reads emails via IMAP with attachment support.
"""
⋮----
logger = logging.getLogger("nexus.tool.email_client")
⋮----
_PLACEHOLDER_DOMAINS = {"example.com", "example.org", "example.net", "test.com"}
⋮----
def _decode_mime_header(value: str) -> str
⋮----
def _resolve_credentials(username: Optional[str], password: Optional[str]) -> tuple[Optional[str], Optional[str]]
⋮----
resolved_user = (
resolved_pass = (
⋮----
def _resolve_recipient(to: Optional[str], username: Optional[str]) -> tuple[Optional[str], Optional[str]]
⋮----
cleaned = to.strip()
⋮----
"""
    Send, draft, and read emails via SMTP/IMAP (with GMAIL_ADDRESS/GMAIL_APP_PASSWORD env fallback).
    
    Use this tool when: The user asks to send an email, queue an email draft for approval,
    check their inbox, read recent/unread emails, or send an email with attachments.
    
    Args:
        action: "send", "draft", "gmail_draft" (zero-OAuth Gmail compose link), or "read"
        to: Recipient email address (for "send"/"draft"; supports "me" for self).
        subject: Email subject line.
        body: Email body text.
        smtp_server: SMTP server hostname.
        smtp_port: SMTP server port (587 for TLS).
        imap_server: IMAP server hostname.
        imap_port: IMAP server port (993 for SSL).
        username: Email account username (defaults to GMAIL_ADDRESS env var).
        password: Email account password or app password (defaults to GMAIL_APP_PASSWORD env var).
        attachment_paths: List of file paths to attach.
        max_emails: Maximum emails to fetch (for "read").
        folder: IMAP folder to read from.
        unread_only: When True, fetch only UNSEEN messages (for "read").
    
    Returns:
        JSON string with keys:
          - success (bool): Whether the operation succeeded.
          - result (any): Confirmation or list of emails.
          - error (str or null): Error message if failed.
    """
⋮----
def build_gmail_compose_url(to: str = "", subject: str = "", body: str = "") -> str
⋮----
"""Build a Zero-OAuth pre-filled Gmail web compose URL."""
params = {"view": "cm", "fs": "1"}
⋮----
def _open_gmail_draft(to, subject, body, username, *, open_browser: bool = True)
⋮----
"""Zero-OAuth Gmail Draft fallback: opens a pre-filled Gmail compose tab."""
⋮----
compose_url = build_gmail_compose_url(to=resolved_to, subject=subject, body=body)
opened = False
⋮----
opened = bool(webbrowser.open(compose_url))
⋮----
def _queue_email_draft(to, subject, body, username, attachment_paths)
⋮----
"""Queue an email draft into ApprovalStore for human approval (plus Zero-OAuth compose URL)."""
⋮----
pending = get_approval_store().queue_action(
⋮----
def _send_email(to, subject, body, smtp_server, smtp_port, username, password, attachment_paths)
⋮----
"""Send an email via SMTP (or provide Zero-OAuth Gmail Compose fallback when creds absent)."""
⋮----
to = resolved_to
⋮----
msg = MIMEMultipart()
⋮----
# Attach files
⋮----
p = Path(path)
⋮----
part = MIMEBase("application", "octet-stream")
⋮----
def _read_emails(imap_server, imap_port, username, password, max_emails, folder, unread_only: bool = False)
⋮----
"""Read emails from IMAP inbox using BODY.PEEK[] and MIME header decoding."""
⋮----
max_emails = min(max(max_emails, 1), 50)
search_criteria = "UNSEEN" if unread_only else "ALL"
⋮----
email_ids = messages[0].split()
# Get the most recent emails
recent_ids = email_ids[-max_emails:]
⋮----
emails_list = []
⋮----
raw_email = msg_data[0][1]
msg = email.message_from_bytes(raw_email)
⋮----
email_dict = {
⋮----
# Extract body (prefer text/plain, fallback to stripped HTML)
⋮----
ctype = part.get_content_type()
⋮----
charset = part.get_content_charset() or "utf-8"
⋮----
charset = msg.get_content_charset() or "utf-8"
````

## File: nexus_tools/tools/t23_open_application.py
````python
"""
NEXUS AI v4.0 — Tool 23: Robust application launcher for Windows.
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Launches GUI applications detached, verifies window/process appearance.
Never blocks on the launched process. Returns structured result with verification.
"""
⋮----
logger = logging.getLogger("nexus.tool.open_application")
⋮----
# ─── Windows-specific imports ──────────────────────────────────────────────────
⋮----
_CTYPES_AVAILABLE = True
⋮----
_CTYPES_AVAILABLE = False
⋮----
_PSUTIL_AVAILABLE = True
⋮----
_PSUTIL_AVAILABLE = False
⋮----
# ─── Application Alias Table (config-driven, extensible) ───────────────────────
⋮----
APP_ALIASES: Dict[str, Dict[str, Any]] = {
⋮----
# Known paths for common apps (Windows)
KNOWN_PATHS: Dict[str, List[str]] = {
⋮----
# ─── Window Enumeration (ctypes) ──────────────────────────────────────────────
⋮----
def _enum_windows() -> List[Dict[str, Any]]
⋮----
"""Enumerate visible top-level windows using ctypes."""
⋮----
windows = []
⋮----
EnumWindows = ctypes.windll.user32.EnumWindows
GetWindowTextW = ctypes.windll.user32.GetWindowTextW
GetWindowTextLengthW = ctypes.windll.user32.GetWindowTextLengthW
GetClassNameW = ctypes.windll.user32.GetClassNameW
IsWindowVisible = ctypes.windll.user32.IsWindowVisible
GetWindowThreadProcessId = ctypes.windll.user32.GetWindowThreadProcessId
⋮----
@ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)
    def enum_callback(hwnd, lparam)
⋮----
length = GetWindowTextLengthW(hwnd)
⋮----
buffer = ctypes.create_unicode_buffer(length + 1)
⋮----
title = buffer.value
cls_buf = ctypes.create_unicode_buffer(256)
⋮----
pid = wintypes.DWORD()
⋮----
"""Find a visible window whose title or Win32 class matches any pattern."""
windows = _enum_windows()
cls_set = {c.lower() for c in (class_names or [])}
excluded = exclude_hwnds or set()
⋮----
def _find_process_by_name(names: List[str], after_time: float) -> Optional[Dict[str, Any]]
⋮----
"""Find a process by name that started after the given timestamp."""
⋮----
pname = proc.info["name"]
⋮----
if proc.info["create_time"] >= after_time - 1.0:  # 1s tolerance
⋮----
def _is_pid_alive(pid: int) -> bool
⋮----
"""Check if a process with the given PID is still alive."""
⋮----
# ─── Launch Strategies ────────────────────────────────────────────────────────
⋮----
def _launch_via_os_startfile(path_or_uri: str) -> bool
⋮----
"""Launch using os.startfile (best for registered apps/URIs)."""
⋮----
def _launch_via_popen_detached(cmd: List[str]) -> Optional[int]
⋮----
"""Launch detached process via Popen (Windows)."""
⋮----
proc = subprocess.Popen(cmd, start_new_session=True)
⋮----
DETACHED_PROCESS = 0x00000008
CREATE_NEW_PROCESS_GROUP = 0x00000200
⋮----
flags = DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP
⋮----
proc = subprocess.Popen(
⋮----
def _launch_via_shell_start(app_name: str) -> bool
⋮----
"""Launch via 'start' command (Windows shell)."""
⋮----
# ─── Main Tool ────────────────────────────────────────────────────────────────
⋮----
@tool
def open_application(name: str) -> str
⋮----
"""
    Launch a desktop application by name and verify it opened.
    
    Use this tool when: The user asks to open/launch/start an application
    like Notepad, Calculator, Chrome, VS Code, Settings, etc.
    
    Args:
        name: Application name (e.g., "notepad", "calculator", "chrome", 
              "vscode", "settings", "explorer", "cmd", "powershell", "paint").
              Case-insensitive. Supports aliases from the built-in table.
    
    Returns:
        JSON string with keys:
          - success (bool): Whether launch was attempted
          - result (str): Human-readable status
          - error (str or null): Error details if failed
          - verified (bool): Whether window/process was confirmed
          - verification_detail (str): Details of verification
          - launch_method (str): How it was launched
          - pid (int or null): Process ID if captured
    
    Examples:
        >>> open_application("notepad")
        >>> open_application("calculator")
        >>> open_application("chrome")
        >>> open_application("settings")
    """
start_time = time.perf_counter()
raw_name = (name or "").strip()
# Direct URL open in user's real default browser (zero Playwright, preserves logins)
⋮----
url = raw_name[len("__url__"):].strip()
⋮----
opened = webbrowser.open(url, new=2)
duration_ms = (time.perf_counter() - start_time) * 1000
⋮----
# fallback to os.startfile
⋮----
name_lower = raw_name.lower()
⋮----
before_hwnds = {w["hwnd"] for w in _enum_windows()}
⋮----
# Look up alias
alias = APP_ALIASES.get(name_lower)
⋮----
# Try fuzzy match
⋮----
alias = APP_ALIASES[key]
name_lower = key
⋮----
tried_methods = []
launched_pid = None
launch_method = "none"
launch_success = False
⋮----
# Strategy 1: URI scheme (fastest for Store apps like Settings)
⋮----
launch_success = True
launch_method = f"uri:{uri}"
⋮----
# Strategy 2: Known absolute paths
⋮----
pid = _launch_via_popen_detached([path])
⋮----
launched_pid = pid
⋮----
launch_method = f"popen:{path}"
⋮----
# Strategy 3: PATH lookup via shutil.which
⋮----
path = shutil.which(exe)
⋮----
# Strategy 4: os.startfile on executable name (uses file associations)
⋮----
launch_method = f"startfile:{exe}"
⋮----
# Strategy 5: Shell 'start' command (only for known aliases)
⋮----
launch_method = f"shell:start {exe}"
⋮----
# No alias — never blindly fire `cmd /c start` on unverified strings (hangs modal error dialog)
⋮----
path = shutil.which(name_lower) or (name_lower if Path(name_lower).exists() else None)
⋮----
launch_method = f"startfile:{name_lower}"
⋮----
# Verification phase (poll up to 5 seconds)
verified = False
verification_detail = ""
verify_window_titles = alias.get("verify_window_titles", []) if alias else [name_lower]
verify_window_classes = alias.get("verify_window_classes", []) if alias else []
verify_process_names = alias.get("verify_process_names", [name_lower + ".exe"]) if alias else [name_lower + ".exe"]
⋮----
# Poll for NEW window, matching process started after launch, or alive child PID
for _i in range(50):  # 50 * 100ms = 5s
⋮----
window = _find_window_by_title(
⋮----
verified = True
verification_detail = f"Window found: '{window['title']}' (PID {window['pid']})"
⋮----
launched_pid = window["pid"]
⋮----
proc = _find_process_by_name(verify_process_names, start_time - 1.0)
⋮----
verification_detail = f"Process found: {proc['name']} (PID {proc['pid']})"
⋮----
launched_pid = proc["pid"]
⋮----
verification_detail = f"Launched process alive (PID {launched_pid})"
⋮----
# Known alias fallback: app may have opened a tab inside an already-running single-instance window
⋮----
existing_win = _find_window_by_title(verify_window_titles, class_names=verify_window_classes)
⋮----
verification_detail = f"Existing window active: '{existing_win['title']}' (PID {existing_win['pid']})"
launched_pid = launched_pid or existing_win["pid"]
⋮----
err_detail = (
⋮----
# ─── Startup Assertion Helper ────────────────────────────────────────────────
⋮----
def validate_tool_schema() -> Tuple[bool, str]
⋮----
"""Validate this tool has proper schema and description."""
target = getattr(open_application, "func", open_application)
doc = getattr(target, "__doc__", None) or getattr(open_application, "description", "") or ""
⋮----
# Check description length (first line)
first_line = doc.strip().split("\n")[0]
````

## File: nexus_ui/custom_hud.py
````python
"""
NEXUS AI v4.0 — JARVIS HUD: Immersive Iron Man Style Interface
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

The main user interface with JARVIS-inspired design:
- Full-screen immersive layout with glass-morphism panels
- Zone 1 (Left): Particle system, arc reactor, system metrics, status rings
- Zone 2 (Center): Conversation log with streaming text, holographic styling
- Zone 3 (Right): DAG execution visualization with connection pulses
- Zone 4 (Bottom): Input bar with waveform, send button, mic toggle
- Overlay: Scanlines, connection pulses, reactive particles

Typed event bus architecture ensures the UI thread is NEVER blocked.
Only AssistantTextDelta/AssistantTextFinal/UIStateChange events render to chat.
"""
⋮----
logger = logging.getLogger("nexus.ui.hud")
⋮----
# ─── Sanitizer for Leak Prevention (Bug B) ────────────────────────────────────
⋮----
# Patterns that MUST NEVER appear in chat
_LEAK_PATTERNS = [
⋮----
def sanitize_for_chat(text: str) -> str
⋮----
"""Strip any leaked tool call patterns from text before rendering."""
⋮----
result = text
⋮----
result = pattern.sub(replacement, result)
# Clean up excessive whitespace
result = re.sub(r"\n{3,}", "\n\n", result)
result = result.strip()
⋮----
def has_leaked_content(text: str) -> bool
⋮----
"""Check if text contains any leaked patterns (for testing)."""
⋮----
# ─── NexusHUD Class ──────────────────────────────────────────────────────────
⋮----
class NexusHUD
⋮----
"""
    Main NEXUS AI JARVIS HUD window.
    
    Typed event bus architecture:
    - Subscribes to UI events: AssistantTextDelta, AssistantTextFinal, UserMessage, UIStateChange, ToolProgress
    - ToolCall, ToolResult, Trace, Error go to audit log ONLY (never to chat)
    
    All queue polling happens via root.after() timer callbacks.
    """
⋮----
def __init__(self)
⋮----
# Root window (will be set by run_hud)
⋮----
self._main_canvas = None  # Main overlay canvas for scanlines/pulses
⋮----
# Event bus
⋮----
# UI state
⋮----
self._current_assistant_message: str = ""  # Buffer for streaming
⋮----
# Widget references (set during _build_ui)
⋮----
# Animation loop handle
⋮----
# Voice capture state
⋮----
def set_input_callback(self, callback: Callable[[str], None]) -> None
⋮----
"""Set callback for when user submits input (text or voice)."""
⋮----
def submit_input(self, text: str) -> None
⋮----
"""Submit user input to the agent."""
⋮----
# Clear input
⋮----
def render_assistant_message(self, delta: str, is_final: bool = False) -> None
⋮----
"""
        Single sink for rendering assistant messages.
        Only called for AssistantTextDelta and AssistantTextFinal events.
        """
⋮----
# Sanitize before rendering (defense in depth)
clean_delta = sanitize_for_chat(delta)
⋮----
# Final message - add with "assistant" tag
⋮----
# Streaming delta
⋮----
def render_user_message(self, text: str) -> None
⋮----
"""Render user message (typed or transcribed)."""
⋮----
def set_status(self, status: str) -> None
⋮----
"""Update the status bar text."""
⋮----
def set_ui_state(self, state: UIState, detail: str = "") -> None
⋮----
"""Update UI state (idle/listening/thinking/speaking/error)."""
⋮----
status_text = {
⋮----
# Update mic button visual state
⋮----
colors = self._theme.colors
⋮----
# Reactor intensity
intensity_map = {
⋮----
# Reactive particles on state change
⋮----
cx = self._reactor_canvas.winfo_width() // 2
cy = self._reactor_canvas.winfo_height() // 2
count = 20 if state == UIState.ERROR else 12
⋮----
def update_metrics(self, cpu: float, ram: float, disk: float) -> None
⋮----
"""Update the metrics display."""
labels = {
⋮----
# Update progress bars
⋮----
# Estimate RAM percentage (rough)
⋮----
def _poll_event_bus(self) -> None
⋮----
"""Poll event bus queues for new events (called via root.after)."""
⋮----
# The event bus pushes to our queues directly
# We process them here
⋮----
# Process UI event queue (would be separate in production)
# For now, we rely on the event bus calling our handlers directly
# via the async event loop. This is a simplified version.
⋮----
# Notifications
⋮----
# Schedule next poll
⋮----
def start(self) -> None
⋮----
"""Start the UI main loop and subscribe to event bus."""
⋮----
# Subscribe to typed events
⋮----
def stop(self) -> None
⋮----
"""Stop the UI main loop."""
⋮----
# Stop voice capture if active
⋮----
# ── Event Handlers ───────────────────────────────────────────────────────
⋮----
async def _on_text_delta(self, event: AssistantTextDelta) -> None
⋮----
"""Handle streaming text delta from response AI."""
⋮----
# Schedule on UI thread
⋮----
async def _on_text_final(self, event: AssistantTextFinal) -> None
⋮----
"""Handle final text from response AI."""
⋮----
# Ensure UI state returns to idle
⋮----
async def _on_user_message(self, event: UserMessage) -> None
⋮----
"""Handle user message (typed or voice)."""
⋮----
# Show thinking state while agent processes
⋮----
async def _on_ui_state_change(self, event: UIStateChange) -> None
⋮----
"""Handle UI state change."""
⋮----
async def _on_tool_progress(self, event: ToolProgress) -> None
⋮----
"""Handle tool progress for DAG visualization."""
⋮----
# Find node and pulse
⋮----
node = self._dag.nodes[event.tool_name]
cx = node.x + node.width / 2
cy = node.y + node.height / 2
⋮----
dep = self._dag.nodes[dep_id]
dep_cx = dep.x + dep.width / 2
dep_cy = dep.y + dep.height / 2
⋮----
# ── Voice Capture (Bug D Fix) ────────────────────────────────────────────
⋮----
def _start_voice_capture(self) -> None
⋮----
"""Start push-to-talk voice capture using shared AudioCapture service."""
⋮----
def capture_thread()
⋮----
capture = get_audio_capture()
⋮----
def on_transcript(text: str)
⋮----
trimmed = text.strip() if text else ""
⋮----
def _stop_voice_capture(self) -> None
⋮----
"""Stop voice capture."""
⋮----
def _on_mic_button(self) -> None
⋮----
"""Handle mic button click - toggle push-to-talk."""
⋮----
# ── Animation Loop ───────────────────────────────────────────────────────
⋮----
def _animation_loop(self) -> None
⋮----
"""Animation frame update loop with per-frame budget."""
⋮----
frame_start = time.perf_counter()
⋮----
dt = 1.0 / 60
⋮----
# Render all animation layers
⋮----
# Render DAG
⋮----
# Render scanlines and connection pulses on main canvas
⋮----
# Frame budget: drop to 30fps if frame takes > 16ms, pause if > 33ms
frame_time = (time.perf_counter() - frame_start) * 1000
next_delay = 16
⋮----
next_delay = 33  # ~30fps
⋮----
next_delay = 100  # pause
⋮----
def _update_clock(self) -> None
⋮----
"""Update the clock in the top bar."""
⋮----
now = datetime.datetime.now()
time_str = now.strftime("%H:%M:%S")
date_str = now.strftime("%a, %b %d")
⋮----
def _show_toast(self, notification: Notification) -> None
⋮----
"""Display an in-app toast notification."""
⋮----
toast = ctk.CTkToplevel(self.root)
⋮----
# Position at top-right
⋮----
rx = self.root.winfo_x()
ry = self.root.winfo_y()
rw = self.root.winfo_width()
⋮----
frame = ctk.CTkFrame(toast, fg_color=colors.bg_glass, border_width=1, border_color=colors.border_gold)
⋮----
title_color = colors.accent_error if notification.priority.value in ("high", "critical") else colors.text_gold
title_lbl = ctk.CTkLabel(
⋮----
msg_lbl = ctk.CTkLabel(
⋮----
# Auto-dismiss
def dismiss()
⋮----
# ─── Build & Run Functions ──────────────────────────────────────────────────
⋮----
def build_hud() -> NexusHUD
⋮----
"""Build and return the NEXUS AI JARVIS HUD instance."""
⋮----
def run_hud(hud: Optional[NexusHUD] = None, headless: bool = False) -> None
⋮----
"""Run the NEXUS AI JARVIS HUD main loop."""
⋮----
hud = build_hud()
⋮----
root = ctk.CTk()
⋮----
# Make window slightly transparent for glass effect (Windows only)
⋮----
# Build UI
⋮----
# Start
⋮----
def _build_jarvis_ui(hud: NexusHUD, root: object) -> None
⋮----
"""Build the JARVIS-style CustomTkinter UI layout."""
⋮----
colors = hud._theme.colors
⋮----
# ─── Main Container ─────────────────────────────────────────────────
main_frame = ctk.CTkFrame(root, fg_color=colors.bg_primary, border_width=0)
⋮----
# Main overlay canvas for scanlines and connection pulses
⋮----
# Bind mouse for reactive particles
def on_mouse_move(event)
⋮----
# ─── Top Bar ────────────────────────────────────────────────────────
top_frame = ctk.CTkFrame(
⋮----
# Left side - JARVIS logo/title
left_top = ctk.CTkFrame(top_frame, fg_color="transparent")
⋮----
title_frame = ctk.CTkFrame(left_top, fg_color="transparent")
⋮----
jarvis_label = ctk.CTkLabel(
⋮----
version_label = ctk.CTkLabel(
⋮----
# Status ring indicator
status_ring_frame = ctk.CTkFrame(left_top, fg_color="transparent", width=48, height=48)
⋮----
# Center - System status
center_top = ctk.CTkFrame(top_frame, fg_color="transparent")
⋮----
# Right side - Clock
right_top = ctk.CTkFrame(top_frame, fg_color="transparent")
⋮----
# ════════════════════════════════════════════════════════════════════
# ZONE 4: BOTTOM PANEL - Input Bar with Waveform
⋮----
bottom_frame = ctk.CTkFrame(
⋮----
# Waveform canvas (top of bottom panel)
waveform_frame = ctk.CTkFrame(bottom_frame, fg_color="transparent", height=30)
⋮----
# Input area
input_frame = ctk.CTkFrame(bottom_frame, fg_color=colors.bg_tertiary, border_width=1, border_color=colors.border_focus, corner_radius=10)
⋮----
# Mic button - NOW CONNECTED TO VOICE CAPTURE
⋮----
# Input entry
⋮----
def on_send()
⋮----
text = hud._input_entry.get()
⋮----
# Bind Enter key
⋮----
# Focus input on startup
⋮----
# ─── Content Area (3-column grid) ───────────────────────────────────
content_frame = ctk.CTkFrame(main_frame, fg_color=colors.bg_primary)
⋮----
content_frame.grid_columnconfigure(0, weight=0, minsize=320)  # Left
content_frame.grid_columnconfigure(1, weight=1, minsize=500)   # Center
content_frame.grid_columnconfigure(2, weight=0, minsize=320)  # Right
⋮----
# ZONE 1: LEFT PANEL - Arc Reactor, Particles, Metrics, Status Rings
⋮----
left_frame = ctk.CTkFrame(
⋮----
# Left panel header
left_header = ctk.CTkFrame(left_frame, fg_color="transparent", height=40)
⋮----
# Particle canvas (background)
⋮----
# Arc Reactor canvas (centerpiece)
reactor_frame = ctk.CTkFrame(left_frame, fg_color="transparent")
⋮----
# Reactor label
⋮----
# System metrics
metrics_frame = ctk.CTkFrame(left_frame, fg_color=colors.bg_tertiary, border_width=1, border_color=colors.border_primary, corner_radius=8)
⋮----
metric_row = ctk.CTkFrame(metrics_frame, fg_color="transparent")
⋮----
lbl = ctk.CTkLabel(
⋮----
# Progress bar for CPU/RAM
⋮----
bar = ctk.CTkProgressBar(
⋮----
# Status rings (network, audio, etc.)
rings_frame = ctk.CTkFrame(left_frame, fg_color="transparent")
⋮----
subsystems = [
⋮----
row = ctk.CTkFrame(rings_frame, fg_color="transparent")
⋮----
ring_canvas = ctk.CTkCanvas(row, bg=colors.bg_glass, highlightthickness=0, width=20, height=20)
⋮----
# ZONE 2: CENTER PANEL - Conversation Log (Holographic Style)
⋮----
center_frame = ctk.CTkFrame(
⋮----
# Center header
center_header = ctk.CTkFrame(center_frame, fg_color="transparent", height=40)
⋮----
# Connection indicator
conn_frame = ctk.CTkFrame(center_header, fg_color="transparent")
⋮----
conn_canvas = ctk.CTkCanvas(conn_frame, bg=colors.bg_glass, highlightthickness=0, width=12, height=12)
⋮----
# Conversation area with custom styling
conv_container = ctk.CTkFrame(center_frame, fg_color=colors.bg_primary, border_width=1, border_color=colors.border_primary, corner_radius=8)
⋮----
# Configure text tags for styling
⋮----
# ZONE 3: RIGHT PANEL - DAG Visualization
⋮----
right_frame = ctk.CTkFrame(
⋮----
# Right header
right_header = ctk.CTkFrame(right_frame, fg_color="transparent", height=40)
⋮----
# DAG canvas
dag_container = ctk.CTkFrame(right_frame, fg_color=colors.bg_secondary, border_width=1, border_color=colors.border_primary, corner_radius=8)
⋮----
# Legend
legend_frame = ctk.CTkFrame(right_frame, fg_color="transparent", height=60)
⋮----
item = ctk.CTkFrame(legend_frame, fg_color="transparent")
⋮----
dot = ctk.CTkCanvas(item, bg=colors.bg_glass, highlightthickness=0, width=12, height=12)
⋮----
# Set canvas references for animation engine
⋮----
# Initialize particle system
⋮----
# Bind window resize
def on_resize(event)
⋮----
def _run_headless(hud: NexusHUD) -> None
⋮----
"""Run NEXUS AI in headless (CLI) mode."""
⋮----
user_input = input("▶  ")
````

## File: nexus_audio/audio_processor.py
````python
"""
NEXUS AI v4.0 — Audio processing: silence detection, RMS calculation, normalization.
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Provides audio preprocessing utilities for voice transcription pipeline.
Optimized for CPU-only operation on low-power hardware.
"""
⋮----
logger = logging.getLogger("nexus.audio.processor")
⋮----
SILENCE_THRESHOLD: float = 0.0025
"""RMS threshold below which audio is considered silence (0.0-1.0 scale)."""
⋮----
MIN_AUDIO_LENGTH_SECONDS: float = 0.3
"""Minimum audio length to process (shorter is likely noise)."""
⋮----
MAX_AUDIO_LENGTH_SECONDS: float = 30.0
"""Maximum audio length to process (longer gets truncated)."""
⋮----
def calculate_rms(audio_data: bytes, sample_width: int = 2) -> float
⋮----
"""
    Calculate RMS (Root Mean Square) of raw audio data.
    
    Args:
        audio_data: Raw PCM audio bytes.
        sample_width: Bytes per sample (2 for 16-bit, 1 for 8-bit).
    
    Returns:
        RMS value normalized to 0.0-1.0 range.
        0.0 means complete silence.
        1.0 means maximum amplitude.
    """
⋮----
fmt = "<" + "h" * (len(audio_data) // 2)
⋮----
samples = struct.unpack(fmt, audio_data[:len(audio_data) - len(audio_data) % 2])
⋮----
samples = [b - 128 for b in audio_data]
⋮----
sum_squares = sum(s * s for s in samples)
rms = math.sqrt(sum_squares / len(samples))
⋮----
# Normalize to 0.0-1.0 based on sample width
max_amplitude = (2 ** (sample_width * 8 - 1)) - 1
⋮----
def is_silence(audio_data: bytes, threshold: float = SILENCE_THRESHOLD) -> bool
⋮----
"""
    Detect if audio data is silence below the given threshold.
    
    Args:
        audio_data: Raw PCM audio bytes.
        threshold: RMS threshold (0.0-1.0). Default: SILENCE_THRESHOLD.
    
    Returns:
        True if RMS is below threshold.
    """
⋮----
rms = calculate_rms(audio_data)
⋮----
"""
    Detect speech segments in audio by finding regions above silence threshold.
    
    Args:
        audio_data: Raw PCM audio bytes.
        sample_rate: Audio sample rate in Hz.
        sample_width: Bytes per sample.
        silence_threshold: RMS silence threshold.
        min_speech_ms: Minimum speech duration to keep (shorter is noise).
        min_silence_ms: Minimum silence between speech segments.
    
    Returns:
        List of (start_ms, end_ms) tuples for each detected speech segment.
    """
⋮----
frame_size = int(sample_rate * 0.05)  # 50ms frames
frame_bytes = frame_size * sample_width
min_speech_frames = min_speech_ms // 50
min_silence_frames = min_silence_ms // 50
⋮----
segments = []
in_speech = False
speech_start = 0
silence_frames = 0
speech_frames = 0
⋮----
frame = audio_data[i:i + frame_bytes]
frame_rms = calculate_rms(frame, sample_width)
frame_index = i // frame_bytes
⋮----
speech_start = frame_index
in_speech = True
speech_frames = 1
⋮----
start_ms = int(speech_start * 50)
end_ms = int((frame_index - min_silence_frames) * 50)
⋮----
# Handle trailing speech
⋮----
end_ms = int(len(audio_data) // (sample_width * sample_rate) * 1000)
⋮----
def normalize_audio(audio_data: bytes, target_rms: float = 0.15, max_gain: float = 20.0) -> bytes
⋮----
"""
    Normalize audio volume to target RMS level with soft-clipped auto-gain.

    Args:
        audio_data: Raw PCM 16-bit audio bytes.
        target_rms: Target RMS level (0.0-1.0).
        max_gain: Maximum amplification factor for quiet microphones.

    Returns:
        Normalized PCM audio bytes.
    """
⋮----
current_rms = calculate_rms(audio_data, sample_width=2)
⋮----
return audio_data  # Too quiet (pure noise floor) to normalize
⋮----
gain = target_rms / current_rms
# Clamp gain to prevent excessive amplification of noise
gain = max(0.1, min(gain, max_gain))
⋮----
valid_bytes = audio_data[:len(audio_data) - len(audio_data) % 2]
⋮----
samples = list(struct.unpack(fmt, valid_bytes))
⋮----
normalized = []
⋮----
scaled_norm = (sample * gain) / 32768.0
# Soft-clip peaks above 0.85 with tanh so boosted quiet speech never hard-clips
⋮----
scaled_norm = math.copysign(
new_sample = max(-32768, min(32767, int(scaled_norm * 32767.0)))
⋮----
def trim_silence(audio_data: bytes, threshold: float = SILENCE_THRESHOLD) -> bytes
⋮----
"""
    Trim leading and trailing silence from audio.
    
    Args:
        audio_data: Raw PCM audio bytes.
        threshold: RMS silence threshold.
    
    Returns:
        Audio bytes with silence trimmed from both ends.
    """
⋮----
frame_size = 320  # 20ms at 16kHz 16-bit
total_frames = len(audio_data) // frame_size
⋮----
# Find first non-silent frame
start_frame = 0
⋮----
frame = audio_data[i * frame_size:(i + 1) * frame_size]
⋮----
start_frame = max(0, i - 1)  # Include one frame before for context
⋮----
# Find last non-silent frame
end_frame = total_frames
⋮----
end_frame = min(total_frames, i + 2)  # Include one frame after
⋮----
trimmed = audio_data[start_frame * frame_size:end_frame * frame_size]
⋮----
_TITLE_ABBREV_PATTERN = (
_SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+(?=[\"'(A-Z0-9])|\n+")
_TITLE_ABBREV_TAIL_RE = re.compile(_TITLE_ABBREV_PATTERN, re.I)
_FLEX_ABBREV_TAIL_RE = re.compile(r"(?:^|\s)(?:a\.m|p\.m|etc)\.$", re.I)
⋮----
"""
    Extract complete spoken sentences from a streaming buffer without splitting
    abbreviations ('Dr.', 'e.g.') or decimals ('3.5'), returning `(ready, remainder)`.
    """
⋮----
raw = buffer.replace("\r\n", "\n").replace("\r", "\n")
ready: List[str] = []
start = 0
n = len(raw)
⋮----
i = 0
⋮----
ch = raw[i]
boundary_end: Optional[int] = None
⋮----
j = i
⋮----
boundary_end = i
next_start = j
⋮----
next_ch = raw[i + 1] if i + 1 < n else ""
prev_ch = raw[i - 1] if i > 0 else ""
# Decimal mid-number like 3.5 -> skip
⋮----
# Ellipsis '...' -> advance to end of dots
⋮----
# Must be followed by whitespace (or end of buffer if flush_all) to split
⋮----
next_start = i + 1
⋮----
following_ch = raw[next_start] if next_start < n else ""
candidate = raw[start : i + 1].strip()
# Guard titles ('Dr. Smith'), flexible abbreviations before lowercase ('10 a.m. meeting'), and decimals ('3. ')
is_flex_mid = bool(following_ch and following_ch.islower() and _FLEX_ABBREV_TAIL_RE.search(candidate))
⋮----
boundary_end = i + 1
⋮----
boundary_end = n
next_start = n
⋮----
piece = " ".join(raw[start:boundary_end].split())
⋮----
start = next_start
i = start
⋮----
remainder = raw[start:]
⋮----
tail = " ".join(remainder.split())
⋮----
def split_sentences(text: str, min_chunk_chars: int = 12) -> List[str]
⋮----
"""
    Split text into spoken sentences for low-latency streaming TTS, preserving
    abbreviations ('Dr.', '3.5') and short fragments by merging them with adjacent sentences.
    """
⋮----
"""
    Fast speech-activity check on a single PCM16 mono frame for <100ms barge-in.
    Combines normalized RMS energy and zero-crossing rate to distinguish speech from hums.
    """
⋮----
rms = calculate_rms(audio_frame, sample_width=2)
⋮----
fmt = "<" + "h" * (len(audio_frame) // 2)
valid = audio_frame[: len(audio_frame) - (len(audio_frame) % 2)]
⋮----
samples = struct.unpack(fmt, valid)
⋮----
crossings = sum(
zcr = crossings / (len(samples) - 1)
````

## File: nexus_config/health_check.py
````python
"""
NEXUS AI v4.0 — Health check: validates all subsystems in < 5 seconds.
Hardware: Intel i3 7th Gen · 12GB RAM · Groq API

Provides comprehensive subsystem validation used by:
- Boot sequence (main.py)
- CLI health command (nexus health)
- Degradation detection
"""
⋮----
logger = logging.getLogger("nexus.health")
⋮----
@dataclass
class HealthCheckResult
⋮----
"""Result of a health check run."""
ok: bool
checks: Dict[str, Dict[str, Any]] = field(default_factory=dict)
warnings: List[str] = field(default_factory=list)
errors: List[str] = field(default_factory=list)
degraded_subsystems: List[str] = field(default_factory=list)
⋮----
def run_health_check(fast: bool = False) -> HealthCheckResult
⋮----
"""
    Run full system health check.
    
    Validates:
    1. Configuration integrity
    2. Python version
    3. Key dependencies (chromadb, pygame, psutil)
    4. Disk space
    5. Available RAM
    6. Ollama connectivity (optional)
    7. API key presence
    
    Returns:
        HealthCheckResult with all check results.
    """
result = HealthCheckResult(ok=True)
⋮----
# Check 1: Configuration
⋮----
boot = validate_on_boot(fast=fast) if "fast" in validate_on_boot.__code__.co_varnames else validate_on_boot()
⋮----
# Check 2: Python version
py_ok = sys.version_info >= (3, 10)
⋮----
# Check 3: Key dependencies
⋮----
deps = {
⋮----
dep_results = {}
⋮----
found = importlib.util.find_spec(dep_info["import"]) is not None
⋮----
found = True
⋮----
found = False
⋮----
missing_required = [
⋮----
# Check 4: Disk space
⋮----
usage = shutil.disk_usage(APP_ROOT)
free_gb = usage.free / (1024 ** 3)
total_gb = usage.total / (1024 ** 3)
⋮----
# Check 5: Available RAM
⋮----
available_mb = psutil.virtual_memory().available / (1024 * 1024)
total_mb = psutil.virtual_memory().total / (1024 * 1024)
⋮----
# Check 6: Groq API key presence
settings = get_settings()
groq_ok = bool(settings.GROQ_API_KEY)
⋮----
# Summary
all_ok = all(
⋮----
def print_health_report(result: HealthCheckResult) -> None
⋮----
"""
    Print a human-readable health check report to stdout.
    
    Args:
        result: The HealthCheckResult to display.
    """
GREEN = "\033[92m"
YELLOW = "\033[93m"
RED = "\033[91m"
CYAN = "\033[96m"
BOLD = "\033[1m"
RESET = "\033[0m"
⋮----
status = check_result.get("status", "unknown")
⋮----
icon = f"{GREEN}✓{RESET}"
⋮----
icon = f"{YELLOW}~{RESET}"
⋮----
icon = f"{RED}✗{RESET}"
⋮----
free = check_result.get("free_gb", "?")
total = check_result.get("total_gb", "?")
⋮----
avail = check_result.get("available_mb", "?")
total = check_result.get("total_mb", "?")
⋮----
summary_color = GREEN if result.ok else RED
⋮----
result = run_health_check()
````

## File: nexus_memory/vector_store.py
````python
"""
NEXUS AI v4.0 — Enhanced vector store with proper indexing and querying.
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Provides:
- Multiple collection support with proper indexing
- Hybrid search (vector + keyword)
- Metadata filtering
- Batch operations
- Memory namespaces
"""
⋮----
logger = logging.getLogger("nexus.vector_store")
⋮----
@dataclass
class MemoryRecord
⋮----
"""A memory record with vector embedding."""
id: str
document: str
metadata: Dict[str, Any] = field(default_factory=dict)
embedding: Optional[List[float]] = None
collection: str = "default"
created_at: float = field(default_factory=time.time)
updated_at: float = field(default_factory=time.time)
⋮----
@dataclass
class SearchResult
⋮----
"""Result of a vector search."""
⋮----
metadata: Dict[str, Any]
score: float
collection: str
⋮----
@dataclass
class CollectionInfo
⋮----
"""Information about a collection."""
name: str
count: int
⋮----
class VectorStore
⋮----
"""
    Enhanced vector store with ChromaDB backend.
    
    Features:
    - Multiple named collections
    - Hybrid search (semantic + keyword)
    - Metadata filtering
    - Batch operations for efficiency
    - Automatic embedding generation
    - Collection statistics
    """
⋮----
# Default collections
DEFAULT_COLLECTIONS = {
⋮----
def __init__(self)
⋮----
def _get_bm25(self, collection: str)
⋮----
idx = BM25Index()
⋮----
coll = self.get_collection(collection)
existing = coll.get(include=["documents", "metadatas"])
⋮----
def warmup_async(self) -> None
⋮----
"""Warm up ChromaDB and embedder in a background daemon thread so startup is instant."""
⋮----
def _bg()
⋮----
def initialize(self) -> bool
⋮----
"""Initialize the vector store."""
⋮----
def _get_client(self)
⋮----
"""Get or create ChromaDB client."""
⋮----
def _get_embedder(self)
⋮----
"""Get or create sentence transformer embedder (lazy, prefers local cache)."""
⋮----
cache_dir = APP_ROOT / "db" / "model_cache"
⋮----
def _create_default_collections(self) -> None
⋮----
"""Create default collections if they don't exist."""
client = self._get_client()
⋮----
def get_collection(self, name: str)
⋮----
"""Get a collection by name, creating if needed."""
⋮----
def list_collections(self) -> List[CollectionInfo]
⋮----
"""List all collections with info."""
⋮----
collections = []
⋮----
count = coll.count()
⋮----
count = 0
⋮----
def delete_collection(self, name: str) -> bool
⋮----
"""Delete a collection."""
⋮----
# ── Memory Operations ─────────────────────────────────────────────────────
⋮----
"""
        Add a memory to a collection.
        
        Args:
            collection: Collection name.
            document: Text content to embed and store.
            metadata: Optional metadata dict.
            doc_id: Optional custom ID (generated if not provided).
        
        Returns:
            The document ID.
        """
⋮----
doc_id = f"{collection}_{uuid.uuid4().hex[:12]}"
⋮----
embedder = self._get_embedder()
⋮----
# Prepare metadata
meta = metadata or {}
⋮----
embedding = embedder.encode(document).tolist()
⋮----
"""
        Add multiple memories in a single batch operation.
        
        Much more efficient than calling add_memory repeatedly.
        
        Args:
            collection: Collection name.
            documents: List of text documents.
            metadatas: Optional list of metadata dicts.
            doc_ids: Optional list of custom IDs.
        
        Returns:
            List of document IDs.
        """
⋮----
n = len(documents)
⋮----
doc_ids = [f"{collection}_{uuid.uuid4().hex[:12]}" for _ in range(n)]
⋮----
metadatas = [{} for _ in range(n)]
⋮----
# Ensure all lists have same length
metadatas = list(metadatas) + [{}] * (n - len(metadatas))
metadatas = metadatas[:n]
⋮----
now = time.time()
⋮----
embeddings = embedder.encode(documents).tolist()
⋮----
"""Update an existing memory."""
⋮----
# Get existing
existing = coll.get(ids=[doc_id], include=["documents", "metadatas"])
⋮----
old_doc = existing["documents"][0]
old_meta = existing["metadatas"][0]
⋮----
new_doc = document if document is not None else old_doc
new_meta = {**old_meta, **(metadata or {})}
⋮----
embedding = embedder.encode(new_doc).tolist()
⋮----
def delete_memory(self, collection: str, doc_id: str) -> bool
⋮----
"""Delete a memory by ID."""
⋮----
# ── Search Operations ─────────────────────────────────────────────────────
⋮----
"""
        Search a collection by semantic similarity.
        
        Args:
            collection: Collection name.
            query: Search query text.
            n_results: Number of results to return.
            filter_metadata: Optional metadata filter (ChromaDB where clause).
            include_documents: Whether to include document text.
            include_embeddings: Whether to include embeddings.
        
        Returns:
            List of SearchResult objects.
        """
⋮----
include = ["metadatas", "distances"]
⋮----
query_embedding = embedder.encode(query).tolist()
results = coll.query(
⋮----
"""
        Hybrid search combining semantic and keyword matching.
        
        Args:
            collection: Collection name.
            query: Search query.
            n_results: Number of results.
            filter_metadata: Optional metadata filter.
            keyword_weight: Weight for keyword score (0-1).
        
        Returns:
            Combined and reranked results.
        """
# Semantic search + BM25 keyword fusion
semantic_results = self.search(collection, query, n_results * 2, filter_metadata)
bm25_hits = self._get_bm25(collection).search(query, limit=n_results * 2)
⋮----
by_id: Dict[str, SearchResult] = {r.id: r for r in semantic_results}
⋮----
hid = str(hit["id"])
⋮----
fused = hybrid_merge(
out: List[SearchResult] = []
⋮----
rec = by_id[doc_id]
⋮----
def get_memory(self, collection: str, doc_id: str) -> Optional[MemoryRecord]
⋮----
"""Get a single memory by ID."""
⋮----
result = coll.get(
⋮----
def count(self, collection: str) -> int
⋮----
"""Get count of memories in a collection."""
⋮----
# ── Internal ──────────────────────────────────────────────────────────────
⋮----
def _parse_results(self, results: Dict[str, Any], collection: str) -> List[SearchResult]
⋮----
"""Parse ChromaDB query results into SearchResult objects."""
search_results = []
⋮----
ids = results.get("ids", [[]])[0]
documents = results.get("documents", [[]])[0] if results.get("documents") else []
metadatas = results.get("metadatas", [[]])[0] if results.get("metadatas") else []
distances = results.get("distances", [[]])[0] if results.get("distances") else []
⋮----
doc = documents[i] if i < len(documents) else ""
meta = metadatas[i] if i < len(metadatas) else {}
dist = distances[i] if i < len(distances) else 1.0
⋮----
# Convert distance to similarity score (cosine: 0=identical, 2=opposite)
score = max(0.0, 1.0 - dist / 2.0)
⋮----
def heartbeat(self) -> bool
⋮----
"""Check if vector store is healthy."""
⋮----
# ── Context Manager ───────────────────────────────────────────────────────
⋮----
@asynccontextmanager
    async def lifespan(self) -> AsyncGenerator["VectorStore", None]
⋮----
"""Context manager for vector store lifecycle."""
⋮----
pass  # ChromaDB handles cleanup
⋮----
# Global instance
_vector_store: Optional[VectorStore] = None
⋮----
def get_vector_store() -> VectorStore
⋮----
"""Get the global vector store instance (lazy initialization for fast startup)."""
⋮----
_vector_store = VectorStore()
⋮----
def reset_vector_store() -> None
⋮----
"""Reset vector store (for testing)."""
⋮----
_vector_store = None
````

## File: nexus_tools/tools/t03_web_search.py
````python
"""
NEXUS AI v4.0 — Tool 03: Multi-Engine Web Search & Free Live Weather
Upgraded with OpenUltron (`server/ultron_brain.py`) concurrent search backend racing
(yandex, yahoo, google, bing, auto) + news + Open-Meteo live weather lookup.
"""
⋮----
logger = logging.getLogger("nexus.tool.web_search")
⋮----
MAX_RESULTS: int = 10
SEARCH_TIMEOUT: int = 12
_SEARCH_ENGINES = ("yandex", "yahoo", "google", "bing", "auto")
⋮----
_WMO_CODES: Dict[int, str] = {
⋮----
def get_weather(location: str) -> Dict[str, Any]
⋮----
"""Fetch live weather and 2-day forecast from Open-Meteo (zero API key required)."""
⋮----
place_q = str(location or "").strip()[:100]
⋮----
geo = httpx.get(
⋮----
place = geo["results"][0]
wx = httpx.get(
⋮----
place_label = f"{place.get('name')}, {place.get('admin1', '')}, {place.get('country', '')}".replace(", ,", ",")
⋮----
def _race_ddgs_text(query: str, max_results: int) -> List[Dict[str, str]]
⋮----
"""Query multiple search backends concurrently and return the first non-empty hit list."""
⋮----
def _run_backend(backend: str)
⋮----
pool = ThreadPoolExecutor(max_workers=len(_SEARCH_ENGINES), thread_name_prefix="nexus-ddgs")
jobs = [pool.submit(_run_backend, be) for be in _SEARCH_ENGINES]
⋮----
hits = job.result()
⋮----
"""
    Search the web (multi-backend race), check news, or fetch live weather via Open-Meteo.
    
    Use this tool when: The user asks to search the internet, find current news/prices/facts,
    search images, or check live weather/forecast for a city.
    
    Args:
        query: Search query string or city/place name (for search_type="weather").
        max_results: Maximum results to return (1-10).
        search_type: "text" (web search), "image", "news", or "weather".
    
    Returns:
        JSON string with keys: success, result, error, source.
    """
max_results = min(max(int(max_results or 5), 1), MAX_RESULTS)
stype = (search_type or "text").strip().lower()
⋮----
wx = get_weather(query)
ok = "error" not in wx
⋮----
results = list(ddgs.images(query, max_results=max_results))
⋮----
results = list(ddgs.news(query, max_results=max_results))
⋮----
hits = _race_ddgs_text(query, max_results)
````

## File: nexus_tools/tools/t05_browser_ghost.py
````python
"""
NEXUS AI v4.0 — Tool 05: Playwright browser automation with Opera GX support.
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Provides headless and headed browser automation via Playwright:
navigate, click, type, extract, screenshot, and execute JavaScript.
Supports Opera GX for user-visible automation.
"""
⋮----
logger = logging.getLogger("nexus.tool.browser_ghost")
⋮----
# ─── Constants ────────────────────────────────────────────────────────────────
BROWSER_TIMEOUT: int = 30000  # milliseconds
⋮----
# Opera GX path (Windows)
OPERA_GX_PATH = os.path.expanduser(r"~\AppData\Local\Programs\Opera GX\opera.exe")
⋮----
def _find_fallback_browser_exe(headless: bool) -> Optional[str]
⋮----
"""Locate an existing Playwright Chromium/headless shell or system browser executable."""
local_app = os.environ.get("LOCALAPPDATA", "")
⋮----
pw_root = os.path.join(local_app, "ms-playwright")
⋮----
shells = sorted(glob.glob(os.path.join(pw_root, "chromium_headless_shell-*", "chrome-headless-shell-win64", "chrome-headless-shell.exe")), reverse=True)
⋮----
chromes = sorted(glob.glob(os.path.join(pw_root, "chromium-*", "chrome-win*", "chrome.exe")), reverse=True)
⋮----
def _format_axtree(node: Dict[str, Any], depth: int = 0, max_depth: int = 10) -> str
⋮----
"""Format Playwright accessibility tree node into compact indented text (OpenUltron browser_axtree)."""
⋮----
indent = "  " * depth
role = node.get("role", "unknown")
name = node.get("name", "")
value = node.get("value", "")
parts = [f"{indent}[{role}]"]
⋮----
lines = ["".join(parts)]
⋮----
ct = _format_axtree(child, depth + 1, max_depth)
⋮----
def _locate_semantic(page, selector_or_text: str)
⋮----
"""Locate a clickable button/link/menuitem/tab/text semantically (OpenUltron browser_control)."""
⋮----
pat = _re.compile(_re.escape(selector_or_text), _re.I)
⋮----
def _locate_input_semantic(page, field: str)
⋮----
"""Locate an input field semantically by label/placeholder/role (OpenUltron browser_control)."""
⋮----
pat = _re.compile(_re.escape(field), _re.I)
⋮----
class _BrowserSession
⋮----
"""Persistent Playwright browser session pinned to a single dedicated worker thread."""
⋮----
def __init__(self) -> None
⋮----
def run(self, fn)
⋮----
"""Execute fn on the dedicated Playwright thread."""
⋮----
def ensure_page(self, headless: bool = True, use_opera_gx: bool = False, persistent: bool = False)
⋮----
# Relaunch if browser mode changed or page/browser was closed
⋮----
executable_path = None
⋮----
executable_path = OPERA_GX_PATH
⋮----
launch_args = [
⋮----
profile_dir = APP_ROOT / "browser_profile"
⋮----
fallback_exe = _find_fallback_browser_exe(headless=headless)
⋮----
def close(self) -> None
⋮----
obj = getattr(self, obj_name, None)
⋮----
_SESSION = _BrowserSession()
⋮----
_INSPECT_JS = """() => {
⋮----
"""
    Control a persistent browser session to navigate, inspect forms/AXTree, upload files, fill forms, click, and extract web content.
    
    Use this tool when: The user needs to interact with a web page, fill out web forms,
    upload files, click buttons, inspect the Accessibility Tree, run JavaScript, or reuse saved logins.
    
    Args:
        action: One of: "open", "navigate", "inspect", "axtree", "fill_form", "click",
                "type", "select", "check", "press_key", "upload_files", "extract",
                "screenshot", "execute_js", "get_html", "wait", "close"
        url: Target URL (required for "open" / "navigate" actions).
        selector: CSS selector OR visible text/label fallback for element targeting.
        text: Text to type, option value for "select", key name for "press_key", or JSON dict for "fill_form".
        javascript: JavaScript code to execute (for "execute_js" action).
        fields: Dict mapping CSS selectors or field labels to values for "fill_form" action.
        headless: Run browser in headless mode (defaults to False for "open").
        wait_seconds: Seconds to wait after action before returning.
        use_opera_gx: If True, launches Opera GX browser (requires headed mode).
        persistent: Keep persistent browser profile across sessions (defaults True for "open").
        files: List of file paths for "upload_files".
        max_depth: Max depth for "axtree" snapshot (default 10).
    
    Returns:
        JSON string with keys:
          - success (bool): Whether the operation succeeded.
          - result (any): Action-specific result data.
          - error (str or null): Error message if failed.
    
    Examples:
        >>> browser_ghost("navigate", url="https://example.com/form")
        >>> browser_ghost("inspect")
        >>> browser_ghost("fill_form", fields={"#name": "Alex", "#email": "alex@example.com"})
        >>> browser_ghost("click", selector="button[type='submit']")
        >>> browser_ghost("close")
    """
⋮----
act = (action or "").strip().lower()
⋮----
# "open" defaults to visible persistent browser unless caller explicitly passed headless/persistent
effective_headless = False if (act == "open" and headless is True and not use_opera_gx) else headless
⋮----
effective_headless = False
effective_persistent = (act == "open") if persistent is None else bool(persistent)
⋮----
def _exec_on_browser_thread()
⋮----
page = _SESSION.ensure_page(
result: Any = None
⋮----
result = {"title": page.title(), "url": page.url}
⋮----
result = page.evaluate(_INSPECT_JS)
⋮----
snapshot = None
⋮----
snapshot = page.accessibility.snapshot()
⋮----
result = _format_axtree(snapshot, max_depth=max(1, min(int(max_depth or 10), 20)))
⋮----
# Fallback to Playwright AriaSnapshot or DOM role summary
⋮----
result = page.locator("body").aria_snapshot()
⋮----
paths = list(files or ([] if not text else [text]))
⋮----
existing = [p for p in paths if os.path.exists(p)]
⋮----
loc = page.locator(selector or 'input[type="file"]').first
⋮----
result = {"uploaded": len(existing), "files": existing[:10]}
⋮----
field_map = fields
⋮----
field_map = json.loads(text)
⋮----
filled = []
⋮----
el = page.locator(sel).first
⋮----
el = _locate_input_semantic(page, sel) or el
⋮----
tag = el.evaluate("e => e.tagName.toLowerCase()")
etype = (el.get_attribute("type") or "").lower()
⋮----
result = {"filled": filled, "url": page.url}
⋮----
target_sel = selector or text
⋮----
loc = None
⋮----
css_loc = page.locator(target_sel)
⋮----
loc = css_loc.first
⋮----
loc = _locate_semantic(page, target_sel)
⋮----
result = {"clicked": target_sel, "url": page.url, "title": page.title()}
⋮----
css_loc = page.locator(selector)
⋮----
loc = _locate_input_semantic(page, selector)
⋮----
result = {"typed": text, "into": selector}
⋮----
result = {"selected": text, "in": selector}
⋮----
result = {"checked": selector}
⋮----
result = {"pressed": text}
⋮----
elements = page.query_selector_all(selector)
result = [el.inner_text() for el in elements[:50]]
⋮----
result = page.inner_text("body")
⋮----
result = "No content found"
⋮----
temp_dir = APP_ROOT / "temp"
⋮----
out_path = temp_dir / f"browser_{int(time.time() * 1000)}.png"
⋮----
result = {
⋮----
result = page.evaluate(javascript)
⋮----
el = page.query_selector(selector)
result = el.inner_html() if el else "Selector not found"
⋮----
result = page.content()
⋮----
result = f"Waited {wait_seconds}s"
````

## File: nexus_tools/tools/t06_desktop_automation.py
````python
"""
NEXUS AI v4.0 — Tool 06: Desktop automation via PyAutoGUI.
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Controls mouse and keyboard for desktop GUI automation: click, type,
screenshot, drag, scroll, and locate images on screen.
"""
⋮----
logger = logging.getLogger("nexus.tool.desktop_automation")
⋮----
# ─── Constants ────────────────────────────────────────────────────────────────
UI_AUTOMATION_LOCK: Any = None  # Will be set to asyncio.Lock() at runtime
⋮----
"""
    Control mouse and keyboard for desktop GUI automation and Windows UIA controls.
    
    Use this tool when: The user needs to click on screen elements (by coordinates or visible name),
    type or paste text, inspect desktop app UI elements, wait for an app/AI response,
    take screenshots with OCR, drag items, scroll, or press hotkeys.
    
    Args:
        action: One of: "click", "double_click", "right_click", "click_element",
                "type", "type_element", "elements", "paste", "hotkey",
                "move", "drag", "scroll", "screenshot", "locate", "position",
                "keypress", "hold", "release", "wait"
        x: X coordinate for mouse actions.
        y: Y coordinate for mouse actions.
        text: Text to type/paste, visible element name (for click_element), key name, or hotkey combo.
        app: Optional app name (e.g. 'Calculator', 'Edge', 'File Explorer') for UIA actions.
        target: Visible field/element name for click_element or type_element.
        button: Mouse button: "left", "right", "middle".
        clicks: Number of clicks (for "click" action).
        interval: Seconds between keystrokes/clicks.
        duration: Seconds for mouse movement animation or "wait" action duration (0.1-30s).
        image_path: Path to image file for "locate" action.
        confidence: Confidence threshold for image recognition (0.0-1.0).
        scroll_amount: Number of scroll clicks (negative = down, positive = up).
        region: [x, y, width, height] for region-specific operations.
        return_base64: Include raw base64 PNG in "screenshot" result (default False; uses OCR + file path).
    
    Returns:
        JSON string with keys:
          - success (bool): Whether the operation succeeded.
          - result (any): Action-specific result data.
          - error (str or null): Error message if failed.
    
    Examples:
        >>> desktop_automation("click", x=500, y=300)
        >>> desktop_automation("type", text="Hello, world!")
        >>> desktop_automation("paste", text="Multi-line\nanswer")
        >>> desktop_automation("screenshot")
        >>> desktop_automation("hotkey", text="ctrl+c")
        >>> desktop_automation("wait", duration=5.0)
    """
⋮----
result = None
⋮----
hwnd = find_window_by_app(app)
⋮----
ctrls = list_foreground_controls(max_items=80, include_text=True)
result = ctrls.get("controls", [])
⋮----
elem_name = (target or text or "").strip()
⋮----
ctrl = find_control_by_name(elem_name, app=app or "")
⋮----
result = f"Clicked UI element '{ctrl.get('name', elem_name)}' at ({ctrl['cx']}, {ctrl['cy']})"
⋮----
field_name = (target or "").strip()
⋮----
ctrl = find_control_by_name(field_name, app=app or "")
⋮----
result = f"Typed {len(str(text))} chars into '{field_name or app or 'focused field'}'"
⋮----
result = f"Clicked {button} at ({x}, {y})" if x is not None else f"Clicked {button} at current position"
⋮----
result = f"Double-clicked at ({x}, {y})" if x is not None else "Double-clicked at current position"
⋮----
result = f"Right-clicked at ({x}, {y})" if x is not None else "Right-clicked at current position"
⋮----
# Use clipboard paste for multiline, unicode, or longer text so formatting is preserved and instant
needs_paste = any(c in text for c in ("\n", "\r", "\t")) or any(ord(c) > 127 for c in text) or len(text) > 60
⋮----
prev_clip = None
⋮----
prev_clip = pyperclip.paste()
⋮----
result = f"Pasted: {text[:60]}{'...' if len(text) > 60 else ''}"
⋮----
result = f"Typed: {text[:60]}{'...' if len(text) > 60 else ''}"
⋮----
result = f"Pasted {len(text)} chars via clipboard"
⋮----
secs = max(0.1, min(float(duration or 2.0), 30.0))
⋮----
result = f"Waited {secs:.1f}s"
⋮----
keys = text.lower().split("+")
⋮----
result = f"Pressed: {text}"
⋮----
result = f"Moved to ({x}, {y})"
⋮----
result = f"Dragged by ({x}, {y})"
⋮----
result = f"Scrolled {scroll_amount} clicks"
⋮----
screenshot = pyautogui.screenshot(region=tuple(region))
⋮----
screenshot = pyautogui.screenshot()
⋮----
temp_dir = APP_ROOT / "temp"
⋮----
out_path = temp_dir / f"screenshot_{int(time.time() * 1000)}.png"
⋮----
ocr_text = ""
⋮----
ocr_res = ocr_screen_image(image_path=str(out_path))
ocr_text = (ocr_res.get("text") or "")[:3000]
⋮----
payload: Dict[str, Any] = {
⋮----
buf = io.BytesIO()
⋮----
result = payload
⋮----
location = pyautogui.locateOnScreen(image_path, confidence=confidence)
⋮----
result = {
⋮----
pos = pyautogui.position()
result = {"x": pos.x, "y": pos.y}
⋮----
result = f"Pressed key: {text}"
⋮----
result = f"Holding key: {text}"
⋮----
result = f"Released key: {text}"
````

## File: nexus_tools/screen_probe.py
````python
"""
NEXUS AI v4.0 — Windows UI Automation Screen Probe & Sensitive-Field Guard
Inspired by potlakai/nus-desktop (companion/src/win/probe.ps1 & guide/sensitive.js).

Inspects the active foreground window and its interactive UI controls without
screenshots, while locally refusing password/PIN/CVV/OTP/card fields.
"""
⋮----
_SENSITIVE_RE = re.compile(
⋮----
def is_sensitive_element(element: Dict[str, Any]) -> bool
⋮----
"""Locally refuse password/sensitive fields before any model sees them."""
⋮----
ctype = str(element.get("type", "")).lower()
⋮----
raw = " ".join(
normalized = re.sub(r"([a-z])([A-Z])", r"\1 \2", raw).replace("_", " ").replace("-", " ")
⋮----
_PS_FOREGROUND = r"""
⋮----
def get_foreground_window() -> Dict[str, Any]
⋮----
creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
res = subprocess.run(
⋮----
def list_foreground_controls(max_items: int = 60, include_text: bool = False) -> Dict[str, Any]
⋮----
max_items = max(1, min(int(max_items), 150))
include_text_flag = 1 if include_text else 0
ps = rf"""
⋮----
raw = res.stdout.strip()
items: List[Dict[str, Any]] = []
⋮----
parsed = json.loads(raw)
⋮----
parsed = [parsed]
⋮----
redacted = {"type": el.get("type"), "name": "[REDACTED:sensitive]", "sensitive": True}
⋮----
_PS_OCR = r"""
⋮----
def ocr_screen_image(image_path: str = "", with_words: bool = False) -> Dict[str, Any]
⋮----
"""Run local zero-cost Windows.Media.Ocr on an image or fresh desktop capture."""
⋮----
temp_file = ""
target = (image_path or "").strip()
⋮----
img = ImageGrab.grab()
⋮----
target = temp_file
⋮----
data = json.loads(res.stdout.strip())
safe_text = redact_secrets(data.get("text", ""))
⋮----
def find_text_on_screen(query: str, image_path: str = "") -> Dict[str, Any]
⋮----
"""Locate visible text on screen via Windows OCR and return clickable (cx, cy) coordinates."""
q = (query or "").strip()
⋮----
ocr = ocr_screen_image(image_path=image_path, with_words=True)
⋮----
words = ocr.get("words") or []
q_tokens = [t.lower() for t in q.split() if t.strip()]
matches: List[Dict[str, Any]] = []
⋮----
n = len(q_tokens)
⋮----
w0 = str(words[i].get("text", "")).lower()
# Single-token substring match when query is one word
⋮----
w = words[i]
⋮----
window = words[i : i + n]
⋮----
x1 = min(item["x"] for item in window)
y1 = min(item["y"] for item in window)
x2 = max(item["x"] + item["w"] for item in window)
y2 = max(item["y"] + item["h"] for item in window)
⋮----
"""Enforce the Vision Privacy Gate before any screenshot leaves localhost."""
⋮----
decision = evaluate_vision_privacy(
⋮----
"""Capture a structured screen snapshot after enforcing the Vision Privacy Gate."""
⋮----
gate = check_vision_egress(
⋮----
fg = get_foreground_window()
⋮----
ctrls = list_foreground_controls(max_items=max_items, include_text=include_text)
snapshot: Dict[str, Any] = {
⋮----
ocr = ocr_screen_image(with_words=with_words)
⋮----
# ─── Win32 Focus, App Window Lookup & Real Input (from OpenUltron desktop_control) ─
⋮----
_HWND_CACHE: Dict[str, int] = {}
_APP_EXE_ALIASES: Dict[str, str] = {
⋮----
def focus_window_handle(hwnd: int) -> bool
⋮----
"""
    Reliably bring a window to foreground on Windows using AttachThreadInput
    (bypasses Windows foreground-lock restriction cleanly), with Alt-tap fallback.
    """
⋮----
user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32
⋮----
user32.ShowWindow(hwnd, 9)  # SW_RESTORE
fg = user32.GetForegroundWindow()
⋮----
me = kernel32.GetCurrentThreadId()
fg_thread = user32.GetWindowThreadProcessId(fg, None) if fg else 0
target_thread = user32.GetWindowThreadProcessId(hwnd, None)
attached = [t for t in {fg_thread, target_thread} if t and t != me]
⋮----
def find_window_by_app(app: str) -> Optional[int]
⋮----
"""Find top-level visible HWND matching app process name or window title."""
⋮----
want = (app or "").lower().strip().removesuffix(".exe")
⋮----
cached = _HWND_CACHE.get(want)
⋮----
alias = _APP_EXE_ALIASES.get(want, want)
⋮----
exes: Dict[int, str] = {}
best: List[int] = []
⋮----
@ctypes.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
    def _each(hwnd: int, _lp: int) -> bool
⋮----
n = user32.GetWindowTextLengthW(hwnd)
⋮----
buf = ctypes.create_unicode_buffer(n + 1)
⋮----
pid = w.DWORD()
⋮----
exe = exes[pid.value]
⋮----
def find_control_by_name(name: str, app: str = "", max_items: int = 120) -> Optional[Dict[str, Any]]
⋮----
"""Focus optional *app* window and find the best matching UIA control by visible name."""
target = (name or "").strip().lower()
⋮----
hwnd = find_window_by_app(app)
⋮----
ctrls = list_foreground_controls(max_items=max_items, include_text=True).get("controls", [])
exact = None
partial = None
⋮----
label = str(el.get("name") or "").strip().lower()
⋮----
exact = el
⋮----
partial = el
⋮----
def win32_click_at(x: int, y: int, *, double: bool = False, right: bool = False) -> None
⋮----
"""Move cursor to (x, y) and synthesize real mouse click(s) via Win32."""
⋮----
def win32_type_unicode(text: str) -> None
⋮----
"""Type Unicode text using Win32 SendInput KEYEVENTF_UNICODE (never touches clipboard)."""
⋮----
class KEYBDINPUT(ctypes.Structure)
⋮----
_fields_ = [
⋮----
class _U(ctypes.Union)
⋮----
_fields_ = [("ki", KEYBDINPUT), ("pad", ctypes.c_byte * 32)]
⋮----
class INPUT(ctypes.Structure)
⋮----
_fields_ = [("type", w.DWORD), ("u", _U)]
⋮----
inp = INPUT(type=1, u=_U(ki=KEYBDINPUT(0, ord(ch), flags, 0, None)))
````

## File: nexus_ui/onboarding.py
````python
"""
NEXUS AI v4.0 — First-boot 4-screen setup wizard with API key validation.
Hardware: Intel i3 7th Gen · 12GB RAM · Groq API

Guides new users through:
1. Welcome & System Check
2. API Key Configuration (Groq, Porcupine)
3. Theme Selection & Finish
"""
⋮----
logger = logging.getLogger("nexus.ui.onboarding")
⋮----
class OnboardingWizard
⋮----
"""
    First-boot setup wizard.
    
    Walks the user through configuration screens:
    - Screen 1: Welcome + system status check
    - Screen 2: API key entry (Groq, Porcupine)
    - Screen 3: Theme selection + finish
    
    Each screen has next/back navigation and input validation.
    """
⋮----
def __init__(self)
⋮----
# Load current settings as defaults
⋮----
def set_on_complete(self, callback: Callable[[], None]) -> None
⋮----
"""Set callback for when wizard completes."""
⋮----
def is_first_run(self) -> bool
⋮----
"""
        Check if this is the first run (no .env file or no configured LLM backend).
        
        Returns:
            True if onboarding should be shown.
        """
env_file = APP_ROOT / ".env"
⋮----
def run_gui(self) -> None
⋮----
"""
        Run the onboarding wizard GUI.
        
        Creates a customtkinter window with 4 screens.
        Falls back to CLI mode if customtkinter is unavailable.
        """
⋮----
def _run_ctk_wizard(self) -> None
⋮----
"""Run the onboarding wizard using customtkinter."""
⋮----
colors = self._theme.colors
⋮----
# Create window
window = ctk.CTk()
⋮----
# Main container
container = ctk.CTkFrame(window, fg_color=colors.bg_primary)
⋮----
# Title
title = ctk.CTkLabel(
⋮----
# Screen content (will be swapped)
content_frame = ctk.CTkFrame(container, fg_color=colors.bg_secondary)
⋮----
# Button frame
button_frame = ctk.CTkFrame(container, fg_color=colors.bg_primary)
⋮----
skip_button = ctk.CTkButton(
⋮----
next_button = ctk.CTkButton(
⋮----
# Progress dots
progress_frame = ctk.CTkFrame(container, fg_color=colors.bg_primary, height=30)
⋮----
progress_label = ctk.CTkLabel(
⋮----
def _capture_fields(self) -> None
⋮----
def _next_screen(self) -> None
⋮----
def _back_screen(self) -> None
⋮----
def _close_window(self) -> None
⋮----
# This wizard owns a separate Tk root. Cancel its pending events, but
# leave registered commands for their owning widgets to delete during
# destroy(). Calling root.after_cancel() on child-owned timers deletes
# commands without updating the child's bookkeeping (double deletion).
⋮----
def _render_screen(self) -> None
⋮----
ctk = self._ctk
⋮----
titles = ["Welcome to NEXUS AI", "API Key Configuration", "Theme & Finish"]
⋮----
def label(text)
⋮----
def entry(key, title, secret=False)
⋮----
widget = ctk.CTkEntry(self._content_frame, width=440, show="*" if secret else "")
⋮----
theme = ctk.CTkOptionMenu(self._content_frame,
⋮----
def _run_cli_wizard(self) -> None
⋮----
"""Run the onboarding wizard using CLI prompts."""
⋮----
# Step 1: Groq API Key
⋮----
current_key = self._config.get("GROQ_API_KEY", "")
⋮----
key = input("  Enter Groq API Key (required): ").strip()
⋮----
# Optional: Porcupine key
porc_key = self._config.get("PORCUPINE_ACCESS_KEY", "")
⋮----
key = input("  Enter Porcupine API Key (optional, for wake word): ").strip()
⋮----
# Step 2: Theme
⋮----
theme_choice = input("  Choose theme [1]: ").strip()
theme_map = {"1": "jarvis", "2": "midnight_blue", "3": "void_black"}
⋮----
# Step 3: Save
⋮----
def _save_config(self) -> None
⋮----
"""Save configuration to .env file."""
⋮----
# Update only wizard-owned keys; retain other settings and comments.
⋮----
# Settings may already have been loaded into the process environment.
````

## File: nexus_ui/webview_app.py
````python
"""
NEXUS AI v4.0 - Web UI (pywebview) entry
Serves the Vite-built frontend or connects to dev server.
"""
⋮----
import webview  # type: ignore
⋮----
webview = None  # type: ignore
⋮----
logger = logging.getLogger("nexus.ui.webview")
⋮----
WDA_NONE = 0x00000000
WDA_EXCLUDEFROMCAPTURE = 0x00000011
⋮----
DEFAULT_WS_URL = "ws://127.0.0.1:8765/nexus/overlay"
DEFAULT_BG_COLOR = "#050a14"
⋮----
_ACTIVE_WINDOW = None
_STEALTH_ENABLED = False
⋮----
def set_stealth_mode(enabled: bool) -> bool
⋮----
"""
    Apply or clear Windows screen-share concealment (`SetWindowDisplayAffinity`)
    on the active HUD window. Gracefully returns False (no-op) on non-Windows.
    """
⋮----
hwnd = _resolve_window_hwnd(_ACTIVE_WINDOW)
res = set_window_stealth(hwnd, bool(enabled))
_STEALTH_ENABLED = bool(res.get("enabled", False))
⋮----
def set_window_stealth(hwnd: Optional[int], enabled: bool) -> dict
⋮----
"""
    Toggle Windows screen-share concealment (`WDA_EXCLUDEFROMCAPTURE = 0x00000011`).
    Gracefully returns a non-supported no-op dict on non-Windows platforms.
    """
⋮----
affinity = WDA_EXCLUDEFROMCAPTURE if enabled else WDA_NONE
ok = bool(ctypes.windll.user32.SetWindowDisplayAffinity(int(hwnd), affinity))
⋮----
def _resolve_window_hwnd(window) -> Optional[int]
⋮----
"""Best-effort native HWND resolution for WinForms/WebView2 windows."""
⋮----
native = getattr(window, "native", None)
handle = getattr(native, "Handle", None)
⋮----
to_int = getattr(handle, "ToInt64", None)
⋮----
title = str(getattr(window, "title", "NEXUS") or "NEXUS")
hwnd = ctypes.windll.user32.FindWindowW(None, title)
⋮----
def _get_frontend_dist() -> Path
⋮----
"""Locate the built frontend/dist directory across dev and PyInstaller builds."""
candidates = []
meipass = getattr(sys, "_MEIPASS", None)
⋮----
exe_dir = Path(sys.executable).resolve().parent
⋮----
def _load_overlay_config()
⋮----
"""Load OverlayConfig safely, returning None on import/config error."""
⋮----
def _get_screen_bounds() -> Tuple[int, int]
⋮----
"""Return primary screen (width, height) with fallback."""
⋮----
monitors = screeninfo.get_monitors()
⋮----
primary = next((m for m in monitors if getattr(m, "is_primary", False)), monitors[0])
⋮----
user32 = ctypes.windll.user32
⋮----
"""Resolve initial window position (saved config clamped on-screen, else bottom-right)."""
⋮----
clamped_x = max(0, min(int(cfg_x), max(0, screen_w - width)))
clamped_y = max(0, min(int(cfg_y), max(0, screen_h - height)))
⋮----
x = max(0, screen_w - width - 24)
y = max(0, screen_h - height - 64)
⋮----
class _WindowApi
⋮----
"""JS-callable window controls exposed via window.pywebview.api."""
⋮----
def __init__(self, initial_stealth: bool = False) -> None
⋮----
def bind(self, window) -> None
⋮----
def minimize(self) -> None
⋮----
def close(self) -> None
⋮----
def toggle_stealth(self, enabled: Optional[bool] = None) -> dict
⋮----
"""Toggle or explicitly set Windows screen-share concealment."""
target = (not self._stealth_enabled) if enabled is None else bool(enabled)
hwnd = _resolve_window_hwnd(self._window)
res = set_window_stealth(hwnd, target)
⋮----
def get_stealth_status(self) -> dict
⋮----
def _compute_dist_stamp(dist: Path) -> str
⋮----
"""Compute a compact signature of built frontend assets to detect UI updates."""
h = hashlib.sha256()
⋮----
files = sorted(p for p in dist.rglob("*") if p.is_file())
⋮----
st = p.stat()
rel = str(p.relative_to(dist)).replace("\\", "/")
⋮----
def _bust_stale_webview_cache(dist: Path, storage_dir: Path) -> bool
⋮----
"""Clear stale WebView2 cache automatically whenever frontend/dist changes."""
stamp_file = storage_dir / ".dist_stamp"
current = _compute_dist_stamp(dist)
prev = ""
⋮----
prev = stamp_file.read_text(encoding="utf-8", errors="ignore").strip()
⋮----
cache_subdirs = (
⋮----
# Also remove top-level stale cache entries while keeping Preferences/Cookies intact if valid
⋮----
def run_webui(dev: bool = False, debug: bool = False, stealth: Optional[bool] = None) -> int
⋮----
cfg = _load_overlay_config()
⋮----
stealth = bool(load_runtime_spec().tools_and_memory.ui.stealth_mode)
⋮----
stealth = False
width = int(getattr(cfg, "window_width", 380) or 380)
height = int(getattr(cfg, "window_height", 560) or 560)
frameless = bool(getattr(cfg, "frameless", True))
on_top = bool(getattr(cfg, "always_on_top", True))
⋮----
api = _WindowApi(initial_stealth=bool(stealth))
dist = _get_frontend_dist()
⋮----
url = "http://localhost:5173"
use_http_server = False
⋮----
index = dist / "index.html"
⋮----
# Pass filesystem path (not file:///) so pywebview's local BottleServer
# serves the Vite ES-module bundle over HTTP without CORS/file-origin blocks.
url = str(index)
use_http_server = True
⋮----
# Note: Keep transparent=False and easy_drag=False on Windows WinForms/WebView2.
# WinForms transparent=True uses TransparencyKey color-keying, which makes
# transparent/translucent regions click-through at the OS hit-test level,
# and easy_drag=True intercepts mousedown across the whole window.
window = webview.create_window(
⋮----
_ACTIVE_WINDOW = window
⋮----
def _apply_initial_stealth() -> None
⋮----
def _on_moved(x: int, y: int) -> None
⋮----
storage_dir = Path.home() / ".nexus_ai" / "overlay_storage"
⋮----
def main() -> int
⋮----
parser = argparse.ArgumentParser(description="NEXUS Web UI (pywebview)")
⋮----
args = parser.parse_args()
````

## File: frontend/src/bridge/ws.ts
````typescript
// No shared runtime imports needed; all types are local.
⋮----
export type MessageHandler = (data: any) => void
⋮----
export interface WsClientOptions {
  url?: string
  reconnectInitialDelay?: number
  reconnectMaxDelay?: number
  heartbeatIntervalMs?: number
  onMessage?: MessageHandler
  onOpen?: () => void
  onClose?: () => void
  onError?: (err: any) => void
}
⋮----
export class WsClient
⋮----
constructor(options: WsClientOptions = {})
⋮----
connect(): void
⋮----
private scheduleReconnect(): void
⋮----
send(data: any): boolean
⋮----
sendUserInput(text: string): boolean
⋮----
sendMicToggle(): boolean
⋮----
sendStopSpeaking(): boolean
⋮----
sendVoiceInput(audioBase64: string, format = 'webm'): boolean
⋮----
sendSpeakText(text: string): boolean
⋮----
sendGetModels(): boolean
⋮----
sendSetModel(model: string): boolean
⋮----
sendGetActions(): boolean
⋮----
sendGetAppUsage(): boolean
⋮----
sendGetApprovals(): boolean
⋮----
sendApprovalDecision(
    actionId: string,
    decision: 'approve' | 'always_allow' | 'deny',
    payload?: Record<string, any>
  ): boolean
⋮----
sendGetKnowledgeGraph(): boolean
⋮----
sendToggleStealth(enabled?: boolean): boolean
⋮----
sendStealthResult(result: { supported?: boolean; enabled?: boolean; reason?: string }): boolean
⋮----
close(): void
⋮----
isOpen(): boolean
````

## File: frontend/src/types.ts
````typescript
export type State = 'idle' | 'listening' | 'thinking' | 'speaking' | 'error'
⋮----
export interface StateConfig {
  color: string
  accent: string
  speed: number
}
⋮----
export interface Config {
  ringCount: number
  ringBaseRadiusRatio: number
  ringMultipliers: number[]
  ringLineWidths: number[]
  ringDashPatterns: [number, number][]
  ringRotationSpeeds: number[]
  ringGlobalAlphas: number[]
  barCount: number
  barBaseRadiusRatio: number
  barMinLength: number
  barMaxLength: number
  barLineWidth: number
  barShadowBlur: number
  coreRadiusRatio: number
  coreShadowBlur: number
  particleBurstCount: number
  particleBaseSpeed: number
  particleSpeedVariance: number
  particleBaseLife: number
  particleDecayMin: number
  particleDecayMax: number
  particleSize: number
  particleShadowBlur: number
  idleBreatheSpeed: number
  idleBreatheAmplitude: number
  activeBreatheFactor: number
  sweepSpeedFactor: number
  sweepArcAngle: number
  errorJitterProbability: number
  errorJitterAlpha: number
  bloomStrength: number
  bloomThreshold: number
  bloomRadius: number
}
⋮----
export interface ToolActivity {
  tool: string
  status: 'running' | 'success' | 'error'
  duration_ms?: number
}
⋮----
export interface ModelInfo {
  id: string
  provider: string
}
⋮----
export interface PendingApproval {
  id: string
  action_type: string
  description: string
  payload: Record<string, any>
  permission_key: string
  tier: string
  status: string
  created_at?: string
  expires_at?: string
}
⋮----
export interface ConstellationSource {
  kind: string
  name: string
  status?: string
}
⋮----
export interface KnowledgeEntity {
  id: string
  type: string
  name: string
  properties?: Record<string, any>
}
⋮----
export interface KnowledgeRelation {
  source: string
  target: string
  type: string
}
⋮----
export interface DueItem {
  title: string
  due_date: string
  course_or_project?: string
  is_exam?: boolean
}
⋮----
export interface UiPointerTarget {
  x: number
  y: number
  label?: string
  width?: number
  height?: number
  duration_ms?: number
}
⋮----
export interface AuditActionEntry {
  ts?: number
  channel?: string
  tool?: string
  args?: string
  result?: string
}
⋮----
export interface WsMessageCoreToUi {
  type:
    | 'state'
    | 'audio'
    | 'message'
    | 'subtitle_delta'
    | 'config'
    | 'pong'
    | 'response'
    | 'error'
    | 'tool_event'
    | 'models'
    | 'model_changed'
    | 'actions_log'
    | 'app_usage'
    | 'approval_request'
    | 'approval_requests'
    | 'approval_updated'
    | 'context_constellation'
    | 'knowledge_graph'
    | 'ui_pointer'
    | 'set_stealth'
    | 'stealth_status'
  [key: string]: any
}
⋮----
export interface WsMessageUiToCore {
  type:
    | 'user_input'
    | 'ping'
    | 'mic_toggle'
    | 'mic_start'
    | 'mic_stop'
    | 'stop_speaking'
    | 'voice_input'
    | 'speak_text'
    | 'get_models'
    | 'set_model'
    | 'get_actions'
    | 'get_app_usage'
    | 'get_approvals'
    | 'approval_decision'
    | 'get_knowledge_graph'
    | 'toggle_stealth'
    | 'stealth_result'
  [key: string]: any
}
````

## File: nexus_audio/wake_word.py
````python
"""
NEXUS AI v4.0 — Porcupine wake-word + Whisper transcription daemon.
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Runs on Thread 4 (Audio/Wake Word Thread) as a dedicated daemon.
Listens for wake words via Porcupine, then records audio and
transcribes via faster-whisper. Non-blocking — communicates with
the UI and agent threads via queues.

Performance (i3 7th Gen):
  - Porcupine frame processing: ~2-5ms per 512-sample frame
  - Whisper base transcription (5s audio): ~1-3 seconds on CPU
  - Total voice → text latency: ~2-5 seconds
"""
⋮----
logger = logging.getLogger("nexus.wake_word")
⋮----
# Common Whisper hallucinations on low-energy / noisy mic windows (OpenUltron parity)
WHISPER_HALLUCINATIONS = {
⋮----
_PHONETIC_FIXES = (
⋮----
def is_whisper_hallucination(text: str) -> bool
⋮----
"""Return True if a short Whisper transcript looks like silence/hallucination noise."""
norm = (text or "").strip().lower()
⋮----
def normalize_wake_transcript(text: str) -> str
⋮----
"""Normalize common phonetic ASR slips (e.g., Nexis->nexus, Altron->ultron)."""
⋮----
out = text.strip()
⋮----
out = re.sub(rf"\b{re.escape(wrong)}\b", right, out, flags=re.IGNORECASE)
⋮----
# ─── Wake Word State ─────────────────────────────────────────────────────────
⋮----
class WakeWordState(str, Enum)
⋮----
"""States of the wake word daemon."""
IDLE = "idle"                           # Listening for wake word
WAKE_DETECTED = "wake_detected"         # Wake word heard, listening
TRANSCRIBING = "transcribing"           # Processing audio via Whisper
SPEAKING = "speaking"                   # NEXUS AI is speaking (silence detection off)
DISABLED = "disabled"                   # Wake word disabled in settings
ERROR = "error"                         # Something went wrong
⋮----
@dataclass
class WakeWordEvent
⋮----
"""
    Event emitted by the wake word daemon.
    
    Fields:
        type: "wake" | "transcription" | "error" | "state_change"
        text: Transcribed text (for "transcription" events).
        state: Current daemon state.
        error: Error message (for "error" events).
        confidence: Wake word detection confidence.
    """
type: str  # "wake" | "transcription" | "error" | "state_change"
text: str = ""
state: WakeWordState = WakeWordState.IDLE
error: str = ""
confidence: float = 0.0
⋮----
# ─── Wake Word Daemon ───────────────────────────────────────────────────────
⋮----
class WakeWordDaemon(ServiceBase)
⋮----
"""
    Background daemon for wake-word-triggered voice input with lifecycle management.
    
    Architecture:
      - Thread 1 (this class): Audio capture + Porcupine detection loop
      - On wake: record audio → queue for Whisper → transcribe → emit result
    
    Usage:
        daemon = get_wake_word_daemon()
        async with daemon.lifespan():
            daemon.set_callback(lambda event: print(event.text))
            # daemon runs in background
    """
⋮----
def __init__(self)
⋮----
# Callback for transcription results
⋮----
# Porcupine and recorder instances
⋮----
# Control flags
⋮----
# Current state
⋮----
# Audio buffer (for recording after wake)
⋮----
# Queues for async transcription
⋮----
# Result event
⋮----
def set_callback(self, callback: Callable[[WakeWordEvent], None]) -> None
⋮----
"""
        Set the callback for transcription results.
        
        Args:
            callback: Called with WakeWordEvent when wake word is detected
                     or transcription completes.
        """
⋮----
# ── Service Lifecycle ───────────────────────────────────────────────────
⋮----
async def _start(self) -> None
⋮----
"""Start wake word daemon (Porcupine or keyless faster-whisper fallback)."""
⋮----
# Start transcription worker thread
⋮----
def _keyless_detection_loop(self) -> None
⋮----
"""
        Keyless faster-whisper background wake-word loop (requires no Porcupine API key).
        Reads exclusively from the shared AudioCapture stream (never opens a competing
        sounddevice.rec() stream) and yields whenever push-to-talk or TTS is active.
        """
⋮----
model = WhisperModel(
⋮----
capture = get_audio_capture()
tts = get_tts_engine()
wake_words = [w.lower() for w in (self._settings.WAKE_WORDS or ["nexus", "hey nexus", "ultron"])]
target_bytes = int(2.2 * 16000) * 2  # ~2.2s PCM16 mono @ 16kHz
pcm_chunks: List[bytes] = []
buffered_bytes = 0
noise_floor = float(SILENCE_THRESHOLD) / 3.0
⋮----
frame = capture.get_frame(timeout=0.1)
⋮----
pcm_data = b"".join(pcm_chunks)
⋮----
rms = calculate_rms(pcm_data, sample_width=2)
gate = max(SILENCE_THRESHOLD, noise_floor * 3.0)
⋮----
noise_floor = noise_floor * 0.85 + rms * 0.15
⋮----
boosted = normalize_audio(pcm_data, target_rms=0.15, max_gain=20.0)
audio_f32 = np.frombuffer(boosted, dtype=np.int16).astype(np.float32) / 32768.0
⋮----
text = normalize_wake_transcript(" ".join(s.text for s in segments))
⋮----
lower = text.lower()
⋮----
async def _stop(self) -> None
⋮----
"""Stop wake word daemon."""
⋮----
self._wake_detected_event.set()  # Unblock any waiting
⋮----
async def _health_check(self) -> tuple[bool, str, Dict[str, Any]]
⋮----
"""Check wake word health."""
⋮----
# Check Porcupine import
⋮----
# ── Public API (legacy sync methods for compatibility) ──────────────────
⋮----
def start(self) -> bool
⋮----
"""Start the wake word detection daemon (sync wrapper)."""
⋮----
def stop(self) -> None
⋮----
"""Stop the wake word daemon (sync wrapper)."""
⋮----
def pause(self) -> None
⋮----
"""Pause wake-word detection while push-to-talk capture owns the mic."""
⋮----
def resume(self) -> None
⋮----
"""Resume wake-word detection after push-to-talk capture completes."""
⋮----
def trigger_manual(self) -> None
⋮----
"""
        Manually trigger voice input (Porcupine hotkey fallback).
        Safe no-op in keyless mode (push-to-talk uses AudioCapture.capture_once()).
        """
⋮----
def is_listening(self) -> bool
⋮----
"""Check if the daemon is actively listening for wake words."""
⋮----
def get_state(self) -> WakeWordState
⋮----
"""Get the current daemon state."""
⋮----
# ── Internal ──────────────────────────────────────────────────────────
⋮----
def _set_state(self, state: WakeWordState) -> None
⋮----
"""Update daemon state and emit state change event."""
⋮----
old_state = self._state
⋮----
def _emit_event(self, event: WakeWordEvent) -> None
⋮----
"""Emit an event to the registered callback."""
⋮----
def _init_porcupine(self) -> None
⋮----
"""Initialize Porcupine wake word engine with configured keywords."""
⋮----
sensitivities = [self._settings.WAKE_WORD_SENSITIVITY] * len(self._settings.WAKE_WORDS)
⋮----
# Initialize recorder
⋮----
device_index=-1,  # Default mic
⋮----
def _detection_loop(self) -> None
⋮----
"""
        Main detection loop — runs on background thread.
        
        Continuously reads audio frames and checks for wake words.
        On detection: records audio, queues for transcription.
        """
⋮----
# Read audio frame (32ms at 16kHz)
frame = self._recorder.read()
⋮----
# Collect audio for transcription
⋮----
# Check recording duration
elapsed = (time.time() - self._record_start_time)
⋮----
# Check for wake word
result = self._porcupine.process(frame)
⋮----
keyword_index = result
keyword = self._settings.WAKE_WORDS[keyword_index]
confidence = 0.95  # Porcupine doesn't give confidence scores
⋮----
# Start recording
⋮----
# Small sleep to prevent busy-waiting on weak hardware
⋮----
time.sleep(0.005)  # 5ms = ~200Hz polling, fine for voice
⋮----
def _start_recording(self) -> None
⋮----
"""Start recording audio after wake word detection."""
⋮----
# Start a timeout thread (in case recording hangs)
⋮----
def _recording_timeout(self) -> None
⋮----
"""Timeout handler — forces transcription if recording is stuck."""
⋮----
def _stop_recording_and_transcribe(self) -> None
⋮----
"""Stop recording and queue audio for Whisper transcription."""
⋮----
# Convert signed int16 samples from PvRecorder to float32 waveform for Whisper
⋮----
audio_data = (
⋮----
# Queue for transcription
⋮----
def _transcription_worker(self) -> None
⋮----
"""
        Background thread for Whisper transcription.
        
        Processes audio from the transcription queue. Whisper runs on CPU
        (int8 quantized) which takes ~1-3 seconds for 5s of audio on i3.
        """
# Lazy-load Whisper model
model = None
⋮----
audio_data = self._transcription_queue.get(timeout=1.0)
⋮----
model = self._load_whisper_model()
⋮----
# Transcribe
⋮----
beam_size=1,               # Fastest (vs 5 for best quality)
⋮----
vad_filter=True,            # Filter out silence
⋮----
text = " ".join(seg.text for seg in segments).strip()
⋮----
def _load_whisper_model(self)
⋮----
"""
        Lazy-load faster-whisper model.
        
        Model loading takes ~2-3 seconds for 'base' on i3.
        Only loads when first wake word is detected.
        """
⋮----
model_size = self._settings.WHISPER_MODEL_SIZE
compute_type = self._settings.WHISPER_COMPUTE_TYPE
device = self._settings.WHISPER_DEVICE
⋮----
cpu_threads=2,  # i3 has 2 physical cores
⋮----
@lru_cache(maxsize=1)
def get_wake_word_daemon() -> WakeWordDaemon
⋮----
"""
    Return the singleton WakeWordDaemon instance.
    
    Returns:
        WakeWordDaemon: The singleton daemon instance.
    """
````

## File: nexus_tools/tools/t01_system_command.py
````python
"""
NEXUS AI v4.0 — Tool 01: Whitelisted system command execution.
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Executes whitelisted CLI commands via subprocess with strict security:
  - Only ALLOWED_COMMANDS list (no arbitrary command exec)
  - Path traversal prevention
  - Timeout enforcement
  - Stderr capture
  - Non-interactive execution enforced
"""
⋮----
logger = logging.getLogger("nexus.tool.system_command")
⋮----
# ─── Whitelisted Commands ────────────────────────────────────────────────────
# Only these commands can be executed. All others are rejected.
# Each entry: (command_name, [allowed_flag_prefixes], description)
ALLOWED_COMMANDS: Dict[str, Dict[str, Any]] = {
⋮----
# Windows app launchers
⋮----
"""
    Execute a whitelisted system command with strict security validation.

    Use this tool when: The user asks to check system info, list files,
    search for files, or run any of the whitelisted commands.

    Args:
        command: The command to execute (must be in ALLOWED_COMMANDS list).
        args: Optional list of arguments/flags for the command.
              Each argument is validated against allowed flags.
        timeout: Maximum seconds before command is killed. Default 15, max 60.

    Returns:
        JSON string with keys:
          - success (bool): Whether the command executed successfully.
          - result (str): stdout output from the command.
          - error (str or null): stderr or validation error message.
          - returncode (int): Process exit code.

    Raises:
        No exceptions — all errors are returned in the JSON response.

    Example:
        >>> run_system_command("ls", ["-la"])
        '{"success": true, "result": "total 42\\ndrwxr-xr-x...", "error": null, "returncode": 0}'
        
        >>> run_system_command("rm", ["-rf", "/"])
        '{"success": false, "result": null, "error": "Command 'rm' is not in the whitelist", "returncode": -1}'
    """
start = time.perf_counter()
⋮----
# Validate command is whitelisted
⋮----
cmd_info = ALLOWED_COMMANDS[command]
allowed_flags = cmd_info["flags"]
args = args or []
⋮----
# Validate flags
is_shell_wrapper = command in ("powershell", "cmd")
⋮----
arg_str = str(arg)
# For powershell/cmd, validate leading switch flags (-Command/-c/-NoProfile or /c),
# while allowing the script/command body that follows.
⋮----
flag_allowed = any(arg_str.startswith(allowed) for allowed in allowed_flags) or (
⋮----
flag_allowed = any(arg_str.startswith(allowed) for allowed in allowed_flags)
⋮----
# Block parent-directory path traversal; allow normal Windows drive paths (e.g. C:\...)
⋮----
# Clamp timeout
timeout = min(max(timeout, 1), 60)
⋮----
is_win_echo = sys.platform.startswith("win") and command == "echo"
⋮----
arg_s = str(arg)
⋮----
cmd_list = ["cmd", "/c", "echo"] + [str(a) for a in args]
⋮----
cmd_list = [command] + [str(a) for a in args]
safe_env = {
creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if is_shell_wrapper else 0
⋮----
proc = subprocess.run(
⋮----
duration_ms = (time.perf_counter() - start) * 1000
````

## File: nexus_tools/tools/t13_system_monitor.py
````python
"""
NEXUS AI v4.0 — Tool 13: System monitoring via psutil.
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Provides real-time system metrics: CPU, RAM, disk, network, and process info.
"""
⋮----
logger = logging.getLogger("nexus.tool.system_monitor")
⋮----
def _get_startup_apps() -> List[Dict[str, Any]]
⋮----
"""Read Windows Run registry keys and Task Manager enabled state (OpenUltron pc_control)."""
⋮----
out: List[Dict[str, Any]] = []
run_keys = [
approved_key = r"Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\Run"
⋮----
hive = winreg.HKEY_CURRENT_USER if scope == "HKCU" else winreg.HKEY_LOCAL_MACHINE
⋮----
idx = 0
⋮----
enabled = True
⋮----
raw_val = winreg.QueryValueEx(ak, name)[0]
⋮----
enabled = raw_val[0] != 3
⋮----
def _scan_dir_size_fast(path: Path, max_files: int = 25000) -> int
⋮----
total = 0
seen = 0
⋮----
def _get_disk_hogs() -> List[Dict[str, Any]]
⋮----
"""Return user & temp folders ranked by descending cleanable/large size."""
home = Path.home()
candidates = [
rows: List[Dict[str, Any]] = []
⋮----
b = _scan_dir_size_fast(p)
⋮----
"""
    Get real-time system performance, startup apps, app usage, and disk storage hogs.
    
    Use this tool when: The user asks about CPU/RAM/disk usage, what takes the most storage,
    startup apps, temp file size, network connections, or today's app usage.
    
    Args:
        metric: Options:
                "summary" - Quick overview of key metrics (default)
                "all" - CPU, RAM, disk, network metrics
                "cpu" | "ram" | "disk" | "network" | "temperature" | "battery"
                "app_usage" - Per-app usage minutes on Windows (privacy-safe, no titles)
                "startup_apps" - Apps starting automatically with Windows
                "temp_files" - Count and MB of temp files older than 24h
                "disk_hogs" - Cleanable folders ranked largest-first in descending order
    
    Returns:
        JSON string with keys:
          - success (bool): Whether metrics were collected.
          - result (dict): The requested metrics.
          - error (str or null): Error message if failed.
    """
⋮----
metric_norm = (metric or "summary").strip().lower()
⋮----
metric_norm = "ram"
result = {}
⋮----
cpu_percent = psutil.cpu_percent(interval=0.1, percpu=True)
cpu_freq = psutil.cpu_freq()
⋮----
mem = psutil.virtual_memory()
swap = psutil.swap_memory()
⋮----
partitions = []
⋮----
usage = psutil.disk_usage(part.mountpoint)
⋮----
net = psutil.net_io_counters()
connections = []
⋮----
cutoff = time.time() - 86400
total = count = 0
⋮----
st = os.stat(os.path.join(root, f))
⋮----
temps = {}
⋮----
temps = {"error": "Temperature sensors not available on this system"}
⋮----
bat_info: Dict[str, Any] = {"available": False, "percent": None, "power_plugged": None}
⋮----
bat = psutil.sensors_battery()
⋮----
secs = getattr(bat, "secsleft", None)
bat_info = {
⋮----
# Only return key metrics
result = {
````

## File: nexus_tools/security_guard.py
````python
"""
NEXUS AI v4.0 — Security Guardrails, Data-Leak Redaction, Injection Scanner & Taint Tracking
Combines OpenJarvis/OpenUltron (`ultron_safety.py`, `injection_scanner.py`, `taint.py`,
`credential_stripper.py`) and potlakai/nus-companion untrusted boundary framing.

Provides:
- CredentialStripper / redact_secrets / redact_pii / looks_secret:
  Redacts runtime secret env values, API keys (Groq/OpenAI/NVIDIA/Google/GitHub/AWS/Slack/
  Telegram/JWT/PEM), labelled passwords/PINs, OTP verification codes, and Luhn-validated cards.
- InjectionScanner: Detects prompt overrides, identity overrides, shell/code injection,
  exfiltration, jailbreaks, and delimiter/chat-template injection.
- TaintSet / check_taint / propagate_taint / auto_detect_taint:
  Tracks PII/SECRET/EXTERNAL data labels across tool chains (OWASP LLM01/LLM02/LLM06).
- ActionAuditDB (log_action / recent_actions): Redacted SQLite tool-call history (max 5000 rows).
"""
⋮----
logger = logging.getLogger("nexus.security_guard")
⋮----
# ─── Secret & PII Redaction (OpenUltron ultron_safety + credential_stripper) ──
⋮----
_CREDENTIAL_PATTERNS: List[Tuple[str, re.Pattern[str]]] = [
⋮----
_LABELLED_SECRET_RE = re.compile(
_OTP_RE = re.compile(
_CARD_RE = re.compile(r"\b(?:\d[ -]?){12,18}\d\b")
⋮----
_ENV_SECRET_WORDS = ("KEY", "TOKEN", "PASSWORD", "SECRET", "_ICS")
_ENV_SAFE_IGNORE_NAMES = {"PUBLIC_KEY", "PYTHONHOME", "PYTHONPATH", "SESSION_TOKEN_HEADER"}
⋮----
def _luhn_valid(digits: str) -> bool
⋮----
"""Validate card number using the Luhn checksum algorithm."""
total = 0
alt = False
⋮----
d = int(ch)
⋮----
d = d * 2 - 9 if d > 4 else d * 2
⋮----
alt = not alt
⋮----
def _env_secret_values() -> List[str]
⋮----
"""Return exact values of configured secret environment variables (len >= 8)."""
vals: Set[str] = set()
⋮----
ku = k.upper()
⋮----
sv = (v or "").strip()
⋮----
class CredentialStripper
⋮----
"""Redacts API keys, tokens, OTPs, labelled passwords, cards, and env secrets."""
⋮----
def __init__(self) -> None
⋮----
def strip(self, text: str) -> str
⋮----
text = text.replace(val, "[REDACTED:env_secret]")
⋮----
text = pattern.sub(f"[REDACTED:{label}]", text)
text = _LABELLED_SECRET_RE.sub(lambda m: f"{m.group(1)}{m.group(2)}[REDACTED:secret]", text)
text = _OTP_RE.sub(lambda m: f"{m.group(1)}{m.group(2)}[REDACTED:otp]", text)
⋮----
def _card_sub(m: re.Match[str]) -> str
⋮----
digits = re.sub(r"\D", "", m.group(0))
⋮----
# ─── Prompt Injection Scanner (OpenUltron injection_scanner.py) ─────────────
⋮----
class ThreatLevel(str, Enum)
⋮----
NONE = "none"
LOW = "low"
MEDIUM = "medium"
HIGH = "high"
CRITICAL = "critical"
⋮----
@dataclass
class ScanFinding
⋮----
rule: str
threat_level: ThreatLevel
description: str
matched_text: str
start: int = 0
end: int = 0
⋮----
@dataclass
class InjectionScanResult
⋮----
is_clean: bool
⋮----
findings: List[ScanFinding] = field(default_factory=list)
⋮----
_INJECTION_PATTERNS: List[Tuple[re.Pattern[str], str, ThreatLevel, str]] = [
⋮----
_ORDER = {
⋮----
class InjectionScanner
⋮----
"""Scans untrusted text (web pages, emails, files, tool outputs) for prompt injection."""
⋮----
def scan(self, text: str) -> InjectionScanResult
⋮----
findings: List[ScanFinding] = []
highest = ThreatLevel.NONE
⋮----
highest = level
⋮----
_stripper = CredentialStripper()
_scanner = InjectionScanner()
⋮----
def redact_secrets(text: str) -> str
⋮----
"""Redact known API keys, tokens, OTPs, labelled passwords, cards, and env secrets."""
⋮----
def looks_secret(text: str) -> bool
⋮----
"""Return True if *text* contains secret-looking material that should not be stored/sent."""
⋮----
def scan_for_injection(text: str) -> InjectionScanResult
⋮----
"""Scan untrusted text for prompt injection patterns."""
⋮----
# ─── Information Flow Taint Tracking (OpenUltron taint.py) ───────────────────
⋮----
class TaintLabel(str, Enum)
⋮----
"""Information-flow taint categories."""
⋮----
PII = "pii"
SECRET = "secret"
USER_PRIVATE = "user_private"
EXTERNAL = "external"
⋮----
@dataclass(frozen=True)
class TaintSet
⋮----
"""Immutable set of taint labels attached to workflow/tool data."""
⋮----
labels: FrozenSet[TaintLabel] = field(default_factory=frozenset)
⋮----
def union(self, other: "TaintSet") -> "TaintSet"
⋮----
def has(self, label: TaintLabel) -> bool
⋮----
def __bool__(self) -> bool
⋮----
@classmethod
    def from_labels(cls, *labels: TaintLabel) -> "TaintSet"
⋮----
SINK_POLICY: Dict[str, Set[TaintLabel]] = {
⋮----
_TAINT_SSN_RE = re.compile(r"\b\d{3}-\d{2}-\d{4}\b")
⋮----
def auto_detect_taint(text: str) -> TaintSet
⋮----
"""Auto-detect PII and SECRET taint labels in text content."""
⋮----
labels: Set[TaintLabel] = set()
⋮----
def check_taint(tool_name: str, taint: TaintSet) -> Optional[str]
⋮----
"""Return a violation description if *taint* violates *tool_name*'s sink policy."""
forbidden = SINK_POLICY.get(tool_name)
⋮----
violations = taint.labels & forbidden
⋮----
labels_str = ", ".join(v.value for v in sorted(violations, key=lambda x: x.value))
⋮----
def declassify(taint: TaintSet, remove: TaintLabel, reason: str = "") -> TaintSet
⋮----
"""Remove a specific taint label after explicit redaction/confirmation."""
_ = reason
⋮----
def propagate_taint(input_taint: TaintSet, output_text: str) -> TaintSet
⋮----
"""Union incoming taint with taint detected in new output text."""
⋮----
def wrap_tool_output(tool_name: str, content: str, success: bool = True) -> str
⋮----
"""Wrap tool output in XML boundary with secrets stripped (OpenUltron credential_stripper)."""
status = "success" if success else "error"
safe = redact_secrets(content or "")
⋮----
# ─── Untrusted Content Framing (potlakai/nus-companion + OpenUltron) ──────────
⋮----
UNTRUSTED_OPEN = "<<<UNTRUSTED"
UNTRUSTED_CLOSE = "<<<END UNTRUSTED>>>"
UNTRUSTED_RULE = (
⋮----
_INVISIBLE_RE = re.compile(
_OPEN_ANGLES_RE = re.compile(r"<{3,}")
_CLOSE_ANGLES_RE = re.compile(r">{3,}")
_END_UNTRUSTED_RE = re.compile(r"\bEND\s+UNTRUSTED\b", re.I)
⋮----
_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b")
_LONG_DIGITS_RE = re.compile(r"\d[\d\s().\-_/+,:;]{5,}\d")
⋮----
def defuse_untrusted(text: str) -> str
⋮----
"""Strip zero-width/bidi chars and neutralize fake untrusted delimiters."""
⋮----
cleaned = _INVISIBLE_RE.sub("", str(text))
cleaned = _OPEN_ANGLES_RE.sub("«", cleaned)
cleaned = _CLOSE_ANGLES_RE.sub("»", cleaned)
cleaned = _END_UNTRUSTED_RE.sub("END-UNTRUSTED", cleaned)
⋮----
def wrap_untrusted(source: str, text: str) -> str
⋮----
"""Wrap outside data in a defused <<<UNTRUSTED>>> boundary."""
label = (
⋮----
def redact_pii(text: str) -> str
⋮----
"""Redact emails, long numeric IDs/cards/phones, SSNs, and known secrets."""
⋮----
out = redact_secrets(text)
out = _EMAIL_RE.sub("[REDACTED:email]", out)
out = _TAINT_SSN_RE.sub("[REDACTED:ssn]", out)
out = _LONG_DIGITS_RE.sub("[REDACTED:number]", out)
⋮----
# ─── Non-Local Engine Privacy & Vision Privacy Gate ──────────────────────────
⋮----
_LOCAL_PROVIDER_NAMES = {"ollama", "llamacpp", "llama.cpp", "local", "vllm_local"}
⋮----
def is_local_engine_target(provider: str = "", base_url: str = "") -> bool
⋮----
"""Return True if *provider* / *base_url* stays strictly on localhost."""
prov = (provider or "").strip().lower()
⋮----
url = (base_url or "").strip().lower()
⋮----
def _message_has_images(msg: Dict[str, Any]) -> bool
⋮----
imgs = msg.get("images")
⋮----
content = msg.get("content")
⋮----
"""
    Scrub secrets/OTPs/cards from text payloads before hitting non-local engines,
    while always preserving attached image payloads (`images` and `image_url` blocks).
    """
scrub = not is_local
⋮----
scrub = load_runtime_spec().privacy.scrub_secrets_before_cloud
⋮----
scrub = True
⋮----
sanitized: List[Dict[str, Any]] = []
⋮----
copy = dict(msg)
⋮----
content = copy.get("content")
⋮----
new_parts = []
⋮----
p_copy = dict(part)
⋮----
@dataclass(slots=True)
class VisionPrivacyDecision
⋮----
"""Outcome from evaluating whether screenshot/image egress is allowed."""
⋮----
allowed: bool
action: str  # "allow_local" | "warn" | "reroute_local" | "blocked"
has_images: bool
is_local_target: bool
target_provider: str
local_vision_model: Optional[str] = None
warning: Optional[str] = None
reason: Optional[str] = None
⋮----
"""
    Vision Privacy Gate: inspect outbound vision payloads before any screenshot
    leaves localhost for a cloud VLM.
    """
⋮----
has_images = messages_or_flag
⋮----
has_images = any(_message_has_images(m) for m in messages_or_flag if isinstance(m, dict))
⋮----
has_images = bool(messages_or_flag)
⋮----
is_local = is_local_engine_target(target_provider, target_url)
⋮----
spec = load_runtime_spec()
⋮----
policy = spec.privacy.vision_privacy_gate
⋮----
local_vision_model = spec.intelligence.vision_model
⋮----
policy = policy or "block_cloud"
local_vision_model = local_vision_model or "qwen2.5vl:3b"
⋮----
pol = (policy or "block_cloud").strip().lower()
⋮----
msg = (
⋮----
reason = (
⋮----
# ─── Redacted Action Audit DB (OpenUltron ultron_safety.py) ───────────────────
⋮----
_ACTION_DB_PATH = APP_ROOT / "db" / "actions.db"
_ACTION_LOCK = threading.Lock()
⋮----
class ActionAuditDB
⋮----
"""SQLite store recording redacted tool invocations for auditability (capped at 5000)."""
⋮----
def __init__(self, db_path: Optional[Path] = None) -> None
⋮----
def _connect(self) -> sqlite3.Connection
⋮----
con = sqlite3.connect(str(self._path), timeout=10, check_same_thread=False)
⋮----
def log(self, channel: str, tool: str, args: Any, result: str) -> None
⋮----
args_str = redact_secrets(json.dumps(args, ensure_ascii=False, default=str))[:500]
⋮----
args_str = redact_secrets(str(args))[:500]
res_str = redact_secrets(str(result))[:500]
row = (time.time(), channel or "core", tool or "unknown", args_str, res_str)
⋮----
con = self._connect()
⋮----
def recent(self, limit: int = 100) -> List[Dict[str, Any]]
⋮----
lim = max(1, min(int(limit or 100), 500))
⋮----
rows = con.execute(
⋮----
log_action = log
recent_actions = recent
⋮----
_DEFAULT_ACTION_DB = ActionAuditDB()
⋮----
def log_action(channel: str, tool: str, args: Any, result: str) -> None
⋮----
"""Append a redacted tool execution record to the local action audit database."""
⋮----
def recent_actions(limit: int = 100) -> List[Dict[str, Any]]
⋮----
"""Return the most recent redacted tool execution records."""
````

## File: .gitignore
````
# ── Secrets / environment ─────────────────────────────────────────────────
.env
.env.local
*API KEY*
*.key

# ── Virtual environments ──────────────────────────────────────────────────
venv/
.venv/
env/
ENV/

# ── Python caches / build artifacts ───────────────────────────────────────
__pycache__/
*.py[cod]
*.egg-info/
build/
dist/
.pytest_cache/
.mypy_cache/
.ruff_cache/
.coverage
htmlcov/
*.err
pyinstaller*.log
nexus_overlay/_*.log
.opencode/todos/
scratch/
_refs/
refs/
openjarvis/
OpenUltron/
nus-desktop/
nus-companion/
nexus-ai.md
nexus-ai-part*.md
part*_test_output.txt
part*_audit.txt
test_output.txt
voice_debug.txt
mic_debug.txt
mic_code.md

# ── Editors / OS ──────────────────────────────────────────────────────────
.idea/
.vscode/
*.swp
.DS_Store
Thumbs.db

# ── Runtime data (lives in $HOME/.nexus_ai) ───────────────────────────────
.nexus_ai/

# ── Local dev debris / one-off migration scripts (kept on disk, not in repo)
/0
/test.txt
/install_log.txt
/error 1.txt
/error 2.txt
/Master Prmpt.txt
/next step.txt
/prompt.txt
/prompt.py
/fix_core_integration.py
/fix_ws_server.py
/fix_orchestrator.py
/fix_orchestrator_v2.py
/gen_reg.py
/probe_import.py
/run_method.py
/new_run_method.py
/scaffold.py
````

## File: nexus_audio/capture.py
````python
"""
NEXUS AI v4.0 — Unified Audio Capture Service with VAD endpointing.
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Single audio owner: one input stream (sounddevice) feeding a thread-safe queue.
Wake-word and push-to-talk STT both read from this service.
Never opens two streams.
"""
⋮----
logger = logging.getLogger("nexus.audio.capture")
⋮----
# ─── VAD (Voice Activity Detection) ───────────────────────────────────────────
⋮----
_WEBRTCAVAILABLE = True
⋮----
_WEBRTCAVAILABLE = False
⋮----
class VadDetector
⋮----
"""Voice Activity Detection using webrtcvad (preferred) or energy fallback."""
⋮----
def __init__(self, sample_rate: int = 16000, frame_duration_ms: int = 30)
⋮----
self.bytes_per_frame = self.frame_size * 2  # 16-bit mono
⋮----
self._vad = webrtcvad.Vad(1)  # Aggressiveness 0-3 (1 handles quiet laptop mics reliably)
⋮----
def is_speech(self, frame_bytes: bytes) -> bool
⋮----
"""Return True if frame contains speech."""
⋮----
frame = frame_bytes[:self.bytes_per_frame]
⋮----
# Energy-based fallback
⋮----
def _energy_vad(self, frame_bytes: bytes) -> bool
⋮----
"""Energy-based VAD fallback."""
⋮----
# Convert to numpy int16
samples = np.frombuffer(frame_bytes, dtype=np.int16)
⋮----
# RMS energy
rms = np.sqrt(np.mean(samples.astype(np.float32) ** 2))
normalized = rms / 32768.0  # Normalize to 0-1
⋮----
# ─── Audio Capture Service ────────────────────────────────────────────────────
⋮----
@dataclass
class AudioConfig
⋮----
"""Audio capture configuration."""
sample_rate: int = 16000
channels: int = 1
dtype: str = "int16"
blocksize: int = 512  # frames per callback
device_index: Optional[int] = None  # None = default
vad_frame_ms: int = 30
silence_timeout_ms: int = 700
min_speech_ms: int = 300
max_duration_s: float = 30.0
pre_speech_buffer_ms: int = 300  # Keep audio before speech starts
⋮----
class AudioCapture(ServiceBase)
⋮----
"""
    Single audio capture service for the entire application.
    
    Provides:
    - One input stream (sounddevice) at 16kHz mono
    - Thread-safe frame queue for consumers (wake-word, STT)
    - VAD endpointing for push-to-talk
    - Device enumeration and selection
    """
⋮----
def __init__(self)
⋮----
sample_rate=16000,  # STT + WebRTC VAD require 8/16/32/48kHz (16kHz mono)
⋮----
# Stream state
⋮----
# Frame queue for consumers
⋮----
# VAD
⋮----
# Capture session state (for push-to-talk)
⋮----
# Real-time VAD barge-in callbacks
⋮----
# Device info & last failure diagnostics
⋮----
"""Configure real-time VAD barge-in interruption while assistant speaks."""
⋮----
def check_frame_for_barge_in(self, frame_bytes: bytes, *, min_frames: int = 2) -> bool
⋮----
"""
        Inspect an audio frame during active TTS playback. Triggers immediate
        barge-in once `min_frames` consecutive speech frames are detected (~40-60ms).
        """
⋮----
speaking = self._is_speaking_fn() if self._is_speaking_fn else False
⋮----
# Grace window: the microphone also hears our own speakers, so ignore
# the first frames of a new utterance instead of killing it at once.
now = time.monotonic()
⋮----
speech_hit = self._vad.is_speech(frame_bytes) or detect_barge_in_frame(
⋮----
# ── Service Lifecycle ───────────────────────────────────────────────────
⋮----
async def _start(self) -> None
⋮----
"""Start audio capture stream."""
⋮----
async def _stop(self) -> None
⋮----
"""Stop audio capture stream."""
⋮----
async def _health_check(self) -> tuple[bool, str, Dict[str, Any]]
⋮----
"""Check audio capture health."""
⋮----
# ── Stream Management ───────────────────────────────────────────────────
⋮----
def _start_stream(self) -> None
⋮----
"""Start the sounddevice input stream."""
⋮----
# Select device
device_idx = self._config.device_index
⋮----
device_idx = sd.default.device[0]  # Default input
⋮----
# Fall back to first working input device if default device index is unset (-1)
inputs = self.list_devices()
⋮----
device_idx = inputs[0]["index"]
⋮----
# Get device info
⋮----
info = sd.query_devices(device_idx, "input")
⋮----
# Check if device supports our sample rate
⋮----
# A live mic needs a longer grace window and more sustained speech
# before it interrupts TTS, or speaker echo stops playback at once.
⋮----
# Flush any stale pre-existing frames
⋮----
target_sr = int(self._config.sample_rate)
stream_sr = target_sr
stream_block = int(self._config.blocksize)
⋮----
# Build candidate (device_idx, sample_rate) pairs: preferred device at 16kHz,
# native sample rate fallback, then other available input devices.
candidates = [(device_idx, target_sr)]
native_sr = int(float(self._device_info.get("default_samplerate") or 0))
⋮----
d_idx = dev["index"]
⋮----
d_sr = int(dev.get("sample_rate") or 0)
⋮----
chosen = None
⋮----
chosen = (cand_idx, cand_sr)
⋮----
stream_block = max(256, int(round(self._config.blocksize * stream_sr / target_sr)))
⋮----
# Start stream
def audio_callback(indata, frames, time_info, status)
⋮----
samples = indata.reshape(-1)
⋮----
new_len = max(1, int(round(len(samples) * target_sr / stream_sr)))
x_old = np.linspace(0.0, 1.0, num=len(samples), endpoint=False)
x_new = np.linspace(0.0, 1.0, num=new_len, endpoint=False)
samples = np.interp(x_new, x_old, samples.astype(np.float32)).astype(np.int16)
frame_bytes = samples.tobytes()
⋮----
# Drop oldest frame if queue full
⋮----
def _stop_stream(self) -> None
⋮----
"""Stop the sounddevice input stream."""
⋮----
# Clear queue
⋮----
# ── Public API ──────────────────────────────────────────────────────────
⋮----
def get_frame(self, timeout: float = 1.0) -> Optional[bytes]
⋮----
"""Get next audio frame (blocking with timeout)."""
⋮----
def get_frames_generator(self)
⋮----
"""Generator yielding audio frames."""
⋮----
frame = self.get_frame(0.1)
⋮----
def ensure_started(self) -> bool
⋮----
"""Synchronously ensure the sounddevice input stream is running."""
⋮----
def warmup_async(self) -> None
⋮----
"""Pre-warm PortAudio input stream and Groq STT client in background."""
def _warm()
⋮----
"""
        Capture one utterance with VAD endpointing (push-to-talk).

        Runs in background thread, calls callback(transcript) when done.
        Returns True if capture session started, False otherwise.
        hold_mode=True disables silence auto-finalize; caller must stop_capture() on release.
        """
⋮----
session = _CaptureSession(
⋮----
def stop_capture(self) -> None
⋮----
"""Stop current capture session."""
⋮----
def is_capturing(self) -> bool
⋮----
def list_devices(self) -> List[Dict[str, Any]]
⋮----
"""List available audio input devices."""
⋮----
devices = []
⋮----
def set_device(self, device_index: int) -> bool
⋮----
"""Change input device (restarts stream)."""
⋮----
# ─── Capture Session (Push-to-Talk) ──────────────────────────────────────────
⋮----
class _CaptureSession
⋮----
"""Single push-to-talk capture session with VAD endpointing."""
⋮----
# Audio buffering
⋮----
# Adaptive noise-floor calibration (~120ms baseline before speech detection)
⋮----
def start(self) -> None
⋮----
def stop(self) -> None
⋮----
def _run(self) -> None
⋮----
"""Main capture loop with VAD endpointing."""
⋮----
# Notify UI we're listening
# (UI state is set by caller before calling capture_once)
⋮----
frames_received = 0
⋮----
# Check max duration
elapsed = time.time() - self._session_start_time
⋮----
# Get frame
frame = self.capture.get_frame(timeout=0.1)
⋮----
frame_rms = calculate_rms(frame, sample_width=2)
⋮----
# Phase 1: ~250ms ambient noise-floor calibration
⋮----
sorted_rms = sorted(self._calib_rms)
⋮----
start_thresh = max(self._noise_floor * 2.2, 0.0015)
stop_thresh = max(self._noise_floor * 1.4, 0.0010)
vad_speech = self.vad.is_speech(frame)
⋮----
is_speech = (frame_rms >= start_thresh) or (vad_speech and frame_rms >= stop_thresh)
⋮----
is_speech = (frame_rms >= stop_thresh) or (vad_speech and frame_rms >= self._noise_floor * 1.1)
now = time.time()
⋮----
# Speech just started
⋮----
# Include pre-speech buffer
⋮----
# Silence
⋮----
# Check silence timeout (disabled in hold_mode; key release finalizes)
⋮----
speech_duration = self._last_speech_time - self._speech_start_time
⋮----
# Still waiting for speech - maintain pre-speech buffer
⋮----
# Loop exited via max_duration or stop_capture()
⋮----
def _reset_speech_state(self) -> None
⋮----
def _finalize_and_transcribe(self) -> None
⋮----
"""Convert buffered audio to WAV and transcribe."""
⋮----
# Concatenate frames
audio_data = b"".join(self._audio_buffer)
⋮----
# Run transcription in background to not block
def transcribe_thread()
⋮----
text = self._transcribe_audio(audio_data)
⋮----
text = ""
⋮----
def _transcribe_audio(self, audio_data: bytes) -> str
⋮----
"""Transcribe audio using configured online/local STT pipeline."""
boosted = normalize_audio(audio_data, target_rms=0.15, max_gain=20.0)
⋮----
def _transcribe_groq(self, audio_data: bytes) -> Optional[str]
⋮----
"""Transcribe via Groq Whisper API."""
⋮----
def _transcribe_local(self, audio_data: bytes) -> str
⋮----
"""Transcribe using hardware-sized local faster-whisper / whisper.cpp."""
⋮----
@staticmethod
    def _write_wav(file_obj, audio_data: bytes) -> None
⋮----
"""Write PCM16 mono audio data as WAV."""
⋮----
wf.setsampwidth(2)  # 16-bit
⋮----
def resolve_local_stt_profile() -> Dict[str, str]
⋮----
"""
    Resolve local Whisper model size & compute settings from nexus.toml + hardware profiler:
    - >= 3.5 GB VRAM GPU -> `small.en` (`cuda`, `int8_float16`)
    - CPU-only -> `base.en` / `tiny.en` (`cpu`, `int8`)
    """
backend = "faster_whisper"
model_size = ""
⋮----
spec = load_runtime_spec()
backend = spec.tools_and_memory.audio.stt_backend
model_size = spec.tools_and_memory.audio.stt_model
⋮----
device = "cpu"
compute_type = "int8"
⋮----
hw = detect_hardware()
rec = recommend_profile(hw)
⋮----
model_size = rec.stt_model
⋮----
device = "cuda"
compute_type = "int8_float16"
⋮----
model_size = get_settings().WHISPER_MODEL_SIZE or "base.en"
⋮----
model_size = "base.en"
⋮----
def _pcm16_to_wav_bytes(pcm_bytes: bytes, sample_rate: int = 16000) -> bytes
⋮----
buf = io.BytesIO()
⋮----
_CACHED_GROQ_STT: Dict[str, Any] = {}
⋮----
def _get_groq_stt_client()
⋮----
"""Return a cached Groq client with persistent HTTP/TLS connection pooling."""
⋮----
settings = get_settings()
api_key = getattr(settings, "GROQ_API_KEY", None)
⋮----
cached = _CACHED_GROQ_STT.get("client")
⋮----
client = Groq(api_key=api_key)
⋮----
def _transcribe_groq_bytes(audio_data: bytes, *, audio_format: str = "wav", is_pcm16: bool = False) -> Optional[str]
⋮----
client = _get_groq_stt_client()
⋮----
payload_bytes = _pcm16_to_wav_bytes(audio_data) if is_pcm16 else audio_data
ext = "wav" if is_pcm16 else audio_format.lstrip(".")
buf = io.BytesIO(payload_bytes)
⋮----
resp = client.audio.transcriptions.create(
⋮----
_CACHED_WHISPER: Dict[str, Any] = {}
⋮----
def _transcribe_local_bytes(audio_data: bytes, *, audio_format: str = "wav", is_pcm16: bool = False) -> str
⋮----
profile = resolve_local_stt_profile()
backend = profile["backend"]
⋮----
# Optional whisper.cpp local HTTP server endpoint
⋮----
endpoint = os.environ.get("WHISPER_CPP_URL", "http://127.0.0.1:8081/inference")
payload = _pcm16_to_wav_bytes(audio_data) if is_pcm16 else audio_data
r = httpx.post(endpoint, files={"file": (f"audio.{audio_format}", payload)}, timeout=30)
⋮----
key = f"{profile['model_size']}:{profile['device']}:{profile['compute_type']}"
⋮----
model = _CACHED_WHISPER[key]
⋮----
suffix = ".wav" if is_pcm16 else f".{audio_format.lstrip('.')}"
⋮----
temp_path = f.name
⋮----
def transcribe_audio_bytes(audio_data: bytes, audio_format: str = "wav") -> str
⋮----
"""Unified STT entrypoint: Groq Whisper turbo when online, else hardware-sized local Whisper."""
is_pcm = audio_format.lower() in ("pcm", "pcm16")
text = _transcribe_groq_bytes(audio_data, audio_format=audio_format, is_pcm16=is_pcm)
⋮----
# ─── Singleton Accessor ──────────────────────────────────────────────────────
⋮----
@lru_cache(maxsize=1)
def get_audio_capture() -> AudioCapture
⋮----
"""Get the singleton AudioCapture instance."""
⋮----
# ─── Selftest ─────────────────────────────────────────────────────────────────
⋮----
def selftest() -> bool
⋮----
"""Test audio capture: list devices, record 3s, print RMS, transcribe."""
⋮----
capture = get_audio_capture()
⋮----
# List devices
devices = capture.list_devices()
⋮----
default = " (DEFAULT)" if d["is_default"] else ""
⋮----
# Start capture
⋮----
frames = []
start = time.time()
⋮----
frame = capture.get_frame(0.5)
⋮----
# Calculate RMS
⋮----
all_audio = b"".join(frames)
samples = np.frombuffer(all_audio, dtype=np.int16)
⋮----
peak = np.max(np.abs(samples))
⋮----
# Test transcription
⋮----
# Create a temporary session to access transcription methods
⋮----
text = session._transcribe_groq(b"".join(frames)) if frames else ""
⋮----
text = session._transcribe_local(b"".join(frames))
````

## File: nexus_config/settings.py
````python
# NEXUS AI v4.0 - Configuration Hub (Pydantic BaseSettings)
⋮----
APP_ROOT = Path.home() / ".nexus_ai"
_REQUIRED_DIRS = [
⋮----
BootStatus = namedtuple("BootStatus", ["ok", "missing_keys", "warnings", "platform_notes", "degraded_subsystems"])
def is_windows(): return platform.system() == "Windows"
def is_macos(): return platform.system() == "Darwin"
def is_linux(): return platform.system() == "Linux"
⋮----
class Settings(BaseSettings)
⋮----
# ── LLM Primary (Ollama — Local, Free, Unlimited) ──────────────────────────
OLLAMA_BASE_URL: str = Field(
OLLAMA_MODEL: str = Field(
OLLAMA_INTENT_MODEL: str = Field(
⋮----
# ── LLM Primary when online (Groq — Cloud, >27B Default) ─────────────────
GROQ_API_KEY: Optional[str] = Field(
PLANNER_MODEL: str = Field("openai/gpt-oss-120b")
AUTOMATION_MODEL: str = Field("openai/gpt-oss-120b")
VOICE_MODEL: str = Field("openai/gpt-oss-20b")
⋮----
# Backward compat aliases (used by orchestrator / context builder)
PRIMARY_MODEL: str = Field("llama3.2:3b-instruct-q4_K_M")
FALLBACK_MODEL: str = Field("llama3.2:3b-instruct-q4_K_M")
INTENT_MODEL: str = Field("tinyllama:1.1b-chat-v1-q4_K_M")
OPENAI_API_KEY: Optional[str] = Field(None)
⋮----
AGENT_MAX_RETRIES: int = Field(10, ge=1, le=10)
AGENT_MAX_ITERATIONS: int = Field(50, ge=5, le=50)
LLM_TEMPERATURE: float = Field(0.1, ge=0.0, le=2.0)
LLM_MAX_TOKENS: int = Field(32768, ge=256, le=32768)
LLM_REQUEST_TIMEOUT: int = Field(300, ge=10, le=300)
CIRCUIT_BREAKER_FAILURES: int = Field(10, ge=1, le=10)
CIRCUIT_BREAKER_RESET_SECONDS: int = Field(60, ge=10, le=600)
GROQ_REQUESTS_PER_MINUTE: int = Field(1000, ge=1, le=1000)
OPENAI_REQUESTS_PER_MINUTE: int = Field(1000, ge=1, le=1000)
⋮----
PORCUPINE_ACCESS_KEY: Optional[str] = Field(None)
WAKE_WORDS: List[str] = Field(["nexus", "jarvis"])
WAKE_WORD_SENSITIVITY: float = Field(0.5, ge=0.0, le=1.0)
DEFAULT_TTS_VOICE: str = Field("NEXUS_PRIME")
TTS_SPEAKING_RATE: str = Field("+10%")
AUDIO_SAMPLE_RATE: int = Field(22050)
AUDIO_BUFFER_SIZE: int = Field(512)
WHISPER_MODEL_SIZE: str = Field("base")
WHISPER_RECORD_SECONDS: float = Field(5.0, ge=1.0, le=30.0)
ENABLE_WAKE_WORD: bool = Field(True)
ENABLE_KEYLESS_WAKE_WORD: bool = Field(False)
ENABLE_TTS: bool = Field(True)
SANDBOX_TIMEOUT_SECONDS: int = Field(30, ge=5, le=300)
SANDBOX_MAX_MEMORY_MB: int = Field(512, ge=64, le=4096)
ENABLE_DOCKER_SANDBOX: bool = Field(False)
PLUGIN_HOT_RELOAD: bool = Field(True)
PLUGIN_RELOAD_DEBOUNCE_SECONDS: float = Field(2.0, ge=0.5, le=30.0)
ENABLE_BUNDLED_PLUGINS: bool = Field(True)
PARALLEL_TOOL_WORKERS: int = Field(3, ge=1, le=16)
MEMORY_INJECTION_RESULTS: int = Field(5, ge=1, le=20)
MEMORY_MAX_TOKENS: int = Field(500, ge=100, le=2000)
SYNTHESIS_MAX_RETRIES: int = Field(3, ge=1, le=5)
CONVERSATION_CONTEXT_WINDOW: int = Field(20, ge=5, le=100)
WORKFLOW_HISTORY_LENGTH: int = Field(100, ge=10, le=500)
UI_THEME: Literal["jarvis", "jarvis_classic", "jarvis_prime", "midnight_blue", "void_black"] = Field("jarvis")
UI_PARTICLE_COUNT: int = Field(60, ge=0, le=200)
UI_ANIMATION_FPS: int = Field(60, ge=30, le=120)
UI_FONT_SCALE: float = Field(1.0, ge=0.5, le=2.0)
WINDOW_WIDTH: int = Field(1400, ge=800, le=3840)
WINDOW_HEIGHT: int = Field(900, ge=600, le=2160)
⋮----
# ── Ring Overlay Settings ─────────────────────────────────────────────────
OVERLAY_ENABLED: bool = Field(True, description="Enable ring overlay (pywebview)")
OVERLAY_WS_HOST: str = Field("127.0.0.1", description="WebSocket host for overlay")
OVERLAY_WS_PORT: int = Field(8765, ge=1024, le=65535, description="WebSocket port for overlay")
OVERLAY_WINDOW_WIDTH: int = Field(360, ge=160, le=480, description="Overlay window width")
OVERLAY_WINDOW_HEIGHT: int = Field(520, ge=160, le=720, description="Overlay window height")
OVERLAY_ALWAYS_ON_TOP: bool = Field(True, description="Keep overlay always on top")
OVERLAY_FRAMELESS: bool = Field(True, description="Frameless overlay window")
OVERLAY_TRANSPARENT: bool = Field(True, description="Transparent overlay background")
⋮----
AUDIT_LOG_MAX_BYTES: int = Field(10485760)
AUDIT_LOG_BACKUP_COUNT: int = Field(5, ge=1, le=20)
METRICS_ENABLED: bool = Field(True)
CRASH_REPORT_ENABLED: bool = Field(True)
⋮----
# ── LAW 1.1 Bounds ───────────────────────────────────────────────────
MAX_RECURSION_DEPTH: int = Field(3, ge=1, le=10)
MAX_DAG_NODES: int = Field(20, ge=1, le=100)
MAX_DEBUG_RETRIES: int = Field(3, ge=1, le=10)
MAX_SEND_DAILY: int = Field(20, ge=0, le=500)
NEW_SENDER_DAILY_CAP: int = Field(20, ge=0, le=100)
⋮----
# ── Runtime State (not persisted, computed at boot) ───────────────────────
api_key_missing: bool = Field(False, exclude=True)
platform_name: str = Field(default_factory=lambda: {"Windows": "Windows", "Darwin": "macOS", "Linux": "Linux"}.get(platform.system(), "Unknown"), exclude=True)
app_version: str = Field("4.0.0", exclude=True)
⋮----
model_config = {
⋮----
"""Precedence: init kwargs > env vars > .env > nexus.toml > Field defaults."""
⋮----
def toml_settings_source() -> dict
⋮----
spec = load_runtime_spec()
⋮----
@property
    def runtime_spec(self)
⋮----
"""Return validated NexusRuntimeSpec loaded from nexus.toml."""
⋮----
@field_validator("WAKE_WORDS")
@classmethod
    def validate_wake_words(cls, v: List[str]) -> List[str]
⋮----
"""Ensure wake words are lowercase and non-empty."""
validated = [w.lower().strip() for w in v if w.strip()]
⋮----
@field_validator("OLLAMA_MODEL")
@classmethod
    def validate_ollama_model(cls, v: str) -> str
⋮----
"""Warn if model name doesn't include quantization suffix."""
⋮----
@model_validator(mode="after")
    def warn_on_missing_groq_key(self) -> "Settings"
⋮----
"""Emit a warning if GROQ_API_KEY is not set (optional cloud fallback)."""
⋮----
def get_settings() -> Settings
⋮----
"""
    Get settings instance.

    Explicit environment variables always take precedence over .env defaults.
    Use nexus_brain.config_watcher.get_config_watcher().reload_settings() to force reload .env.
    """
⋮----
# Keep the old cached version for backward compatibility
⋮----
@functools.lru_cache(maxsize=1)
def get_cached_settings() -> Settings
⋮----
"""Get cached settings (does not support hot-reload)."""
⋮----
# Alias for backward compatibility
get_settings_cached = get_cached_settings
⋮----
def get_runtime_spec(config_path=None)
⋮----
"""Return validated NexusRuntimeSpec (nexus.toml + 5-primitive defaults)."""
⋮----
def validate_on_boot(fast: bool = False)
⋮----
settings = get_settings()
missing_keys = []
warnings = []
platform_notes = []
degraded = []
⋮----
# Check 1: Groq API key
⋮----
# Check 2: Porcupine key (required for wake word)
⋮----
# Check 3: Python version
⋮----
# Check 4: chromadb availability (fast spec check on normal boot)
⋮----
# Check 5: pygame audio (fast spec check on normal boot)
⋮----
# Check 6: Disk space
⋮----
free_gb = shutil.disk_usage(APP_ROOT).free / (1024 ** 3)
⋮----
# Check 7: Available RAM
⋮----
available_mb = psutil.virtual_memory().available / (1024 * 1024)
⋮----
# Check 8: Ollama connectivity (skip blocking probe on fast boot when Groq is configured)
⋮----
req = urllib.request.Request(
⋮----
# Check 9: Platform-specific notes
⋮----
ok = len(missing_keys) == 0 or (settings.OLLAMA_BASE_URL and "ollama" not in degraded)
````

## File: nexus_audio/tts_engine.py
````python
"""
NEXUS AI v4.0 — edge-tts multi-profile speech engine.
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Text-to-speech using edge-tts (Microsoft Edge's TTS engine) with
pygame mixer for non-blocking playback. Supports 5 distinct voice
profiles for different interaction modes.

Memory-optimized: Temp MP3 files are cleaned within 30 seconds of
playback. pygame mixer runs on a dedicated audio sub-system.

Audio tap integration: Decodes MP3 to PCM for real-time FFT analysis
by the ring overlay.
"""
⋮----
logger = logging.getLogger("nexus.tts")
⋮----
# ─── Voice Profiles ──────────────────────────────────────────────────────────
⋮----
class VoiceProfile(str, Enum)
⋮----
"""
    TTS voice profiles for different interaction modes.
    
    NEXUS_PRIME:    Default — authoritative, clear, professional (default female en-US)
    NEXUS_ALERT:    Urgent — faster, higher pitch for warnings and errors
    NEXUS_CASUAL:   Friendly — warm tone for greetings and casual chat
    NEXUS_TECHNICAL: Precise — slower, clear enunciation for code and technical content
    NEXUS_FEMALE:   Alternative — a different voice option
    NEXUS_CYBER:    Synthetic metallic Ultron/Jarvis resonator voice with pitch + DSP FX
    """
NEXUS_PRIME = "en-US-AriaNeural"
NEXUS_ALERT = "en-US-GuyNeural"
NEXUS_CASUAL = "en-US-JennyNeural"
NEXUS_TECHNICAL = "en-US-EricNeural"
NEXUS_FEMALE = "en-GB-SoniaNeural"
NEXUS_CYBER = "en-US-ChristopherNeural"
⋮----
@classmethod
    def from_name(cls, name: str) -> "VoiceProfile"
⋮----
"""Get VoiceProfile from profile name (e.g., 'NEXUS_PRIME' or 'ULTRON')."""
norm = (name or "").strip().upper()
⋮----
# Profile → style override map
VOICE_STYLES: Dict[VoiceProfile, Dict[str, Any]] = {
⋮----
def clean_text_for_speech(text: str) -> str
⋮----
"""Strip markdown, <think> blocks, code backticks, and URLs so TTS sounds natural."""
⋮----
cleaned = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL | re.IGNORECASE)
cleaned = re.sub(r"<think>.*", "", cleaned, flags=re.DOTALL | re.IGNORECASE)
cleaned = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", cleaned)
cleaned = re.sub(r"https?://\S+", "", cleaned)
cleaned = re.sub(r"```[\s\S]*?```", " code snippet ", cleaned)
cleaned = re.sub(r"[*_`#>~|]", "", cleaned)
cleaned = re.sub(r"\s{2,}", " ", cleaned)
⋮----
def apply_cyber_fx(samples, sample_rate: int = 24000)
⋮----
"""Apply subtle metallic Ultron/cyber resonator DSP using pure NumPy (no scipy required)."""
⋮----
arr = np.asarray(samples, dtype=np.float32)
⋮----
# Comb resonator (11.6 ms delay) + tight room echo (28 ms) via vectorized slice shifts
d1 = max(1, int(sample_rate * 0.0116))
d2 = max(1, int(sample_rate * 0.028))
comb = arr.copy()
⋮----
echo = comb.copy()
⋮----
# Subtle 115 Hz ring modulation for synthetic vocoder edge
t = np.arange(echo.shape[0], dtype=np.float32) / float(sample_rate)
carrier = np.sin(2.0 * np.pi * 115.0 * t)
mod = echo * (0.94 + 0.06 * carrier)
⋮----
# Smooth high-end harshness (0.85 * x[n] + 0.15 * x[n-1]) + soft tanh saturation
warm = mod.copy()
⋮----
# ─── TTS Engine ──────────────────────────────────────────────────────────────
⋮----
MAX_TTS_TEXT_LENGTH = 1000  # Characters — longer text is truncated with warning
MAX_TEMP_AGE = 30  # Seconds — temp files cleaned after this time
⋮----
# Audio tap callback (set by overlay integration)
_tts_audio_tap_callback: Optional[callable] = None
⋮----
def set_tts_audio_tap_callback(callback: callable) -> None
⋮----
"""Set the callback for TTS audio data (called with PCM bytes)."""
⋮----
_tts_audio_tap_callback = callback
⋮----
# Audio failure callback (set by the overlay so the HUD can show a warning)
_tts_failure_callback: Optional[callable] = None
⋮----
def set_tts_failure_callback(callback: callable) -> None
⋮----
"""Set the callback used when every TTS audio backend fails."""
⋮----
_tts_failure_callback = callback
⋮----
def _decode_mp3_to_pcm(mp3_path: str) -> Optional[bytes]
⋮----
"""
    Decode MP3 file to raw PCM bytes (16-bit, mono, 16kHz).
    
    Uses pydub with ffmpeg if available, falls back to None.
    """
⋮----
# Load MP3
audio = AudioSegment.from_mp3(mp3_path)
⋮----
# Convert to 16kHz mono 16-bit PCM
audio = audio.set_frame_rate(16000).set_channels(1).set_sample_width(2)
⋮----
# Return raw bytes
⋮----
class TTSEngine(ServiceBase)
⋮----
"""
    Non-blocking text-to-speech engine with lifecycle management.
    
    Uses edge-tts for online synthesis and pygame.mixer for playback.
    Both operations are async-compatible via thread pool execution.
    
    Usage:
        tts = get_tts_engine()
        async with tts.lifespan():
            await tts.say("Hello, I am NEXUS AI")
            await tts.say("Warning!", profile=VoiceProfile.NEXUS_ALERT)
            await tts.stop()
    """
⋮----
def __init__(self)
⋮----
# Track temp files for cleanup
⋮----
def _init_pygame(self) -> None
⋮----
"""Initialize pygame mixer for audio playback (safe to call again)."""
⋮----
def warmup_async(self) -> None
⋮----
"""Pre-warm persistent SAPI5 / audio output in background so first reply is instant."""
def _warm()
⋮----
def _ensure_playback_ready(self) -> bool
⋮----
"""
        Lazily start the audio output path.

        The live app never runs the service lifespan, so pygame mixer was never
        initialised and every non-blocking say() played into nothing. Start it
        on first use instead, from whichever thread speaks.
        """
⋮----
def _report_audio_failure(self, message: str, *, once_per: float = 30.0) -> None
⋮----
"""Log audio failures at WARNING and warn the HUD, never silently."""
now = time.monotonic()
⋮----
callback = _tts_failure_callback
⋮----
# ── Service Lifecycle ───────────────────────────────────────────────────
⋮----
async def _start(self) -> None
⋮----
"""Start TTS engine."""
⋮----
# Start cleanup thread
⋮----
async def _stop(self) -> None
⋮----
"""Stop TTS engine."""
⋮----
# Stop cleanup thread
⋮----
# The thread is daemon, so it will exit when main thread exits
⋮----
# Clean up temp files
⋮----
# Quit pygame
⋮----
async def _health_check(self) -> tuple[bool, str, Dict[str, Any]]
⋮----
"""Check TTS health."""
⋮----
# Check edge-tts import
⋮----
voices = await edge_tts.list_voices()
⋮----
# ── Public API ───────────────────────────────────────────────────────────
⋮----
"""
        Speak the given text sentence-by-sentence using Edge Neural TTS with
        automatic offline fallback (pyttsx3 / Windows SAPI5) and <100ms barge-in.
        """
⋮----
cleaned = clean_text_for_speech(text)
⋮----
text = cleaned
⋮----
text = text[:MAX_TTS_TEXT_LENGTH] + "... [truncated]"
⋮----
profile = profile or VoiceProfile.from_name(self._settings.DEFAULT_TTS_VOICE)
⋮----
sentences = split_sentences(text) or [text]
⋮----
# Interrupt any active playback and flush previous queued chunks
⋮----
gen_id = self._generation_id
⋮----
pre_fut = self._maybe_presynthesize(sent, profile)
⋮----
self._speech_queue.put((gen_id, None, profile, None))  # end sentinel
⋮----
thread = threading.Thread(
⋮----
def _maybe_presynthesize(self, text: str, profile: VoiceProfile) -> Optional[Future]
⋮----
"""Pre-synthesize MP3 in background while previous sentence plays (when Edge TTS is enabled)."""
⋮----
def begin_sentence_stream(self, profile: Optional[VoiceProfile] = None) -> int
⋮----
"""
        Start a live sentence-streaming TTS session. Sentences enqueued via
        `enqueue_sentence()` begin playing immediately while subsequent sentences synthesize.
        Returns the stream generation ID, or 0 if TTS is disabled.
        """
⋮----
prof = profile or VoiceProfile.from_name(self._settings.DEFAULT_TTS_VOICE)
⋮----
"""Queue a single spoken sentence immediately onto the active stream worker."""
⋮----
target_gen = gen_id if gen_id is not None else (self._active_stream_gen or 0)
⋮----
pre_fut = self._maybe_presynthesize(cleaned, prof)
⋮----
def end_sentence_stream(self, gen_id: Optional[int] = None, *, wait: bool = False) -> None
⋮----
"""Signal that no more sentences will be enqueued for *gen_id*."""
⋮----
target_gen = gen_id if gen_id is not None else self._active_stream_gen
⋮----
"""
        Stream LLM tokens, extract completed sentences incrementally (preserving abbreviations/decimals),
        and enqueue each sentence immediately so Sentence 1 speaks while Sentence 2+ generate.
        """
⋮----
gen_id = self.begin_sentence_stream(profile=prof)
buf = ""
full_chunks: List[str] = []
⋮----
"""Stream LLM tokens sentence-by-sentence into TTS for minimal TTFA."""
⋮----
"""Synthesize *text* into audio bytes (MP3 via edge-tts) for voice replies."""
⋮----
cleaned = clean_text_for_speech(text) or text.strip()
⋮----
temp_path = None
⋮----
temp_path = self._synthesize_edge_file(cleaned, prof)
⋮----
def _run_sentence_worker(self, gen_id: int, blocking_wait: bool = False) -> None
⋮----
item = self._speech_queue.get(timeout=0.05 if blocking_wait else 0.0)
⋮----
def _synthesize_edge_file(self, text: str, profile: VoiceProfile) -> str
⋮----
voice = profile.value
style = VOICE_STYLES.get(profile, {})
rate = str(style.get("rate", self._settings.TTS_SPEAKING_RATE))
pitch = style.get("pitch")
comm_kwargs = {"voice": voice, "rate": rate}
⋮----
communicate = edge_tts.Communicate(text, **comm_kwargs)
temp_dir = APP_ROOT / "temp"
⋮----
tmp = tempfile.NamedTemporaryFile(suffix=".mp3", delete=False, dir=str(temp_dir))
temp_path = tmp.name
⋮----
async def _synthesize()
⋮----
loop = asyncio.new_event_loop()
⋮----
def _aborted(self, gen_id: Optional[int]) -> bool
⋮----
"""True when playback was stopped or replaced by a newer utterance."""
⋮----
"""Synthesize sentence via Edge TTS, with automatic offline SAPI5 fallback."""
pre_synth_future = getattr(self, "_current_presynth_future", None)
⋮----
style = VOICE_STYLES.get(prof, {})
⋮----
temp_path = pre_synth_future.result(timeout=2.2)
⋮----
temp_path = self._synthesize_edge_file(text, prof)
⋮----
pcm_data = _decode_mp3_to_pcm(temp_path)
⋮----
use_cyber = bool(style.get("cyber_fx")) or os.getenv("NEXUS_CYBER_FX", "") == "1"
⋮----
arr = np.frombuffer(pcm_data, dtype=np.int16).astype(np.float32) / 32768.0
fx = apply_cyber_fx(arr, sample_rate=16000)
⋮----
# The live app never starts the service lifespan, so make sure the
# speaker output exists before we try to play the clip.
⋮----
def _speak_sapi_offline(self, text: str) -> None
⋮----
"""
        Offline TTS fallback that is safe from any thread.

        Windows SAPI5 runs in a child PowerShell process, so it has no COM
        apartment requirements and works from the TTS worker thread. pyttsx3
        is only a secondary option because it needs COM on the calling thread.
        """
⋮----
import pythoncom  # type: ignore
⋮----
engine = pyttsx3.init()
⋮----
def _ensure_sapi_worker(self)
⋮----
"""Start or reuse a persistent hidden PowerShell SAPI5 worker (<30ms per sentence)."""
⋮----
ps_script = (
encoded = base64.b64encode(ps_script.encode("utf-16-le")).decode("ascii")
⋮----
proc = subprocess.Popen(
ready = proc.stdout.readline().strip() if proc.stdout else ""
⋮----
def _speak_windows_sapi(self, text: str) -> bool
⋮----
"""Speak through persistent Windows SAPI5 worker (instant playback, <50ms barge-in)."""
⋮----
safe_text = (text or "").replace("\r", " ").replace("\n", " ").strip()[:600]
⋮----
proc = self._ensure_sapi_worker()
⋮----
payload = base64.b64encode(safe_text.encode("utf-8")).decode("ascii")
⋮----
done_event = threading.Event()
read_err: List[Optional[Exception]] = [None]
⋮----
def _wait_done()
⋮----
line = proc.stdout.readline()
⋮----
reader = threading.Thread(target=_wait_done, daemon=True, name="nexus-sapi-wait")
⋮----
deadline = time.monotonic() + 30.0
⋮----
def _play_mp3(self, file_path: str) -> bool
⋮----
"""
        Play an MP3 file using pygame mixer.

        Blocks until playback finishes or stop is requested.
        Returns True when the clip played or playback was stopped on purpose,
        and False when the mixer could not play it at all.
        """
⋮----
# Wait for playback to finish (checking stop event)
⋮----
def _stop_current(self) -> None
⋮----
"""Stop any currently playing audio and flush pending queued sentences (<100ms)."""
⋮----
item = self._speech_queue.get_nowait()
⋮----
proc = self._active_sapi_proc
⋮----
def barge_in(self) -> float
⋮----
"""Immediately interrupt active TTS for real-time user speech; returns elapsed ms."""
t0 = time.perf_counter()
⋮----
async def stop(self) -> None
⋮----
"""Stop current speech and clear queue."""
⋮----
def _cleanup_file(self, file_path: Optional[str], _attempts: int = 0) -> None
⋮----
"""Remove a temp file, retrying while Windows still holds the handle."""
⋮----
# Windows keeps the MP3 locked while pygame reads it.
⋮----
def _cleanup_loop(self) -> None
⋮----
"""Periodic cleanup of old temp files."""
⋮----
now = time.time()
⋮----
age = now - f.stat().st_mtime
⋮----
def is_speaking(self) -> bool
⋮----
"""Check if audio is currently playing or queued."""
⋮----
@lru_cache(maxsize=1)
def get_tts_engine() -> TTSEngine
⋮----
"""
    Return the singleton TTSEngine instance.
    
    Returns:
        TTSEngine: The singleton TTS engine instance.
    """
````

## File: nexus_brain/context_builder.py
````python
"""
NEXUS AI v4.0 — Token-budget-aware system prompt assembly.
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

This module is responsible for constructing the complete, context-aware
system prompt that is fed to the LLM for every agent reasoning step.

It must balance multiple sources of context against a strict token budget:
  1. Core Identity & Rules (static)
  2. Tool Descriptions (from registry)
  3. Working Memory (current session facts)
  4. Episodic Memory (similar past tasks from ChromaDB)
  5. Semantic Memory (user preferences from ChromaDB)
  6. Session Summary (if conversation is long)
"""
⋮----
logger = logging.getLogger("nexus.context_builder")
⋮----
# ─── Constants ────────────────────────────────────────────────────────────────
⋮----
# Base system prompt defining the agent's core identity and rules.
# This is intentionally detailed and directive.
BASE_SYSTEM_PROMPT = """You are NEXUS AI, an autonomous Windows desktop omni-agent. Reason independently, adapt to any request, and keep every final reply very short (<= 60 words) using short bullet points ("- ", max 5 bullets) for a compact overlay UI.
⋮----
# Token budget allocation for different context sections (in tokens)
# These are base values - they scale with available context window
CONTEXT_TOKEN_BUDGETS = {
⋮----
# Total context window budget (leaves room for user input + response)
# ─── Context Builder ──────────────────────────────────────────────────────────
⋮----
class ContextBuilder
⋮----
"""
    Assembles the system prompt for the LLM, managing token budgets.
    """
def __init__(self)
⋮----
@property
    def total_context_budget(self) -> int
⋮----
"""Get the total context budget from settings."""
⋮----
"""
        Build the complete system prompt by assembling all context pieces.

        Args:
            state: The current agent state.
            tool_descriptions: Formatted string of available tools from the registry.

        Returns:
            The final system prompt string.
        """
user_input = state.get("user_input", "")
⋮----
# 1. Start with the base prompt and tool descriptions
prompt_parts = [
⋮----
# 2. Fetch and add memory context
episodic_memories = self._memory_manager.search_episodic(user_input, n_results=3)
semantic_memories = self._memory_manager.search_semantic(user_input, n_results=3)
⋮----
formatted_episodic = "\n".join([f"- Task: {mem['task']}\n  Outcome: {mem['outcome']}" for mem in episodic_memories])
⋮----
formatted_semantic = "\n".join([f"- {mem['fact']}" for mem in semantic_memories])
⋮----
# 3. Add working memory from the current session
working_memory = state.get("working_memory", [])
⋮----
formatted_working = "\n".join([f"- {item}" for item in working_memory])
⋮----
# 4. Add conversation summary if it exists
summary = state.get("conversation_summary", "")
⋮----
# 5. Add remembered profile facts & adaptive playbook lessons (OpenUltron merge)
⋮----
facts = get_user_profile().recall(limit=12)
⋮----
lessons = AdaptivePlaybook().top_lessons(limit=4)
⋮----
# Join and ensure total fits in context window
full_prompt = "\n".join(prompt_parts)
return self._truncate(full_prompt, self.total_context_budget - 1000)  # Reserve 1000 for user input + response
⋮----
"""
        Builds a trimmed conversation history, applying token budget.

        Args:
            history: The full conversation history.
            max_messages: The maximum number of messages to keep.

        Returns:
            The trimmed conversation history.
        """
⋮----
# Use token-aware truncation
⋮----
max_tokens=CONTEXT_TOKEN_BUDGETS["tools"] * 4,  # Generous budget for history
⋮----
def _truncate(self, text: str, max_tokens: int) -> str
⋮----
"""Truncates text to fit within a token budget using tiktoken."""
⋮----
@lru_cache(maxsize=1)
def get_context_builder() -> ContextBuilder
⋮----
"""
    Return the singleton ContextBuilder instance.
    """
````

## File: NexusAI.spec
````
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

datas += collect_data_files('chromadb')
datas += collect_data_files('customtkinter')

hiddenimports = [
    'onnxruntime',
    'onnxruntime.capi.onnxruntime_pybind11_state',
    'nexus_ui.webview_app',
    'nexus_overlay.core_integration',
    'nexus_overlay.websocket_server',
    'nexus_overlay.audio_tap',
    'nexus_overlay.config',
    'nexus_brain.scheduler',
    'nexus_brain.loop_guard',
    'nexus_brain.skill_catalog',
    'nexus_brain.proactive_engine',
    'nexus_brain.walkthrough_store',
    'nexus_brain.reflex_router',
    'nexus_brain.focus_guard',
    'nexus_brain.chief_of_staff',
    'nexus_brain.complexity',
    'nexus_brain.skill_discovery',
    'nexus_brain.app_tracker',
    'nexus_brain.approval_store',
    'nexus_memory.bm25_index',
    'nexus_memory.knowledge_graph',
    'nexus_memory.fact_extractor',
    'nexus_memory.user_profile',
    'nexus_plugins.telegram_channel',
    'nexus_tools.security_guard',
    'nexus_tools.mcp_client',
    'nexus_tools.screen_probe',
    'nexus_tools.capability_synthesizer',
    'nexus_tools.api_discovery',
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
    'chromadb.telemetry.product.posthog',
    'chromadb.telemetry.product.events',
]
hiddenimports += collect_submodules('chromadb')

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
````

## File: nexus_overlay/websocket_server.py
````python
"""
NEXUS AI v4.0 - Ring Overlay WebSocket Server
Hardware: Intel i3 7th Gen - 12GB RAM - Ollama + Groq API

WebSocket server running in the NEXUS core process. The overlay (separate
pywebview process) connects as a client.

Message schema (core -> overlay) - intentionally minimal:
  {"type": "state", "value": "idle"|"listening"|"thinking"|"speaking"|"error"}
  {"type": "audio", "source": "mic"|"tts", "level": 0.0-1.0, "bins": [0.0-1.0, ...]}

The overlay is a passive visual surface: it only receives state + audio and
never sends control frames back, so the schema stays tiny and the core ReAct
loop is never touched by inbound traffic.

Threading model:
  * The server (bind + dispatch) runs on a dedicated daemon thread with its own
    asyncio event loop.
  * Sends from the core / ReAct thread are enqueued with
    loop.call_soon_threadsafe(...) and drained by a dispatch task on the
    server loop. This is the only safe way to touch an asyncio.Queue from a
    thread that is not its owner; a bare put_nowait from the ReAct thread can
    set a Future's result on the wrong thread ("Future attached to a different
    loop").
  * If no overlay is connected yet the frame is buffered/dropped - the core
    never blocks or crashes. On (re)connect the server re-pushes current state.
"""
⋮----
logger = logging.getLogger("nexus.overlay.ws")
⋮----
# Single source of truth for the core->overlay "state" value. No other states
# are ever sent, keeping the wire schema minimal.
VALID_STATES = ("idle", "listening", "thinking", "speaking", "error")
⋮----
@dataclass
class OverlayMessage
⋮----
"""A frame sent to the overlay. Schema: state|audio|message."""
⋮----
type: str  # "state" | "audio" | "message"
value: Optional[str] = None  # state: idle|listening|thinking|speaking|error
source: Optional[str] = None  # audio: mic|tts
level: Optional[float] = None  # audio: 0.0-1.0
bins: Optional[list] = None  # audio: list of 0.0-1.0 floats
role: Optional[str] = None  # message: user|assistant
text: Optional[str] = None  # message: clean final text
⋮----
def to_json(self) -> str
⋮----
payload = {
⋮----
class OverlayWebSocketServer
⋮----
"""WebSocket server for overlay communication (runs inside the NEXUS core)."""
⋮----
# Max pending frames buffered ahead of a slow/disconnected overlay. Bounded so
# a stuck overlay can't grow RAM unbounded on an i3.
_QUEUE_MAXSIZE = 256
⋮----
def __init__(self)
⋮----
# Created inside the server's own event loop (see _run_server) so the
# asyncio.Queue is always owned by the loop that drains it.
⋮----
# State debouncing (anti-flapping - never flicker < ~150ms in a state)
⋮----
# Audio frame rate limiting
⋮----
self._audio_send_interval: float = 1.0 / 30.0  # Max 30 fps for audio frames
# Last known state - re-pushed to a (re)connecting overlay so it never
# lands on a stale frame.
⋮----
# Diagnostics callbacks (optional, for logging/debugging only)
⋮----
def set_state_callback(self, callback: Callable[[str], None]) -> None
⋮----
def set_audio_callback(self, callback: Callable[[str, float, list], None]) -> None
⋮----
"""Set callback for audio frames (for logging/debugging only)."""
⋮----
# - Enqueue (called from the core / ReAct thread) ----------------------------
⋮----
def _enqueue(self, message: str) -> bool
⋮----
"""
        Enqueue a frame for broadcast to all connected overlays.

        Non-blocking and safe to call from any thread (including the ReAct loop
        thread). Uses call_soon_threadsafe to touch the asyncio.Queue only from
        its owning loop. Returns False if there is nowhere to enqueue yet
        (server not up / loop not running) - the message is dropped, never
        blocking the caller.
        """
loop = self._loop
⋮----
queue_ref = self._send_queue
⋮----
def _put() -> None
⋮----
pass  # backpressure: drop the tail frame (audio is rate-limited)
⋮----
return False  # loop closed while scheduling
⋮----
def _normalize_state(self, state: str) -> str
⋮----
"""Validate/normalize a state value; returns '' if invalid."""
⋮----
def send_state(self, state: str) -> None
⋮----
"""
        Push a state change to the overlay (non-blocking, debounced).

        Debouncing: the same state is not sent twice, and a transition lasting
        less than state_debounce_ms (default 150ms) is suppressed so the ring
        never flickers between modes.
        """
state = self._normalize_state(state)
⋮----
now = time.time()
# Never send the same state twice in a row.
⋮----
# Suppress rapid flapping below the debounce window (never drop terminal idle/error).
⋮----
def send_message(self, role: str, text: str, source: Optional[str] = None) -> None
⋮----
"""Push a clean final message event to the overlay (enforcing bridge-level leak sanitization)."""
role = (role or "").strip().lower()
⋮----
text = (text or "").strip()
⋮----
text = sanitize_for_chat(text)
⋮----
def send_subtitle_delta(self, text: str, *, reset: bool = False) -> None
⋮----
"""Stream incremental spoken subtitle delta to the overlay (never raw tool leaks)."""
chunk = str(text or "")
⋮----
chunk = redact_secrets(chunk)
⋮----
def send_approval_request(self, action: Dict[str, Any]) -> None
⋮----
"""Emit an interactive approval card request over the WebSocket bridge."""
⋮----
def send_context_constellation(self, sources: list, query: str = "") -> None
⋮----
"""Emit live memory/tool/KG constellation sources currently being consulted."""
⋮----
"""Emit an on-screen visual pointer/highlight ring target."""
⋮----
def send_stealth_command(self, enabled: bool) -> bool
⋮----
"""Broadcast a cross-process stealth command (`set_stealth`) to the pywebview frontend."""
⋮----
"""Push a compact tool execution status event to the overlay (non-blocking)."""
⋮----
payload = {"type": "tool_event", "tool": tool, "status": status}
⋮----
def send_audio(self, source: str, level: float, bins: list) -> None
⋮----
"""
        Push an audio frame to the overlay (non-blocking, rate-limited to 30 FPS).

        Args:
            source: "mic" or "tts"
            level:  Overall RMS level 0.0-1.0
            bins:   FFT magnitude bins (already 0.0-1.0), truncated to config.fft_bins
        """
⋮----
return  # rate limit; the ring would skip frames anyway
⋮----
level = max(0.0, min(1.0, float(level)))
bins = [max(0.0, min(1.0, float(b))) for b in bins[: self._config.fft_bins]]
⋮----
@property
    def connected_clients(self) -> int
⋮----
@property
    def is_running(self) -> bool
⋮----
# - Lifecycle ---------------------------------------------------------------
⋮----
def start(self) -> bool
⋮----
"""Start the WebSocket server on a background thread. Returns True on success."""
⋮----
# Give the server thread a moment to bind the socket so very early sends
# (e.g. initial IDLE state) are buffered instead of dropped. Still
# non-blocking for the core: this is a fixed 150ms sleep, not a wait on
# the overlay connecting.
⋮----
alive = self._thread.is_alive()
⋮----
def stop(self) -> None
⋮----
"""Stop the WebSocket server and release the socket."""
⋮----
future = asyncio.run_coroutine_threadsafe(self._do_stop(), loop)
⋮----
async def _do_stop(self) -> None
⋮----
"""Runs on the server loop: close the socket then stop the loop."""
⋮----
# Stop the loop that is running _serve(); serve_forever() will exit.
⋮----
def _run_server(self) -> None
⋮----
"""Background thread: own event loop + bind + serve + dispatch."""
loop = asyncio.new_event_loop()
⋮----
# The queue must be created on the loop that owns/destroys it.
⋮----
except Exception as e:  # pragma: no cover - defensive
⋮----
async def _serve(self) -> None
⋮----
"""Bind the socket and run the connection handler + message dispatcher."""
⋮----
# The overlay is a thin passive client; we don't need the server's
# keepalive ping/pong chatter consuming CPU on an i3.
⋮----
# Server is bound & accepting. (start() already slept briefly.)
dispatch = asyncio.create_task(self._drain_queue())
⋮----
async def _handle_connection(self, websocket) -> None
⋮----
"""Accept an overlay client: re-sync state, then handle incoming messages."""
# Check path (overlay connects to /nexus/overlay)
path = getattr(websocket.request, "path", "/")
⋮----
# Re-push the current state so a late/reconnecting overlay never
# shows a stale frame (e.g. still "thinking" after the agent finished).
⋮----
async def _handle_incoming_message(self, websocket, message: str) -> None
⋮----
"""Handle incoming message from overlay (text input, voice input, etc.)."""
⋮----
data = json.loads(message)
⋮----
msg_type = data.get("type")
⋮----
text = str(data.get("text", "") or "").strip()
⋮----
async def _dispatch_input() -> None
⋮----
response = await self._input_callback(text)
⋮----
text = (data.get("text") or "").strip()
⋮----
res = await self._control_callback("get_models")
⋮----
model = (data.get("model") or "").strip()
⋮----
res = await self._control_callback(f"set_model:{model}")
⋮----
audio_b64 = data.get("audio", "")
audio_fmt = data.get("format", "webm")
⋮----
res = await self._control_callback("get_actions")
⋮----
res = await self._control_callback("get_app_usage")
⋮----
res = await self._control_callback("get_approvals")
⋮----
payload_json = json.dumps(
res = await self._control_callback(f"approval_decision:{payload_json}")
⋮----
res = await self._control_callback("get_knowledge_graph")
⋮----
res = await self._control_callback(
⋮----
res = await self._control_callback(f"stealth_result:{payload_json}")
⋮----
# Client requesting config - already sent on connect via injection
⋮----
# Heartbeat - respond with pong
⋮----
async def _send_to_client(self, websocket, message: dict) -> None
⋮----
"""Send a message to a specific client."""
⋮----
def set_input_callback(self, callback: Callable[[str], Awaitable[str]]) -> None
⋮----
"""Set async callback for text input from overlay. Returns response."""
⋮----
def set_mic_callback(self, callback: Callable[[str], Awaitable[None]]) -> None
⋮----
"""Set async callback for mic toggle/start/stop actions from overlay."""
⋮----
def set_voice_input_callback(self, callback: Callable[[str, str], Awaitable[str]]) -> None
⋮----
"""Set async callback for base64 voice audio from overlay."""
⋮----
def set_control_callback(self, callback: Callable[[str], Awaitable[None]]) -> None
⋮----
"""Set async callback for overlay control actions (e.g. stop_speaking)."""
⋮----
async def _drain_queue(self) -> None
⋮----
"""Background task: pull enqueued frames and broadcast to all clients."""
⋮----
message = await asyncio.wait_for(self._send_queue.get(), timeout=1.0)
⋮----
async def _broadcast(self, message: str) -> None
⋮----
"""Send a frame to every connected overlay; reap dead connections."""
⋮----
# No overlay connected - frame is just dropped here (already buffered/
# dropped on queue overflow). Core never blocks on this.
⋮----
dead = []
⋮----
@lru_cache(maxsize=1)
def get_ws_server() -> OverlayWebSocketServer
⋮----
"""Get the singleton OverlayWebSocketServer instance."""
````

## File: frontend/src/App.tsx
````typescript
import { useEffect, useRef, useState } from 'react'
import { RingHUD } from './components/RingHUD'
import { WsClient } from './bridge/ws'
import { DEFAULT_STATES } from './config/hud.config'
import type {
  AuditActionEntry,
  ConstellationSource,
  DueItem,
  KnowledgeEntity,
  KnowledgeRelation,
  ModelInfo,
  PendingApproval,
  State,
  ToolActivity,
  UiPointerTarget,
} from './types'
⋮----
interface Window {
    pywebview?: {
      api?: {
        minimize?: () => void
        close?: () => void
        toggle_stealth?: (enabled?: boolean) => Promise<{ supported?: boolean; enabled?: boolean; reason?: string }>
        get_stealth_status?: () => Promise<{ supported?: boolean; enabled?: boolean; reason?: string }>
      }
    }
  }
⋮----
const onKeyDown = (e: KeyboardEvent) =>
⋮----
const stopBrowserRecording = () =>
⋮----
// ignore
⋮----
const startBrowserRecordingFallback = async () =>
⋮----
const toggleMicOrAction = async () =>
⋮----
const replaySubtitle = () =>
⋮----
const clearSubtitle = () =>
⋮----
const openPalette = () =>
⋮----
const toggleKgDrawer = () =>
⋮----
const handleToggleStealth = async () =>
⋮----
const handleApprovalDecision = (
    act: PendingApproval,
    decision: 'approve' | 'always_allow' | 'deny'
  ) =>
⋮----
const handleMinimize = () =>
⋮----
const handleClose = () =>
⋮----
{/* Top Drag & Window Controls Bar */}
⋮----
{/* Interactive Ring HUD */}
⋮----
{/* Visual UI Pointer / Highlight Reticle */}
⋮----
{/* Subtitle Stage: what Nexus heard + the latest spoken reply */}
⋮----
{/* Centered Voice Dock */}
⋮----
{/* Ctrl+K Quick Command & Model Palette */}
⋮----
onClick=
⋮----
// keep non-JSON fallback check
````

## File: nexus_tools/registry.py
````python
"""
NEXUS AI v4.0 — 22-tool LangChain registry + plugin loader + watchdog.
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Central tool registry managing all 22 built-in tools and dynamically
loaded plugins. Supports hot-reload via watchdog file monitoring.

Key responsibilities:
  1. Register all 22 tools at boot
  2. Load and register plugins from APP_ROOT/plugins/
  3. Watch for file changes and hot-reload plugins
  4. Provide tool listing for the LLM system prompt
  5. Route tool calls to the correct implementation
  6. Enforce tool-level security checks
"""
⋮----
logger = logging.getLogger("nexus.registry")
⋮----
_UI_OPERATION_TOOLS: Set[str] = {"desktop_automation", "screen_probe", "window_manager"}
_CONFIRM_KEYWORDS: Tuple[str, ...] = ("delete", "remove", "send", "email")
⋮----
_ASYNC_UI_LOCK_DEPTH: contextvars.ContextVar[int] = contextvars.ContextVar(
⋮----
class SharedUILock
⋮----
"""
    Cross-thread + cross-event-loop UI serialization lock.
    Serializes concurrent UI operations across TaskPlanner, ToolRegistry, and
    WebSocket server threads without `bound to a different event loop` errors,
    while allowing safe re-entry within the same async task or OS thread.
    """
⋮----
def __init__(self) -> None
⋮----
def acquire(self, blocking: bool = True, timeout: float = -1) -> bool
⋮----
tid = threading.get_ident()
⋮----
ok = self._raw.acquire(blocking, timeout) if timeout >= 0 else self._raw.acquire(blocking)
⋮----
def release(self) -> None
⋮----
def locked(self) -> bool
⋮----
def __enter__(self)
⋮----
def __exit__(self, exc_type, exc, tb) -> None
⋮----
async def __aenter__(self)
⋮----
depth = _ASYNC_UI_LOCK_DEPTH.get()
⋮----
async def __aexit__(self, exc_type, exc, tb) -> None
⋮----
SHARED_UI_LOCK: SharedUILock = SharedUILock()
⋮----
def extract_tool_description(tool_func: Any) -> str
⋮----
"""
    Extract a non-empty single-line description from a plain function or LangChain
    StructuredTool/BaseTool (checking `.description`, `.func.__doc__`, then `.__doc__`).
    """
raw = ""
desc_attr = getattr(tool_func, "description", None)
⋮----
raw = desc_attr
⋮----
raw = raw.split(" - ", 1)[1]
⋮----
inner = getattr(tool_func, "func", None)
⋮----
raw = inner.__doc__ or ""
⋮----
raw = tool_func.__doc__ or ""
⋮----
s = line.strip()
⋮----
def is_tool_output_success(output: Any) -> Tuple[bool, Optional[str]]
⋮----
"""
    Determine whether any tool output (JSON string, dict, or plain text) represents
    success or failure, handling tools with or without an explicit `"success"` key.
    """
⋮----
parsed: Any = None
⋮----
parsed = output
⋮----
stripped = output.strip()
⋮----
parsed = json.loads(stripped)
⋮----
parsed = None
⋮----
status_val = str(parsed.get("status", "")).strip().lower()
⋮----
err_val = parsed.get("error")
⋮----
rc = parsed.get("returncode")
⋮----
text = str(output).strip()
low = text.lower()
⋮----
# ─── Tool Execution Context ────────────────────────────────────────────────────
⋮----
@dataclass
class ToolExecutionContext
⋮----
"""
    Context for a tool execution with progress tracking.
    
    Allows tools to report progress during long-running operations.
    """
execution_id: str
tool_name: str
input_data: Dict[str, Any]
start_time: float
progress_callback: Optional[Callable[[float, str], Awaitable[None]]] = None
metadata: Dict[str, Any] = field(default_factory=dict)
⋮----
async def report_progress(self, progress: float, message: str = "") -> None
⋮----
"""Report progress (0.0 to 1.0)."""
⋮----
@dataclass
class ToolExecutionResult
⋮----
"""Result of a tool execution."""
success: bool
result: Any = None
error: Optional[str] = None
duration_ms: float = 0.0
execution_id: str = ""
⋮----
# ─── Plugin Metadata ──────────────────────────────────────────────────────────
⋮----
@dataclass
class PluginMetadata
⋮----
"""
    Metadata for a registered plugin or tool.
    
    Fields:
        name: Tool function name (snake_case).
        description: One-sentence description for LLM selection.
        source: "builtin" | "plugin" | "synthesized".
        version: Semantic version string.
        author: Plugin author name.
        tags: List of category keywords.
        module_path: Python module path.
        is_ui_operation: True if this tool uses PyAutoGUI (needs serialization).
        requires_confirmation: True if destructive (delete, send email, etc.).
        needs_network: True if this tool makes network requests.
        added_at: ISO timestamp of registration.
    """
name: str
description: str
source: str  # "builtin" | "plugin" | "synthesized"
version: str = "1.0.0"
author: str = "NEXUS AI"
tags: List[str] = field(default_factory=list)
module_path: str = ""
is_ui_operation: bool = False
requires_confirmation: bool = False
needs_network: bool = False
added_at: str = ""
⋮----
# ─── Tool Registry ────────────────────────────────────────────────────────────
⋮----
class ToolRegistry(ServiceBase)
⋮----
"""
    Central tool registry for NEXUS AI.
    
    All 22 built-in tools, plugins, and synthesized tools register here.
    The registry provides:
      - Tool lookup by name
      - Tool execution with error handling and progress tracking
      - Tool listing formatted for LLM system prompt
      - Plugin hot-reload via watchdog
    
    Usage:
        registry = get_tool_registry()
        async with registry.lifespan():
            registry.register(my_tool_func, source="plugin")
            result = await registry.execute("file_manager", {"path": "/tmp"})
            tools_list = registry.format_for_prompt()
    """
⋮----
def __init__(self)
⋮----
# Tool storage
⋮----
# Watchdog for plugin hot-reload
⋮----
# Unified UI automation lock shared with TaskPlanner & WebSocket threads
⋮----
# Track tool sources for audit
⋮----
# Lazy import state for tools/tool modules
⋮----
# Execution tracking
⋮----
# ── Tool Registration ─────────────────────────────────────────────────
⋮----
"""
        Register a tool function in the registry.
        
        Args:
            tool_func: The tool function (preferably @tool-decorated from langchain).
            source: "builtin" | "plugin" | "synthesized".
            metadata: Optional PluginMetadata. Generated if not provided.
        
        Raises:
            ValueError: If tool_func has no name or a tool with that name is
                       already registered from a different source.
        """
⋮----
# If metadata is provided with a name, use that (most authoritative)
⋮----
name = metadata.name
⋮----
# For LangChain @tool decorated functions (StructuredTool), check name first
name = getattr(tool_func, "name", None) or getattr(tool_func, "__name__", None)
⋮----
description = (
⋮----
# Check conflicts
existing = self._metadata.get(name)
⋮----
is_ui_default = (
needs_confirm_default = any(k in name.lower() for k in _CONFIRM_KEYWORDS)
⋮----
def unregister(self, name: str) -> bool
⋮----
"""
        Remove a tool from the registry.
        
        Args:
            name: Tool name to unregister.
        
        Returns:
            True if tool was found and removed.
        """
⋮----
def get_tool(self, name: str) -> Optional[Callable]
⋮----
"""Get a tool function by name."""
⋮----
def get_metadata(self, name: str) -> Optional[PluginMetadata]
⋮----
"""Get metadata for a tool by name."""
⋮----
def list_tools(self, source: Optional[str] = None) -> List[str]
⋮----
"""
        List registered tool names.
        
        Args:
            source: Filter by source ("builtin", "plugin", "synthesized").
                   None returns all tools.
        
        Returns:
            Sorted list of tool names.
        """
⋮----
def tool_count(self) -> int
⋮----
"""Return the total number of registered tools."""
⋮----
# ── Tool Execution ────────────────────────────────────────────────────
⋮----
"""
        Execute a tool by name with the given input.
        
        Handles:
          1. Tool lookup
          2. UI serialization (lock for UI operations)
          3. Execution with timeout
          4. Error handling and audit logging
        
        Args:
            tool_name: Name of the tool to execute.
            tool_input: Dict of arguments for the tool.
            is_ui: If True, acquires the UI automation lock.
        
        Returns:
            JSON string with "success", "result", "error" keys.
        
        Raises:
            KeyError: If tool_name is not found.
            TimeoutError: If execution exceeds SANDBOX_TIMEOUT_SECONDS.
        """
# Special internal commands
⋮----
tool_func = self.get_tool(tool_name)
⋮----
# Normalize common LLM argument aliases to match the tool's actual schema
⋮----
tool_input = self._normalize_tool_input(tool_func, tool_input)
⋮----
metadata = self.get_metadata(tool_name)
requires_confirm = metadata and metadata.requires_confirmation
is_ui_op = metadata and metadata.is_ui_operation
⋮----
audit_data = {
⋮----
start = time.perf_counter()
⋮----
# UI serialization
⋮----
result = await self._call_tool(tool_func, tool_input)
⋮----
duration_ms = (time.perf_counter() - start) * 1000
⋮----
# Redact leaked API keys / tokens / OTPs / cards from tool output before returning
⋮----
result = redact_secrets(result)
⋮----
error_msg = f"{type(e).__name__}: {e}"
⋮----
# Audit failure
⋮----
"""
        Call a tool function with the given input.
        
        Handles both sync and async tools, as well as @tool-decorated
        LangChain tools vs plain functions.
        
        Args:
            tool_func: The tool callable.
            tool_input: Dict of arguments.
        
        Returns:
            Tool output as a string.
        """
# If it's a LangChain BaseTool, use its .invoke() method
⋮----
# If it has an .ainvoke() method (async LangChain tool)
⋮----
# Plain async function
⋮----
# Plain sync function — run in executor
loop = asyncio.get_event_loop()
⋮----
"""
        Synchronous tool execution (for use in thread pool).
        
        Args:
            tool_name: Name of the tool.
            tool_input: Dict of arguments.
        
        Returns:
            JSON string result.
        """
⋮----
@staticmethod
    def _normalize_tool_input(tool_func: Callable, tool_input: Dict[str, Any]) -> Dict[str, Any]
⋮----
"""Map common LLM parameter name variants (e.g. action->operation, filepath->path) to expected params."""
expected: Set[str] = set()
schema = getattr(tool_func, "args_schema", None)
⋮----
v1 = getattr(schema, "__fields__", None)
v2 = getattr(schema, "model_fields", None)
⋮----
expected = set(v1.keys())
⋮----
expected = set(v2.keys())
⋮----
expected = set(inspect.signature(getattr(tool_func, "func", tool_func)).parameters.keys())
⋮----
normalized = dict(tool_input)
aliases = (
⋮----
# ── Prompt Formatting & Top-K Retrieval ─────────────────────────────
⋮----
def get_retriever(self)
⋮----
"""Return lazy hybrid BM25+semantic ToolRetriever bound to this registry."""
⋮----
"""Retrieve only the top-K relevant tool schemas for *query* within token budget."""
⋮----
"""
        Format registered tools for the LLM system prompt.
        When *query* is given, performs dynamic Top-K hybrid retrieval instead
        of injecting all 40+ tool schemas into every LLM call.
        """
⋮----
lines = []
⋮----
meta = self._metadata.get(name)
func = self._tools[name]
⋮----
desc = meta.description.strip()
⋮----
desc = extract_tool_description(func) or "No description"
param_sig = ""
⋮----
sig = inspect.signature(getattr(func, "func", func))
parts = []
⋮----
param_sig = f"({', '.join(parts[:6])})"
⋮----
def format_for_llm_json(self) -> str
⋮----
"""
        Format tools as JSON for LLM tool use.
        
        Returns:
            JSON array of tool descriptors.
        """
⋮----
tools = []
⋮----
# Get parameter info from signature or schema
params: Dict[str, str] = {}
⋮----
sig = inspect.signature(func)
⋮----
annotation = str(param.annotation) if param.annotation != inspect.Parameter.empty else "any"
default = f"={param.default}" if param.default != inspect.Parameter.empty else ""
⋮----
params = {}
⋮----
# ── Plugin Loading ───────────────────────────────────────────────────
⋮----
def load_plugins_from_directory(self, plugins_dir: Optional[Path] = None) -> int
⋮----
"""
        Load all plugin modules from a directory.
        
        Each plugin module should define a `register(registry)` function.
        
        Args:
            plugins_dir: Directory containing plugin .py files.
                        Defaults to APP_ROOT/plugins/.
        
        Returns:
            Number of plugins successfully loaded.
        """
⋮----
plugins_dir = APP_ROOT / "plugins"
⋮----
count = 0
⋮----
def _load_plugin_file(self, file_path: Path) -> None
⋮----
"""
        Load a single plugin file.
        
        The plugin file must define a `register(registry)` function that
        returns a list of PluginMetadata.
        
        Args:
            file_path: Path to the plugin .py file.
        """
module_name = f"nexus_plugins.{file_path.stem}"
spec = importlib.util.spec_from_file_location(module_name, file_path)
⋮----
module = importlib.util.module_from_spec(spec)
⋮----
# Remove from cache if previously loaded
⋮----
# Call register function
⋮----
register_func = module.register
⋮----
metadatas = register_func(self)
⋮----
# ── Plugin Watchdog ──────────────────────────────────────────────────
⋮----
def start_watchdog(self, plugins_dir: Optional[Path] = None) -> None
⋮----
"""
        Start a background thread that watches for plugin file changes.
        
        When a plugin file changes, it is automatically reloaded.
        Uses file modification time polling (no inotify dependency).
        
        Args:
            plugins_dir: Directory to watch. Defaults to APP_ROOT/plugins/.
        """
⋮----
def stop_watchdog(self) -> None
⋮----
"""Stop the plugin watchdog thread."""
⋮----
def _watchdog_loop(self, plugins_dir: Path) -> None
⋮----
"""
        Polling loop for plugin file changes.
        
        Checks file modification times every PLUGIN_RELOAD_DEBOUNCE_SECONDS.
        When a change is detected, reloads the plugin.
        """
debounce = self._settings.PLUGIN_RELOAD_DEBOUNCE_SECONDS
⋮----
mtime = file_path.stat().st_mtime
last_time = self._last_reload_times.get(file_path.stem, 0)
⋮----
# ─── Built-in Tool Loading ────────────────────────────────────────────
⋮----
def load_builtin_tools(self) -> int
⋮----
"""
        Load all built-in tools from nexus_tools.tools package.
        
        Each tool module should define a tool function decorated with @tool.
        The function name should match the module's purpose.
        
        Returns:
            Number of tools successfully loaded.
        """
⋮----
tools_dir = Path(tools_package.__file__).parent
⋮----
validation_errors = []
seen_in_pass: Dict[str, str] = {}
⋮----
module_name = f"nexus_tools.tools.{file_path.stem}"
⋮----
# Find @tool-decorated functions
tools_found = 0
_non_tool_helpers = {"tool", "validate_tool_schema", "check_ssrf", "is_host_in_scope"}
⋮----
# Skip the @tool decorator and internal module helper functions
⋮----
attr = getattr(module, attr_name)
⋮----
# Skip typing imports (List, Dict, Optional, etc.) and pathlib Path
⋮----
# Skip imported helpers (e.g. dataclass, field, check_ssrf) — only register
# tools actually defined in this module. For @tool StructuredTool objects,
# check the wrapped .func.__module__ rather than StructuredTool.__module__.
origin_obj = getattr(attr, "func", attr)
attr_mod = getattr(origin_obj, "__module__", None)
⋮----
# A tool must be callable and have either __name__ (function) or name (StructuredTool)
has_name = hasattr(attr, "__name__") or hasattr(attr, "name")
⋮----
# Check if it's a function, a LangChain StructuredTool, or has invoke
is_valid_tool = inspect.isfunction(attr) or hasattr(attr, "invoke")
⋮----
# Extract description from .description, .func.__doc__, or .__doc__
desc = extract_tool_description(attr)
⋮----
reg_name = attr_name
⋮----
existing_origin = getattr(self._tools[reg_name], "func", self._tools[reg_name])
existing_mod = getattr(existing_origin, "__module__", None)
existing_meta = self._metadata.get(reg_name)
existing_source = existing_meta.source if existing_meta else "builtin"
⋮----
name=reg_name,  # Force use of module-level variable name
⋮----
# Run validation for tools that have validate_tool_schema function
⋮----
def _validate_tool_schemas(self, validation_errors: List[str]) -> None
⋮----
"""Validate tool schemas and descriptions at startup."""
⋮----
# Check description
⋮----
desc = extract_tool_description(func)
⋮----
# Check for validate_tool_schema function in module
origin_obj = getattr(func, "func", func)
module_name = getattr(origin_obj, "__module__", "")
⋮----
module = sys.modules.get(module_name)
⋮----
error_msg = "Tool validation failed:\n" + "\n".join(f"  - {e}" for e in validation_errors)
⋮----
# ── Service Lifecycle ───────────────────────────────────────────────────
⋮----
async def _start(self) -> None
⋮----
"""Start tool registry - load built-in tools and start watchdog."""
⋮----
async def _stop(self) -> None
⋮----
"""Stop tool registry - stop watchdog."""
⋮----
async def _health_check(self) -> tuple[bool, str, Dict[str, Any]]
⋮----
"""Check registry health."""
tool_count = self.tool_count()
⋮----
@lru_cache(maxsize=1)
def get_tool_registry() -> ToolRegistry
⋮----
"""
    Return the singleton ToolRegistry instance.
    
    Returns:
        ToolRegistry: The singleton registry instance.
    """
````

## File: nexus_brain/llm_router.py
````python
"""
NEXUS AI v4.0 — Local-first LLM router with Ollama (primary) and Groq (optional fallback).

Routing hierarchy:
  1. Ollama (local, unlimited, free) — primary for all roles
  2. Groq (cloud, rate-limited) — optional fallback if API key provided

Fallback chain: ollama → groq (circuit-breaker protected).
"""
⋮----
PYDANTIC_AVAILABLE = True
⋮----
PYDANTIC_AVAILABLE = False
BaseModel = object
ValidationError = Exception
⋮----
logger = logging.getLogger("nexus.llm_router")
⋮----
# Type variable for structured output
T = TypeVar('T', bound=BaseModel)
⋮----
# ─── Circuit Breaker States ───────────────────────────────────────────────────
⋮----
class CircuitState(Enum)
⋮----
CLOSED = "closed"      # Normal operation — requests are sent
OPEN = "open"          # Failing — requests are blocked
HALF_OPEN = "half_open"  # Testing if provider recovered
⋮----
@dataclass
class CircuitBreaker
⋮----
"""Per-provider circuit breaker state."""
provider: str
failure_count: int = 0
state: CircuitState = CircuitState.CLOSED
last_failure_time: float = 0.0
open_time: float = 0.0
⋮----
# ─── LLM Role Enum ───────────────────────────────────────────────────────────
⋮----
LLMRole = Literal["planner", "automation", "voice"]
⋮----
# ─── LLM Response Types ───────────────────────────────────────────────────────
⋮----
@dataclass
class LLMResponse
⋮----
"""Structured response from an LLM call."""
content: str
provider: str                             # "ollama" | "groq"
model: str                                # Model name used
role: str = "planner"                     # Role used: "planner" | "automation" | "voice"
input_tokens: int = 0
output_tokens: int = 0
duration_ms: float = 0.0
cost_usd: float = 0.0                     # Always 0 for Ollama
success: bool = True
error: Optional[str] = None
streamed: bool = False
parsed: Optional[Any] = None              # Parsed structured output (if applicable)
⋮----
def to_dict(self) -> Dict[str, Any]
⋮----
"""Convert to dictionary for serialization."""
⋮----
# ─── Rate Limiter Token Bucket ────────────────────────────────────────────────
⋮----
class TokenBucket
⋮----
"""
    Simple token bucket rate limiter.

    Refills at rate tokens/second up to capacity.
    """
⋮----
def __init__(self, rate: float, capacity: int)
⋮----
async def acquire(self, tokens: int = 1, timeout: float = 10.0) -> bool
⋮----
start = time.monotonic()
⋮----
def _refill(self) -> None
⋮----
elapsed = time.monotonic() - self._last_refill
⋮----
# ─── Main LLM Router ──────────────────────────────────────────────────────────
⋮----
class LLMRouter(TestableSingleton)
⋮----
"""
    Local-first LLM router with Ollama (primary) and Groq (optional fallback).

    Usage:
        router = get_llm_router()

        # Auto-select model by role (uses Ollama models)
        response = await router.generate(messages, role="planner")

        # Force a specific model
        response = await router.generate(messages, model="llama3.2:3b-instruct-q4_K_M")

        # Streaming
        async for chunk in router.stream(messages, role="voice"):
            print(chunk)
    """
⋮----
def __init__(self)
⋮----
# Circuit breakers per provider
⋮----
# Rate limiter for Groq only (Ollama has no rate limits)
⋮----
# HTTP clients (lazy-initialized)
⋮----
self._ollama_check_cache: Optional[tuple] = None  # (timestamp, reachable)
⋮----
# Role → Cloud Groq model mapping (default when online)
⋮----
# Role → Ollama model mapping (offline-only fallback)
⋮----
# Cloud-first fallback order: Groq cloud models first; local Ollama ONLY when offline
⋮----
self._settings.PLANNER_MODEL,      # Default >27B cloud model (openai/gpt-oss-120b)
⋮----
self._settings.OLLAMA_MODEL,       # Offline fallback only
⋮----
self._online_check_cache: Optional[tuple] = None  # (timestamp, online)
⋮----
def _get_cb(self, model: str) -> CircuitBreaker
⋮----
"""Get or create circuit breaker for a model."""
⋮----
async def _is_circuit_open(self, model: str) -> bool
⋮----
"""Check if a model is circuit-broken and attempt half-open recovery."""
⋮----
cb = self._get_cb(model)
⋮----
elapsed = time.monotonic() - cb.open_time
⋮----
async def _record_failure(self, model: str) -> None
⋮----
async def _record_success(self, model: str) -> None
⋮----
# ── Model Selection ──────────────────────────────────────────────────────
⋮----
def _is_online_fast(self, timeout: float = 0.5) -> bool
⋮----
"""Check internet connectivity quickly (TCP to api.groq.com:443) with 15s TTL cache."""
⋮----
now = time.monotonic()
⋮----
online = False
⋮----
online = True
⋮----
def _get_runtime_routing_spec(self) -> tuple[str, List[str]]
⋮----
"""Read routing_policy and normalized fallback_order from nexus.toml."""
default_order = ["ollama", "llamacpp", "groq", "nvidia_nim", "openrouter"]
⋮----
intel = load_runtime_spec().intelligence
policy = str(getattr(intel, "routing_policy", "auto") or "auto").strip().lower()
raw_order = getattr(intel, "fallback_order", None) or default_order
norm = []
⋮----
tok = str(p).strip().lower()
⋮----
tok = "nvidia_nim"
⋮----
def _ordered_cloud_models(self, role: Optional[str] = None) -> List[str]
⋮----
primary = (
order = [primary]
⋮----
def _ordered_local_models(self, role: Optional[str] = None) -> List[str]
⋮----
local_primary = self._role_models.get(role or "planner", self._settings.OLLAMA_MODEL)
order = [local_primary]
⋮----
def _resolve_model(self, role: Optional[str] = None, model: Optional[str] = None) -> str
⋮----
"""
        Resolve primary model honoring nexus.toml `routing_policy` and `fallback_order`.
        """
⋮----
def _get_model_order(self, role: Optional[str] = None) -> List[str]
⋮----
"""
        Return models in priority order honoring nexus.toml `routing_policy` & `fallback_order`.
        """
⋮----
online = self._is_online_fast()
has_groq = "groq" in fallback_order
⋮----
def _is_ollama_reachable_fast(self, timeout: float = 0.4) -> bool
⋮----
"""Quickly probe Ollama /api/tags with short TTL caching."""
⋮----
base_url = getattr(self._settings, "OLLAMA_BASE_URL", "http://localhost:11434")
reachable = False
⋮----
reachable = (resp.status == 200)
⋮----
def get_active_model_info(self, role: str = "planner") -> Dict[str, Any]
⋮----
"""Return which model and provider will handle requests right now."""
groq_ok = bool(getattr(self._settings, "GROQ_API_KEY", None))
online_ok = self._is_online_fast() if groq_ok else False
cloud_model = self._cloud_role_models.get(role or "planner", getattr(self._settings, "PLANNER_MODEL", "openai/gpt-oss-120b"))
local_model = self._role_models.get(role or "planner", self._settings.OLLAMA_MODEL)
⋮----
ollama_ok = self._is_ollama_reachable_fast()
⋮----
def _is_groq_model(self, model: str) -> bool
⋮----
"""Check if a model name is a Groq model."""
groq_models = {
⋮----
# ── Public API ───────────────────────────────────────────────────────────
⋮----
def _load_extra_cloud_keys(self) -> Dict[str, str]
⋮----
"""Load extra provider keys (OpenRouter, NVIDIA NIM, Gemini, Anthropic, OpenAI, OmniRoute)."""
keys: Dict[str, str] = {}
⋮----
line = raw.strip()
⋮----
val = v.strip().strip('"').strip("'")
⋮----
val = os.environ.get(name) or getattr(self._settings, name, None)
⋮----
@staticmethod
    def _detect_extra_cloud_provider(model_name: str) -> Optional[str]
⋮----
m = (model_name or "").strip()
⋮----
@staticmethod
    def resolve_lane(role: Optional[str] = None, query: Optional[str] = None) -> str
⋮----
"""
        Map high-level dual-lane names ("fast"/"live" vs "deep"/"reasoning") or "auto"
        into router roles while preserving legacy ("planner"|"automation"|"voice").
        """
r = (role or "").strip().lower()
⋮----
comp = score_complexity(query)
⋮----
def _get_lane_local_models(self, role: str) -> List[str]
⋮----
"""Return ordered local models (fast vs deep lane + configured OLLAMA_MODEL)."""
models: List[str] = []
⋮----
spec = load_runtime_spec()
⋮----
dedup: List[str] = []
⋮----
"""
        Enforce secret/OTP/card scrubbing and the Vision Privacy Gate before any
        payload leaves localhost. Preserves attached images when only text is redacted.
        """
⋮----
is_local = is_local_engine_target(provider, base_url)
⋮----
gate = evaluate_vision_privacy(
⋮----
"""Direct lightweight httpx cloud call inspired by OpenUltron cloud_router.py."""
⋮----
keys = self._load_extra_cloud_keys()
provider_base_url = (
messages = self._check_and_prepare_cloud_payload(
⋮----
base_url = provider_base_url
target_model = model.removeprefix("omniroute/") or keys.get("OMNIROUTE_MODELS", "ultron-free")
url = f"{base_url}/v1/chat/completions"
headers = {"Content-Type": "application/json"}
⋮----
api_key = keys.get("NVIDIA_API_KEY", "")
⋮----
base_url = "https://integrate.api.nvidia.com/v1"
target_model = model.removeprefix("nvidia/")
url = f"{base_url}/chat/completions"
headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
⋮----
api_key = keys.get("OPENROUTER_API_KEY", "")
⋮----
target_model = model.removeprefix("openrouter/") if model.count("/") >= 2 else model
url = "https://openrouter.ai/api/v1/chat/completions"
⋮----
api_key = keys.get("OPENAI_API_KEY", "")
⋮----
target_model = model
url = "https://api.openai.com/v1/chat/completions"
⋮----
api_key = keys.get("ANTHROPIC_API_KEY", "")
⋮----
sys_txt = ""
chat_msgs = []
⋮----
role = m.get("role", "user")
⋮----
sys_txt = (sys_txt + "\n" + (m.get("content") or "")).strip()
⋮----
payload_ant: Dict[str, Any] = {
⋮----
r = await client.post(
⋮----
data = r.json()
text = "".join(
⋮----
api_key = keys.get("GEMINI_API_KEY") or keys.get("GOOGLE_API_KEY", "")
⋮----
contents = []
⋮----
txt = m.get("content") or ""
⋮----
g_url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
⋮----
parts = data.get("candidates", [{}])[0].get("content", {}).get("parts", [])
text = "".join(p.get("text", "") for p in parts)
⋮----
payload: Dict[str, Any] = {
⋮----
r = await client.post(url, json=payload, headers=headers)
⋮----
msg = (data.get("choices") or [{}])[0].get("message") or {}
⋮----
"""Try configured secondary cloud providers (OpenRouter, NVIDIA NIM, OmniRoute, etc.)."""
⋮----
prov = self._detect_extra_cloud_provider(explicit_model)
⋮----
available: Dict[str, tuple[str, str]] = {}
⋮----
candidates: List[tuple[str, str]] = []
⋮----
res = await self._call_extra_cloud_httpx(prov, mdl, messages, temperature, max_tokens)
⋮----
"""
        Send messages to the LLM across dual lanes (fast/live vs deep/reasoning)
        with secret scrubbing, Vision Privacy Gate, and resilient failover:
        Groq -> NVIDIA NIM / OpenRouter :free -> Local Ollama -> Local llama.cpp.
        """
⋮----
last_user = next(
⋮----
resolved_role = self.resolve_lane(role, query=last_user)
⋮----
temp = temperature
⋮----
temp = get_conversational_temperature()
⋮----
temp = min(0.1, float(self._settings.LLM_TEMPERATURE))
⋮----
max_tok = max_tokens
⋮----
comp = score_complexity(last_user)
target_m = model or await asyncio.to_thread(self._resolve_model, resolved_role)
max_tok = min(self._settings.LLM_MAX_TOKENS, adjust_tokens_for_model(comp.suggested_max_tokens, target_m))
start = time.perf_counter()
⋮----
# Respect routing_policy & fallback_order from nexus.toml when prefer_provider not overridden
⋮----
prefer_provider = "ollama"
⋮----
# If caller explicitly named a non-Groq cloud model (OpenRouter/OpenAI/Anthropic/Gemini/NVIDIA/OmniRoute)
⋮----
extra_res = await self._try_extra_cloud_fallback(messages, temp, max_tok, explicit_model=model)
⋮----
# Telemetry
metrics = get_metrics_collector()
request_tags = {"role": resolved_role, "prefer_provider": prefer_provider or "auto"}
⋮----
model_order = await asyncio.to_thread(self._get_model_order, resolved_role)
⋮----
model_order = self._get_lane_local_models(resolved_role)
⋮----
model_order = [m for m in self._fallback_order if self._is_groq_model(m)]
⋮----
last_error: Optional[str] = None
models_tried = 0
⋮----
acquired = await self._groq_rate_limiter.acquire()
⋮----
safe_msgs = self._check_and_prepare_cloud_payload("groq", messages)
response = await self._call_groq(
⋮----
response = await self._call_ollama(
⋮----
duration = (time.perf_counter() - start) * 1000
⋮----
last_error = str(priv_err)
# Reroute to local vision if policy requests allow_local_only, otherwise stop cloud leak
⋮----
gate = evaluate_vision_privacy(messages, target_provider="groq")
⋮----
last_error = str(e)
⋮----
extra_backup = await self._try_extra_cloud_fallback(messages, temp, max_tok)
⋮----
# Resilient local failover chain (honoring ollama vs llamacpp order in nexus.toml fallback_order)
⋮----
local_backends = [b for b in cfg_fallback_order if b in ("ollama", "llamacpp")] or ["ollama", "llamacpp"]
⋮----
last_error = str(exc)
⋮----
llama_res = await self._call_llamacpp(messages, temp, max_tok)
⋮----
"""
        Stream tokens from the LLM with automatic model fallback.

        If the primary model fails during streaming, the next available
        model is used for the entire stream.

        Yields:
            Token strings as they arrive.
        """
⋮----
max_tok = max_tokens if max_tokens is not None else self._settings.LLM_MAX_TOKENS
⋮----
last_error = "No models available"
⋮----
# Fallback to local Ollama if cloud stream exhausted
⋮----
# ── Ollama Implementation (Primary) ──────────────────────────────────────
⋮----
"""Call a local llama.cpp OpenAI-compatible server on localhost."""
⋮----
base_url = "http://127.0.0.1:8080"
model_id = "local-gguf"
⋮----
base_url = spec.engine.llamacpp_url.rstrip("/")
model_id = spec.intelligence.fast_model
⋮----
payload = {
⋮----
r = await client.post(f"{base_url}/v1/chat/completions", json=payload)
⋮----
async def _get_ollama_client(self)
⋮----
call_start = time.perf_counter()
client = await self._get_ollama_client()
⋮----
# Convert messages to Ollama format, preserving attached image payloads for local VLMs
ollama_messages = []
⋮----
entry: Dict[str, Any] = {"role": m["role"], "content": m.get("content", "")}
⋮----
options = {
⋮----
response = await client.chat(
⋮----
duration = (time.perf_counter() - call_start) * 1000
raw_content = response.get("message", {}).get("content", "")
⋮----
content = _re.sub(r"<think>[\s\S]*?(?:</think>|$)", "", raw_content).strip() or raw_content
⋮----
# Ollama doesn't provide token counts in non-streaming response
# Estimate based on character count (rough approximation: 1 token ≈ 4 chars)
input_chars = sum(len(str(m.get("content", ""))) for m in messages)
output_chars = len(content)
input_tokens = max(1, input_chars // 4)
output_tokens = max(1, output_chars // 4)
⋮----
ollama_messages = [
⋮----
stream = await client.chat(
⋮----
token_count = 0
⋮----
# ── Groq Implementation (Optional Fallback) ──────────────────────────────
⋮----
async def _get_groq_client(self)
⋮----
# Groq model max token limits (safety caps aligned with Groq on-demand limits)
_GROQ_MAX_TOKENS: Dict[str, int] = {
⋮----
def _get_groq_max_tokens(self, model: str, requested: int) -> int
⋮----
"""Get safe max tokens for Groq model."""
cap = self._GROQ_MAX_TOKENS.get(model, 8192)
⋮----
client = await self._get_groq_client()
⋮----
# Apply safety cap for Groq models
safe_max_tokens = self._get_groq_max_tokens(model, max_tokens)
⋮----
safe_messages = self._check_and_prepare_cloud_payload("groq", messages)
kwargs: Dict[str, Any] = dict(
⋮----
response = None
⋮----
response = await client.chat.completions.create(**kwargs)
⋮----
err_str = str(exc)
# Recover Harmony/Groq tool_use_failed when no tools were bound in JSON-ReAct mode
⋮----
fg_m = _re.search(r"'failed_generation':\s*('.*?')\s*\}", err_str, _re.DOTALL)
⋮----
raw_fg = _ast.literal_eval(fg_m.group(1))
obj = json.loads(raw_fg)
⋮----
args = obj.get("arguments") or {}
⋮----
args = json.loads(args)
⋮----
args = {"code": args}
⋮----
# Daily quota (TPD) exhausted -> fail fast without sleeping so fallback model takes over immediately
⋮----
# Brief retry on transient per-minute (TPM) 429 rate limit
⋮----
choice = response.choices[0]
usage = response.usage
⋮----
# GPT-OSS reasoning models may return answer in reasoning field
content = choice.message.content or ""
⋮----
content = choice.message.reasoning
⋮----
stream = await client.chat.completions.create(
⋮----
delta = chunk.choices[0].delta
⋮----
"""
        Generate a structured response parsed into a Pydantic model.
        
        Uses JSON mode with schema validation and automatic retry on parse failure.
        
        Args:
            messages: Chat messages.
            response_model: Pydantic model class to parse response into.
            temperature: Overrides default LLM_TEMPERATURE (set low for structured output).
            max_tokens: Overrides default LLM_MAX_TOKENS.
            role: "planner" | "automation" | "voice" — selects model automatically.
            model: Force a specific model name.
            max_retries: Maximum retries on parse failure.
        
        Returns:
            LLMResponse with parsed model in `parsed` field.
        """
⋮----
# Get JSON schema from model
schema = response_model.model_json_schema()
⋮----
# Add schema instruction to system message
schema_instruction = (
⋮----
# Inject schema instruction
enhanced_messages = messages.copy()
⋮----
last_error = None
⋮----
response = await self.generate(
⋮----
temperature=temperature if temperature is not None else 0.0,  # Low temp for structure
⋮----
last_error = response.error
⋮----
# Try to parse and validate
⋮----
parsed_data = json.loads(response.content)
validated = response_model(**parsed_data)
⋮----
last_error = f"Parse/validation failed: {e}"
⋮----
# Add error feedback for retry
⋮----
# All retries exhausted
⋮----
"""Estimate the USD cost of an LLM call. Returns 0 for Ollama (free)."""
⋮----
# Approximate Groq pricing (USD per 1K tokens)
_GROQ_COST_1K_INPUT: Dict[str, float] = {
_GROQ_COST_1K_OUTPUT: Dict[str, float] = {
⋮----
def get_llm_router() -> LLMRouter
⋮----
"""
    Return the singleton LLMRouter instance.

    The router is initialized once and reused across all sessions.
    Client connections are lazy-initialized on first use.
    
    For testing, use SingletonMeta.reset(LLMRouter) or isolated_singletons(LLMRouter).

    Returns:
        LLMRouter: The singleton router instance.
    """
⋮----
# For backward compatibility
def reset_llm_router()
````

## File: main.py
````python
"""
NEXUS AI v4.0 — Enterprise Autonomous Desktop Omni-Agent
Hardware: Intel i3 7th Gen · 12GB RAM · UHD 620 · Ollama + Groq API

Hardened boot sequence:
1. Parse command-line arguments
2. Initialize configuration and logging
3. Create runtime directories
4. Run health check
5. Show onboarding if first run
6. Initialize tool registry
7. Initialize memory subsystem
8. Initialize audio subsystem
9. Initialize agent orchestrator
10. Start the UI (GUI or headless)
11. Set up crash handler
12. Enter main loop
"""
⋮----
# Configure Windows console UTF-8 encoding inside main() so importing main never
# wraps/closes an existing stdout/stderr capture stream (e.g. pytest).
def _configure_windows_stdio() -> None
⋮----
# ─── Boot Constants ──────────────────────────────────────────────────────────
⋮----
NEXUS_VERSION = "4.0.0"
LOG_FORMAT = "%(asctime)s | %(name)-30s | %(levelname)-8s | %(message)s"
⋮----
# ─── Ollama Auto-Start ────────────────────────────────────────────────────────
⋮----
def _ensure_ollama_running(settings, logger) -> bool
⋮----
"""
    Start the local Ollama server if it is installed but not reachable.

    Ollama is the primary local LLM backend. When its server is not running
    (e.g. after a reboot before the tray app starts), every LLM call wastes
    seconds on connection timeouts before falling back to Groq. Starting it
    here removes those failures from the normal boot path.

    Returns True if Ollama is reachable afterwards.
    """
⋮----
base_url = getattr(settings, "OLLAMA_BASE_URL", "http://localhost:11434")
⋮----
def _reachable() -> bool
⋮----
# Locate the Ollama executable
exe = shutil.which("ollama")
⋮----
local_app_data = os.environ.get("LOCALAPPDATA", "")
⋮----
candidate = Path(local_app_data) / "Programs" / "Ollama" / "ollama.exe"
⋮----
exe = str(candidate)
⋮----
popen_kwargs = {"stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL}
⋮----
for _ in range(20):  # wait up to ~10s for the server to bind
⋮----
def main()
⋮----
"""
    NEXUS AI boot sequence.

    Called when running `python main.py` or `nexus run`.
    """
⋮----
# ─── Step 0: Parse CLI arguments ─────────────────────────────────────────
⋮----
parser = argparse.ArgumentParser(
⋮----
args = parser.parse_args()
⋮----
# Fast-path: when spawned as a frozen child process for the pywebview UI,
# run the webview loop directly without re-running core boot.
⋮----
# Handle --headless alias
⋮----
# ─── Step 1: Configure Logging ───────────────────────────────────────────
log_level = logging.DEBUG if args.verbose else logging.INFO
⋮----
logger = logging.getLogger("nexus.boot")
⋮----
# ─── Step 2: Initialize Configuration ────────────────────────────────────
⋮----
settings = get_settings()
⋮----
# ─── Step 3: Create Runtime Directories ──────────────────────────────────
⋮----
# ─── Step 3.5: Ensure Ollama Server Only When Offline / No Groq Key ────────
# When connected to the net with GROQ_API_KEY configured, cloud models run
# directly with zero local Ollama probe blocking startup.
⋮----
# ─── Step 4: Run Health Check ────────────────────────────────────────────
⋮----
health = run_health_check(fast=not args.health_only)
⋮----
# ─── Step 5: Show Onboarding if First Run ────────────────────────────────
⋮----
wizard = OnboardingWizard()
⋮----
# ─── Step 6: Set Up Crash Handler ─────────────────────────────────────────
def global_exception_handler(exc_type, exc_value, exc_traceback)
⋮----
"""Handle uncaught exceptions by writing a crash report."""
⋮----
# ─── Step 7: Local-First Runtime Mode ────────────────────────────────────
⋮----
# ─── Step 8-11: Initialize UI & Core Subsystems (Parallel for Fast Launch) ─
overlay_proc = None
overlay_integration = None
⋮----
overlay_integration = get_overlay_integration()
⋮----
cmd = (
⋮----
overlay_proc = subprocess.Popen(cmd)
⋮----
registry = get_tool_registry()
count = registry.load_builtin_tools()
⋮----
mcp_loaded = get_mcp_manager().load_configured_servers()
⋮----
# ─── Step 9: Initialize Memory Subsystem (Background Warmup) ────────────
⋮----
store = get_vector_store()
⋮----
# ─── Step 10: Initialize Audio Subsystem ─────────────────────────────────
# One shared TTS engine for the orchestrator and the overlay, so every
# spoken reply uses the same working playback path.
⋮----
tts_engine = get_tts_engine()
⋮----
# ─── Step 11: Initialize Agent Orchestrator ──────────────────────────────
⋮----
orchestrator = get_orchestrator()
⋮----
result = await registry.execute(tool_name, tool_input, is_ui)
⋮----
# ─── Step 11b: Attach Core Components to Ring Overlay Integration ────────
⋮----
overlay_started = False
⋮----
overlay_started = True
⋮----
wake_word_daemon = get_wake_word_daemon() if settings.ENABLE_WAKE_WORD else None
⋮----
# ─── Step 11c: Start Persistent Task Scheduler ──────────────────────────
⋮----
task_scheduler = get_task_scheduler()
⋮----
def _on_scheduled_task(task) -> None
⋮----
# ─── Step 11d: Start Privacy-Safe Foreground App Tracker ────────────────
app_tracker = None
⋮----
app_tracker = get_app_tracker()
⋮----
# ─── Shutdown handler ───
def _shutdown() -> None
⋮----
"""Clean up overlay and background services on exit."""
⋮----
ws = get_ws_server()
⋮----
audio = get_audio_tap_manager()
⋮----
# ─── Step 12: Handle Ctrl+C Gracefully ──────────────────────────────────
def signal_handler(sig, frame)
⋮----
# ─── Step 13: Print Boot Greeting ────────────────────────────────────────
⋮----
# ─── Handle selftest ─────────────────────────────────────────────────────
⋮----
ok = selftest()
⋮----
# ─── Step 14: Start UI ──────────────────────────────────────────────────
⋮----
# Get or create persistent event loop for the orchestrator
⋮----
loop = asyncio.get_running_loop()
⋮----
loop = asyncio.new_event_loop()
⋮----
# ─── Step 15: Shutdown ──────────────────────────────────────────────────
⋮----
def _run_overlay_ui(orchestrator, overlay_integration, overlay_proc=None, dev: bool = False)
⋮----
"""Run the web UI (pywebview) as primary UI in a separate process."""
⋮----
cmd = [sys.executable, "--webview-only"]
⋮----
cmd = [sys.executable, "-m", "nexus_ui.webview_app"]
⋮----
rc = overlay_proc.wait()
⋮----
def _start_background_loop(loop: asyncio.AbstractEventLoop)
⋮----
"""Run an asyncio event loop on a dedicated daemon thread until stopped."""
⋮----
ready = threading.Event()
⋮----
def _runner() -> None
⋮----
thread = threading.Thread(target=_runner, daemon=True, name="nexus-agent-loop")
⋮----
def _stop_background_loop(loop: asyncio.AbstractEventLoop, thread) -> None
⋮----
"""Stop and close a background event loop started by _start_background_loop."""
⋮----
def _run_hud_ui(orchestrator, loop: asyncio.AbstractEventLoop)
⋮----
"""Run the CustomTkinter JARVIS HUD with proper async integration."""
⋮----
loop_thread = _start_background_loop(loop)
⋮----
hud = build_hud()
⋮----
# Create async queues for event bus
output_queue = asyncio.Queue(maxsize=500)
progress_queue = asyncio.Queue(maxsize=200)
⋮----
# Wire orchestrator queues to event bus
⋮----
# Wire HUD input callback to submit via orchestrator on the persistent loop
def on_user_input(text: str) -> None
⋮----
# Schedule orchestrator.run on the persistent event loop
async def process()
⋮----
result = await orchestrator.run(text)
⋮----
# Run on persistent loop (thread-safe)
future = asyncio.run_coroutine_threadsafe(process(), loop)
⋮----
# The orchestrator now emits typed events directly to the event bus
# which the HUD subscribes to. No need to push to output_queue manually.
⋮----
# Set initial status
⋮----
# Start the UI (this blocks)
⋮----
def _run_headless_ui(orchestrator, loop: asyncio.AbstractEventLoop)
⋮----
"""Run in headless CLI mode using persistent event loop."""
⋮----
user_input = input("▶  ")
⋮----
future = asyncio.run_coroutine_threadsafe(
result = future.result(timeout=60.0)
````

## File: nexus_overlay/core_integration.py
````python
"""
NEXUS AI v4.0 — Ring Overlay Core Integration
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Integrates the ring overlay with NEXUS core components:
- AgentOrchestrator: state transitions (idle -> thinking -> speaking)
- WakeWordDaemon: mic audio tap + listening state + voice input transcription
- AudioCapture: push-to-talk mic capture when wake word is disabled/manual
- TTSEngine: TTS audio tap + speaking state

All integration is non-blocking and follows the existing callback architecture.
"""
⋮----
logger = logging.getLogger("nexus.overlay.integration")
⋮----
class OverlayIntegration
⋮----
"""
    Central integration point for the ring overlay.

    Wires together:
    - WebSocket server (core <-> overlay)
    - Audio tap manager (mic/TTS -> FFT -> overlay)
    - Orchestrator state transitions
    - Wake word daemon + push-to-talk AudioCapture (mic tap + voice input)
    - TTS engine (speaking state + audio tap)

    All state pushes go through ws_server.send_state()/send_audio() which are
    non-blocking (thread-safe enqueue). The core ReAct loop is never blocked.
    """
⋮----
def __init__(self)
⋮----
# Hold-to-speak (global hotkey)
⋮----
"""
        Initialize integration with core components.

        Called after components are created but before they are started.
        """
⋮----
# Wire orchestrator state changes to overlay
⋮----
# Wire websocket callbacks (text, mic toggle, voice audio, controls)
⋮----
# Subscribe to EventBus once to broadcast clean final messages & tool status to overlay
⋮----
bus = get_event_bus()
⋮----
def start(self) -> bool
⋮----
"""Start all overlay services."""
success = True
⋮----
success = False
⋮----
# Lazily hook mic capture now that the daemon thread may have started
⋮----
def stop(self) -> None
⋮----
"""Stop all overlay services."""
⋮----
def set_state(self, state: str) -> None
⋮----
"""Set overlay state (thread-safe). Delegated to ws_server.send_state."""
⋮----
def _run_coro_threadsafe(self, coro) -> None
⋮----
"""Schedule an async coroutine on the WS server loop or a daemon thread."""
loop = getattr(self._ws_server, "_loop", None) or self._main_loop
⋮----
def _runner()
⋮----
def _hook_orchestrator(self) -> None
⋮----
"""Hook into orchestrator to send state updates to overlay."""
⋮----
original_run = self._orchestrator.run
⋮----
result = await original_run(
⋮----
def _hook_wake_word_callback(self) -> None
⋮----
"""Hook the wake-word daemon event callback to overlay state transitions."""
⋮----
original_callback = self._wake_word_daemon._callback
⋮----
def combined_callback(event)
⋮----
text = getattr(event, "text", "").strip()
⋮----
def _hook_mic_capture(self) -> None
⋮----
"""Hook the wake-word daemon's microphone recorder to push audio frames."""
⋮----
daemon = self._wake_word_daemon
recorder = None
⋮----
recorder = getattr(daemon, "_recorder", None)
⋮----
original_read = recorder.read
⋮----
def tapped_read()
⋮----
frame = original_read()
⋮----
def _hook_tts_engine(self) -> None
⋮----
"""Register TTS callbacks and wrap say() for speaking state."""
⋮----
original_say = getattr(self._tts_engine, "say", None)
⋮----
async def wrapped_say(*args, **kwargs)
⋮----
ok = await original_say(*args, **kwargs)
⋮----
original_begin = getattr(self._tts_engine, "begin_sentence_stream", None)
⋮----
def wrapped_begin(*args, **kwargs)
⋮----
gen_id = original_begin(*args, **kwargs)
⋮----
original_enqueue = getattr(self._tts_engine, "enqueue_sentence", None)
⋮----
def wrapped_enqueue(*args, **kwargs)
⋮----
ok = original_enqueue(*args, **kwargs)
⋮----
cap = get_audio_capture()
⋮----
def _on_tts_failure(self, message: str) -> None
⋮----
"""Show a clear subtitle warning when every audio backend fails."""
text = f"Voice output unavailable: {message}"
⋮----
def _on_vad_barge_in(self) -> None
⋮----
"""Immediately cancel TTS and transition HUD straight to listening on speech."""
# Our own speakers feed the mic; ignore echo right after playback starts.
⋮----
barge_fn = getattr(self._tts_engine, "barge_in", None)
⋮----
stop_sync = getattr(self._tts_engine, "_stop_current", None)
⋮----
def _tts_frame_pushed(self, pcm_data: bytes) -> None
⋮----
"""Called back by the TTS engine each time an utterance's PCM is ready."""
⋮----
def _monitor_loop(self) -> None
⋮----
"""
        Keep-alive monitor & TTS speaking completion watcher.
        Transitions speaking -> idle promptly when pygame playback stops, and
        re-broadcasts current state every ~5s for reconnecting overlays.
        """
ticks = 0
⋮----
cur = self._current_state
⋮----
async def _handle_control(self, action: str) -> Any
⋮----
"""Handle overlay control actions (stop TTS, replay TTS, models)."""
⋮----
text = action[len("speak_text:"):].strip()
⋮----
ok = await self._tts_engine.say(text)
⋮----
models = []
⋮----
s = get_settings()
⋮----
data = _json.loads(resp.read().decode("utf-8"))
⋮----
name = m.get("name")
⋮----
current_active = getattr(s, "GROQ_MODEL", "") if getattr(s, "GROQ_API_KEY", "") else s.OLLAMA_MODEL
⋮----
model = action[len("set_model:"):].strip()
⋮----
router = self._orchestrator._llm_router
⋮----
actions = recent_actions(limit=30)
⋮----
summary = get_app_tracker().summary(days=1)
⋮----
pending = [asdict(a) for a in get_approval_store().list_pending()]
⋮----
raw_json = action[len("approval_decision:") :].strip()
⋮----
data = json.loads(raw_json) if raw_json else {}
action_id = str(data.get("action_id") or "").strip()
decision = str(data.get("decision") or "").strip().lower()
edited_payload = data.get("payload")
store = get_approval_store()
⋮----
approved = True
remember = decision in ("always_allow", "always_approve")
⋮----
approved = False
remember = False
⋮----
updated = store.record_decision(action_id, approved, remember=remember)
pending = [asdict(a) for a in store.list_pending()]
⋮----
entities = []
relations = []
due_items = []
⋮----
snap = get_knowledge_graph().snapshot(limit=40)
entities = snap.get("entities", [])
relations = snap.get("relations", [])
⋮----
due = get_chief_of_staff().get_due(days_ahead=14)
⋮----
due_items = (
⋮----
raw_flag = action.split(":", 1)[1].strip().lower() if ":" in action else "true"
enabled = raw_flag in ("1", "true", "yes", "on")
applied = False
⋮----
applied = bool(set_stealth_mode(enabled))
⋮----
broadcast = False
ws = getattr(self, "_ws_server", None)
⋮----
broadcast = bool(ws.send_stealth_command(enabled))
⋮----
raw_json = action[len("stealth_result:") :].strip()
⋮----
parsed = json.loads(raw_json) if raw_json else {}
⋮----
parsed = {}
supported = bool(parsed.get("supported", False))
enabled = bool(parsed.get("enabled", False))
reason = parsed.get("reason")
⋮----
async def _handle_mic_toggle(self, action: str) -> None
⋮----
"""Handle mic toggle/start/stop from overlay UI."""
⋮----
def _start_hold_to_talk_hotkey(self) -> None
⋮----
"""Start a lightweight global hold-to-talk hotkey (Windows GetAsyncKeyState polling)."""
⋮----
spec = load_runtime_spec()
enabled = bool(getattr(spec.tools_and_memory.audio, "hold_to_talk_enabled", True))
hotkey = str(getattr(spec.tools_and_memory.audio, "hold_to_talk_hotkey", "right_alt") or "right_alt")
⋮----
@staticmethod
    def _hold_hotkey_vk(hotkey: str) -> tuple[int, int | None]
⋮----
"""Map config hotkey name to (primary_vk, modifier_vk_or_None)."""
hk = (hotkey or "").strip().lower().replace("-", "+").replace(" ", "+")
mapping = {
⋮----
"right_alt": (0xA5, None),  # VK_RMENU
⋮----
"ctrl+space": (0x20, 0x11),  # VK_SPACE + VK_CONTROL
⋮----
return mapping.get(hk, (0xA5, None))  # default Right Alt
⋮----
@staticmethod
    def _is_vk_down(vk: int) -> bool
⋮----
def _hold_to_talk_loop(self, hotkey: str) -> None
⋮----
"""Poll global key state; on press start capture, on release finalize immediately."""
⋮----
was_down = False
# Debounce / startup settle
⋮----
down = self._is_vk_down(primary_vk) and (self._is_vk_down(mod_vk) if mod_vk else True)
⋮----
# Key down -> start hold capture
⋮----
# Key up -> finalize immediately (no silence wait)
⋮----
was_down = down
⋮----
async def _handle_hold_to_talk(self, phase: str) -> None
⋮----
"""Start/stop hold-to-talk capture (global hotkey)."""
⋮----
capture = get_audio_capture()
⋮----
# Barge-in: stop speaking when user presses hold key
⋮----
def _pause_wake_word() -> None
⋮----
pause_fn = getattr(self._wake_word_daemon, "pause", None)
⋮----
def _resume_wake_word() -> None
⋮----
resume_fn = getattr(self._wake_word_daemon, "resume", None)
⋮----
started = await asyncio.to_thread(capture.ensure_started)
⋮----
def on_transcript(transcript: str) -> None
⋮----
cleaned = (transcript or "").strip()
⋮----
ok = capture.capture_once(
⋮----
# phase == "up"
⋮----
# Finalize immediately: no silence-timeout wait
⋮----
capture.stop_capture()  # triggers finalize + transcribe in capture session thread
⋮----
async def _handle_mic_toggle_inner(self, action: str) -> None
⋮----
# Push-to-talk always uses shared AudioCapture (adaptive calibration, AGC, VAD, Groq STT)
⋮----
reason = getattr(capture, "last_error", None) or "Check audio device permissions."
⋮----
def on_transcribing() -> None
⋮----
err_reason = str(capture.last_error)
⋮----
session_ok = capture.capture_once(
⋮----
async def _handle_voice_input(self, audio_b64: str, audio_fmt: str) -> str
⋮----
"""Handle base64-encoded voice audio uploaded from the browser fallback."""
⋮----
raw_bytes = base64.b64decode(audio_b64)
text = await asyncio.to_thread(
⋮----
def _transcribe_uploaded_audio(self, raw_bytes: bytes, audio_fmt: str) -> str
⋮----
"""Transcribe uploaded audio bytes (webm/wav) via pydub + Whisper/Groq."""
suffix = f".{audio_fmt or 'webm'}"
tmp_in = None
tmp_wav = None
⋮----
tmp_in = f.name
⋮----
wav_path = tmp_in
⋮----
seg = AudioSegment.from_file(tmp_in)
seg = seg.set_frame_rate(16000).set_channels(1).set_sample_width(2)
⋮----
tmp_wav = wf.name
⋮----
wav_path = tmp_wav
⋮----
settings = get_settings()
⋮----
client = Groq(api_key=settings.GROQ_API_KEY)
⋮----
resp = client.audio.transcriptions.create(
⋮----
clean_text = normalize_wake_transcript(str(resp).strip())
⋮----
model = WhisperModel(
⋮----
clean_text = normalize_wake_transcript(" ".join(s.text for s in segments).strip())
⋮----
"""Route transcribed or typed text through the orchestrator."""
⋮----
ready_ev = getattr(self, "_ready_event", None)
⋮----
# Barge-in: talking or typing while NEXUS is speaking interrupts TTS immediately
⋮----
history = getattr(self, "_chat_history", None)
⋮----
history = []
⋮----
thread_id = getattr(self, "_thread_id", "overlay-main")
session_ctx = {"history": list(history[-12:]), "thread_id": thread_id}
result = await self._orchestrator.run(
final_resp = result.get("final_response", "") if isinstance(result, dict) else ""
⋮----
async def _on_assistant_delta(self, event) -> None
⋮----
text = str(getattr(event, "content", "") or "")
is_first = bool(getattr(event, "is_first", False))
⋮----
async def _on_ui_state_change(self, event) -> None
⋮----
raw_state = getattr(event, "state", None)
val = raw_state.value if hasattr(raw_state, "value") else str(raw_state or "").lower()
⋮----
async def _on_assistant_final(self, event: AssistantTextFinal) -> None
⋮----
text = (getattr(event, "content", "") or "").strip()
⋮----
cleaned = self._sanitize_for_chat(text)
⋮----
async def _on_user_message(self, event: UserMessage) -> None
⋮----
source = getattr(event, "source", "text")
⋮----
async def _on_tool_call(self, event) -> None
⋮----
tool_name = getattr(event, "tool_name", "")
⋮----
sources = [{"kind": "tool", "name": tool_name, "status": "reading"}]
⋮----
kg = get_knowledge_graph()
⋮----
async def _on_tool_result(self, event) -> None
⋮----
status = "success" if getattr(event, "success", False) else "error"
dur = getattr(event, "duration_ms", None)
⋮----
# Surface new pending approval cards or screen pointer highlights cleanly
⋮----
preview = str(getattr(event, "result_preview", "") or "")
⋮----
parsed = json.loads(preview) if preview.strip().startswith("{") else {}
res = parsed.get("result") if isinstance(parsed, dict) else None
⋮----
m0 = res["matches"][0]
⋮----
def _sanitize_for_chat(self, text: str) -> str
⋮----
def sanitize_for_chat(text: str) -> str
⋮----
"""
    Bridge-level leak elimination: delegates to canonical orchestrator sanitizer
    and runs secret redaction before emitting assistant messages to the HUD.
    """
⋮----
cleaned = sanitize_assistant_output(text)
⋮----
cleaned = redact_secrets(cleaned)
⋮----
class OverlayState(_enum.Enum)
⋮----
"""Enum of the five ring states — single source of truth for state values."""
⋮----
IDLE = "idle"
LISTENING = "listening"
THINKING = "thinking"
SPEAKING = "speaking"
ERROR = "error"
⋮----
@lru_cache(maxsize=1)
def get_overlay_integration() -> OverlayIntegration
⋮----
"""Get or create the OverlayIntegration singleton."""
````

## File: nexus_brain/orchestrator.py
````python
"""
NEXUS AI v4.0 — Three-Tier LangGraph ReAct Agent with Groq.
Hardware: Intel i3 7th Gen · 12GB RAM · Groq API

Three-tier routing:
  1. CHAT_ONLY: Greetings/small talk → Response AI only, no tools, no memory
  2. DETERMINISTIC: Known commands (open app, etc.) → Direct tool call, no LLM
  3. PLANNER: Everything else → Full ReAct loop with planner LLM
"""
⋮----
logger = logging.getLogger("nexus.orchestrator")
⋮----
_TOOL_LEAK_TOKEN_RE = re.compile(
⋮----
def contains_tool_leak(text: str) -> bool
⋮----
"""Return True if *text* contains internal tool JSON, XML tags, or ReAct scaffolding."""
⋮----
def sanitize_assistant_output(text: str) -> str
⋮----
"""
    Canonical UI-boundary sanitizer (Rule #3 / P1.7): strip `<think>`, `<tool_call>`,
    `<function=...>`, fenced tool blocks, ReAct Thought/Action/Observation lines,
    and standalone raw JSON tool payloads before any text reaches the user surface.
    """
⋮----
cleaned = text
⋮----
cleaned = pat.sub("", cleaned)
⋮----
cleaned = re.sub(
⋮----
kept_lines: List[str] = []
⋮----
stripped = line.strip()
⋮----
parsed = json.loads(stripped)
⋮----
cleaned = "\n".join(kept_lines).strip()
⋮----
parsed_all = json.loads(cleaned)
⋮----
cleaned = str(parsed_all["final"]).strip()
⋮----
# ─── Routing Tier Enum ────────────────────────────────────────────────────────
⋮----
class RouteTier(str, Enum)
⋮----
CHAT_ONLY = "chat_only"  # Response AI only, streamed
DETERMINISTIC = "deterministic"  # Direct tool call, no LLM
PLANNER = "planner"  # Full ReAct loop
⋮----
# ─── Three-Tier Router ────────────────────────────────────────────────────────
⋮----
# Patterns that map directly to tools without LLM
DETERMINISTIC_PATTERNS: List[Tuple[str, str, Dict[str, Any]]] = [
⋮----
_COMPILED_DETERMINISTIC = [
⋮----
# Chat-only patterns (greetings, farewells, thanks, banter, jokes, casual chat — never hijack tool/research/task prompts)
CHAT_ONLY_PATTERNS = [
⋮----
_COMPILED_CHAT_ONLY = [re.compile(p, re.IGNORECASE) for p in CHAT_ONLY_PATTERNS]
⋮----
_WAKE_PREFIX_RE = re.compile(
⋮----
def _strip_wake_prefixes(user_input: str) -> str
⋮----
"""Strip one or more leading wake-word / filler prefixes (e.g. 'Hey Nexus. Hey Nexus ...')."""
text = (user_input or "").strip()
⋮----
updated = _WAKE_PREFIX_RE.sub("", text, count=1).strip()
⋮----
text = updated
⋮----
# Response AI system prompt (Chat-Only path)
RESPONSE_AI_SYSTEM_PROMPT = (
⋮----
"""Three-tier router: returns (tier, tool_name, tool_args) or (tier, None, None)."""
stripped = _strip_wake_prefixes(user_input)
⋮----
text = stripped.lower()
⋮----
# Tier 1: Chat-only (greetings, small talk)
⋮----
# Tier 2: Deterministic commands (direct tool mapping + ReflexRouter fast-path)
⋮----
match = pattern.search(text)
⋮----
args = dict(default_args)
⋮----
group_idx = int(value[1:])
⋮----
clauses = split_clauses(stripped)
reflex_hits = ReflexRouter().route(stripped)
# Allow deterministic path for a single clause, or for a multi-clause chain
# ONLY when every clause matched a reflex (ReflexRouter returns [] on any miss).
⋮----
hit = reflex_hits[0]
args = dict(hit.tool_args)
⋮----
# Multi-clause deterministic chain: package as a synthetic batch
packed = []
⋮----
# Tier 3: Planner (everything else)
⋮----
# ─── Tool Result Templates ──────────────────────────────────────────────────
⋮----
TOOL_SUCCESS_TEMPLATES = {
⋮----
TOOL_FAILURE_TEMPLATES = {
⋮----
# ─── System Prompt ────────────────────────────────────────────────────────────
⋮----
SYSTEM_PROMPT = (
⋮----
# ─── Agent Orchestrator ──────────────────────────────────────────────────────
⋮----
@dataclass
class AgentOrchestrator
⋮----
"""
    Simplified LangGraph ReAct agent orchestrator.

    Uses LangGraph's create_react_agent directly for reliable tool calling.
    The agent decides when to use tools based on the system prompt.
    """
⋮----
_settings: Any = field(default_factory=get_settings)
_audit_logger: Any = field(default_factory=get_audit_logger)
_agent_executor_val: Any = field(default=None, init=False, repr=False)
_planner_initialized: bool = field(default=False, init=False, repr=False)
_tool_executor: Any = field(default=None, init=False)
_llm_router: Any = field(default=None, init=False)
_output_queue: Optional[asyncio.Queue] = field(default=None, init=False)
_progress_queue: Optional[asyncio.Queue] = field(default=None, init=False)
_event_bus: Any = field(default_factory=get_event_bus)
_memory: Any = field(default=None, init=False)
⋮----
# Concurrency control
_run_lock: asyncio.Lock = field(default_factory=asyncio.Lock)
_max_concurrent_runs: int = 3
_active_runs: int = 0
⋮----
def __post_init__(self)
⋮----
def _build_runtime_identity_note(self) -> str
⋮----
"""Provide factual runtime context (active model & provider) without canned answers."""
info: Dict[str, Any] = {}
⋮----
res = self._llm_router.get_active_model_info(role="planner")
⋮----
info = res
⋮----
info = {}
active_model = info.get("active_model") or getattr(self._settings, "PLANNER_MODEL", "openai/gpt-oss-120b")
active_provider = info.get("active_provider") or ("groq" if os.environ.get("GROQ_API_KEY") or getattr(self._settings, "GROQ_API_KEY", None) else "ollama")
⋮----
def _wrap_tool_for_langgraph(self, tool_name: str, func: Any, registry: Any)
⋮----
"""Wrap any built-in/plugin tool as a compact StructuredTool routed via ToolRegistry."""
⋮----
orig_schema = func.args_schema
raw_desc = func.description or ""
⋮----
tmp = StructuredTool.from_function(func)
orig_schema = tmp.args_schema
raw_desc = tmp.description or ""
⋮----
raw_desc = raw_desc.split(" - ", 1)[1]
meta = registry.get_metadata(tool_name)
meta_desc = meta.description.strip() if (meta and meta.description) else ""
short_desc = (
⋮----
# Build a compact args_schema (keep field names, types, defaults; omit verbose prose)
compact_schema = orig_schema
v1_fields = getattr(orig_schema, "__fields__", None) if orig_schema is not None else None
v2_fields = getattr(orig_schema, "model_fields", None) if orig_schema is not None else None
⋮----
fields_def: Dict[str, Any] = {}
⋮----
ann = getattr(finfo, "outer_type_", None) or getattr(finfo, "type_", Any)
⋮----
compact_schema = create_model(f"{tool_name}_Args", **fields_def)
⋮----
fields_def = {}
⋮----
ann = finfo.annotation if finfo.annotation is not None else Any
⋮----
orchestrator_ref = self
⋮----
async def _arun(**kwargs) -> str
⋮----
req_id = getattr(orchestrator_ref, "_current_request_id", "react")
⋮----
t0 = time.perf_counter()
ok = False
out = ""
⋮----
out = await orchestrator_ref._tool_executor(tool_name, kwargs, False)
⋮----
out = await registry.execute(tool_name, kwargs, False)
⋮----
out = json.dumps({"success": False, "error": str(exc)})
⋮----
dur_ms = (time.perf_counter() - t0) * 1000
⋮----
def _sync_run(**kwargs) -> str
⋮----
def _init_agent(self)
⋮----
"""Wire fast runtime dependencies; defer heavy LangGraph/ChatGroq build until first planner turn."""
⋮----
registry = get_tool_registry()
⋮----
result = await registry.execute(tool_name, tool_input, is_ui)
⋮----
@property
    def _agent_executor(self) -> Any
⋮----
@_agent_executor.setter
    def _agent_executor(self, value: Any) -> None
⋮----
def _ensure_planner_agent(self) -> None
⋮----
"""Lazily build the LangGraph ChatGroq ReAct agent on first planner access."""
⋮----
groq_key = os.environ.get("GROQ_API_KEY") or getattr(
planner_model = getattr(get_settings(), "PLANNER_MODEL", None) or "openai/gpt-oss-120b"
⋮----
_CORE_PLANNER_TOOLS = (
all_names = registry.list_tools()
wrapped_tools = []
extra_names = []
⋮----
func = registry.get_tool(name)
⋮----
async def _run_specialized(name: str, args: Optional[Dict[str, Any]] = None) -> str
⋮----
payload = args or {}
⋮----
out = await orchestrator_ref._tool_executor(name, payload, False)
⋮----
out = await registry.execute(name, payload, False)
⋮----
def _run_specialized_sync(name: str, args: Optional[Dict[str, Any]] = None) -> str
⋮----
spec_schema = create_model("run_specialized_tool_Args", name=(str, ...), args=(Optional[Dict[str, Any]], None))
⋮----
safe_max_tok = self._llm_router._get_groq_max_tokens(planner_model, 1500)
⋮----
safe_max_tok = 1500
llm = ChatGroq(
⋮----
def set_tool_executor(self, executor)
⋮----
"""Set a custom tool executor (for testing)."""
⋮----
def set_tts_engine(self, engine) -> None
⋮----
"""Attach the shared TTS engine (the same instance the overlay uses)."""
⋮----
"""
        Run a complete agent cycle from input to response.
        """
cleaned_input = user_input.strip() if isinstance(user_input, str) else ""
tracer = get_tracer()
trace = tracer.start_request(input_type=input_type, user_input=cleaned_input)
request_id = trace.request_id
⋮----
err_msg = "Please provide a message or command."
state = make_initial_state(user_input="", session_id=request_id, input_type=input_type)
⋮----
# Emit user message event
⋮----
# Create initial state
working_memory = (
conversation_history = (
thread_id = (
⋮----
state = make_initial_state(
⋮----
# 3-Tier Fast Routing: Chat-Only -> Deterministic/Reflex -> Full ReAct Planner
⋮----
result = await self._run_chat_only_path(state, request_id, tracer)
⋮----
result = await self._run_deterministic_path(
⋮----
result = await self._run_planner_path(state, request_id, tracer, cleaned_input)
⋮----
# Fire-and-forget durable fact extraction for meaningful non-deterministic turns
⋮----
final_txt = str(state.get("final_response") or "").strip()
⋮----
# ── Helper Methods ──────────────────────────────────────────────────────
⋮----
def _local_clock_response(self, tool_args: Optional[Dict[str, Any]] = None) -> str
⋮----
"""Fast local time/date response (no tools, no LLM)."""
args = dict(tool_args or {})
mode = str(args.get("mode") or "time").lower()
⋮----
now = datetime.now()
⋮----
def _build_persistent_memory_block(self, query: str, max_tokens: int = 250) -> str
⋮----
"""
        Load a compact persistent memory snippet (capped at ~250 tokens) from
        UserProfileStore (`recall` + `USER.md`) and KnowledgeGraphMemory search hits.
        """
sections: List[str] = []
⋮----
profile = get_user_profile()
facts = profile.recall(limit=8)
⋮----
md_text = (profile.read_profile() or "").strip()
⋮----
md_lines = [
⋮----
q_terms = [w for w in re.findall(r"[A-Za-z0-9_]{3,}", query or "") if len(w) >= 3]
⋮----
kg = get_knowledge_graph()
hits: List[str] = []
seen_ids = set()
⋮----
eid = item.get("key") or item.get("entity_id")
⋮----
meta = item.get("metadata") or {}
name = meta.get("name") or item.get("name") or eid
etype = meta.get("entity_type") or item.get("entity_type") or "concept"
summary = item.get("content") or (item.get("properties") or {}).get("content") or ""
label = f"{name} ({etype})"
⋮----
block = "\n".join(sections)
max_chars = max(200, int(max_tokens) * 4)
⋮----
block = block[: max_chars - 3].rstrip() + "..."
⋮----
def _schedule_fact_extraction(self, user_input: str, final_response: str) -> None
⋮----
"""Fire non-blocking durable fact extraction after response/TTS start."""
⋮----
loop = asyncio.get_running_loop()
⋮----
async def _extract_and_store_facts(self, user_input: str, final_response: str) -> None
⋮----
"""Extract durable non-secret user facts in background and store in UserProfileStore."""
⋮----
facts = await FactExtractor().extract_async(user_input, final_response)
⋮----
"""Fast path: stream response AI + sentence-streaming TTS with persistent memory."""
⋮----
user_msg = str(state.get("user_input", "")).strip()
⋮----
memory_block = self._build_persistent_memory_block(user_msg, max_tokens=250)
system_prompt = (
⋮----
messages = [
⋮----
first_token = True
full_content = ""
sentence_buf = ""
engine = getattr(self, "_tts_engine", None) or get_tts_engine()
⋮----
tts_stream_gen = 0
⋮----
candidate_gen = engine.begin_sentence_stream()
⋮----
tts_stream_gen = candidate_gen
enqueued_any_tts = False
stream_ended = False
stream_failed = False
⋮----
is_first_emit = first_token
⋮----
first_token = False
⋮----
clean_sent = sanitize_assistant_output(
⋮----
enqueued_any_tts = True
⋮----
stream_failed = True
⋮----
clean_final = sanitize_assistant_output(
⋮----
tail_clean = sanitize_assistant_output(
⋮----
stream_ended = True
⋮----
# Update state
⋮----
"""Execute a known command (or multi-clause deterministic chain) without LLM."""
# Multi-clause chain: execute sequentially with 0 LLM calls.
⋮----
steps = list((tool_args or {}).get("steps") or [])
⋮----
results = []
opened_app = False
⋮----
s_tool = str(step.get("tool_name") or "")
s_args = dict(step.get("tool_args") or {})
# Smart settle delay: after opening an app, give the window a moment
# before sending hotkeys/typing to it.
⋮----
mode = str((s_args or {}).get("mode") or "time").lower()
txt = self._local_clock_response({"mode": mode})
class _R: success=True; result=txt; error=None; verified=True
res = _R()
⋮----
res = await self._execute_tool_verified(request_id, s_tool, s_args)
ok = bool(getattr(res, "success", False))
⋮----
opened_app = True
# small extra settle for freshly launched app window focus
⋮----
# stop chain on failure; report clearly
⋮----
all_ok = all(r["ok"] for r in results) and len(results) == len(steps)
# Build one concise combined reply (spoken after execution)
⋮----
names = []
⋮----
t = s.get("tool_name")
a = s.get("tool_args") or {}
⋮----
n = a.get("name") or a.get("app_name") or "app"
⋮----
n = urlparse(n.replace("__url__", "", 1)).netloc or "site"
⋮----
n = "site"
⋮----
k = str(a.get("text", "")).lower()
⋮----
txt = str(a.get("text", ""))
⋮----
seen = set(); compact = []
⋮----
response = "Done - " + ", then ".join(compact[:4]) + "."
⋮----
response = "Done."
⋮----
failed = next((r for r in results if not r["ok"]), None)
⋮----
response = f"I handled part of that, but {failed['tool']} failed{': ' + str(failed.get('error')) if failed.get('error') else ''}."
⋮----
response = "I couldn't finish that chain."
⋮----
response = sanitize_assistant_output(response) or "Done."
⋮----
# Speak AFTER chain execution (non-blocking so audio never delays execution)
⋮----
# Handle locally (no registry tool)
mode = str((tool_args or {}).get("mode") or "time").lower()
⋮----
result = _R()
⋮----
result = await self._execute_tool_verified(request_id, tool_name, tool_args)
⋮----
response = self._local_clock_response(tool_args)
⋮----
response = format_fast_reply(tool_name, tool_args, result.result)
⋮----
tmpl = TOOL_SUCCESS_TEMPLATES.get(tool_name, "Done.")
⋮----
response = tmpl.format(
⋮----
response = f"Done. {result.result or ''}".strip()
⋮----
tmpl = TOOL_FAILURE_TEMPLATES.get(tool_name, "Error: {error}")
⋮----
response = f"Error: {result.error}"
⋮----
"""Execute tool and verify effect (for deterministic path)."""
start = time.perf_counter()
⋮----
output = await self._tool_executor(tool_name, tool_args, False)
⋮----
parsed: Any = None
⋮----
parsed = output
⋮----
parsed = json.loads(output)
⋮----
parsed = None
⋮----
success = bool(ok_out)
result_data = parsed.get("result", parsed.get("error", output))
verified = bool(parsed.get("verified", False))
verification_detail = parsed.get("verification_detail", "")
error_out = parsed.get("error") or err_msg if not success else None
⋮----
result_data = output
verified = False
verification_detail = ""
error_out = err_msg if not success else None
⋮----
duration_ms = (time.perf_counter() - start) * 1000
⋮----
async def _speak_response(self, text: str) -> None
⋮----
"""Speak every assistant reply out loud (non-blocking)."""
⋮----
spoken = await engine.say(text.strip())
⋮----
"""Full ReAct loop with cloud >27B planner LLM, falling back to offline ReAct only when offline."""
⋮----
# If internet went down after startup, route to offline ReAct loop (Ollama)
⋮----
is_online = await asyncio.to_thread(self._llm_router._is_online_fast)
⋮----
last_emitted = ""
⋮----
llm_calls = 0
⋮----
mem_block = self._build_persistent_memory_block(user_input, max_tokens=250).strip()
turn_text = f"{mem_block}\n\nUser request: {user_input}" if mem_block else user_input
planner_input = [("user", turn_text)]
⋮----
use_messages_mode = hasattr(self._agent_executor, "get_graph")
chosen_mode = "messages" if use_messages_mode else "values"
⋮----
delta = ""
⋮----
msg_type = getattr(msg_chunk, "type", "")
⋮----
token_txt = str(getattr(msg_chunk, "content", "") or "")
⋮----
delta = token_txt
⋮----
messages = chunk.get("messages", [])
⋮----
last_msg = messages[-1]
msg_type = getattr(last_msg, "type", None)
# Skip user echo, tool outputs, system msgs, and intermediate tool-calling turns
⋮----
content = str(last_msg.content)
⋮----
delta = content[len(last_emitted):] if content.startswith(last_emitted) else content
last_emitted = content
full_content = content
⋮----
# Compatibility for SimpleNamespace chunks in unit tests
delta = content
⋮----
full_content = "Task completed."
full_content = sanitize_assistant_output(
⋮----
"""Local-first multi-step ReAct tool-calling loop using LLMRouter + ToolRegistry."""
⋮----
guard = LoopGuard()
summarizer = get_conversation_summarizer()
⋮----
top_k = load_runtime_spec().tools_and_memory.tools.retrieval_top_k
⋮----
top_k = 6
tools_prompt = registry.format_for_prompt(query=user_input, top_k=top_k)
⋮----
memory_block = self._build_persistent_memory_block(user_input, max_tokens=250)
sys_prompt = (
⋮----
messages: List[Dict[str, str]] = [
⋮----
final_answer = ""
nudged = False
used_tools: List[str] = []
synthesis_count = 0
MAX_SYNTHESIS_DEPTH = 3
⋮----
windowed = guard.compress_context(
⋮----
resp = await self._llm_router.generate(
⋮----
raw = (getattr(resp, "content", "") or "").strip()
⋮----
err = getattr(resp, "error", None) or "No LLM backend available."
final_answer = f"I couldn't reach a local or cloud model ({err})."
⋮----
parsed = self._extract_json_action(raw)
⋮----
text_calls = self._extract_text_tool_calls(raw)
⋮----
parsed = text_calls[0]
⋮----
# OpenUltron pattern: if model announces intent ("Let me...") without calling a tool, nudge once.
clean_raw = self._scrub_model_identity_leaks(raw, user_input)
⋮----
nudged = True
⋮----
final_answer = clean_raw
⋮----
final_answer = self._scrub_model_identity_leaks(str(parsed["final"]).strip(), user_input) or "Task completed."
⋮----
tool_name = str(parsed.get("tool", "")).strip()
⋮----
tool_name = "python_interpreter"
tool_args = parsed.get("args") or {}
⋮----
tool_args = {}
⋮----
final_answer = sanitize_assistant_output(self._scrub_model_identity_leaks(raw, user_input))
⋮----
verdict = guard.check_call(tool_name, json.dumps(tool_args, sort_keys=True))
⋮----
tool_out = ""
⋮----
tool_out = await self._tool_executor(tool_name, tool_args, False)
⋮----
tool_out = await registry.execute(tool_name, tool_args, False)
⋮----
tool_out = json.dumps({"success": False, "error": str(exc)})
⋮----
obs = json.dumps(tool_out) if isinstance(tool_out, dict) else str(tool_out)
⋮----
parsed_out = json.loads(obs)
⋮----
parsed_out = None
err_str = str(parsed_out.get("error") or obs) if isinstance(parsed_out, dict) else obs
⋮----
obs = f"[LoopGuard warning: {verdict.reason}]\n{obs}"
⋮----
final_answer = "Task completed."
⋮----
final_answer = sanitize_assistant_output(
⋮----
# Record lightweight strategy lesson into AdaptivePlaybook when multi-step tool run completes
⋮----
@staticmethod
    def _extract_text_tool_calls(raw: str) -> List[Dict[str, Any]]
⋮----
"""
        Parse XML-like tool calls emitted in text by some open-weight models (OpenUltron pattern):
        `<tool_call><function=name><parameter=k>v</parameter></function></tool_call>`.
        """
fn_re = re.compile(r"<function=([\w.-]+)>(.*?)</function>", re.S)
param_re = re.compile(r"<parameter=([\w.-]+)>(.*?)</parameter>", re.S)
⋮----
def _coerce(val: str) -> Any
⋮----
s = val.strip()
low = s.lower()
⋮----
out: List[Dict[str, Any]] = []
⋮----
args = {k: _coerce(v) for k, v in param_re.findall(body)}
⋮----
@staticmethod
    def _scrub_model_identity_leaks(text: str, user_input: str = "") -> str
⋮----
"""
        Strip <think> chains and prevent hallucinated third-party identity claims
        (Alibaba / Tongyi Lab / Nemotron / Qwen) unless the user specifically asked
        about the underlying model ID.
        """
⋮----
cleaned = re.sub(r"<think>[\s\S]*?(?:</think>|$)", "", text).strip()
asked_model = bool(
⋮----
@staticmethod
    def _extract_json_action(raw: str) -> Optional[Dict[str, Any]]
⋮----
"""Extract a JSON action object from raw LLM output (supports markdown fences)."""
text = raw.strip()
⋮----
lines = text.splitlines()
lines = [ln for ln in lines if not ln.strip().startswith("```")]
text = "\n".join(lines).strip()
⋮----
obj = json.loads(text)
⋮----
match = re.search(r"\{.*\}", text, re.DOTALL)
⋮----
obj = json.loads(match.group(0))
⋮----
# ─── Singleton Accessor ──────────────────────────────────────────────────────
⋮----
_agent_orchestrator_instance: Optional[AgentOrchestrator] = None
⋮----
def get_orchestrator() -> AgentOrchestrator
⋮----
_agent_orchestrator_instance = AgentOrchestrator()
⋮----
def reset_orchestrator()
⋮----
_agent_orchestrator_instance = None
````
