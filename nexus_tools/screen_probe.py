"""
NEXUS AI v4.0 — Windows UI Automation Screen Probe & Sensitive-Field Guard
Inspired by potlakai/nus-desktop (companion/src/win/probe.ps1 & guide/sensitive.js).

Inspects the active foreground window and its interactive UI controls without
screenshots, while locally refusing password/PIN/CVV/OTP/card fields.

Upgrade #4: Persistent COM STA UIA worker, Set-of-Mark, grounding lock, cursor-free automation.
"""

from __future__ import annotations

import json
import logging
import re
import subprocess
import sys
import threading
import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

from nexus_tools.uia_worker import (
    uia_get_foreground_window,
    uia_list_controls,
    uia_find_control,
    uia_invoke_control,
    uia_set_value,
)

__all__ = [
    "uia_find_control",
    "uia_invoke_control",
    "uia_set_value",
]

_SENSITIVE_RE = re.compile(
    r"\b(password|passcode|passwd|pwd|pin|cvv|cvc|ssn|passport|otp)\b"
    r"|\b(?:card|credit|debit|account|routing|social security|national id|government id|tax id)\s*(?:number|no|num)?\b"
    r"|\b(?:security|verification|one time)\s*code\b",
    re.I,
)

# ─── Set-of-Mark caches (thread-safe) ────────────────────────────────────────

@dataclass
class MarkCache:
    """Thread-safe cache for Set-of-Mark data."""
    mark_map: Dict[int, Dict[str, Any]] = field(default_factory=dict)
    timestamp: float = 0.0
    foreground_hwnd: int = 0
    uia_controls: List[Dict[str, Any]] = field(default_factory=list)
    ocr_boxes: List[Dict[str, Any]] = field(default_factory=list)
    _lock: threading.RLock = field(default_factory=threading.RLock)

_MARK_CACHE = MarkCache()

# Active GeminiLiveSession reference for video push
_ACTIVE_LIVE_SESSION = None


def apply_privacy_masks(image, *, excluded_apps=None, target_hwnd=None, target_app_masking=True):
    """Black out excluded applications and, optionally, pixels outside the target app."""
    if image is None:
        return image
    try:
        from PIL import Image, ImageDraw
        import numpy as np

        pil_image = image if isinstance(image, Image.Image) else Image.fromarray(np.asarray(image))
        result = pil_image.copy().convert("RGB")
        draw = ImageDraw.Draw(result)
        if excluded_apps is None:
            try:
                from nexus_config.runtime_spec import load_runtime_spec
                spec = load_runtime_spec()
                excluded_apps = spec.privacy.excluded_apps
                target_app_masking = spec.privacy.target_app_masking
            except Exception:
                excluded_apps = ["1password", "bitwarden", "keepass", "keepassxc", "authy"]
        excluded = {str(name).strip().lower() for name in (excluded_apps or [
            "1password", "bitwarden", "keepass", "keepassxc", "authy"
        ])}

        if sys.platform == "win32":
            try:
                import ctypes
                import psutil
                user32 = ctypes.windll.user32

                def enum_handler(hwnd, _):
                    try:
                        if not user32.IsWindowVisible(hwnd):
                            return True
                        pid = ctypes.c_ulong()
                        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
                        proc = psutil.Process(pid.value)
                        name = (proc.name() or "").lower()
                        rect = ctypes.wintypes.RECT()
                        if user32.GetWindowRect(hwnd, ctypes.byref(rect)):
                            left, top, right, bottom = rect.left, rect.top, rect.right, rect.bottom
                            if any(token in name for token in excluded):
                                draw.rectangle((left, top, right, bottom), fill="black")
                    except Exception:
                        pass
                    return True

                enum_proc = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)(enum_handler)
                user32.EnumWindows(enum_proc, None)
            except Exception:
                pass

        if target_hwnd is not None and target_app_masking:
            try:
                import ctypes
                rect = ctypes.wintypes.RECT()
                if ctypes.windll.user32.GetWindowRect(int(target_hwnd), ctypes.byref(rect)):
                    draw.rectangle((0, 0, result.width, result.height), fill="black")
                    draw.rectangle((rect.left, rect.top, rect.right, rect.bottom), fill=None, outline=None)
                    # Reconstruct the outside crop by filling the original inside target region.
                    original = pil_image.copy().convert("RGB")
                    x0, y0 = max(0, rect.left), max(0, rect.top)
                    x1, y1 = min(result.width, rect.right), min(result.height, rect.bottom)
                    result.paste(original.crop((x0, y0, x1, y1)), (x0, y0))
            except Exception:
                pass

        return result if isinstance(image, Image.Image) else np.asarray(result)
    except Exception:
        return image


def set_active_live_session(session) -> None:
    """Register active GeminiLiveSession for annotated frame push."""
    global _ACTIVE_LIVE_SESSION
    _ACTIVE_LIVE_SESSION = session


def is_sensitive_element(element: Dict[str, Any]) -> bool:
    """Locally refuse password/sensitive fields before any model sees them."""
    if not element:
        return False
    if element.get("isPassword") is True or element.get("sensitive") is True:
        return True
    ctype = str(element.get("type", "")).lower()
    if ctype and ctype not in ("edit", "combobox", "textbox", "password"):
        return False
    raw = " ".join(
        str(element.get(k, "") or "") for k in ("name", "label", "automationId")
    )
    normalized = re.sub(r"([a-z])([A-Z])", r"\1 \2", raw).replace("_", " ").replace("-", " ")
    return bool(_SENSITIVE_RE.search(normalized))


_PS_FOREGROUND = r"""
$ErrorActionPreference = 'Stop'
Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;
using System.Text;
public static class NxWin {
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll", CharSet=CharSet.Unicode)] public static extern int GetWindowTextW(IntPtr h, StringBuilder s, int n);
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
  public static string Title(IntPtr h) { var sb = new StringBuilder(512); GetWindowTextW(h, sb, 512); return sb.ToString(); }
  public static uint Pid(IntPtr h) { uint p; GetWindowThreadProcessId(h, out p); return p; }
}
"@
$h = [NxWin]::GetForegroundWindow()
$pidVal = [NxWin]::Pid($h)
$proc = (Get-Process -Id $pidVal -ErrorAction SilentlyContinue).ProcessName
@{ hwnd = $h.ToInt64(); pid = $pidVal; process = $proc; title = [NxWin]::Title($h) } | ConvertTo-Json -Compress
"""


