"""
NEXUS AI v4.0 — Persistent COM STA UIA Worker Thread
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Single-threaded COM STA worker for UI Automation (UIA) queries.
Maintains a persistent CUIAutomation instance and services requests
via a thread-safe queue. Target latency: 15–40ms per query after warm-up.
"""

from __future__ import annotations

import ctypes
import logging
import os
import queue
import sys
import tempfile
import threading
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

logger = logging.getLogger("nexus.uia_worker")


def _resolve_comtypes_gen_dir() -> Path:
    """Resolve and create a user-writable comtypes_gen cache directory (safe in frozen .exe)."""
    base = os.environ.get("LOCALAPPDATA") or tempfile.gettempdir()
    gen_dir = Path(base) / "NexusAI" / "comtypes_gen"
    os.makedirs(gen_dir, exist_ok=True)
    os.environ["COMTYPES_GEN_DIR"] = str(gen_dir)
    return gen_dir


# Global constants
COMTYPES_GEN_DIR = _resolve_comtypes_gen_dir()

# Request/Response types
@dataclass
class UIARequest:
    """Request sent to the UIA worker thread."""
    req_id: int
    method: str
    args: tuple
    kwargs: dict
    result_queue: "queue.Queue[UIAResponse]"

@dataclass
class UIAResponse:
    """Response from the UIA worker thread."""
    req_id: int
    success: bool
    result: Any = None
    error: Optional[str] = None


