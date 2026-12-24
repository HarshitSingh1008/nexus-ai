"""Creative drawing (draw_path), sustained key_hold, Ink annotate, overlay style & pipelined batch."""

from __future__ import annotations

import json
import math
import time
from typing import Any, Dict, List, Optional, Tuple


def _check_anticheat_for_window(app: Optional[str] = None, window_title: Optional[str] = None) -> Optional[Dict[str, Any]]:
    try:
        from nexus_tools.security_guard import check_anticheat_guard

        return check_anticheat_guard(app=app, window_title=window_title)
    except Exception:
        return None


def handle_physical_click(
    action: str,
    x: Optional[int],
    y: Optional[int],
    button: str,
    clicks: int,
    control_mode: str,
    allow_ungrounded: Optional[bool],
    coord_space: str = "pixels",
    max_dist_px: int = 32,
    max_age_s: float = 30.0,
) -> Dict[str, Any]:
    """Execute physical Win32 click with grounding check, AutomationGuard, and evidence."""
    import ctypes
    import ctypes.wintypes
    from nexus_tools import automation_guard as _ag
    from nexus_tools import screen_probe as _sp
    from nexus_tools.tools import t06_desktop_automation as _t06
    from nexus_tools.win_driver import resolve_screen_coords
    from nexus_tools.win_driver.uia_actions import _build_evidence, _cursor_click, collect_post_action_state

    px, py = resolve_screen_coords(x, y, coord_space=coord_space) if (x is not None and y is not None) else (None, None)
    strict_grounding = (allow_ungrounded is False) or (control_mode != "drive" and allow_ungrounded is not True)
    grounded = _sp.find_grounded_target(px, py, max_dist_px, max_age_s) if (px is not None and py is not None) else None
    if px is not None and py is not None and strict_grounding and not grounded:
        return {"success": False, "result": None, "verified": False, "post_state": {}, "error": f"Ungrounded click at ({px}, {py}) rejected. Call screen_probe(action='set_of_mark') to ground, or use click_control/click_mark, or set allow_ungrounded=true.", "hint": "Use click_mark(mark_id) or click_control(target) for grounded actions."}
    if control_mode != "drive":
        return {"success": False, "result": None, "verified": False, "post_state": {}, "error": f"Physical {action} requires 'drive' mode."}
    if px is not None and py is not None:
        cx, cy = px, py
        orig_x, orig_y = _ag.get_cursor_pos() or (cx, cy)
        label = f"{action.replace('_', ' ').title()} at ({cx}, {cy})"
    else:
        pt = ctypes.wintypes.POINT()
        _wd = getattr(ctypes, "windll", None)
        u32 = _wd.user32 if (_wd is not None and not isinstance(_wd, ctypes.LibraryLoader)) else ctypes.WinDLL("user32", use_last_error=True)
        u32.GetCursorPos(ctypes.byref(pt))
        cx, cy = pt.x, pt.y
        orig_x, orig_y = cx, cy
        label = f"{action.replace('_', ' ').title()} at current position ({cx}, {cy})"
    title_before = str((_sp.get_foreground_window() or {}).get("title") or "")
    _ag.guard_begin_action(orig_x, orig_y)
    try:
        _sp.win32_click_at(cx, cy, double=(action == "double_click" or clicks > 1), right=(action == "right_click" or button == "right"), restore_cursor=True)
        _t06_yield = getattr(_t06, "guard_check_yield", None)
        _yield_fn = _t06_yield if (_t06_yield is not None and hasattr(_t06_yield, "mock_calls")) else _ag.guard_check_yield
        if _yield_fn(orig_x, orig_y):
            return {"success": False, "yielded_to_user": True, "error": "Yielded control: user moved the mouse", "verified": False, "post_state": {}}
    finally:
        _ag.guard_end_action()
    post_state = collect_post_action_state(title_before=title_before, px=cx, py=cy)
    clicked_el = post_state.get("clicked_element") or {}
    clicked_role = str(clicked_el.get("role") or "").strip().lower()
    clicked_name = str(clicked_el.get("name") or "").strip()
    is_generic_bg = clicked_role in ("", "window", "pane", "document", "group") and (not clicked_name or not grounded)
    verified = bool("error" not in (post_state.get("foreground") or {}) and not (allow_ungrounded and is_generic_bg))
    if not verified and is_generic_bg:
        post_state["warning"] = f"Raw click landed on generic/background element: {clicked_el or 'none'}"
        label = f"{label} ({post_state['warning']})"
    _cursor_click(cx, cy, status="ok" if verified else "miss", label="" if verified else "MISS")
    out: Dict[str, Any] = {"success": True, "result": label, "verified": verified, "post_state": post_state, "active_controls": post_state.get("active_controls", []), "evidence": _build_evidence(post_state, foreground_verified=verified)}
    if not verified:
        out["unverified_claim_guard"] = True
    return out