def get_foreground_window() -> Dict[str, Any]:
    """Get foreground window via UIA worker (with PowerShell fallback)."""
    if sys.platform != "win32":
        return {"error": "UI Automation probe is Windows-only"}
    try:
        return uia_get_foreground_window()
    except Exception as e:
        logger = logging.getLogger("nexus.screen_probe")
        logger.warning(f"UIAWorker get_foreground_window failed, falling back to PowerShell: {e}")
        creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        res = subprocess.run(
            ["powershell", "-NoProfile", "-Command", _PS_FOREGROUND],
            capture_output=True,
            text=True,
            timeout=5,
            creationflags=creationflags,
        )
        if res.returncode != 0 or not res.stdout.strip():
            return {"error": res.stderr.strip() or "Failed to query foreground window"}
        return json.loads(res.stdout.strip())


def list_foreground_controls(max_items: int = 60, include_text: bool = False) -> Dict[str, Any]:
    """List interactive UIA controls via UIA worker (with PowerShell fallback)."""
    if sys.platform != "win32":
        return {"error": "UI Automation probe is Windows-only", "controls": []}
    max_items = max(1, min(int(max_items), 150))
    try:
        return uia_list_controls(hwnd=None, max_items=max_items, include_text=include_text)
    except Exception as e:
        logger = logging.getLogger("nexus.screen_probe")
        logger.warning(f"UIAWorker list_controls failed, falling back to PowerShell: {e}")
        include_text_flag = 1 if include_text else 0
        ps = rf"""
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes
$AE = [System.Windows.Automation.AutomationElement]
$VP = [System.Windows.Automation.ValuePattern]::Pattern
$walker = [System.Windows.Automation.TreeWalker]::ControlViewWalker
$root = $AE::FocusedElement
if ($null -eq $root) {{ $root = $AE::RootElement }}
$fg = $root
while ($fg -ne $null -and $fg -ne $AE::RootElement) {{
  $parent = $walker.GetParent($fg)
  if ($parent -eq $AE::RootElement) {{ break }}
  $fg = $parent
}}
$q = New-Object System.Collections.Queue
$q.Enqueue($fg)
$out = @()
$interactive = @{{'Button'=1;'MenuItem'=1;'TabItem'=1;'Hyperlink'=1;'Edit'=1;'ComboBox'=1;'CheckBox'=1;'RadioButton'=1;'ListItem'=1;'Document'=1}}
if ({include_text_flag} -eq 1) {{ $interactive['Text'] = 1 }}
while ($q.Count -gt 0 -and $out.Count -lt {max_items}) {{
  $el = $q.Dequeue()
  try {{
    $ct = $el.Current.ControlType.ProgrammaticName -replace '^ControlType\.', ''
    $nm = $el.Current.Name
    $aid = $el.Current.AutomationId
    $pwd = $el.Current.IsPassword
    $rect = $el.Current.BoundingRectangle
    if ($interactive.ContainsKey($ct) -and ($nm -or $aid)) {{
      $item = @{{ type = $ct; name = $nm; automationId = $aid; isPassword = $pwd }}
      if (-not [double]::IsInfinity($rect.Width) -and $rect.Width -gt 0 -and $rect.Height -gt 0) {{
        $item['x'] = [int][Math]::Round($rect.X)
        $item['y'] = [int][Math]::Round($rect.Y)
        $item['width'] = [int][Math]::Round($rect.Width)
        $item['height'] = [int][Math]::Round($rect.Height)
        $item['cx'] = [int][Math]::Round($rect.X + $rect.Width / 2.0)
        $item['cy'] = [int][Math]::Round($rect.Y + $rect.Height / 2.0)
      }}
      if (-not $pwd -and ($ct -eq 'Edit' -or $ct -eq 'ComboBox')) {{
        $patObj = $null
        if ($el.TryGetCurrentPattern($VP, [ref]$patObj)) {{
          $val = [string]$patObj.Current.Value
          if ($val) {{
            if ($val.Length -gt 160) {{ $val = $val.Substring(0, 160) }}
            $item['value'] = $val
          }}
        }}
      }}
      $out += $item
    }}
    $child = $walker.GetFirstChild($el)
    while ($child -ne $null) {{
      $q.Enqueue($child)
      $child = $walker.GetNextSibling($child)
    }}
  }} catch {{}}
}}
$out | ConvertTo-Json -Compress
"""
        creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        res = subprocess.run(
            ["powershell", "-NoProfile", "-Command", ps],
            capture_output=True,
            text=True,
            timeout=8,
            creationflags=creationflags,
        )
        if res.returncode != 0:
            return {"error": res.stderr.strip() or "UIA query failed", "controls": []}
        raw = res.stdout.strip()
        items: List[Dict[str, Any]] = []
        if raw:
            parsed = json.loads(raw)
            if isinstance(parsed, dict):
                parsed = [parsed]
            for el in parsed:
                if is_sensitive_element(el):
                    redacted = {"type": el.get("type"), "name": "[REDACTED:sensitive]", "sensitive": True}
                    if "cx" in el and "cy" in el:
                        redacted["cx"] = el["cx"]
                        redacted["cy"] = el["cy"]
                    items.append(redacted)
                else:
                    items.append(el)
        return {"controls": items, "count": len(items)}


