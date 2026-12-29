"""NEXUS AI v6.2 (Phase 2) — Zero-GPU GUI Grounding Unit Tests."""

from __future__ import annotations

from PIL import Image


def test_v6_2_hybrid_som_deduplicates_uia_and_ocr_and_caps_marks():
    """hybrid_som prioritizes UIA over overlapping OCR boxes and caps total marks <= 80."""
    from nexus_tools.win_driver.hybrid_som import build_hybrid_marks

    img = Image.new("RGB", (800, 600), color=(30, 30, 30))
    uia_boxes = [
        {"name": "Submit", "x": 100, "y": 100, "w": 80, "h": 30, "cx": 140, "cy": 115, "source": "uia"},
    ]
    ocr_boxes = [
        {"text": "Submit", "x": 102, "y": 101, "w": 76, "h": 28, "cx": 140, "cy": 115, "source": "winrt_ocr"},
        {"text": "Settings", "x": 300, "y": 200, "w": 90, "h": 26, "cx": 345, "cy": 213, "source": "winrt_ocr"},
    ]
    res = build_hybrid_marks(uia_boxes, img, ocr_boxes=ocr_boxes, include_icons=False, max_marks=80)
    marks = res["marks"]
    assert len(marks) == 2
    assert marks[0]["source"] == "uia"
    assert marks[1]["source"] == "winrt_ocr"
    assert marks[0]["mark_id"] == 1 and marks[1]["mark_id"] == 2


def test_v6_2_zoom_grounder_round_trip_math():
    """crop_to_active_window -> build_zoom_patch -> map_patch_point_to_screen lands within <= 2px."""
    from nexus_tools.win_driver.zoom_grounder import build_zoom_patch, crop_to_active_window, map_patch_point_to_screen

    full = Image.new("RGB", (1920, 1080), color=(15, 15, 15))
    win_rect = (320, 140, 1320, 840)  # 1000x700 window
    cropped, ox, oy = crop_to_active_window(full, window_rect=win_rect)
    assert (ox, oy) == (320, 140)
    assert cropped.size == (1000, 700)

    # Target at (500, 350) inside cropped window -> norm (500, 500) -> screen (820, 490)
    patch_img, meta = build_zoom_patch(cropped, [400, 400, 600, 600], scale=3, origin_x=ox, origin_y=oy)
    assert patch_img.size[0] >= 300
    sx, sy = map_patch_point_to_screen(50.0, 50.0, meta)
    assert abs(sx - 820) <= 2
    assert abs(sy - 490) <= 2


def test_v6_2_layout_cache_relative_coords_and_invalidation(tmp_path):
    """layout_cache converts relative coords across moved windows and invalidates on failure."""
    from nexus_memory.layout_cache import LayoutCache

    cache = LayoutCache(db_path=tmp_path / "layout_cache.db")
    rect_a = (100, 100, 1100, 700)  # 1000x600
    cache.record_verified("notepad.exe", "Notepad", "Save", 300, 220, rect_a)

    # Moved window of same size (1000x600) at (500, 200) -> expected (700, 320)
    rect_b = (500, 200, 1500, 800)
    hit = cache.lookup("notepad.exe", "Notepad", "Save", rect_b)
    assert hit is not None
    assert abs(hit[0] - 700) <= 2 and abs(hit[1] - 320) <= 2

    removed = cache.invalidate_near("notepad.exe", "Notepad", 700, 320, rect_b)
    assert removed >= 1
    assert cache.lookup("notepad.exe", "Notepad", "Save", rect_b) is None
