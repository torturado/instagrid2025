from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from PIL import Image, ImageColor

FitMode = Literal["crop-center", "letterbox"]


@dataclass(frozen=True)
class GridSpec:
    """Specification for the output grid of tiles.

    Attributes:
        cols: Number of columns in the grid.
        rows: Number of rows in the grid.
        tile_width: Width of each tile in pixels.
        tile_height: Height of each tile in pixels.
    """

    cols: int
    rows: int
    tile_width: int = 1080
    tile_height: int = 1350

    @property
    def composite_size(self) -> tuple[int, int]:
        return self.cols * self.tile_width, self.rows * self.tile_height


def generate_publication_order(cols: int, rows: int) -> list[tuple[int, int]]:
    """Generate bottom-right → top-left publication order.

    Iterates rows bottom-to-top and columns right-to-left.

    Returns:
        A list of ``(row_index, col_index)`` tuples.
    """

    order: list[tuple[int, int]] = []
    for r in reversed(range(rows)):
        for c in reversed(range(cols)):
            order.append((r, c))
    return order


def _cover_scale(src_w: int, src_h: int, dst_w: int, dst_h: int) -> float:
    return max(dst_w / src_w, dst_h / src_h)


def _contain_scale(src_w: int, src_h: int, dst_w: int, dst_h: int) -> float:
    return min(dst_w / src_w, dst_h / src_h)


def compute_resize_for_mode(
    src_size: tuple[int, int],
    target_size: tuple[int, int],
    mode: FitMode,
) -> tuple[tuple[int, int], tuple[int, int]]:
    """Compute resized size and offset for placing the source image.

    - For ``crop-center``, first scale with a cover strategy, then center-crop.
      The returned offset is negative crop offset for the resized image.
    - For ``letterbox``, scale with contain and return positive paste offsets to
      center the image on the background.

    Returns:
        A pair ``((resized_width, resized_height), (offset_x, offset_y))``.
    """

    src_w, src_h = src_size
    dst_w, dst_h = target_size

    if mode == "crop-center":
        scale = _cover_scale(src_w, src_h, dst_w, dst_h)
        new_w = int(round(src_w * scale))
        new_h = int(round(src_h * scale))
        offset_x = (new_w - dst_w) // 2
        offset_y = (new_h - dst_h) // 2
        return (new_w, new_h), (-offset_x, -offset_y)

    if mode == "letterbox":
        scale = _contain_scale(src_w, src_h, dst_w, dst_h)
        new_w = int(round(src_w * scale))
        new_h = int(round(src_h * scale))
        offset_x = (dst_w - new_w) // 2
        offset_y = (dst_h - new_h) // 2
        return (new_w, new_h), (offset_x, offset_y)

    raise ValueError(f"Unsupported fit mode: {mode}")


def _prepare_composite_image(
    image: Image.Image,
    grid: GridSpec,
    fit: FitMode = "crop-center",
    bg: str = "#000000",
) -> Image.Image:
    """Create the composite image sized to the grid using the chosen fit mode."""

    target_w, target_h = grid.composite_size

    # Always operate in RGB for consistent output
    src = image.convert("RGB")
    (resized_w, resized_h), (ox, oy) = compute_resize_for_mode(
        src.size, (target_w, target_h), fit
    )

    if fit == "crop-center":
        # Resize with cover then crop to the target size
        resized = src.resize((resized_w, resized_h), Image.Resampling.LANCZOS)
        left = -ox
        top = -oy
        right = left + target_w
        bottom = top + target_h
        return resized.crop((left, top, right, bottom))

    # letterbox: create background and paste centered
    background = Image.new("RGB", (target_w, target_h), ImageColor.getrgb(bg))
    resized = src.resize((resized_w, resized_h), Image.Resampling.LANCZOS)
    background.paste(resized, (ox, oy))
    return background


def _tile_filename(index_one_based: int, total_tiles: int) -> str:
    pad = max(2, len(str(total_tiles)))
    return f"tile_{index_one_based:0{pad}d}.jpg"


