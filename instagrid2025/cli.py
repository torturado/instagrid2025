from __future__ import annotations

from pathlib import Path
from typing import cast, Callable, Any

import click

from .preview import generate_preview, generate_profile_preview
from .slicer import slice_image, FitMode


@click.group()
def cli() -> None:
    """instagrid2025 CLI: Slice images into Instagram tiles and create previews."""


_common_options = [
    click.option("--cols", type=int, required=True, help="Number of columns"),
    click.option("--rows", type=int, required=True, help="Number of rows"),
    click.option("--tile-width", type=int, default=1080, show_default=True),
    click.option("--tile-height", type=int, default=1350, show_default=True),
    click.option("--safe-width", type=int, default=1013, show_default=True),
    click.option(
        "--fit",
        type=click.Choice(["crop-center", "letterbox"], case_sensitive=False),
        default="crop-center",
        show_default=True,
        help="Fit strategy for input image",
    ),
    click.option("--bg", type=str, default="#000000", show_default=True, help="Letterbox background color"),
    click.option("--out", "out_dir", type=click.Path(file_okay=False, path_type=Path), required=True, help="Output directory"),
]


def _apply_common_options(func: Callable[..., Any]) -> Callable[..., Any]:
    for opt in reversed(_common_options):
        func = opt(func)
    return func


@cli.command()
@_apply_common_options
@click.option(
    "--protect-profile/--no-protect-profile",
    default=False,
    show_default=True,
    help="Envuelve cada tile en 1080x1350 con márgenes laterales para que en el perfil no se pierda nada",
)
@click.argument("input_path", type=click.Path(dir_okay=False, path_type=Path))
def slice(
    cols: int,
    rows: int,
    tile_width: int,
    tile_height: int,
    safe_width: int,
    fit: str,
    bg: str,
    out_dir: Path,
    input_path: Path,
    protect_profile: bool = False,
) -> None:
    """Slice an input image into tiles (tile_NN.jpg)."""
    fit_mode: FitMode = cast(FitMode, fit.lower())
    tiles = slice_image(
        input_path=input_path,
        out_dir=out_dir,
        cols=cols,
        rows=rows,
        tile_width=tile_width,
        tile_height=tile_height,
        safe_width=safe_width,
        fit=fit_mode,
        bg=bg,
        protect_profile=protect_profile,
    )
    click.echo(f"Generated {len(tiles)} tiles in {out_dir}")


@cli.command()
@_apply_common_options
@click.option(
    "--protect-profile/--no-protect-profile",
    default=False,
    show_default=True,
    help="(Solo tiles) Opción aceptada para consistencia; no afecta a esta preview",
)
@click.argument("input_path", type=click.Path(dir_okay=False, path_type=Path))
def preview(
    cols: int,
    rows: int,
    tile_width: int,
    tile_height: int,
    safe_width: int,
    fit: str,
    bg: str,
    out_dir: Path,
    input_path: Path,
    protect_profile: bool = False,
) -> None:
    """Generate a preview.png with guides and safe areas."""
    fit_mode: FitMode = cast(FitMode, fit.lower())
    out_path = generate_preview(
        input_path=input_path,
        out_dir=out_dir,
        cols=cols,
        rows=rows,
        tile_width=tile_width,
        tile_height=tile_height,
        safe_width=safe_width,
        fit=fit_mode,
        bg=bg,
        protect_profile=protect_profile,
    )
    click.echo(f"Saved preview to {out_path}")

@cli.command(name="profile-preview")
@_apply_common_options
@click.option(
    "--protect-profile/--no-protect-profile",
    default=False,
    show_default=True,
    help="(Solo tiles) Opción aceptada para consistencia; no afecta a esta preview",
)
@click.argument("input_path", type=click.Path(dir_okay=False, path_type=Path))
def profile_preview(
    cols: int,
    rows: int,
    tile_width: int,
    tile_height: int,
    safe_width: int,
    fit: str,
    bg: str,
    out_dir: Path,
    input_path: Path,
    protect_profile: bool = False,
) -> None:
    """Genera preview_profile.png simulando la vista del perfil (1013×1350 por tile)."""

    fit_mode: FitMode = cast(FitMode, fit.lower())
    out_path = generate_profile_preview(
        input_path=input_path,
        out_dir=out_dir,
        cols=cols,
        rows=rows,
        tile_width=tile_width,
        tile_height=tile_height,
        safe_width=safe_width,
        fit=fit_mode,
        bg=bg,
        protect_profile=protect_profile,
    )
    click.echo(f"Saved profile preview to {out_path}")


if __name__ == "__main__":
    cli()
