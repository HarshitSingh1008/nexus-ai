"""
NEXUS AI v4.0 — Windows UI Automation Screen Probe & Sensitive-Field Guard
Inspired by potlakai/nus-desktop (companion/src/win/probe.ps1 & guide/sensitive.js).

Inspects the active foreground window and its interactive UI controls without
screenshots, while locally refusing password/PIN/CVV/OTP/card fields.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from typing import Any, Dict, List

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
    if sys.platform != "win32":
        return {"error": "UI Automation probe is Windows-only"}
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
    if sys.platform != "win32":
        return {"error": "UI Automation probe is Windows-only", "controls": []}
    max_items = max(1, min(int(max_items), 150))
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


def see_screen(
    max_items: int = 50,
    include_ocr: bool = True,
    with_words: bool = False,
    include_text: bool = True,
) -> Dict[str, Any]:
    """Capture a complete structured snapshot of what is currently on the user's screen."""
    fg = get_foreground_window()
    ctrls = list_foreground_controls(max_items=max_items, include_text=include_text)
    snapshot: Dict[str, Any] = {
        "foreground": fg,
        "controls": ctrls.get("controls", []),
        "controls_count": ctrls.get("count", 0),
    }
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
