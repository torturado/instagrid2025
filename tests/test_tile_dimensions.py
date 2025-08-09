from __future__ import annotations

from pathlib import Path

from PIL import Image

from instagrid2025.slicer import slice_image


def _make_solid(path: Path, size: tuple[int, int], color: tuple[int, int, int]) -> None:
    im = Image.new("RGB", size, color)
    im.save(path)


def test_tile_dimensions(tmp_path: Path) -> None:
    src = tmp_path / "src.jpg"
    _make_solid(src, (3000, 2000), (120, 120, 120))

    out_dir = tmp_path / "out"
    tiles = slice_image(src, out_dir, cols=3, rows=3, tile_width=1080, tile_height=1350, fit="crop-center")

    assert len(tiles) == 9
    for tile_path in tiles:
        with Image.open(tile_path) as im:
            assert im.size == (1080, 1350)