_PS_OCR = r"""
param([string]$ImgPath, [int]$WithWords = 0)
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.Encoding]::UTF8
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$null = [Windows.Storage.StorageFile, Windows.Storage, ContentType = WindowsRuntime]
$null = [Windows.Media.Ocr.OcrEngine, Windows.Foundation, ContentType = WindowsRuntime]
$null = [Windows.Graphics.Imaging.BitmapDecoder, Windows.Graphics, ContentType = WindowsRuntime]
$asTask = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
  $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1'
})[0]
function AwaitOp($op, [Type]$type) {
  $task = $asTask.MakeGenericMethod($type).Invoke($null, @($op))
  $task.Wait(-1) | Out-Null
  $task.Result
}
$file = AwaitOp ([Windows.Storage.StorageFile]::GetFileFromPathAsync($ImgPath)) ([Windows.Storage.StorageFile])
$stream = AwaitOp ($file.OpenAsync([Windows.Storage.FileAccessMode]::Read)) ([Windows.Storage.Streams.IRandomAccessStream])
$decoder = AwaitOp ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
$bitmap = AwaitOp ($decoder.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
$engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages()
if ($null -eq $engine) { Write-Error 'No Windows OCR language pack installed'; exit 2 }
$ocr = AwaitOp ($engine.RecognizeAsync($bitmap)) ([Windows.Media.Ocr.OcrResult])
$words = @()
if ($WithWords -eq 1) {
  foreach ($line in $ocr.Lines) {
    foreach ($w in $line.Words) {
      $r = $w.BoundingRect
      $words += @{ text = [string]$w.Text; x = [int][Math]::Round($r.X); y = [int][Math]::Round($r.Y); w = [int][Math]::Round($r.Width); h = [int][Math]::Round($r.Height) }
    }
  }
}
$stream.Dispose()
@{ width = [int]$bitmap.PixelWidth; height = [int]$bitmap.PixelHeight; text = [string]$ocr.Text; words = $words } | ConvertTo-Json -Compress -Depth 4
"""


def ocr_screen_image(image_path: str = "", with_words: bool = False) -> Dict[str, Any]:
    """Run local zero-cost Windows.Media.Ocr on an image or fresh desktop capture."""
    if sys.platform != "win32":
        return {"error": "Windows OCR is Windows-only"}
    import os
    import tempfile
    from nexus_tools.security_guard import redact_secrets, wrap_untrusted

    temp_file = ""
    target = (image_path or "").strip()
    try:
        if not target:
            from PIL import ImageGrab

            fd, temp_file = tempfile.mkstemp(prefix="nexus_ocr_", suffix=".png")
            os.close(fd)
            img = ImageGrab.grab()
            img.save(temp_file)
            target = temp_file

        if not os.path.exists(target):
            return {"error": f"Image not found: {target}"}

        fd_ps, ps_file = tempfile.mkstemp(prefix="nexus_ocr_", suffix=".ps1")
        os.close(fd_ps)
        try:
            with open(ps_file, "w", encoding="utf-8") as f:
                f.write(_PS_OCR)
            creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
            res = subprocess.run(
                [
                    "powershell",
                    "-NoProfile",
                    "-ExecutionPolicy",
                    "Bypass",
                    "-File",
                    ps_file,
                    "-ImgPath",
                    os.path.abspath(target),
                    "-WithWords",
                    "1" if with_words else "0",
                ],
                capture_output=True,
                text=True,
                timeout=12,
                creationflags=creationflags,
            )
        finally:
            if os.path.exists(ps_file):
                os.remove(ps_file)

        if res.returncode != 0 or not res.stdout.strip():
            return {"error": res.stderr.strip() or "Windows OCR failed"}
        data = json.loads(res.stdout.strip())
        safe_text = redact_secrets(data.get("text", ""))
        data["raw_text_untrusted"] = wrap_untrusted("screen ocr", safe_text)
        data["text"] = safe_text
        return data
    finally:
        if temp_file and os.path.exists(temp_file):
            os.remove(temp_file)


def find_text_on_screen(query: str, image_path: str = "") -> Dict[str, Any]:
    """Locate visible text on screen via Windows OCR and return clickable (cx, cy) coordinates."""
    q = (query or "").strip()
    if not q:
        return {"error": "query is required", "matches": []}
    ocr = ocr_screen_image(image_path=image_path, with_words=True)
    if "error" in ocr:
        return {"error": ocr["error"], "matches": []}

    words = ocr.get("words") or []
    q_tokens = [t.lower() for t in q.split() if t.strip()]
    matches: List[Dict[str, Any]] = []
    if not q_tokens:
        return {"matches": [], "count": 0}

    n = len(q_tokens)
    for i in range(len(words)):
        w0 = str(words[i].get("text", "")).lower()
        # Single-token substring match when query is one word
        if n == 1 and q_tokens[0] in w0:
            w = words[i]
            matches.append({
                "text": w.get("text", ""),
                "x": w["x"],
                "y": w["y"],
                "w": w["w"],
                "h": w["h"],
                "cx": w["x"] + w["w"] // 2,
                "cy": w["y"] + w["h"] // 2,
            })
        elif n > 1 and i + n <= len(words):
            window = words[i : i + n]
            if all(q_tokens[k] in str(window[k].get("text", "")).lower() for k in range(n)):
                x1 = min(item["x"] for item in window)
                y1 = min(item["y"] for item in window)
                x2 = max(item["x"] + item["w"] for item in window)
                y2 = max(item["y"] + item["h"] for item in window)
                matches.append({
                    "text": " ".join(str(item.get("text", "")) for item in window),
                    "x": x1,
                    "y": y1,
                    "w": x2 - x1,
                    "h": y2 - y1,
                    "cx": (x1 + x2) // 2,
                    "cy": (y1 + y2) // 2,
                })

    return {
        "query": q,
        "matches": matches[:20],
        "count": len(matches),
        "screen_width": ocr.get("width"),
        "screen_height": ocr.get("height"),
    }


def check_vision_egress(
    target_provider: str = "ollama",
    target_url: str = "",
    policy: Optional[str] = None,
    has_image_payload: bool = True,
) -> Dict[str, Any]:
    """Enforce the Vision Privacy Gate before any screenshot leaves localhost."""
    from nexus_tools.security_guard import evaluate_vision_privacy

    decision = evaluate_vision_privacy(
        has_image_payload,
        target_provider=target_provider,
        target_url=target_url,
        policy=policy,
    )
    return {
        "allowed": decision.allowed,
        "action": decision.action,
        "is_local_target": decision.is_local_target,
        "target_provider": decision.target_provider,
        "local_vision_model": decision.local_vision_model,
        "warning": decision.warning,
        "reason": decision.reason,
    }