class UIAWorker:
    """
    Persistent COM STA thread hosting a single CUIAutomation instance.
    
    Usage:
        worker = UIAWorker()
        worker.start()
        hwnd_info = worker.get_foreground_window()
        controls = worker.list_controls(hwnd=12345, max_items=60)
        worker.stop()
    """
    
    _instance: Optional["UIAWorker"] = None
    _lock = threading.Lock()
    
    def __new__(cls) -> "UIAWorker":
        with cls._lock:
            if cls._instance is None:
                cls._instance = super().__new__(cls)
                cls._instance._initialized = False
            return cls._instance
    
    def __init__(self) -> None:
        if getattr(self, "_initialized", False):
            return
        self._initialized = True
        
        self._thread: Optional[threading.Thread] = None
        self._request_queue: "queue.Queue[UIARequest]" = queue.Queue()
        self._running = False
        self._ready_event = threading.Event()
        self._coinitialized = False
        self._iu = None  # IUIAutomation instance
        self._mod = None  # comtypes module for UIAutomationCore
        self._req_counter = 0
        self._counter_lock = threading.Lock()
        self._last_foreground_hwnd = 0
        self._last_foreground_title = ""
        self._last_foreground_pid = 0
        self._init_ok = False
        
    def start(self) -> bool:
        """Start the COM STA worker thread."""
        if self._running and self._thread and self._thread.is_alive():
            return bool(self._init_ok)

        self._init_ok = False
        self._running = True
        self._ready_event.clear()
        self._thread = threading.Thread(target=self._run, name="nexus-uia-worker", daemon=True)
        self._thread.start()
        
        # Wait for COM initialization and CUIAutomation creation
        if not self._ready_event.wait(timeout=10.0):
            logger.error("UIAWorker failed to start within 10 seconds")
            self._running = False
            return False

        if not self._init_ok:
            self._running = False
            return False
        logger.info("UIAWorker started successfully")
        return True
    
    def stop(self) -> None:
        """Stop the worker thread."""
        self._running = False
        # Send a sentinel to unblock the queue
        try:
            self._request_queue.put(None, timeout=1.0)
        except queue.Full:
            pass
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=3.0)
        self._thread = None
        self._iu = None
        self._mod = None
        self._coinitialized = False
        self._init_ok = False
        logger.info("UIAWorker stopped")
    
    def _run(self) -> None:
        """Main worker thread loop - runs in COM STA."""
        gen_dir = _resolve_comtypes_gen_dir()
        import comtypes
        import comtypes.client

        try:
            # Initialize COM in STA mode
            comtypes.CoInitialize()
            self._coinitialized = True

            # Set gen_dir BEFORE loading UIAutomationCore
            comtypes.client.gen_dir = str(gen_dir)

            # Load UIAutomationCore type library (self-heal stale comtypes cache)
            try:
                self._mod = comtypes.client.GetModule("UIAutomationCore.dll")
            except ImportError as imp_err:
                if "typelib different than module" in str(imp_err).lower():
                    for mod_name in [
                        k for k in list(sys.modules)
                        if k.startswith("comtypes.gen")
                    ]:
                        sys.modules.pop(mod_name, None)
                    for stale in gen_dir.glob("*"):
                        if stale.is_file():
                            try:
                                stale.unlink(missing_ok=True)
                            except (PermissionError, OSError):
                                pass
                    self._mod = comtypes.client.GetModule("UIAutomationCore.dll")
                else:
                    raise
            
            # Create CUIAutomation via CoCreateInstance (direct mod.CUIAutomation() lacks interface methods)
            self._iu = comtypes.CoCreateInstance(
                self._mod.CUIAutomation._reg_clsid_,
                self._mod.IUIAutomation,
                1  # CLSCTX_INPROC_SERVER
            )
            self._init_ok = True
            logger.debug("UIAWorker: CUIAutomation created successfully")
            self._ready_event.set()
            
        except Exception as e:
            logger.error(f"UIAWorker COM initialization failed: {e}", exc_info=True)
            self._ready_event.set()
            return
        
        # Main request processing loop (wrapped in try/finally so COM always cleans up on STA thread)
        try:
            while self._running:
                try:
                    req = self._request_queue.get(timeout=0.5)
                    if req is None:  # Sentinel
                        break
                    self._process_request(req)
                except queue.Empty:
                    continue
                except Exception as e:
                    logger.error(f"UIAWorker loop error: {e}", exc_info=True)
        finally:
            # Cleanup COM (release COM pointers BEFORE CoUninitialize to prevent foreign-thread Release() AV)
            self._iu = None
            self._mod = None
            try:
                import gc
                gc.collect()
                if self._coinitialized:
                    import comtypes
                    comtypes.CoUninitialize()
                    self._coinitialized = False
            except Exception:
                pass
    
    def _process_request(self, req: UIARequest) -> None:
        """Process a single request on the worker thread."""
        try:
            method = getattr(self, f"_do_{req.method}", None)
            if method is None:
                raise AttributeError(f"Unknown method: {req.method}")
            result = method(*req.args, **req.kwargs)
            req.result_queue.put(UIAResponse(req.req_id, True, result=result))
        except Exception as e:
            logger.error(f"UIAWorker request {req.method} failed: {e}", exc_info=True)
            req.result_queue.put(UIAResponse(req.req_id, False, error=f"{type(e).__name__}: {e}"))
    
    def _submit(self, method: str, *args, **kwargs) -> Any:
        """Submit a request to the worker thread and wait for result."""
        if not self._running or not self._thread or not self._thread.is_alive():
            if not self.start():
                raise RuntimeError("UIAWorker not running")
        
        with self._counter_lock:
            self._req_counter += 1
            req_id = self._req_counter
        
        result_queue: "queue.Queue[UIAResponse]" = queue.Queue(maxsize=1)
        req = UIARequest(req_id, method, args, kwargs, result_queue)
        self._request_queue.put(req)
        
        # Wait for response with timeout
        try:
            resp = result_queue.get(timeout=8.0)
        except queue.Empty as e:
            raise TimeoutError(f"UIAWorker request {method} timed out") from e
        
        if not resp.success:
            raise RuntimeError(resp.error or "UIAWorker request failed")
        return resp.result
    
    # ─── Public API (thread-safe, called from any thread) ─────────────────────
    
    def get_foreground_window(self) -> Dict[str, Any]:
        """Get foreground window HWND, title, process name, and rect."""
        return self._submit("get_foreground_window")
    
    def list_controls(self, hwnd: Optional[int] = None, max_items: int = 60, include_text: bool = False) -> Dict[str, Any]:
        """List interactive UIA controls for a window (or foreground if None)."""
        return self._submit("list_controls", hwnd, max_items, include_text)
    
    def invoke_control(self, target: str, app: str = "", control_type: str = "") -> Dict[str, Any]:
        """Invoke a control by name (supports InvokePattern/SelectionItemPattern)."""
        return self._submit("invoke_control", target, app, control_type)
    
    def set_value(self, target: str, value: str, app: str = "") -> Dict[str, Any]:
        """Set value on a control via ValuePattern."""
        return self._submit("set_value", target, value, app)
    
    def find_control(self, name: str, app: str = "", max_items: int = 120) -> Optional[Dict[str, Any]]:
        """Find a control by name in the specified app window."""
        return self._submit("find_control", name, app, max_items)

    def element_from_point(self, x: int, y: int) -> Optional[Dict[str, Any]]:
        """Inspect the live UIA element at physical screen coordinates (x, y)."""
        return self._submit("element_from_point", int(x), int(y))

    def get_focused_element(self) -> Optional[Dict[str, Any]]:
        """Return the live UIA element currently holding keyboard focus."""
        return self._submit("get_focused_element")

    def invoke_element(self, ctrl: Dict[str, Any], hwnd: Optional[int] = None) -> Dict[str, Any]:
        """Directly invoke a control dict via UIA InvokePattern/SelectionItemPattern."""
        return self._submit("invoke_element", ctrl, hwnd)
    
    # ─── Worker-thread implementations (run on COM STA) ───────────────────────
    
    def _do_get_foreground_window(self) -> Dict[str, Any]:
        """Get foreground window info via UIA."""
        import ctypes.wintypes as w
        import psutil
        
        user32 = ctypes.windll.user32
        hwnd = user32.GetForegroundWindow()
        if not hwnd:
            return {"error": "No foreground window"}
        
        # Get window title
        n = user32.GetWindowTextLengthW(hwnd)
        title = ""
        if n:
            buf = ctypes.create_unicode_buffer(n + 1)
            user32.GetWindowTextW(hwnd, buf, n + 1)
            title = buf.value
        
        # Get process ID and name
        pid = w.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        proc_name = ""
        try:
            proc_name = psutil.Process(pid.value).name()
        except psutil.Error:
            pass
        
        # Get window rect (private WinDLL avoids pygetwindow LP_RECT argtypes collision)
        rect = w.RECT()
        ctypes.WinDLL("user32").GetWindowRect(hwnd, ctypes.byref(rect))
        
        self._last_foreground_hwnd = hwnd
        self._last_foreground_title = title
        self._last_foreground_pid = pid.value
        
        return {
            "hwnd": hwnd,
            "title": title,
            "process": proc_name,
            "pid": pid.value,
            "rect": {"left": rect.left, "top": rect.top, "right": rect.right, "bottom": rect.bottom},
        }
    
    def _do_list_controls(self, hwnd: Optional[int], max_items: int, include_text: bool) -> Dict[str, Any]:
        """List interactive controls via UIA."""
        max_items = max(1, min(int(max_items), 150))
        
        # Get root element
        if hwnd is None:
            hwnd = ctypes.windll.user32.GetForegroundWindow()
        if hwnd:
            root = self._iu.ElementFromHandle(hwnd)
        elif hwnd == 0:
            root = self._iu.GetFocusedElement()
            if not root:
                root = self._iu.GetRootElement()
        else:
            root = None
        
        if not root:
            return {"error": "Could not get UIA root element", "controls": []}
        
        # Create property condition for interactive control types
        # UIA_ControlTypePropertyId = 30003
        interactive_types = [
            self._mod.UIA_ButtonControlTypeId,
            self._mod.UIA_MenuItemControlTypeId,
            self._mod.UIA_TabItemControlTypeId,
            self._mod.UIA_HyperlinkControlTypeId,
            self._mod.UIA_EditControlTypeId,
            self._mod.UIA_ComboBoxControlTypeId,
            self._mod.UIA_CheckBoxControlTypeId,
            self._mod.UIA_RadioButtonControlTypeId,
            self._mod.UIA_ListItemControlTypeId,
            self._mod.UIA_DocumentControlTypeId,
        ]
        if include_text:
            interactive_types.append(self._mod.UIA_TextControlTypeId)
        
        conditions = []
        for ct_id in interactive_types:
            cond = self._iu.CreatePropertyCondition(self._mod.UIA_ControlTypePropertyId, ct_id)
            conditions.append(cond)
        
        # Combine with OR condition
        final_cond = conditions[0]
        for cond in conditions[1:]:
            final_cond = self._iu.CreateOrCondition(final_cond, cond)
        
        # Find all descendants (bounded by wall-clock budget for heavy browser DOMs)
        t_start = time.perf_counter()
        deadline = t_start + 1.6
        elements = root.FindAll(self._mod.TreeScope_Descendants, final_cond)
        length = elements.Length
        # Wake Chromium's lazy renderer accessibility tree if only browser chrome was returned
        if 0 < length <= 25:
            try:
                has_doc = any(
                    elements.GetElement(j).CurrentControlType == self._mod.UIA_DocumentControlTypeId
                    for j in range(length)
                )
                if not has_doc:
                    time.sleep(0.35)
                    elements = root.FindAll(self._mod.TreeScope_Descendants, final_cond)
                    length = elements.Length
            except Exception:
                pass
        walker = self._iu.ControlViewWalker
        collect_limit = max(max_items * 2, 100)

        controls = []
        for i in range(length):
            if len(controls) >= collect_limit or time.perf_counter() >= deadline:
                break
            el = elements.GetElement(i)
            if not el:
                continue

            try:
                # Read current properties (avoid CacheRequest - known to fail)
                ctype_id = el.CurrentControlType
                name = el.CurrentName or ""
                auto_id = el.CurrentAutomationId or ""
                is_pwd = el.CurrentIsPassword
                is_offscreen = el.CurrentIsOffscreen
                proc_id = el.CurrentProcessId

                # Bounding rectangle
                rect = el.CurrentBoundingRectangle
                x = y = w = h = cx = cy = 0
                has_rect = False
                if rect:
                    x = int(round(rect.left))
                    y = int(round(rect.top))
                    w = int(round(rect.right - rect.left))
                    h = int(round(rect.bottom - rect.top))
                    cx = x + w // 2
                    cy = y + h // 2
                    has_rect = w > 0 and h > 0

                # Control type name
                ctype_name = self._control_type_name(ctype_id)

                # Filter: must have name or automationId, not offscreen, has rect
                if not (name or auto_id) or is_offscreen or not has_rect:
                    continue

                # Skip password fields
                if is_pwd:
                    continue

                # Annotate browser tab Close buttons with parent TabItem title
                display_name = name
                if ctype_id == self._mod.UIA_ButtonControlTypeId and name.strip().lower() in ("close", "close tab"):
                    try:
                        parent = walker.GetParentElement(el)
                        if parent and parent.CurrentControlType == self._mod.UIA_TabItemControlTypeId:
                            tab_title = (parent.CurrentName or "").strip()
                            if tab_title:
                                display_name = f"Close {tab_title}"
                    except Exception:
                        pass

                item = {
                    "type": ctype_name,
                    "name": display_name,
                    "automationId": auto_id,
                    "isPassword": is_pwd,
                    "x": x, "y": y, "width": w, "height": h,
                    "cx": cx, "cy": cy,
                    "processId": proc_id,
                }
                try:
                    from nexus_tools.screen_probe import is_sensitive_element
                    if is_sensitive_element(item):
                        continue
                except Exception:
                    pass
                
                # Try to get value for Edit/ComboBox
                if ctype_id in (self._mod.UIA_EditControlTypeId, self._mod.UIA_ComboBoxControlTypeId):
                    try:
                        pattern_obj = el.GetCurrentPattern(self._mod.UIA_ValuePatternId)
                        if pattern_obj:
                            vp = pattern_obj.QueryInterface(self._mod.IUIAutomationValuePattern)
                            val = vp.CurrentValue
                            if val:
                                item["value"] = val[:160] if len(val) > 160 else val
                    except Exception:
                        pass
                
                controls.append(item)
                
            except Exception:
                continue

        if len(controls) > max_items:
            # Keep high-signal interactive controls (dialogs/inputs/buttons/tabs) within max_items
            priority_types = {"Edit", "ComboBox", "Button", "CheckBox", "RadioButton", "TabItem", "MenuItem"}
            prio = [c for c in controls if c.get("type") in priority_types or c.get("automationId") != "RootWebArea"]
            rest = [c for c in controls if c not in prio]
            controls = (prio + rest)[:max_items]

        return {"controls": controls, "count": len(controls)}
    
    def _do_invoke_control(self, target: str, app: str, control_type: str) -> Dict[str, Any]:
        """Invoke a control by name."""
        ctrl = self._do_find_control(target, app, 120)
        if not ctrl:
            return {"success": False, "error": f"Control '{target}' not found"}
        
        # Get element from handle/process
        hwnd = self._find_window_for_control(ctrl)
        if not hwnd:
            return {"success": False, "error": "Could not locate window for control"}
        
        root = self._iu.ElementFromHandle(hwnd)
        if not root:
            return {"success": False, "error": "Could not get UIA root"}
        
        # Find the element by automationId or name
        el = self._find_element_by_identity(root, ctrl)
        if not el:
            return {"success": False, "error": "Could not locate element for invocation"}
        
        # Try InvokePattern first
        try:
            pattern_obj = el.GetCurrentPattern(self._mod.UIA_InvokePatternId)
            if pattern_obj:
                ip = pattern_obj.QueryInterface(self._mod.IUIAutomationInvokePattern)
                ip.Invoke()
                return {"success": True, "result": f"Invoked '{ctrl.get('name', target)}' via InvokePattern"}
        except Exception:
            pass
        
        # Try SelectionItemPattern
        try:
            pattern_obj = el.GetCurrentPattern(self._mod.UIA_SelectionItemPatternId)
            if pattern_obj:
                sip = pattern_obj.QueryInterface(self._mod.IUIAutomationSelectionItemPattern)
                sip.Select()
                return {"success": True, "result": f"Selected '{ctrl.get('name', target)}' via SelectionItemPattern"}
        except Exception:
            pass
        
        return {"success": False, "error": "Control does not support InvokePattern or SelectionItemPattern"}
    
    def _do_set_value(self, target: str, value: str, app: str) -> Dict[str, Any]:
        """Set value on a control via ValuePattern."""
        ctrl = self._do_find_control(target, app, 120)
        if not ctrl:
            return {"success": False, "error": f"Control '{target}' not found"}
        
        hwnd = self._find_window_for_control(ctrl)
        if not hwnd:
            return {"success": False, "error": "Could not locate window for control"}
        
        root = self._iu.ElementFromHandle(hwnd)
        if not root:
            return {"success": False, "error": "Could not get UIA root"}
        
        el = self._find_element_by_identity(root, ctrl)
        if not el:
            return {"success": False, "error": "Could not locate element for value setting"}
        
        try:
            pattern_obj = el.GetCurrentPattern(self._mod.UIA_ValuePatternId)
            if not pattern_obj:
                return {"success": False, "error": "Control does not support ValuePattern"}
            
            vp = pattern_obj.QueryInterface(self._mod.IUIAutomationValuePattern)
            if vp.CurrentIsReadOnly:
                return {"success": False, "error": "Control is read-only"}
            
            vp.SetValue(value)
            return {"success": True, "result": f"Set value on '{ctrl.get('name', target)}'"}
        except Exception as e:
            return {"success": False, "error": f"SetValue failed: {e}"}
    
    def _do_find_control(self, name: str, app: str, max_items: int) -> Optional[Dict[str, Any]]:
        """Find a control by name."""
        if app:
            hwnd = self._find_window_by_app(app)
            if hwnd:
                self._focus_window(hwnd)
        else:
            hwnd = 0
        
        res = self._do_list_controls(hwnd if hwnd else None, max_items, True)
        controls = res.get("controls", [])
        target = name.strip().lower()
        
        exact = None
        partial = None
        for el in controls:
            label = str(el.get("name") or "").strip().lower()
            if not label:
                continue
            if label == target:
                exact = el
                break
            if partial is None and target in label:
                partial = el
        
        return exact or partial

    def _annotate_element_name(self, el, name: str, ctype_id: int) -> str:
        """Annotate browser tab Close buttons with their parent TabItem title."""
        if ctype_id == self._mod.UIA_ButtonControlTypeId and name.strip().lower() in ("close", "close tab"):
            try:
                walker = self._iu.ControlViewWalker
                parent = walker.GetParentElement(el)
                if parent and parent.CurrentControlType == self._mod.UIA_TabItemControlTypeId:
                    tab_title = (parent.CurrentName or "").strip()
                    if tab_title:
                        return f"Close {tab_title}"
            except Exception:
                pass
        return name

    def _do_element_from_point(self, x: int, y: int) -> Optional[Dict[str, Any]]:
        """Inspect live UIA element at physical screen coordinates (x, y)."""
        import ctypes.wintypes as w

        pt = w.POINT(int(x), int(y))
        el = self._iu.ElementFromPoint(pt)
        if not el:
            return None
        try:
            ctype_id = el.CurrentControlType
            raw_name = el.CurrentName or ""
            name = self._annotate_element_name(el, raw_name, ctype_id)
            return {
                "name": name,
                "role": self._control_type_name(ctype_id),
                "automationId": el.CurrentAutomationId or "",
                "isPassword": bool(el.CurrentIsPassword),
            }
        except Exception:
            return None

    def _do_get_focused_element(self) -> Optional[Dict[str, Any]]:
        """Return the UIA element currently holding keyboard focus, with editable metadata."""
        el = self._iu.GetFocusedElement()
        if not el:
            return None
        try:
            ctype_id = el.CurrentControlType
            raw_name = el.CurrentName or ""
            name = self._annotate_element_name(el, raw_name, ctype_id)
            auto_id = el.CurrentAutomationId or ""
            aria_role = ""
            aria_props = ""
            try:
                aria_role = str(getattr(el, "CurrentAriaRole", "") or el.GetCurrentPropertyValue(30101) or "").strip()
            except Exception:
                aria_role = ""
            try:
                aria_props = str(getattr(el, "CurrentAriaProperties", "") or el.GetCurrentPropertyValue(30102) or "").strip()
            except Exception:
                aria_props = ""

            is_editable = ctype_id in (self._mod.UIA_EditControlTypeId, self._mod.UIA_ComboBoxControlTypeId)
            if not is_editable and aria_role.lower() in ("textbox", "searchbox", "combobox", "spinbutton"):
                is_editable = True
            if not is_editable and ctype_id == self._mod.UIA_DocumentControlTypeId and auto_id != "RootWebArea":
                if "multiline=true" in aria_props.lower():
                    is_editable = True
                else:
                    try:
                        import ctypes.wintypes as wt

                        vp_obj = el.GetCurrentPattern(self._mod.UIA_ValuePatternId)
                        if vp_obj:
                            vp = vp_obj.QueryInterface(self._mod.IUIAutomationValuePattern)
                            if not vp.CurrentIsReadOnly:
                                r = el.CurrentBoundingRectangle
                                el_area = max(0.0, (r.right - r.left) * (r.bottom - r.top)) if r else 0.0
                                fg_hwnd = ctypes.WinDLL("user32").GetForegroundWindow()
                                fg_r = wt.RECT()
                                ctypes.WinDLL("user32").GetWindowRect(fg_hwnd, ctypes.byref(fg_r))
                                fg_area = max(1.0, float((fg_r.right - fg_r.left) * (fg_r.bottom - fg_r.top)))
                                if 0.0 < el_area < (0.65 * fg_area):
                                    is_editable = True
                    except Exception:
                        pass
            if not is_editable and ctype_id not in (
                self._mod.UIA_DocumentControlTypeId,
                self._mod.UIA_WindowControlTypeId,
                self._mod.UIA_PaneControlTypeId,
                self._mod.UIA_TabItemControlTypeId,
                self._mod.UIA_ButtonControlTypeId,
            ):
                try:
                    vp_obj = el.GetCurrentPattern(self._mod.UIA_ValuePatternId)
                    if vp_obj:
                        vp = vp_obj.QueryInterface(self._mod.IUIAutomationValuePattern)
                        if not vp.CurrentIsReadOnly:
                            is_editable = True
                except Exception:
                    pass
            return {
                "name": name,
                "role": self._control_type_name(ctype_id),
                "ariaRole": aria_role,
                "editable": bool(is_editable),
                "automationId": auto_id,
                "isPassword": bool(el.CurrentIsPassword),
            }
        except Exception:
            return None

    def _do_invoke_element(self, ctrl: Dict[str, Any], hwnd: Optional[int] = None) -> Dict[str, Any]:
        """Directly invoke a control dict via UIA InvokePattern or SelectionItemPattern."""
        import ctypes.wintypes as w

        el = None
        if hwnd is None:
            hwnd = self._find_window_for_control(ctrl)
        if hwnd:
            root = self._iu.ElementFromHandle(hwnd)
            if root:
                el = self._find_element_by_identity(root, ctrl)
        if not el and "cx" in ctrl and "cy" in ctrl:
            try:
                el = self._iu.ElementFromPoint(w.POINT(int(ctrl["cx"]), int(ctrl["cy"])))
            except Exception:
                el = None
        if not el:
            return {"success": False, "error": "Could not locate UIA element for direct invoke"}

        role = str(ctrl.get("type") or ctrl.get("control_type") or "").lower()
        if role == "checkbox":
            try:
                pattern_obj = el.GetCurrentPattern(self._mod.UIA_TogglePatternId)
                if pattern_obj:
                    tp = pattern_obj.QueryInterface(self._mod.IUIAutomationTogglePattern)
                    before_st = tp.CurrentToggleState
                    tp.Toggle()
                    time.sleep(0.04)
                    after_st = tp.CurrentToggleState
                    if after_st != before_st:
                        return {"success": True, "pattern": "TogglePattern", "result": f"Toggled '{ctrl.get('name', '')}'"}
                    return {"success": False, "error": "TogglePattern did not change CheckBox state"}
            except Exception:
                pass
        if role == "tabitem":
            try:
                pattern_obj = el.GetCurrentPattern(self._mod.UIA_SelectionItemPatternId)
                if pattern_obj:
                    sip = pattern_obj.QueryInterface(self._mod.IUIAutomationSelectionItemPattern)
                    sip.Select()
                    return {"success": True, "pattern": "SelectionItemPattern", "result": f"Selected '{ctrl.get('name', '')}'"}
            except Exception:
                pass
        try:
            pattern_obj = el.GetCurrentPattern(self._mod.UIA_InvokePatternId)
            if pattern_obj:
                ip = pattern_obj.QueryInterface(self._mod.IUIAutomationInvokePattern)
                ip.Invoke()
                return {"success": True, "pattern": "InvokePattern", "result": f"Invoked '{ctrl.get('name', '')}'"}
        except Exception:
            pass
        try:
            pattern_obj = el.GetCurrentPattern(self._mod.UIA_SelectionItemPatternId)
            if pattern_obj:
                sip = pattern_obj.QueryInterface(self._mod.IUIAutomationSelectionItemPattern)
                sip.Select()
                return {"success": True, "pattern": "SelectionItemPattern", "result": f"Selected '{ctrl.get('name', '')}'"}
        except Exception:
            pass
        return {"success": False, "error": "Control does not support InvokePattern or SelectionItemPattern"}
    
    # ─── Helpers (run on worker thread) ──────────────────────────────────────
    
    def _control_type_name(self, ctype_id: int) -> str:
        """Map UIA control type ID to name."""
        # Common control type IDs
        type_map = {
            50000: "Button",
            50001: "Calendar",
            50002: "CheckBox",
            50003: "ComboBox",
            50004: "Edit",
            50005: "Hyperlink",
            50006: "Image",
            50007: "ListItem",
            50008: "List",
            50009: "Menu",
            50010: "MenuBar",
            50011: "MenuItem",
            50012: "ProgressBar",
            50013: "RadioButton",
            50014: "ScrollBar",
            50015: "Slider",
            50016: "Spinner",
            50017: "StatusBar",
            50018: "Tab",
            50019: "TabItem",
            50020: "Text",
            50021: "ToolBar",
            50022: "ToolTip",
            50023: "Tree",
            50024: "TreeItem",
            50025: "Custom",
            50026: "Group",
            50027: "Thumb",
            50028: "DataGrid",
            50029: "DataItem",
            50030: "Document",
            50031: "SplitButton",
            50032: "Window",
            50033: "Pane",
            50034: "Header",
            50035: "HeaderItem",
            50036: "Table",
            50037: "TitleBar",
            50038: "Separator",
        }
        return type_map.get(ctype_id, f"Unknown({ctype_id})")
    
    def _find_window_by_app(self, app: str) -> Optional[int]:
        """Find window HWND by app name."""
        import ctypes.wintypes as w
        import psutil
        
        want = (app or "").lower().strip().removesuffix(".exe")
        if not want or want in {"active", "current", "this"}:
            return ctypes.windll.user32.GetForegroundWindow() or None
        
        from nexus_tools.screen_probe import _APP_EXE_ALIASES
        alias = _APP_EXE_ALIASES.get(want, want)
        
        user32 = ctypes.windll.user32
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
        return best[0] if best else None
    
    def _focus_window(self, hwnd: int) -> bool:
        """Focus a window using AttachThreadInput."""
        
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
    
    def _find_window_for_control(self, ctrl: Dict[str, Any]) -> Optional[int]:
        """Find the HWND for a control (by process ID)."""
        import ctypes.wintypes as w
        
        proc_id = ctrl.get("processId")
        if not proc_id:
            return self._last_foreground_hwnd or None
        
        user32 = ctypes.windll.user32
        best: List[int] = []
        
        @ctypes.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
        def _each(hwnd: int, _lp: int) -> bool:
            pid = w.DWORD()
            user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            if pid.value == proc_id and user32.IsWindowVisible(hwnd):
                best.append(hwnd)
            return True
        
        user32.EnumWindows(_each, 0)
        return best[0] if best else None
    
    def _find_element_by_identity(self, root, ctrl: Dict[str, Any]):
        """Find UIA element by automationId + name (or name alone) within root."""
        auto_id = ctrl.get("automationId")
        name = ctrl.get("name")

        if auto_id and name:
            cond_aid = self._iu.CreatePropertyCondition(self._mod.UIA_AutomationIdPropertyId, auto_id)
            cond_name = self._iu.CreatePropertyCondition(self._mod.UIA_NamePropertyId, name)
            cond = self._iu.CreateAndCondition(cond_aid, cond_name)
            elements = root.FindAll(self._mod.TreeScope_Descendants, cond)
            if elements.Length > 0:
                return elements.GetElement(0)

        if auto_id and not name:
            cond = self._iu.CreatePropertyCondition(self._mod.UIA_AutomationIdPropertyId, auto_id)
            elements = root.FindAll(self._mod.TreeScope_Descendants, cond)
            if elements.Length > 0:
                return elements.GetElement(0)

        if name:
            cond = self._iu.CreatePropertyCondition(self._mod.UIA_NamePropertyId, name)
            elements = root.FindAll(self._mod.TreeScope_Descendants, cond)
            if elements.Length > 0:
                return elements.GetElement(0)

        return None


