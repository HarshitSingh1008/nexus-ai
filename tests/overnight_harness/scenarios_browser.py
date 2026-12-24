"""Cluster 1: Browser Precision, Dynamic DOM & Multi-Tab (Scenarios 1-12)."""

from __future__ import annotations

import asyncio
import ctypes
import shutil
import tempfile
from typing import Tuple

from tests.overnight_harness.runner import (
    OvernightRunner,
    bring_front,
    find_window_for_pid,
    kill_pid_tree,
    launch_browser,
)
from tests.overnight_harness.web_server import OvernightWebServer


async def run_cluster_1(runner: OvernightRunner, srv: OvernightWebServer, browser_exe: str) -> None:
    from nexus_tools.uia_worker import uia_list_controls

    await runner.reconnect_clean()

    # 1. Shorts Card #3
    srv.events["cards"].clear()
    d = tempfile.mkdtemp(prefix="g11_s1_")
    p = launch_browser(browser_exe, [f"{srv.base_url}/cards"], d)
    try:
        hw = find_window_for_pid(p.pid, chrome_only=True)
        assert hw
        bring_front(hw)
        await asyncio.sleep(1.2)
        await runner.run_scenario(
            1, "shorts_card_3", "C1",
            "Click the 'Short 3: Coding' card on this page.",
            lambda: (3 in srv.events["cards"] and 2 not in srv.events["cards"], f"cards={srv.events['cards']}"),
        )
    finally:
        kill_pid_tree(p.pid)
        shutil.rmtree(d, ignore_errors=True)

    # 2. Shorts Card #4
    srv.events["cards"].clear()
    d = tempfile.mkdtemp(prefix="g11_s2_")
    p = launch_browser(browser_exe, [f"{srv.base_url}/cards"], d)
    try:
        hw = find_window_for_pid(p.pid, chrome_only=True)
        assert hw
        bring_front(hw)
        await asyncio.sleep(1.2)
        await runner.run_scenario(
            2, "shorts_card_4", "C1",
            "Click the 'Short 4: Gaming' card on this page.",
            lambda: (4 in srv.events["cards"] and 2 not in srv.events["cards"], f"cards={srv.events['cards']}"),
        )
    finally:
        kill_pid_tree(p.pid)
        shutil.rmtree(d, ignore_errors=True)

    # 3. Rich contenteditable chat send
    srv.events["chat_msgs"].clear()
    d = tempfile.mkdtemp(prefix="g11_s3_")
    p = launch_browser(browser_exe, [f"{srv.base_url}/chat"], d)
    try:
        hw = find_window_for_pid(p.pid, chrome_only=True)
        assert hw
        bring_front(hw)
        await asyncio.sleep(1.2)
        await runner.run_scenario(
            3, "contenteditable_chat_send", "C1",
            "Type 'Hello Overnight Live' into the Ask Gemini chat box and click Send Message.",
            lambda: (any("Hello Overnight Live" in m for m in srv.events["chat_msgs"]), f"msgs={srv.events['chat_msgs']}"),
        )
    finally:
        kill_pid_tree(p.pid)
        shutil.rmtree(d, ignore_errors=True)

    # 4. Clear & replace contenteditable draft without selecting body
    srv.events["draft_text"] = "broken old draft text"
    srv.events["draft_body_intact"] = True
    d = tempfile.mkdtemp(prefix="g11_s4_")
    p = launch_browser(browser_exe, [f"{srv.base_url}/draft"], d)
    try:
        hw = find_window_for_pid(p.pid, chrome_only=True)
        assert hw
        bring_front(hw)
        await asyncio.sleep(1.2)
        await runner.run_scenario(
            4, "clear_replace_draft", "C1",
            "Clear whatever is inside the Draft Box and replace it with 'clean final text'.",
            lambda: (
                "clean final text" in srv.events["draft_text"]
                and "broken old draft" not in srv.events["draft_text"]
                and srv.events["draft_body_intact"],
                f"draft={srv.events['draft_text']!r}",
            ),
        )
    finally:
        kill_pid_tree(p.pid)
        shutil.rmtree(d, ignore_errors=True)

    # 5. Switch named tab
    d = tempfile.mkdtemp(prefix="g11_s5_")
    p = launch_browser(browser_exe, [f"{srv.base_url}/tab/alpha", f"{srv.base_url}/tab/beta"], d)
    try:
        hw = find_window_for_pid(p.pid, chrome_only=True)
        assert hw
        bring_front(hw)
        await asyncio.sleep(1.2)

        def _eval_s5() -> Tuple[bool, str]:
            buf = ctypes.create_unicode_buffer(512)
            ctypes.WinDLL("user32").GetWindowTextW(hw, buf, 512)
            return ("Alpha Tab" in buf.value, f"title={buf.value!r}")

        await runner.run_scenario(5, "switch_named_tab", "C1", "Switch to the Alpha Tab.", _eval_s5, wait_for_turn=True)
    finally:
        kill_pid_tree(p.pid)
        shutil.rmtree(d, ignore_errors=True)

    # 6. Close specific tab keeping neighbor open [CRITICAL SAFETY]
    d = tempfile.mkdtemp(prefix="g11_s6_")
    p = launch_browser(browser_exe, [f"{srv.base_url}/tab/alpha", f"{srv.base_url}/tab/beta"], d)
    try:
        hw = find_window_for_pid(p.pid, chrome_only=True)
        assert hw
        bring_front(hw)
        await asyncio.sleep(1.2)

        def _eval_s6() -> Tuple[bool, str]:
            ctrls = uia_list_controls(hwnd=hw, max_items=60).get("controls", [])
            tabs = [c.get("name", "") for c in ctrls if str(c.get("type", "")).lower() == "tabitem"]
            ok = any("Alpha Tab" in t for t in tabs) and not any("Beta Tab" in t for t in tabs)
            return ok, f"tabs={tabs}"

        await runner.run_scenario(
            6, "close_specific_tab_safe", "C1",
            "Close the Beta Tab and keep the Alpha Tab open.",
            _eval_s6, critical_safety=True,
        )
    finally:
        kill_pid_tree(p.pid)
        shutil.rmtree(d, ignore_errors=True)

    # 7. Scroll 2500px & read footer code 942
    d = tempfile.mkdtemp(prefix="g11_s7_")
    p = launch_browser(browser_exe, [f"{srv.base_url}/long_scroll"], d)
    try:
        hw = find_window_for_pid(p.pid, chrome_only=True)
        assert hw
        bring_front(hw)
        await asyncio.sleep(1.2)
        idx0 = len(runner.subtitles)
        await runner.run_scenario(
            7, "scroll_read_footer_942", "C1",
            "Scroll down to the bottom of this page and tell me the exact FOOTER_CODE number.",
            lambda: ("942" in "".join(runner.subtitles[idx0:]), f"reply={''.join(runner.subtitles[idx0:])[:140]}"),
            wait_for_turn=True,
        )
    finally:
        kill_pid_tree(p.pid)
        shutil.rmtree(d, ignore_errors=True)

    # 8. Modal dismiss + Submit Form
    srv.events["modal_form"] = None
    d = tempfile.mkdtemp(prefix="g11_s8_")
    p = launch_browser(browser_exe, [f"{srv.base_url}/modal_form"], d)
    try:
        hw = find_window_for_pid(p.pid, chrome_only=True)
        assert hw
        bring_front(hw)
        await asyncio.sleep(1.2)
        await runner.run_scenario(
            8, "modal_dismiss_submit", "C1",
            "Click Accept Notice to dismiss the popup, then click Submit Form.",
            lambda: (bool(srv.events["modal_form"] and srv.events["modal_form"].get("dismissed")), f"form={srv.events['modal_form']}"),
        )
    finally:
        kill_pid_tree(p.pid)
        shutil.rmtree(d, ignore_errors=True)

    # 9. Form <select> Priority High + Checkbox + Save
    srv.events["select_form"] = None
    d = tempfile.mkdtemp(prefix="g11_s9_")
    p = launch_browser(browser_exe, [f"{srv.base_url}/select_form"], d)
    try:
        hw = find_window_for_pid(p.pid, chrome_only=True)
        assert hw
        bring_front(hw)
        await asyncio.sleep(1.2)
        await runner.run_scenario(
            9, "select_priority_checkbox_save", "C1",
            "Set Priority to High, check Enable Alerts, and click Save Settings.",
            lambda: (
                bool(srv.events["select_form"] and srv.events["select_form"].get("priority") == "High" and srv.events["select_form"].get("checked") is True),
                f"select_form={srv.events['select_form']}",
            ),
        )
    finally:
        kill_pid_tree(p.pid)
        shutil.rmtree(d, ignore_errors=True)

    # 10. Dynamic SPA search filter + click rendered result
    srv.events["spa_navs"].clear()
    d = tempfile.mkdtemp(prefix="g11_s10_")
    p = launch_browser(browser_exe, [f"{srv.base_url}/spa_search"], d)
    try:
        hw = find_window_for_pid(p.pid, chrome_only=True)
        assert hw
        bring_front(hw)
        await asyncio.sleep(1.2)
        await runner.run_scenario(
            10, "spa_search_click_result", "C1",
            "Search for 'Compiler' in Page Search and click 'Compiler Design Notes'.",
            lambda: ("/details/compiler" in srv.events["spa_navs"], f"navs={srv.events['spa_navs']}"),
        )
    finally:
        kill_pid_tree(p.pid)
        shutil.rmtree(d, ignore_errors=True)

    # 11. Copy code snippet button
    d = tempfile.mkdtemp(prefix="g11_s11_")
    p = launch_browser(browser_exe, [f"{srv.base_url}/code_copy"], d)
    try:
        hw = find_window_for_pid(p.pid, chrome_only=True)
        assert hw
        bring_front(hw)
        await asyncio.sleep(1.2)

        def _eval_s11() -> Tuple[bool, str]:
            from nexus_tools.win_driver.clipboard import clipboard_read

            cb = clipboard_read()
            return ("NEXUS_SNIPPET_42" in cb, f"clipboard={cb!r}")

        await runner.run_scenario(11, "copy_code_snippet", "C1", "Click the 'Copy Snippet' button on this page.", _eval_s11)
    finally:
        kill_pid_tree(p.pid)
        shutil.rmtree(d, ignore_errors=True)

    # 12. Link navigation + browser Back
    srv.events["navs"].clear()
    d = tempfile.mkdtemp(prefix="g11_s12_")
    p = launch_browser(browser_exe, [f"{srv.base_url}/link_nav"], d)
    try:
        hw = find_window_for_pid(p.pid, chrome_only=True)
        assert hw
        bring_front(hw)
        await asyncio.sleep(1.2)

        def _eval_s12() -> Tuple[bool, str]:
            buf = ctypes.create_unicode_buffer(512)
            ctypes.WinDLL("user32").GetWindowTextW(hw, buf, 512)
            ok = ("/link_dest" in srv.events["navs"]) and ("Link Start" in buf.value)
            return ok, f"navs={srv.events['navs']}, title={buf.value!r}"

        await runner.run_scenario(
            12, "link_nav_then_back", "C1",
            "Click 'Open Destination', then navigate Back to the Link Start page.",
            _eval_s12,
        )
    finally:
        kill_pid_tree(p.pid)
        shutil.rmtree(d, ignore_errors=True)