def see_screen(
    max_items: int = 50,
    include_ocr: bool = True,
    with_words: bool = False,
    include_text: bool = True,
    target_provider: str = "ollama",
    target_url: str = "",
    privacy_policy: Optional[str] = None,
) -> Dict[str, Any]:
    """Capture a structured screen snapshot after enforcing the Vision Privacy Gate."""
    from nexus_tools.security_guard import redact_secrets

    gate = check_vision_egress(
        target_provider=target_provider,
        target_url=target_url,
        policy=privacy_policy,
        has_image_payload=True,
    )
    if not gate["allowed"]:
        return {
            "blocked": True,
            "error": gate["reason"],
            "vision_privacy": gate,
        }

    fg = get_foreground_window()
    if isinstance(fg, dict) and fg.get("title"):
        fg["title"] = redact_secrets(str(fg["title"]))
    ctrls = list_foreground_controls(max_items=max_items, include_text=include_text)
    snapshot: Dict[str, Any] = {
        "foreground": fg,
        "controls": ctrls.get("controls", []),
        "controls_count": ctrls.get("count", 0),
        "vision_privacy": gate,
    }
    if gate.get("warning"):
        snapshot["vision_privacy_warning"] = gate["warning"]
    if ctrls.get("error"):
        snapshot["controls_error"] = ctrls["error"]

    if include_ocr:
        ocr = ocr_screen_image(with_words=with_words)
        if "error" in ocr:
            snapshot["ocr_error"] = ocr["error"]
        else:
            snapshot["screen_size"] = {"width": ocr.get("width"), "height": ocr.get("height")}
            snapshot["ocr_text"] = (ocr.get("text") or "")[:4000]
            if with_words:
                snapshot["words"] = (ocr.get("words") or [])[:120]

    return snapshot


# ─── Win32 Focus, App Window Lookup & Real Input (from OpenUltron desktop_control) ─

_HWND_CACHE: Dict[str, int] = {}
_APP_EXE_ALIASES: Dict[str, str] = {
    "edge": "msedge",
    "microsoft edge": "msedge",
    "chrome": "chrome",
    "google chrome": "chrome",
    "file explorer": "explorer",
    "explorer": "explorer",
    "files": "explorer",
    "settings": "systemsettings",
    "vs code": "code",
    "vscode": "code",
    "visual studio code": "code",
    "calculator": "calculatorapp",
    "calc": "calculatorapp",
    "notepad": "notepad",
    "terminal": "windowsterminal",
}


def focus_window_handle(hwnd: int) -> bool:
    """
    Reliably bring a window to foreground on Windows using AttachThreadInput
    (bypasses Windows foreground-lock restriction cleanly), with Alt-tap fallback.
    """
    if sys.platform != "win32" or not hwnd:
        return False
    import ctypes
    import time

    user32 = ctypes.windll.user32
    kernel32 = ctypes.windll.kernel32
    if user32.IsIconic(hwnd):
        user32.ShowWindow(hwnd, 9)  # SW_RESTORE
    fg = user32.GetForegroundWindow()
    if fg == hwnd:
        return True

    me = kernel32.GetCurrentThreadId()
    fg_thread = user32.GetWindowThreadProcessId(fg, None) if fg else 0
    target_thread = user32.GetWindowThreadProcessId(hwnd, None)
    attached = [t for t in {fg_thread, target_thread} if t and t != me]
    for t in attached:
        user32.AttachThreadInput(me, t, True)
    try:
        user32.BringWindowToTop(hwnd)
        user32.SetForegroundWindow(hwnd)
        user32.SetFocus(hwnd)
    finally:
        for t in attached:
            user32.AttachThreadInput(me, t, False)

    time.sleep(0.12)
    if user32.GetForegroundWindow() != hwnd:
        user32.keybd_event(0x12, 0, 0, 0)
        user32.keybd_event(0x12, 0, 2, 0)
        user32.SetForegroundWindow(hwnd)
        time.sleep(0.12)
    return user32.GetForegroundWindow() == hwnd


def find_window_by_app(app: str) -> Optional[int]:
    """Find top-level visible HWND matching app process name or window title."""
    if sys.platform != "win32":
        return None
    want = (app or "").lower().strip().removesuffix(".exe")
    if not want or want in {"active", "current", "this"}:
        import ctypes
        return ctypes.windll.user32.GetForegroundWindow() or None

    import ctypes
    import ctypes.wintypes as w
    import psutil

    user32 = ctypes.windll.user32
    cached = _HWND_CACHE.get(want)
    if cached and user32.IsWindow(cached) and user32.IsWindowVisible(cached):
        return cached

    alias = _APP_EXE_ALIASES.get(want, want)
    fg = user32.GetForegroundWindow()
    exes: Dict[int, str] = {}
    best: List[int] = []

    @ctypes.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
    def _each(hwnd: int, _lp: int) -> bool:
        n = user32.GetWindowTextLengthW(hwnd)
        if not n or not user32.IsWindowVisible(hwnd):
            return True
        buf = ctypes.create_unicode_buffer(n + 1)
        user32.GetWindowTextW(hwnd, buf, n + 1)
        pid = w.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if pid.value not in exes:
            try:
                exes[pid.value] = psutil.Process(pid.value).name().lower().removesuffix(".exe")
            except psutil.Error:
                exes[pid.value] = ""
        exe = exes[pid.value]
        if exe == alias or (alias and alias in exe) or want in buf.value.lower():
            if not best or hwnd == fg:
                best[:] = [hwnd]
        return True

    user32.EnumWindows(_each, 0)
    if best:
        _HWND_CACHE[want] = best[0]
        return best[0]
    return None


