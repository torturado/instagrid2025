from __future__ import annotations

from pathlib import Path

from PIL import Image

from instagrid2025.slicer import slice_image


def _solid(path: Path, size: tuple[int, int], color: tuple[int, int, int]) -> None:
    Image.new("RGB", size, color).save(path)


def test_safe_width_padding(tmp_path: Path) -> None:
    src = tmp_path / "src.jpg"
    _solid(src, (4000, 3000), (10, 20, 30))

    out_dir = tmp_path / "out"
    tiles = slice_image(
        src,
        out_dir,
        cols=2,
        rows=1,
        tile_width=1080,
        tile_height=1350,
        safe_width=1013,
        fit="crop-center",
        bg="#112233",
        protect_profile=True,
    )

    total_pad = 1080 - 1013
    left_pad_expected = total_pad // 2
    right_pad_expected = total_pad - left_pad_expected

    # Inspect first tile to verify padding color and size
    with Image.open(tiles[0]) as im:
        assert im.size == (1080, 1350)
        # Left band
        left_band = im.crop((0, 0, left_pad_expected, 1350))
        # Right band
        right_band = im.crop((1080 - right_pad_expected, 0, 1080, 1350))

        # Check padding color approximately equals the bg color (JPEG may shift by ≤1)
        def close_rgb(a: tuple[int, int, int], b: tuple[int, int, int], tol: int = 2) -> bool:
            return all(abs(x - y) <= tol for x, y in zip(a, b))

        assert close_rgb(left_band.getpixel((0, 0)), (17, 34, 51))
        assert close_rgb(right_band.getpixel((0, 0)), (17, 34, 51))

        # Center strip width equals safe_width
        center_strip = im.crop((left_pad_expected, 0, left_pad_expected + 1013, 1350))
        assert center_strip.size == (1013, 1350)