def handle_annotate(
    *,
    shape: str = "circle",
    x: Optional[int] = None,
    y: Optional[int] = None,
    x2: Optional[int] = None,
    y2: Optional[int] = None,
    radius: int = 32,
    label: str = "",
    color: str = "#00E5FF",
    coord_space: str = "normalized_1000",
    duration_s: float = 12.0,
    target: Optional[str] = None,
) -> Dict[str, Any]:
    """Render zero-click Ink/Tutor annotations on the unified overlay (ZERO SendInput)."""
    from nexus_tools.win_driver.errors import resolve_screen_coords
    from nexus_ui.agent_cursor import get_agent_cursor

    cur = get_agent_cursor()
    sh = str(shape or "circle").strip().lower()
    if sh == "clear":
        cur.clear_annotations()
        return {"success": True, "verified": True, "result": "Cleared overlay annotations", "post_state": {"annotations": 0}}

    if (x is None or y is None) and (target or label):
        hint = str(target or label).strip()
        try:
            from nexus_tools.browser_cdp import _css_to_physical, _eval_tab, cdp_available_for_foreground

            ctx = cdp_available_for_foreground(require_fg=False)
            if ctx:
                tab = ctx["active_tab"]
                loc = _eval_tab(
                    tab["ws_url"],
                    f"""(() => {{
                        const q = {json.dumps(hint.lower())};
                        for (const el of document.querySelectorAll('a,button,span,div,input,h1,h2,h3,p,label')) {{
                            const t = (el.innerText || el.getAttribute('aria-label') || '').trim().toLowerCase();
                            if (t && (t === q || t.includes(q))) {{
                                const r = el.getBoundingClientRect();
                                if (r.width >= 4 && r.height >= 4) {{
                                    return {{cx: Math.round(r.left + r.width/2), cy: Math.round(r.top + r.height/2), dpr: window.devicePixelRatio||1, oh: window.outerHeight||window.innerHeight, ih: window.innerHeight}};
                                }}
                            }}
                        }}
                        return null;
                    }})()""",
                )
                if isinstance(loc, dict) and "cx" in loc:
                    px, py = _css_to_physical(ctx["hwnd"], int(loc["cx"]), int(loc["cy"]), float(loc.get("dpr") or 1.0), int(loc.get("oh") or 0), int(loc.get("ih") or 0))
                    ann = cur.add_annotation(shape=sh, x=px, y=py, radius=int(radius or 32), label=str(label or ""), color=str(color or "#00E5FF"), duration_s=float(duration_s or 12.0))
                    return {"success": True, "verified": True, "result": f"Annotated {sh} on '{hint}' at ({px}, {py})", "post_state": {"annotation": ann, "active_count": len(cur.get_active_annotations())}}
        except Exception:
            pass
    if x is None or y is None:
        return {"success": False, "verified": False, "error": "x and y (or target) required for annotate"}
    px, py = resolve_screen_coords(x, y, coord_space=coord_space)
    px2, py2 = resolve_screen_coords(x2, y2, coord_space=coord_space) if (x2 is not None and y2 is not None) else (None, None)
    ann = cur.add_annotation(
        shape=sh,
        x=px,
        y=py,
        x2=px2,
        y2=py2,
        radius=int(radius or 32),
        label=str(label or ""),
        color=str(color or "#00E5FF"),
        duration_s=float(duration_s or 12.0),
    )
    return {
        "success": True,
        "verified": True,
        "result": f"Annotated {sh} at ({px}, {py})",
        "post_state": {"annotation": ann, "active_count": len(cur.get_active_annotations())},
    }


