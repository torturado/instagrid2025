from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageChops, ImageStat

from instagrid2025.slicer import slice_image, GridSpec, _prepare_composite_image


def _make_gradient(path: Path, size: tuple[int, int]) -> None:
    # Horizontal gradient to easily verify lateral cropping/padding
    w, h = size
    im = Image.new("RGB", (w, h))
    for x in range(w):
        color = int(255 * x / max(1, w - 1))
        for y in range(h):
            im.putpixel((x, y), (color, 0, 255 - color))
    im.save(path)


def test_protect_profile_padding(tmp_path: Path) -> None:
    src = tmp_path / "src.jpg"
    _make_gradient(src, (3600, 2400))

    out_dir = tmp_path / "out"
    tiles = slice_image(
        src,
        out_dir,
        cols=3,
        rows=1,
        tile_width=1080,
        tile_height=1350,
        safe_width=1013,
        fit="crop-center",
        bg="#000000",
        protect_profile=True,
    )

    # Build safe composite separately for comparison
    with Image.open(src) as im:
        safe_grid = GridSpec(cols=3, rows=1, tile_width=1013, tile_height=1350)
        safe_composite = _prepare_composite_image(im, safe_grid, fit="crop-center", bg="#000000")

    # Verify padding amount
    total_pad = 1080 - 1013
    assert total_pad == 67

    # Check each tile: center 1013 px matches the safe composite strip
    for c, tile_path in enumerate(tiles, start=0):
        with Image.open(tile_path) as tile_img:
            assert tile_img.size == (1080, 1350)
            # Extract center strip
            left_pad = total_pad // 2
            strip = tile_img.crop((left_pad, 0, left_pad + 1013, 1350))

            # Safe strip from composite
            safe_left = c * 1013
            safe_strip = safe_composite.crop((safe_left, 0, safe_left + 1013, 1350))

            # Allow tiny JPEG differences: require very low mean diff
            diff_img = ImageChops.difference(strip, safe_strip)
            stats = ImageStat.Stat(diff_img)
            mean_diff = sum(stats.mean) / len(stats.mean)
            assert mean_diff < 1.0