# Global singleton accessor
def get_uia_worker() -> UIAWorker:
    """Get the global UIAWorker singleton."""
    return UIAWorker()


# Convenience functions for backward compatibility / easy imports
def uia_get_foreground_window() -> Dict[str, Any]:
    """Get foreground window via UIA worker (with PowerShell fallback)."""
    try:
        return get_uia_worker().get_foreground_window()
    except Exception as e:
        logger.warning(f"UIAWorker get_foreground_window failed, falling back: {e}")
        from nexus_tools.screen_probe import get_foreground_window as ps_get_foreground
        return ps_get_foreground()


def uia_list_controls(hwnd: Optional[int] = None, max_items: int = 60, include_text: bool = False) -> Dict[str, Any]:
    """List controls via UIA worker (with PowerShell fallback)."""
    try:
        return get_uia_worker().list_controls(hwnd, max_items, include_text)
    except Exception as e:
        logger.warning(f"UIAWorker list_controls failed, falling back: {e}")
        from nexus_tools.screen_probe import list_foreground_controls as ps_list_controls
        return ps_list_controls(max_items, include_text)


def uia_invoke_control(target: str, app: str = "", control_type: str = "") -> Dict[str, Any]:
    """Invoke control via UIA worker (with PowerShell fallback)."""
    try:
        return get_uia_worker().invoke_control(target, app, control_type)
    except Exception as e:
        logger.warning(f"UIAWorker invoke_control failed: {e}")
        return {"success": False, "error": f"UIA invoke failed: {e}"}