def slice_image(
    input_path: str | Path,
    out_dir: str | Path,
    cols: int,
    rows: int,
    *,
    tile_width: int = 1080,
    tile_height: int = 1350,
    safe_width: int = 1013,
    fit: FitMode = "crop-center",
    bg: str = "#000000",
    protect_profile: bool = False,
) -> list[Path]:
    """Slice an image into Instagram-ready tiles.

    Returns a list of paths to the generated tiles in grid order (top-left to
    bottom-right). Also writes ``order.txt`` and ``meta.json`` to the output.

    Args:
        input_path: Source image.
        out_dir: Output directory.
        cols: Number of columns.
        rows: Number of rows.
        tile_width: Tile width (default 1080).
        tile_height: Tile height (default 1350).
        safe_width: Profile-visible width per tile (default 1013).
        fit: Fit strategy, ``crop-center`` or ``letterbox``.
        bg: Background color for letterbox/padding.
        protect_profile: If True, wrap each tile with lateral padding so that
            profile view (1013×1350) shows the full image without loss.
    """

    input_path = Path(input_path)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    grid = GridSpec(cols=cols, rows=rows, tile_width=tile_width, tile_height=tile_height)

    with Image.open(input_path) as im:
        if protect_profile:
            # Build composite sized for profile view (safe_width × tile_height per tile)
            safe_grid = GridSpec(cols=cols, rows=rows, tile_width=safe_width, tile_height=tile_height)
            composite_safe = _prepare_composite_image(im, safe_grid, fit=fit, bg=bg)
        else:
            composite = _prepare_composite_image(im, grid, fit=fit, bg=bg)

    tiles: list[Path] = []
    total = cols * rows
    idx = 0
    for r in range(rows):
        for c in range(cols):
            idx += 1
            filename = _tile_filename(idx, total)
            tile_path = out_dir / filename

            if protect_profile:
                # Crop safe strip then letterbox it onto full tile
                left_safe = c * safe_width
                top_safe = r * tile_height
                box = (left_safe, top_safe, left_safe + safe_width, top_safe + tile_height)
                safe_tile = composite_safe.crop(box)

                total_pad = tile_width - safe_width
                left_pad = total_pad // 2
                # Keep calculation explicit to ensure exact sum, even if unused directly
                _right_pad = total_pad - left_pad

                background = Image.new("RGB", (tile_width, tile_height), ImageColor.getrgb(bg))
                background.paste(safe_tile, (left_pad, 0))
                background.save(tile_path, format="JPEG", quality=95, subsampling=1)
                tiles.append(tile_path)
                continue

            # default: crop directly from composite
            left = c * tile_width
            top = r * tile_height
            right = left + tile_width
            bottom = top + tile_height
            tile = composite.crop((left, top, right, bottom))
            tile.save(tile_path, format="JPEG", quality=95, subsampling=1)
            tiles.append(tile_path)

    # Build publication order mappings
    order_rc = generate_publication_order(cols, rows)
    # Map (r,c) to 1-based tile index in grid order
    def rc_to_index(row: int, col: int) -> int:
        return row * cols + col + 1

    order_indices = [rc_to_index(r, c) for (r, c) in order_rc]
    order_files = [_tile_filename(i, total) for i in order_indices]

    # Write order.txt
    order_txt = out_dir / "order.txt"
    order_txt.write_text("\n".join(order_files) + "\n", encoding="utf-8")

    # Write meta.json
    import json

    meta = {
        "cols": cols,
        "rows": rows,
        "tile_width": tile_width,
        "tile_height": tile_height,
        "safe_width": safe_width,
        "fit": fit,
        "bg": bg,
        "protect_profile": protect_profile,
        "publication_order_indices": order_indices,
        "publication_order_tiles": order_files,
        "publication_order_rc": order_rc,
    }
    (out_dir / "meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")

    return tiles
