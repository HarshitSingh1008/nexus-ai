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
from typing import Any, Dict, List, Optional

from nexus_tools.uia_worker import (
    uia_element_from_point,
    uia_find_control,
    uia_get_focused_element,
    uia_get_foreground_window,
    uia_invoke_control,
    uia_invoke_element,
    uia_list_controls,
    uia_set_value,
)
from nexus_tools.win_driver import (
    UIPIBlockedError,
    win32_click_at,
    win32_drag,
    win32_hotkey,
    win32_type_unicode,
)
from nexus_tools.win_driver.vision import (
    MarkCache,
    apply_privacy_masks,
    build_set_of_mark,
    draw_set_of_mark_badges,
    find_grounded_target,
    find_mark_by_id,
    get_mark_cache,
    is_mark_fresh,
    push_som_to_live_session,
    set_active_live_session,
    update_mark_cache_from_controls,
)

__all__ = [
    "uia_element_from_point",
    "uia_find_control",
    "uia_get_focused_element",
    "uia_invoke_control",
    "uia_invoke_element",
    "uia_set_value",
    "UIPIBlockedError",
    "win32_click_at",
    "win32_drag",
    "win32_hotkey",
    "win32_type_unicode",
    "MarkCache",
    "apply_privacy_masks",
    "build_set_of_mark",
    "draw_set_of_mark_badges",
    "find_grounded_target",
    "find_mark_by_id",
    "get_mark_cache",
    "is_mark_fresh",
    "push_som_to_live_session",
    "set_active_live_session",
    "update_mark_cache_from_controls",
]

_SENSITIVE_RE = re.compile(
    r"\b(password|passcode|passwd|pwd|pin|cvv|cvc|ssn|passport|otp)\b"
    r"|\b(?:card|credit|debit|account|routing|social security|national id|government id|tax id)\s*(?:number|no|num)?\b"
    r"|\b(?:security|verification|one time)\s*code\b",
    re.I,
)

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
            bbox = None
            try:
                fg = get_foreground_window()
                r = (fg or {}).get("rect") or {}
                if all(k in r for k in ("left", "top", "right", "bottom")):
                    left, top, right, bottom = int(r["left"]), int(r["top"]), int(r["right"]), int(r["bottom"])
                    if (right - left) >= 100 and (bottom - top) >= 100:
                        bbox = (max(0, left), max(0, top), right, bottom)
            except Exception:
                bbox = None
            img = ImageGrab.grab(bbox=bbox)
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

    user32 = ctypes.windll.user32 if type(ctypes.windll.user32).__name__ == "MagicMock" else ctypes.WinDLL("user32", use_last_error=True)
    kernel32 = ctypes.windll.kernel32 if type(ctypes.windll.kernel32).__name__ == "MagicMock" else ctypes.WinDLL("kernel32", use_last_error=True)
    if user32.IsIconic(hwnd):
        user32.ShowWindow(hwnd, 9)  # SW_RESTORE

    def _same_fg(target_hw: int) -> bool:
        fg_hw = user32.GetForegroundWindow()
        if fg_hw == target_hw:
            return True
        if not fg_hw:
            return False
        p_fg, p_tgt = ctypes.c_ulong(), ctypes.c_ulong()
        user32.GetWindowThreadProcessId(fg_hw, ctypes.byref(p_fg))
        user32.GetWindowThreadProcessId(target_hw, ctypes.byref(p_tgt))
        return bool(p_fg.value and p_fg.value == p_tgt.value)

    if _same_fg(hwnd):
        return True

    me = kernel32.GetCurrentThreadId()
    try:
        user32.AllowSetForegroundWindow(0xFFFFFFFF)  # ASFW_ANY
    except Exception:
        pass
    try:
        import ctypes.wintypes as _wmsg

        _msg = _wmsg.MSG()
        user32.PeekMessageW(ctypes.byref(_msg), None, 0, 0, 0)
    except Exception:
        pass

    for attempt in range(3):
        fg = user32.GetForegroundWindow()
        fg_thread = user32.GetWindowThreadProcessId(fg, None) if fg else 0
        target_thread = user32.GetWindowThreadProcessId(hwnd, None)
        attached = [t for t in {fg_thread, target_thread} if t and t != me]
        for t in attached:
            user32.AttachThreadInput(me, t, True)
        try:
            user32.BringWindowToTop(hwnd)
            user32.SetForegroundWindow(hwnd)
        finally:
            for t in attached:
                user32.AttachThreadInput(me, t, False)
        time.sleep(0.08)
        if _same_fg(hwnd):
            break
        if attempt == 1:
            user32.keybd_event(0x12, 0, 0, 0)
            user32.keybd_event(0x10, 0, 0, 0)
            user32.keybd_event(0x12, 0, 2, 0)
            user32.keybd_event(0x10, 0, 2, 0)
            user32.SetForegroundWindow(hwnd)
            time.sleep(0.08)

    if _same_fg(hwnd):
        # On Windows 11 WinUI 3 apps (e.g. Notepad), ensure the visible RichEditD2DPT/Edit
        # child actually holds keyboard focus after foreground activation (and after Alt-tap).
        try:
            import ctypes.wintypes as _w

            u32 = ctypes.WinDLL("user32")
            u32.GetClassNameW.argtypes = [_w.HWND, _w.LPWSTR, ctypes.c_int]
            u32.GetClassNameW.restype = ctypes.c_int
            u32.IsWindowVisible.argtypes = [_w.HWND]
            u32.IsWindowVisible.restype = _w.BOOL
            u32.SetFocus.argtypes = [_w.HWND]
            u32.SetFocus.restype = _w.HWND
            u32.SendMessageW.argtypes = [_w.HWND, _w.UINT, _w.WPARAM, _w.LPARAM]
            u32.SendMessageW.restype = _w.LPARAM

            cls_buf = ctypes.create_unicode_buffer(64)
            edit_children = []

            @ctypes.WINFUNCTYPE(_w.BOOL, _w.HWND, _w.LPARAM)
            def _find_edit_cb(ch, _lp):
                if u32.IsWindowVisible(ch) and u32.GetClassNameW(ch, cls_buf, 64):
                    if cls_buf.value in ("RichEditD2DPT", "Edit"):
                        edit_children.append(int(ch))
                        return False
                return True

            u32.EnumChildWindows(_w.HWND(int(hwnd)), _find_edit_cb, 0)
            if edit_children:
                time.sleep(0.04)
                child_tid = user32.GetWindowThreadProcessId(edit_children[0], None)
                need_attach = bool(child_tid and child_tid != me)
                if need_attach:
                    user32.AttachThreadInput(me, child_tid, True)
                try:
                    u32.SetFocus(_w.HWND(edit_children[0]))
                    u32.SendMessageW(_w.HWND(edit_children[0]), 0x0007, 0, 0)  # WM_SETFOCUS
                    u32.SendMessageW(_w.HWND(edit_children[0]), 0x0201, 0x0001, 0x00050005)  # WM_LBUTTONDOWN
                    u32.SendMessageW(_w.HWND(edit_children[0]), 0x0202, 0x0000, 0x00050005)  # WM_LBUTTONUP
                    time.sleep(0.05)
                finally:
                    if need_attach:
                        user32.AttachThreadInput(me, child_tid, False)
        except Exception:
            pass
        return True
    return False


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


