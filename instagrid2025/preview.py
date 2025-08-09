from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageColor

from .slicer import GridSpec, FitMode, _prepare_composite_image, generate_publication_order


def _draw_grid(draw: ImageDraw.ImageDraw, grid: GridSpec) -> None:
    """Draw tile grid lines on the given canvas."""
    w, h = grid.composite_size
    for c in range(1, grid.cols):
        x = c * grid.tile_width
        draw.line([(x, 0), (x, h)], fill=(255, 255, 255), width=2)
    for r in range(1, grid.rows):
        y = r * grid.tile_height
        draw.line([(0, y), (w, y)], fill=(255, 255, 255), width=2)


def _draw_safe_areas(base: Image.Image, grid: GridSpec, safe_width: int) -> None:
    """Draw safe area (green) and profile-cropped margins (red) overlays."""
    overlay = Image.new("RGBA", base.size, (0, 0, 0, 0))
    o = ImageDraw.Draw(overlay)
    alpha_safe = 96  # semi-transparent green for safe area
    alpha_crop = 80  # semi-transparent red for cropped margins (profile view)
    for r in range(grid.rows):
        for c in range(grid.cols):
            left_tile = c * grid.tile_width
            top_tile = r * grid.tile_height
            safe_left = left_tile + (grid.tile_width - safe_width) // 2
            safe_right = safe_left + safe_width
            safe_top = top_tile
            safe_bottom = top_tile + grid.tile_height
            # Shade left/right margins (cropped in profile view)
            if safe_left > left_tile:
                o.rectangle(
                    [(left_tile, safe_top), (safe_left, safe_bottom)],
                    fill=(255, 0, 0, alpha_crop),
                    outline=(200, 0, 0, 180),
                    width=2,
                )
            if safe_right < left_tile + grid.tile_width:
                o.rectangle(
                    [(safe_right, safe_top), (left_tile + grid.tile_width, safe_bottom)],
                    fill=(255, 0, 0, alpha_crop),
                    outline=(200, 0, 0, 180),
                    width=2,
                )
            # Fill safe area (visible in profile)
            o.rectangle(
                [(safe_left, safe_top), (safe_right, safe_bottom)],
                fill=(0, 255, 0, alpha_safe),
                outline=(0, 180, 0, 200),
                width=3,
            )
    base.alpha_composite(overlay)


def _draw_numbers(draw: ImageDraw.ImageDraw, grid: GridSpec) -> None:
    """Draw 1-based publication order numbers at tile centers."""
    order = generate_publication_order(grid.cols, grid.rows)
    # Attempt to use a default font; fall back gracefully
    font: ImageFont.ImageFont | None
    try:
        from typing import cast as _cast
        font = _cast(ImageFont.ImageFont, ImageFont.load_default())
    except Exception:
        font = None

    for idx, (r, c) in enumerate(order, start=1):
        cx = c * grid.tile_width + grid.tile_width // 2
        cy = r * grid.tile_height + grid.tile_height // 2
        label = str(idx)
        if font is not None:
            bbox = font.getbbox(label)
            text_w = bbox[2] - bbox[0]
            text_h = bbox[3] - bbox[1]
        else:
            # Fallback approximate size
            text_w, text_h = (12 * len(label), 14)
        x = cx - text_w // 2
        y = cy - text_h // 2
        # Draw outline for readability
        draw.text((x + 1, y + 1), label, fill=(0, 0, 0), font=font)
        draw.text((x, y), label, fill=(255, 255, 255), font=font)


def generate_preview(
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
) -> Path:
    """Generate a preview PNG with grid guides, safe areas and numbering.

    If ``protect_profile`` is True, the preview is composed from padded tiles,
    where the profile-visible width (``safe_width``) is centered within each
    1080×1350 tile, matching the protected slicing layout.
    """

    input_path = Path(input_path)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    grid = GridSpec(cols=cols, rows=rows, tile_width=tile_width, tile_height=tile_height)

    from PIL import Image as PILImage

    with PILImage.open(input_path) as im:
        if protect_profile:
            # Build safe composite (safe_width × tile_height per tile)
            safe_grid = GridSpec(cols=cols, rows=rows, tile_width=safe_width, tile_height=tile_height)
            composite_safe = _prepare_composite_image(im, safe_grid, fit=fit, bg=bg)
            # Create padded composite of full size and paste safe strips centered per tile
            padded = Image.new("RGB", grid.composite_size, ImageColor.getrgb(bg))
            left_pad = (tile_width - safe_width) // 2
            for r in range(rows):
                for c in range(cols):
                    x_safe = c * safe_width
                    y_safe = r * tile_height
                    strip = composite_safe.crop((x_safe, y_safe, x_safe + safe_width, y_safe + tile_height))
                    dest_x = c * tile_width + left_pad
                    dest_y = r * tile_height
                    padded.paste(strip, (dest_x, dest_y))
            composite_rgb = padded
        else:
            composite_rgb = _prepare_composite_image(im, grid, fit=fit, bg=bg)

    # Work in RGBA to allow semi-transparent overlays
    base = composite_rgb.convert("RGBA")
    draw = ImageDraw.Draw(base)
    # Draw numbers and grid first; draw safe area LAST so it's visible
    _draw_numbers(draw, grid)
    _draw_grid(draw, grid)
    _draw_safe_areas(base, grid, safe_width)

    out_path = out_dir / "preview.png"
    base.save(out_path, format="PNG")
    return out_path


def generate_profile_preview(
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
) -> Path:
    """Generate a preview that simulates Instagram profile view (cropped to 1013×1350 per tile).

    The output stitches the center strip of width `safe_width` from each tile, preserving
    alignment, to show exactly how the grid looks on the profile.
    """

    input_path = Path(input_path)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    grid = GridSpec(cols=cols, rows=rows, tile_width=tile_width, tile_height=tile_height)

    with Image.open(input_path) as im:
        if protect_profile:
            # Build padded composite first, then crop safe strips
            safe_grid = GridSpec(cols=cols, rows=rows, tile_width=safe_width, tile_height=tile_height)
            composite_safe = _prepare_composite_image(im, safe_grid, fit=fit, bg=bg)
            padded = Image.new("RGB", grid.composite_size, ImageColor.getrgb(bg))
            left_pad = (tile_width - safe_width) // 2
            for r in range(rows):
                for c in range(cols):
                    x_safe = c * safe_width
                    y_safe = r * tile_height
                    strip = composite_safe.crop((x_safe, y_safe, x_safe + safe_width, y_safe + tile_height))
                    dest_x = c * tile_width + left_pad
                    dest_y = r * tile_height
                    padded.paste(strip, (dest_x, dest_y))
            composite_rgb = padded
        else:
            composite_rgb = _prepare_composite_image(im, grid, fit=fit, bg=bg)

    # Create target image sized to the visible profile width per tile
    profile_w = cols * safe_width
    profile_h = rows * tile_height
    profile_img = Image.new("RGB", (profile_w, profile_h), (0, 0, 0))

    for r in range(rows):
        for c in range(cols):
            left_tile = c * tile_width
            top_tile = r * tile_height
            safe_left = left_tile + (tile_width - safe_width) // 2
            box = (safe_left, top_tile, safe_left + safe_width, top_tile + tile_height)
            strip = composite_rgb.crop(box)
            dest = (c * safe_width, r * tile_height)
            profile_img.paste(strip, dest)

    out_path = out_dir / "preview_profile.png"
    profile_img.save(out_path, format="PNG")
    return out_path