def uia_set_value(target: str, value: str, app: str = "") -> Dict[str, Any]:
    """Set value via UIA worker."""
    try:
        return get_uia_worker().set_value(target, value, app)
    except Exception as e:
        logger.warning(f"UIAWorker set_value failed: {e}")
        return {"success": False, "error": f"UIA set_value failed: {e}"}


def uia_find_control(name: str, app: str = "", max_items: int = 120) -> Optional[Dict[str, Any]]:
    """Find control via UIA worker."""
    try:
        return get_uia_worker().find_control(name, app, max_items)
    except Exception as e:
        logger.warning(f"UIAWorker find_control failed: {e}")
        return None


def uia_element_from_point(x: int, y: int) -> Optional[Dict[str, Any]]:
    """Inspect live UIA element at physical coordinates (x, y) via UIA worker."""
    try:
        return get_uia_worker().element_from_point(x, y)
    except Exception as e:
        logger.debug(f"UIAWorker element_from_point failed: {e}")
        return None


def uia_get_focused_element() -> Optional[Dict[str, Any]]:
    """Return currently focused UIA element via UIA worker."""
    try:
        return get_uia_worker().get_focused_element()
    except Exception as e:
        logger.debug(f"UIAWorker get_focused_element failed: {e}")
        return None


def uia_invoke_element(ctrl: Dict[str, Any], hwnd: Optional[int] = None) -> Dict[str, Any]:
    """Directly invoke a control dict via UIA InvokePattern/SelectionItemPattern."""
    try:
        return get_uia_worker().invoke_element(ctrl, hwnd)
    except Exception as e:
        logger.debug(f"UIAWorker invoke_element failed: {e}")
        return {"success": False, "error": f"UIA invoke_element failed: {e}"}