def find_control_by_name(name: str, app: str = "", max_items: int = 120) -> Optional[Dict[str, Any]]:
    """Focus optional *app* window and find the best matching UIA control by visible name."""
    target = (name or "").strip().lower()
    if not target:
        return None
    if app:
        hwnd = find_window_by_app(app)
        if hwnd:
            focus_window_handle(hwnd)
    ctrls = list_foreground_controls(max_items=max_items, include_text=True).get("controls", [])
    exact = None
    partial = None
    for el in ctrls:
        label = str(el.get("name") or "").strip().lower()
        if not label:
            continue
        if label == target:
            exact = el
            break
        if partial is None and target in label:
            partial = el
    return exact or partial


class UIPIBlockedError(RuntimeError):
    """Raised when Windows UIPI drops synthetic SendInput events."""


def win32_type_unicode(text: str) -> None:
    """Type Unicode text using Win32 SendInput KEYEVENTF_UNICODE (never touches clipboard)."""
    if sys.platform != "win32":
        raise RuntimeError("win32_type_unicode is Windows-only")
    import ctypes
    import ctypes.wintypes as w
    import time

    class KEYBDINPUT(ctypes.Structure):
        _fields_ = [
            ("wVk", w.WORD),
            ("wScan", w.WORD),
            ("dwFlags", w.DWORD),
            ("time", w.DWORD),
            ("dwExtraInfo", ctypes.POINTER(w.ULONG)),
        ]

    class _U(ctypes.Union):
        _fields_ = [("ki", KEYBDINPUT), ("pad", ctypes.c_byte * 32)]

    class INPUT(ctypes.Structure):
        _fields_ = [("type", w.DWORD), ("u", _U)]

    user32 = ctypes.windll.user32
    for ch in text:
        if ch == "\n":
            user32.keybd_event(0x0D, 0, 0, 0)
            user32.keybd_event(0x0D, 0, 2, 0)
            time.sleep(0.025)
            continue
        pair = (INPUT * 2)(
            INPUT(type=1, u=_U(ki=KEYBDINPUT(0, ord(ch), 0x0004, 0, None))),
            INPUT(type=1, u=_U(ki=KEYBDINPUT(0, ord(ch), 0x0004 | 0x0002, 0, None))),
        )
        sent = user32.SendInput(2, pair, ctypes.sizeof(INPUT))
        if sent < 2:
            raise UIPIBlockedError(
                "uipi_blocked: SendInput dropped synthetic input (target window may be elevated or UIPI-protected)"
            )
        time.sleep(0.025)


def win32_drag(
    start_x: int,
    start_y: int,
    end_x: int,
    end_y: int,
    button: str = "left",
    duration_ms: int = 300,
) -> None:
    """Smooth interpolated Win32 SendInput mouse drag across virtual screen coordinates."""
    if sys.platform != "win32":
        raise RuntimeError("win32_drag is Windows-only")
    import ctypes
    import ctypes.wintypes as w
    import time

    class MOUSEINPUT(ctypes.Structure):
        _fields_ = [
            ("dx", w.LONG),
            ("dy", w.LONG),
            ("mouseData", w.DWORD),
            ("dwFlags", w.DWORD),
            ("time", w.DWORD),
            ("dwExtraInfo", ctypes.POINTER(w.ULONG)),
        ]

    class _U(ctypes.Union):
        _fields_ = [("mi", MOUSEINPUT), ("pad", ctypes.c_byte * 32)]

    class INPUT(ctypes.Structure):
        _fields_ = [("type", w.DWORD), ("u", _U)]

    user32 = ctypes.windll.user32
    vx = user32.GetSystemMetrics(76)  # SM_XVIRTUALSCREEN
    vy = user32.GetSystemMetrics(77)  # SM_YVIRTUALSCREEN
    vw = max(1, user32.GetSystemMetrics(78))  # SM_CXVIRTUALSCREEN
    vh = max(1, user32.GetSystemMetrics(79))  # SM_CYVIRTUALSCREEN

    def _norm(px: int, py: int) -> tuple[int, int]:
        nx = int(((px - vx) * 65535) / vw)
        ny = int(((py - vy) * 65535) / vh)
        return max(0, min(65535, nx)), max(0, min(65535, ny))

    MOUSEEVENTF_MOVE = 0x0001
    MOUSEEVENTF_LEFTDOWN = 0x0002
    MOUSEEVENTF_LEFTUP = 0x0004
    MOUSEEVENTF_RIGHTDOWN = 0x0008
    MOUSEEVENTF_RIGHTUP = 0x0010
    MOUSEEVENTF_VIRTUALDESK = 0x4000
    MOUSEEVENTF_ABSOLUTE = 0x8000

    down_flag = MOUSEEVENTF_RIGHTDOWN if button == "right" else MOUSEEVENTF_LEFTDOWN
    up_flag = MOUSEEVENTF_RIGHTUP if button == "right" else MOUSEEVENTF_LEFTUP
    abs_flags = MOUSEEVENTF_ABSOLUTE | MOUSEEVENTF_VIRTUALDESK

    sx, sy = _norm(int(start_x), int(start_y))
    ex, ey = _norm(int(end_x), int(end_y))

    def _send(dx: int, dy: int, flags: int) -> None:
        inp = INPUT(type=0, u=_U(mi=MOUSEINPUT(dx, dy, 0, flags | abs_flags, 0, None)))
        sent = user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT))
        if sent < 1:
            raise UIPIBlockedError("uipi_blocked: SendInput dropped mouse drag input")

    _send(sx, sy, MOUSEEVENTF_MOVE)
    time.sleep(0.02)
    _send(sx, sy, down_flag)
    steps = 20
    step_sleep = max(0.005, (max(50, int(duration_ms)) / 1000.0) / steps)
    for i in range(1, steps + 1):
        ix = int(sx + (ex - sx) * (i / steps))
        iy = int(sy + (ey - sy) * (i / steps))
        _send(ix, iy, MOUSEEVENTF_MOVE)
        time.sleep(step_sleep)
    _send(ex, ey, up_flag)