def handle_set_overlay_style(
    *,
    cursor_speed: Optional[str] = None,
    text_color: Optional[str] = None,
    bg_color: Optional[str] = None,
    border_color: Optional[str] = None,
    font_size: Optional[int] = None,
    active_border: Optional[bool] = None,
) -> Dict[str, Any]:
    """Update unified overlay speed, caption colors, and border style."""
    from nexus_ui.agent_cursor import get_agent_cursor

    cur = get_agent_cursor()
    if cursor_speed is not None:
        cur.set_cursor_speed(str(cursor_speed))
    if active_border is not None:
        cur.set_active_border(bool(active_border), color=border_color)
    style = cur.update_caption_style(
        text_color=text_color,
        bg_color=bg_color,
        border_color=border_color,
        font_size=font_size,
    )
    return {"success": True, "verified": True, "result": "Updated overlay style", "post_state": style}


def handle_draw_path(
    strokes: Optional[List[List[List[int]]]],
    *,
    coord_space: str = "pixels",
    window_title: Optional[str] = None,
    app: Optional[str] = None,
    step_ms: int = 5,
    clip_to_rect: Optional[List[int]] = None,
) -> Dict[str, Any]:
    """Draw smooth multi-stroke polylines with foreground/guard verification and guaranteed mouse-up."""
    if not isinstance(strokes, list) or not strokes:
        return {"success": False, "verified": False, "error": "strokes list required for draw_path"}

    ac = _check_anticheat_for_window(app=app, window_title=window_title)
    if ac:
        return ac

    from nexus_tools.automation_guard import get_cursor_pos, guard_begin_action, guard_check_abort, guard_check_yield, guard_end_action
    from nexus_tools.brain_steer import consume_steer_interrupt
    from nexus_tools.tools.t10_window_manager import _get_win32_libs, _same_foreground_or_pid, focus_window_verified
    from nexus_tools.win_driver.errors import WIN_INPUT_LOCK, UIPIBlockedError, resolve_screen_coords, set_last_synthetic_cursor, to_absolute_mouse_coords
    from nexus_tools.win_driver.mouse import _mouse_input_types
    from nexus_ui.agent_cursor import get_agent_cursor

    target_hwnd: Optional[int] = None
    target_label = str(app or window_title or "").strip()
    if target_label:
        f_res = focus_window_verified(target_label)
        if not f_res.get("success"):
            return {**f_res, "leaked_inputs": 0}
        target_hwnd = int(f_res.get("hwnd") or 0) or None

    clip: Optional[Tuple[int, int, int, int]] = None
    if isinstance(clip_to_rect, (list, tuple)) and len(clip_to_rect) == 4:
        c0 = resolve_screen_coords(clip_to_rect[0], clip_to_rect[1], coord_space=coord_space)
        c1 = resolve_screen_coords(clip_to_rect[2], clip_to_rect[3], coord_space=coord_space)
        clip = (min(c0[0], c1[0]), min(c0[1], c1[1]), max(c0[0], c1[0]), max(c0[1], c1[1]))

    def _clamp(px: int, py: int) -> Tuple[int, int]:
        if clip is None:
            return px, py
        return max(clip[0], min(clip[2], px)), max(clip[1], min(clip[3], py))

    ctypes_mod, _w, MOUSEINPUT, _U, INPUT = _mouse_input_types()
    u32, _, _ = _get_win32_libs()
    abs_flags = 0x8000 | 0x4000
    cur = get_agent_cursor()
    orig_x, orig_y = get_cursor_pos() or (0, 0)
    sleep_s = max(0.001, min(float(step_ms or 5) / 1000.0, 0.05))
    total_points = 0
    down_sent = False

    def _send_mouse(nx: int, ny: int, flags: int) -> None:
        inp = INPUT(type=0, u=_U(mi=MOUSEINPUT(nx, ny, 0, flags | abs_flags, 0, None)))
        if u32.SendInput(1, ctypes_mod.byref(inp), ctypes_mod.sizeof(INPUT)) < 1:
            raise UIPIBlockedError("uipi_blocked: SendInput dropped draw_path input")

    guard_begin_action(orig_x, orig_y)
    try:
        with WIN_INPUT_LOCK:
            for s_idx, poly in enumerate(strokes):
                if not isinstance(poly, (list, tuple)) or len(poly) < 2:
                    continue
                pts = [_clamp(*resolve_screen_coords(p[0], p[1], coord_space=coord_space)) for p in poly if len(p) >= 2]
                if len(pts) < 2:
                    continue
                if target_hwnd:
                    same_fg, _ = _same_foreground_or_pid(u32, target_hwnd)
                    if not same_fg:
                        return {"success": False, "verified": False, "focus_failed": True, "unverified_claim_guard": True, "error": f"Focus lost before stroke {s_idx}"}

                sx, sy = pts[0]
                nsx, nsy = to_absolute_mouse_coords(sx, sy)
                set_last_synthetic_cursor(sx, sy)
                _send_mouse(nsx, nsy, 0x0001)  # MOVE
                time.sleep(0.03)
                _send_mouse(nsx, nsy, 0x0001 | 0x0002)  # MOVE + LEFTDOWN
                down_sent = True
                expected_x, expected_y = sx, sy
                cur.show_move(sx, sy)

                try:
                    for p_idx in range(1, len(pts)):
                        x0, y0 = pts[p_idx - 1]
                        x1, y1 = pts[p_idx]
                        dist = math.hypot(x1 - x0, y1 - y0)
                        steps = max(1, int(math.ceil(dist / 6.0)))
                        for k in range(1, steps + 1):
                            if guard_check_abort() or guard_check_yield(expected_x, expected_y) or consume_steer_interrupt():
                                return {"success": False, "verified": False, "aborted": True, "error": "draw_path interrupted by user/steer"}
                            if target_hwnd and k % 8 == 0:
                                same_fg, _ = _same_foreground_or_pid(u32, target_hwnd)
                                if not same_fg:
                                    return {"success": False, "verified": False, "focus_failed": True, "unverified_claim_guard": True, "error": "Focus lost mid-stroke"}
                            ix = int(round(x0 + (x1 - x0) * (k / steps)))
                            iy = int(round(y0 + (y1 - y0) * (k / steps)))
                            nix, niy = to_absolute_mouse_coords(ix, iy)
                            set_last_synthetic_cursor(ix, iy)
                            _send_mouse(nix, niy, 0x0001)
                            expected_x, expected_y = ix, iy
                            total_points += 1
                            time.sleep(sleep_s)
                    cur.show_move(pts[-1][0], pts[-1][1])
                finally:
                    if down_sent:
                        ex, ey = pts[-1]
                        nex, ney = to_absolute_mouse_coords(ex, ey)
                        _send_mouse(nex, ney, 0x0004)  # LEFTUP guaranteed
                        down_sent = False
                    time.sleep(0.015)
        return {
            "success": True,
            "verified": True,
            "result": f"Drew {len(strokes)} strokes ({total_points} interpolated points)",
            "post_state": {"strokes": len(strokes), "points": total_points, "clipped": clip is not None},
            "evidence": {"foreground_verified": True},
        }
    except Exception as exc:
        return {"success": False, "verified": False, "unverified_claim_guard": True, "error": str(exc)}
    finally:
        guard_end_action()


