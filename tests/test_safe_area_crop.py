from __future__ import annotations

from pathlib import Path

from PIL import Image

from instagrid2025.preview import generate_preview


def _make_solid(path: Path, size: tuple[int, int], color: tuple[int, int, int]) -> None:
    im = Image.new("RGB", size, color)
    im.save(path)


def test_safe_area_visible_center(tmp_path: Path) -> None:
    src = tmp_path / "src.png"
    # Use neutral gray to highlight green overlay dominance
    _make_solid(src, (2500, 2500), (128, 128, 128))

    out_dir = tmp_path / "out"
    out_path = generate_preview(
        src,
        out_dir,
        cols=3,
        rows=2,
        tile_width=1080,
        tile_height=1350,
        safe_width=1013,
        fit="crop-center",
    )

    with Image.open(out_path).convert("RGBA") as im:
        # Check the center pixel of each tile is greener than red/blue
        tw, th = 1080, 1350
        for r in range(2):
            for c in range(3):
                cx = c * tw + tw // 2
                cy = r * th + th // 2
                rch, gch, bch, ach = im.getpixel((cx, cy))
                assert gch > rch and gch > bch