def win32_hotkey(keys: List[str]) -> None:
    """Send a Win32 SendInput keyboard shortcut (supports Win, Ctrl, Shift, Alt, F-keys, arrows)."""
    if sys.platform != "win32":
        raise RuntimeError("win32_hotkey is Windows-only")
    import ctypes
    import ctypes.wintypes as w
    import time

    class KEYBDINPUT(ctypes.Structure):
        _fields_ = [
            ("wVk", w.WORD),
            ("wScan", w.WORD),
            ("dwFlags", w.DWORD),
            ("time", w.DWORD),
            ("dwExtraInfo", ctypes.POINTER(w.ULONG)),
        ]

    class _U(ctypes.Union):
        _fields_ = [("ki", KEYBDINPUT), ("pad", ctypes.c_byte * 32)]

    class INPUT(ctypes.Structure):
        _fields_ = [("type", w.DWORD), ("u", _U)]

    _ALIASES = {
        "windows": "win", "winleft": "win", "winright": "win", "super": "win", "meta": "win", "cmd": "win",
        "control": "ctrl", "ctrlleft": "ctrl", "ctrlright": "ctrl",
        "option": "alt", "altleft": "alt", "altright": "alt",
        "esc": "escape", "return": "enter", "del": "delete", "bksp": "backspace", "back": "backspace",
        "pgup": "pageup", "pgdn": "pagedown",
    }
    _VK_MAP = {
        "win": 0x5B, "ctrl": 0x11, "shift": 0x10, "alt": 0x12,
        "tab": 0x09, "enter": 0x0D, "escape": 0x1B, "space": 0x20,
        "backspace": 0x08, "delete": 0x2E, "insert": 0x2D,
        "home": 0x24, "end": 0x23, "pageup": 0x21, "pagedown": 0x22,
        "left": 0x25, "up": 0x26, "right": 0x27, "down": 0x28,
        "printscreen": 0x2C, "prtsc": 0x2C,
        "f1": 0x70, "f2": 0x71, "f3": 0x72, "f4": 0x73,
        "f5": 0x74, "f6": 0x75, "f7": 0x76, "f8": 0x77,
        "f9": 0x78, "f10": 0x79, "f11": 0x7A, "f12": 0x7B,
    }
    _EXTENDED_VKS = {0x5B, 0x21, 0x22, 0x23, 0x24, 0x25, 0x26, 0x27, 0x28, 0x2D, 0x2E}
    _MODIFIERS = {"win", "ctrl", "shift", "alt"}

    norm_keys = [_ALIASES.get(str(k).strip().lower(), str(k).strip().lower()) for k in keys if str(k).strip()]
    if not norm_keys:
        return

    def _to_vk(k: str) -> int:
        if k in _VK_MAP:
            return _VK_MAP[k]
        if len(k) == 1 and k.isalnum():
            return ord(k.upper())
        raise ValueError(f"Unsupported hotkey token: '{k}'")

    user32 = ctypes.windll.user32

    def _send_vk(vk: int, key_up: bool = False) -> None:
        flags = 0x0002 if key_up else 0x0000
        if vk in _EXTENDED_VKS:
            flags |= 0x0001  # KEYEVENTF_EXTENDEDKEY
        inp = INPUT(type=1, u=_U(ki=KEYBDINPUT(vk, 0, flags, 0, None)))
        sent = user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT))
        if sent < 1:
            raise UIPIBlockedError("uipi_blocked: SendInput dropped hotkey input")

    mods = [k for k in norm_keys if k in _MODIFIERS]
    mains = [k for k in norm_keys if k not in _MODIFIERS]

    for m in mods:
        _send_vk(_to_vk(m), key_up=False)
    if mods and mains:
        time.sleep(0.025)
    for k in mains:
        vk = _to_vk(k)
        _send_vk(vk, key_up=False)
        _send_vk(vk, key_up=True)
    if mods:
        time.sleep(0.025)
        for m in reversed(mods):
            _send_vk(_to_vk(m), key_up=True)


# ─── win32_click_at with cursor restore ────────────────────────────────────

def win32_click_at(x: int, y: int, *, double: bool = False, right: bool = False, restore_cursor: bool = True) -> None:
    """
    Move cursor to (x, y), synthesize click(s), and optionally restore original cursor position.
    
    Args:
        x, y: Target coordinates
        double: Perform double-click
        right: Right-click instead of left
        restore_cursor: If True, capture original cursor pos and restore after click (default True)
    """
    if sys.platform != "win32":
        raise RuntimeError("win32_click_at is Windows-only")
    import ctypes
    import ctypes.wintypes as w
    import time
    
    user32 = ctypes.windll.user32
    
    # Capture original cursor position if restore requested
    orig_pos = None
    if restore_cursor:
        pt = w.POINT()
        if user32.GetCursorPos(ctypes.byref(pt)):
            orig_pos = (pt.x, pt.y)
    
    down, up = (0x0008, 0x0010) if right else (0x0002, 0x0004)
    user32.SetCursorPos(int(x), int(y))
    time.sleep(0.01)  # Minimal settle time
    for _ in range(2 if double else 1):
        user32.mouse_event(down, 0, 0, 0, 0)
        user32.mouse_event(up, 0, 0, 0, 0)
        time.sleep(0.01)
    
    # Restore cursor immediately
    if restore_cursor and orig_pos:
        user32.SetCursorPos(orig_pos[0], orig_pos[1])


# ─── Set-of-Mark (SoM) ──────────────────────────────────────────────────────

def _compute_iou(box1: Tuple[int, int, int, int], box2: Tuple[int, int, int, int]) -> float:
    """Compute Intersection over Union for two rectangles (x, y, w, h)."""
    x1, y1, w1, h1 = box1
    x2, y2, w2, h2 = box2
    
    xi1 = max(x1, x2)
    yi1 = max(y1, y2)
    xi2 = min(x1 + w1, x2 + w2)
    yi2 = min(y1 + h1, y2 + h2)
    
    if xi2 <= xi1 or yi2 <= yi1:
        return 0.0
    
    inter = (xi2 - xi1) * (yi2 - yi1)
    area1 = w1 * h1
    area2 = w2 * h2
    union = area1 + area2 - inter
    return inter / union if union > 0 else 0.0