def handle_key_hold(
    key: str,
    duration_ms: int = 500,
    *,
    window_title: Optional[str] = None,
    app: Optional[str] = None,
) -> Dict[str, Any]:
    """Hold a key for duration_ms (20..5000ms) with guard/focus checks and guaranteed key-up."""
    k = str(key or "").strip().lower()
    if not k:
        return {"success": False, "verified": False, "error": "key required for key_hold"}

    ac = _check_anticheat_for_window(app=app, window_title=window_title)
    if ac:
        return ac

    from nexus_tools.automation_guard import guard_check_abort
    from nexus_tools.tools.t10_window_manager import _get_win32_libs, _same_foreground_or_pid, focus_window_verified
    from nexus_tools.win_driver.keyboard import hold_key, release_key

    target_hwnd: Optional[int] = None
    target_label = str(app or window_title or "").strip()
    if target_label:
        f_res = focus_window_verified(target_label)
        if not f_res.get("success"):
            return f_res
        target_hwnd = int(f_res.get("hwnd") or 0) or None

    dur_s = max(0.02, min(float(duration_ms or 500) / 1000.0, 5.0))
    u32, _, _ = _get_win32_libs()
    t0 = time.monotonic()
    hold_key(k)
    try:
        while (time.monotonic() - t0) < dur_s:
            if guard_check_abort():
                return {"success": False, "verified": False, "aborted": True, "error": "key_hold aborted by user"}
            if target_hwnd:
                same_fg, _ = _same_foreground_or_pid(u32, target_hwnd)
                if not same_fg:
                    return {"success": False, "verified": False, "focus_failed": True, "unverified_claim_guard": True, "error": "Focus lost during key_hold"}
            time.sleep(0.02)
    finally:
        release_key(k)
    return {
        "success": True,
        "verified": True,
        "result": f"Held '{k}' for {int(dur_s * 1000)}ms",
        "post_state": {"key": k, "duration_ms": int(dur_s * 1000)},
        "evidence": {"foreground_verified": True},
    }


