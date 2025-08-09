from __future__ import annotations

 

from instagrid2025.slicer import compute_resize_for_mode


def test_letterbox_preserves_aspect_ratio() -> None:
    src_size = (4000, 1000)  # aspect 4.0
    target_size = (2160, 4050)  # e.g., 2x3 grid of 1080x1350
    (rw, rh), _ = compute_resize_for_mode(src_size, target_size, mode="letterbox")
    orig_ratio = src_size[0] / src_size[1]
    new_ratio = rw / rh
    assert abs(orig_ratio - new_ratio) < 1e-6