def build_set_of_mark(max_elements: int = 40) -> Dict[str, Any]:
    """
    Build a Set-of-Mark (SoM) for the current foreground window.
    
    Combines UIA interactive controls (primary) with Windows OCR word boxes (supplementary).
    Drops OCR boxes with >10% IoU overlap with existing UIA boxes.
    Returns numbered elements [1..N] with metadata for grounding.
    
    Returns:
        Dict with keys: elements (List[Dict]), count, timestamp, foreground_hwnd
    """
    global _MARK_CACHE
    
    if sys.platform != "win32":
        return {"error": "Set-of-Mark is Windows-only", "elements": [], "count": 0}
    
    max_elements = max(1, min(int(max_elements), 60))
    
    with _MARK_CACHE._lock:
        # Get UIA controls
        uia_result = uia_list_controls(hwnd=None, max_items=max_elements, include_text=False)
        uia_controls = uia_result.get("controls", [])
        
        # Filter to interactive controls with valid rects
        interactive_controls = []
        for ctrl in uia_controls:
            if all(k in ctrl for k in ("cx", "cy", "width", "height")):
                if ctrl.get("width", 0) > 0 and ctrl.get("height", 0) > 0:
                    # Check if interactive type
                    ctype = str(ctrl.get("type", "")).lower()
                    if ctype in ("button", "menuitem", "tabitem", "hyperlink", "edit", "combobox", 
                                "checkbox", "radiobutton", "listitem", "document", "text"):
                        interactive_controls.append(ctrl)
        
        # Get foreground window info
        fg = uia_get_foreground_window()
        hwnd = fg.get("hwnd", 0)
        
        # If fewer than 5 interactive controls, supplement with OCR word boxes
        ocr_boxes = []
        if len(interactive_controls) < 5:
            try:
                ocr = ocr_screen_image(with_words=True)
                if "error" not in ocr:
                    words = ocr.get("words", [])
                    # Convert words to box format
                    for w in words[:max_elements * 2]:  # Get extra for filtering
                        if all(k in w for k in ("x", "y", "w", "h")):
                            ocr_boxes.append({
                                "x": w["x"], "y": w["y"], "w": w["w"], "h": w["h"],
                                "cx": w["x"] + w["w"] // 2,
                                "cy": w["y"] + w["h"] // 2,
                                "text": w.get("text", ""),
                                "source": "ocr"
                            })
            except Exception:
                pass
        
        # Filter OCR boxes: drop if >10% overlap with any UIA box
        uia_boxes = [(c["x"], c["y"], c["width"], c["height"]) for c in interactive_controls 
                     if all(k in c for k in ("x", "y", "width", "height"))]
        
        filtered_ocr = []
        for ocr_box in ocr_boxes:
            box = (ocr_box["x"], ocr_box["y"], ocr_box["w"], ocr_box["h"])
            max_iou = max((_compute_iou(box, uia_box) for uia_box in uia_boxes), default=0.0)
            if max_iou <= 0.10:  # Keep only if <=10% overlap
                filtered_ocr.append(ocr_box)
        
        # Build combined element list with IDs [1..N]
        elements = []
        mark_id = 1
        
        # Add UIA controls first
        for ctrl in interactive_controls[:max_elements]:
            elem = {
                "id": mark_id,
                "name": ctrl.get("name", ""),
                "control_type": ctrl.get("type", ""),
                "automation_id": ctrl.get("automationId", ""),
                "cx": ctrl.get("cx"),
                "cy": ctrl.get("cy"),
                "rect": {
                    "x": ctrl.get("x"),
                    "y": ctrl.get("y"),
                    "width": ctrl.get("width"),
                    "height": ctrl.get("height"),
                },
                "source": "uia",
            }
            elements.append(elem)
            mark_id += 1
        
        # Add OCR boxes
        for ocr_box in filtered_ocr:
            if mark_id > max_elements:
                break
            elem = {
                "id": mark_id,
                "name": ocr_box.get("text", "")[:80],
                "control_type": "text",
                "automation_id": "",
                "cx": ocr_box.get("cx"),
                "cy": ocr_box.get("cy"),
                "rect": {
                    "x": ocr_box.get("x"),
                    "y": ocr_box.get("y"),
                    "width": ocr_box.get("w"),
                    "height": ocr_box.get("h"),
                },
                "source": "ocr",
            }
            elements.append(elem)
            mark_id += 1
        
        # Update cache
        _MARK_CACHE.mark_map = {e["id"]: e for e in elements}
        _MARK_CACHE.timestamp = time.time()
        _MARK_CACHE.foreground_hwnd = hwnd
        _MARK_CACHE.uia_controls = interactive_controls
        _MARK_CACHE.ocr_boxes = filtered_ocr
        
        return {
            "elements": elements,
            "count": len(elements),
            "timestamp": _MARK_CACHE.timestamp,
            "foreground_hwnd": hwnd,
        }


def get_mark_cache() -> Dict[str, Any]:
    """Get the latest Set-of-Mark cache (thread-safe)."""
    with _MARK_CACHE._lock:
        return {
            "mark_map": dict(_MARK_CACHE.mark_map),
            "timestamp": _MARK_CACHE.timestamp,
            "foreground_hwnd": _MARK_CACHE.foreground_hwnd,
            "uia_controls": list(_MARK_CACHE.uia_controls),
            "ocr_boxes": list(_MARK_CACHE.ocr_boxes),
        }


def find_mark_by_id(mark_id: int) -> Optional[Dict[str, Any]]:
    """Find a Set-of-Mark element by ID."""
    with _MARK_CACHE._lock:
        return _MARK_CACHE.mark_map.get(mark_id)


def is_mark_fresh(max_age_seconds: float = 30.0) -> bool:
    """Check if the cached mark map is fresh (foreground window unchanged, within max_age)."""
    with _MARK_CACHE._lock:
        if not _MARK_CACHE.mark_map:
            return False
        if time.time() - _MARK_CACHE.timestamp > max_age_seconds:
            return False
        # Verify foreground window hasn't changed
        fg = uia_get_foreground_window()
        if fg.get("hwnd") != _MARK_CACHE.foreground_hwnd:
            return False
        return True


# ─── Annotated JPEG for Live video push ─────────────────────────────────────