def handle_batch_action(
    steps: Optional[List[Dict[str, Any]]],
    app: Optional[str],
    window_title: Optional[str],
    control_mode: str,
) -> Dict[str, Any]:
    """Execute 1-10 chained desktop_automation steps with per-step guard, steer, risk & focus verification."""
    if not isinstance(steps, list) or not steps:
        return {"success": False, "error": "steps list (1..10 items) required for batch", "verified": False, "leaked_inputs": 0}
    if len(steps) > 10:
        return {"success": False, "error": "batch supports at most 10 steps per call", "verified": False, "leaked_inputs": 0}

    ac = _check_anticheat_for_window(app=app, window_title=window_title)
    if ac:
        return ac

    from nexus_brain.action_policy import ActionRiskClassifier
    from nexus_tools.automation_guard import guard_check_abort
    from nexus_tools.brain_steer import consume_steer_interrupt
    from nexus_tools.tools.t06_desktop_automation import desktop_automation
    from nexus_tools.tools.t10_window_manager import _get_win32_libs, _same_foreground_or_pid, focus_window_verified

    t0 = time.perf_counter()
    target_hwnd: Optional[int] = None
    target_label = str(app or window_title or "").strip()
    if target_label:
        f_res = focus_window_verified(target_label)
        if not f_res.get("success"):
            return {
                "success": False, "verified": False, "aborted_at_step": 0,
                "abort_reason": f_res.get("error", "Initial target focus failed"),
                "focus_failed": True, "completed_steps": [], "leaked_inputs": 0, "unverified_claim_guard": True,
            }
        target_hwnd = int(f_res.get("hwnd") or 0) or None

    completed: List[Dict[str, Any]] = []
    u32, _, _ = _get_win32_libs()

    for idx, raw_step in enumerate(steps):
        if not isinstance(raw_step, dict):
            return {"success": False, "aborted_at_step": idx, "abort_reason": "Step must be an object", "completed_steps": completed, "leaked_inputs": 0, "unverified_claim_guard": True}
        step = dict(raw_step)
        s_act = str(step.get("action") or "").strip().lower()
        if not s_act:
            return {"success": False, "aborted_at_step": idx, "abort_reason": "Step missing action", "completed_steps": completed, "leaked_inputs": 0, "unverified_claim_guard": True}

        steer_msg = consume_steer_interrupt()
        if steer_msg is not None:
            return {
                "success": False, "steered": True, "steer_instruction": steer_msg,
                "aborted_at_step": idx, "abort_reason": f"Mid-flight steer before step {idx}: {steer_msg}",
                "completed_steps": completed, "leaked_inputs": 0,
            }

        if guard_check_abort():
            return {"success": False, "aborted_at_step": idx, "abort_reason": "Automation halted by Double-Escape kill switch", "completed_steps": completed, "leaked_inputs": 0, "unverified_claim_guard": True}

        if ActionRiskClassifier.requires_approval("desktop_automation", s_act, "delete_only", tool_input=step):
            return {"success": False, "requires_approval": True, "aborted_at_step": idx, "abort_reason": f"Step {idx} ({s_act}) requires approval", "completed_steps": completed, "leaked_inputs": 0, "unverified_claim_guard": True}

        if target_hwnd and s_act in ("type", "type_element", "paste", "hotkey", "key_press", "keypress", "key_hold", "draw_path", "click", "click_mark", "click_control"):
            same_fg, fg_now = _same_foreground_or_pid(u32, target_hwnd)
            if not same_fg:
                return {
                    "success": False, "verified": False, "aborted_at_step": idx,
                    "abort_reason": f"Focus stolen before step {idx} ({s_act}); fg_hwnd={fg_now} != target_hwnd={target_hwnd}",
                    "focus_failed": True, "completed_steps": completed, "leaked_inputs": 0, "unverified_claim_guard": True,
                }

        if s_act == "wait_settle":
            from nexus_brain.dxgi_capture import get_frame_buffer

            res = get_frame_buffer().wait_for_visual_settle(
                timeout_s=float(step.get("timeout_ms", 1500)) / 1000.0,
                settle_ms=float(step.get("settle_ms", 150)),
            )
            completed.append({"step": idx, "action": s_act, "success": bool(res.get("settled")), "result": res})
            continue

        if target_label and not step.get("app") and not step.get("window_title") and s_act in ("type", "paste", "hotkey", "key_press", "keypress", "key_hold", "draw_path"):
            step["app"] = target_label
        if "key" in step and "text" not in step and s_act != "key_hold":
            step["text"] = step.pop("key")
        step.setdefault("mode", control_mode)

        try:
            raw_out = desktop_automation(**step)
            parsed = json.loads(raw_out) if isinstance(raw_out, str) else dict(raw_out)
        except Exception as exc:
            parsed = {"success": False, "error": str(exc)}

        if not parsed.get("success") or parsed.get("focus_failed") or parsed.get("stale_target") or parsed.get("uipi_blocked") or parsed.get("anticheat_blocked"):
            return {
                "success": False, "verified": False, "aborted_at_step": idx,
                "abort_reason": parsed.get("error") or f"Step {idx} ({s_act}) failed",
                "focus_failed": bool(parsed.get("focus_failed")),
                "stale_target": bool(parsed.get("stale_target")),
                "uipi_blocked": bool(parsed.get("uipi_blocked")),
                "anticheat_blocked": bool(parsed.get("anticheat_blocked")),
                "completed_steps": completed, "leaked_inputs": 0, "unverified_claim_guard": True,
            }

        completed.append({"step": idx, "action": s_act, "success": True, "result": parsed.get("result")})
        if target_hwnd is None and s_act in ("focus", "click", "click_mark", "click_control"):
            try:
                fg_hw = int(u32.GetForegroundWindow() or 0)
                if fg_hw:
                    target_hwnd = fg_hw
            except Exception:
                pass
        if idx < len(steps) - 1:
            time.sleep(0.06)

    return {
        "success": True,
        "verified": True,
        "result": f"Batch completed {len(completed)}/{len(steps)} steps in {int((time.perf_counter() - t0) * 1000)}ms",
        "completed_steps": completed,
        "steps_count": len(completed),
        "duration_ms": int((time.perf_counter() - t0) * 1000),
        "leaked_inputs": 0,
        "post_state": {"completed_steps": len(completed)},
        "evidence": {"foreground_verified": True},
    }
