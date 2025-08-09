"""instagrid2025: Instagram grid slicer and preview generator.

Provides high-level utilities and a CLI to slice an image into 1080×1350 tiles,
generate previews, and simulate Instagram's profile view safe area.

All public functions are type-annotated.
"""

__version__ = "0.1.0"

from .slicer import (
    generate_publication_order,
    slice_image,
    compute_resize_for_mode,
)
from .preview import generate_preview, generate_profile_preview

__all__ = [
    "__version__",
    "generate_publication_order",
    "slice_image",
    "compute_resize_for_mode",
    "generate_preview",
    "generate_profile_preview",
]