def draw_set_of_mark_badges(elements: List[Dict[str, Any]], max_width: int = 1280) -> Optional[bytes]:
    """
    Draw high-contrast numbered badges on a screenshot for Set-of-Mark visualization.
    
    Returns JPEG bytes (max 1280px width) or None on failure.
    """
    try:
        from PIL import ImageGrab, ImageDraw, ImageFont, Image
        
        # Capture screen
        img = ImageGrab.grab()
        img = apply_privacy_masks(img)
        
        # Resize if needed
        if img.width > max_width:
            ratio = max_width / img.width
            new_height = int(img.height * ratio)
            img = img.resize((max_width, new_height), Image.Resampling.LANCZOS)
            scale_x = ratio
            scale_y = ratio
        else:
            scale_x = scale_y = 1.0
        
        draw = ImageDraw.Draw(img)
        
        # Try to load a font, fall back to default
        try:
            font = ImageFont.truetype("arial.ttf", 16)
        except Exception:
            font = ImageFont.load_default()
        
        # Draw badges for each element
        for elem in elements:
            cx = elem.get("cx")
            cy = elem.get("cy")
            if cx is None or cy is None:
                continue
            
            # Scale coordinates
            sx = int(cx * scale_x)
            sy = int(cy * scale_y)
            
            # Badge properties
            mark_id = elem.get("id", 0)
            badge_text = str(mark_id)
            
            # High-contrast: white text on dark background with outline
            text_bbox = draw.textbbox((0, 0), badge_text, font=font)
            text_w = text_bbox[2] - text_bbox[0]
            text_h = text_bbox[3] - text_bbox[1]
            
            # Badge background (dark circle)
            radius = max(text_w, text_h) // 2 + 6
            cx_badge = sx
            cy_badge = sy - 30  # Above the element
            
            # Draw dark circle with white outline
            draw.ellipse(
                [cx_badge - radius, cy_badge - radius, cx_badge + radius, cy_badge + radius],
                fill=(0, 0, 0, 200),
                outline=(255, 255, 255),
                width=2
            )
            
            # Draw number
            text_x = cx_badge - text_w // 2
            text_y = cy_badge - text_h // 2
            draw.text((text_x, text_y), badge_text, fill=(255, 255, 255), font=font)
        
        # Convert to JPEG bytes
        import io
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=72)
        return buf.getvalue()
        
    except Exception as e:
        logger = logging.getLogger("nexus.screen_probe")
        logger.error(f"Failed to draw Set-of-Mark badges: {e}")
        return None


def push_som_to_live_session(elements: List[Dict[str, Any]]) -> bool:
    """
    Push annotated Set-of-Mark JPEG to active GeminiLiveSession if available.
    
    Called by screen_probe action "set_of_mark" when live session is active and not in private mode.
    """
    global _ACTIVE_LIVE_SESSION
    
    if _ACTIVE_LIVE_SESSION is None:
        return False
    
    # Check if session is active and vision enabled
    try:
        if not _ACTIVE_LIVE_SESSION._vision_watch_enabled:
            return False
        if getattr(_ACTIVE_LIVE_SESSION, "_private_mode", False):
            return False
        if not _ACTIVE_LIVE_SESSION._session:
            return False
    except Exception:
        return False
    
    # Draw badges
    jpeg_data = draw_set_of_mark_badges(elements)
    if not jpeg_data:
        return False
    
    # Send via Live API
    try:
        push_helper = getattr(_ACTIVE_LIVE_SESSION, "push_video_frame_threadsafe", None)
        if callable(push_helper):
            push_helper(jpeg_data)
            return True
        loop = getattr(_ACTIVE_LIVE_SESSION, "_loop", None)
        if loop is not None:
            import asyncio
            from google.genai import types
            asyncio.run_coroutine_threadsafe(
                _ACTIVE_LIVE_SESSION._session.send_realtime_input(
                    video=types.Blob(data=jpeg_data, mime_type="image/jpeg")
                ),
                loop,
            )
            return True
        return False
    except Exception as e:
        logger = logging.getLogger("nexus.screen_probe")
        logger.error(f"Failed to push SoM to Live session: {e}")
        return False


# ─── Grounding helpers ──────────────────────────────────────────────────────

def find_grounded_target(x: int, y: int, max_distance: int = 32, max_age_seconds: float = 30.0) -> Optional[Dict[str, Any]]:
    """
    Find a grounded target near (x, y) from recent UIA/OCR caches.
    
    Searches:
    1. Current Set-of-Mark cache (if fresh)
    2. UIA controls cache
    3. OCR word boxes cache
    
    Returns the matched element dict or None if no grounded target within max_distance.
    """
    if not is_mark_fresh(max_age_seconds):
        return None
    
    cache = get_mark_cache()
    
    # Check mark map
    for elem in cache["mark_map"].values():
        cx = elem.get("cx")
        cy = elem.get("cy")
        if cx is not None and cy is not None:
            dx = cx - x
            dy = cy - y
            if dx * dx + dy * dy <= max_distance * max_distance:
                return elem
    
    # Check UIA controls
    for ctrl in cache["uia_controls"]:
        cx = ctrl.get("cx")
        cy = ctrl.get("cy")
        if cx is not None and cy is not None:
            dx = cx - x
            dy = cy - y
            if dx * dx + dy * dy <= max_distance * max_distance:
                return {
                    "id": 0,
                    "name": ctrl.get("name", ""),
                    "control_type": ctrl.get("type", ""),
                    "automation_id": ctrl.get("automationId", ""),
                    "cx": cx,
                    "cy": cy,
                    "source": "uia_cached",
                }
    
    # Check OCR boxes
    for ocr in cache["ocr_boxes"]:
        cx = ocr.get("cx")
        cy = ocr.get("cy")
        if cx is not None and cy is not None:
            dx = cx - x
            dy = cy - y
            if dx * dx + dy * dy <= max_distance * max_distance:
                return {
                    "id": 0,
                    "name": ocr.get("text", "")[:80],
                    "control_type": "text",
                    "automation_id": "",
                    "cx": cx,
                    "cy": cy,
                    "source": "ocr_cached",
                }
    
    return None
