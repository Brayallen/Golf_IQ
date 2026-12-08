"""Load and prepare the optional Dashboard hero photograph."""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageOps


GOLF_HEADER_PATH = Path(__file__).resolve().parents[1] / "assets" / "golf_header.jpg"


def load_golf_header(path: Path = GOLF_HEADER_PATH) -> Image.Image | None:
    """Load the repository hero image, returning None when it is unavailable."""
    try:
        with Image.open(path) as source:
            return ImageOps.exif_transpose(source).convert("RGB")
    except (Image.DecompressionBombError, OSError, ValueError):
        return None


def render_golf_header(
    source: Image.Image,
    size: tuple[int, int],
    corner_radius: int = 14,
) -> Image.Image:
    """Proportionally crop the photograph and round only its top corners."""
    width, height = size
    if width < 1 or height < 1:
        raise ValueError("Hero image dimensions must be positive.")

    rendered = ImageOps.fit(
        source.convert("RGB"),
        size,
        method=Image.Resampling.LANCZOS,
        centering=(0.5, 0.58),
    ).convert("RGBA")
    rendered.putalpha(_rounded_top_mask(size, corner_radius))
    return rendered


def render_golf_fallback(
    size: tuple[int, int],
    color: str,
    corner_radius: int = 14,
) -> Image.Image:
    """Create a forest-green photograph-section fallback with rounded top corners."""
    width, height = size
    if width < 1 or height < 1:
        raise ValueError("Hero image dimensions must be positive.")

    image = Image.new("RGBA", size, color)
    image.putalpha(_rounded_top_mask(size, corner_radius))
    return image


def _rounded_top_mask(size: tuple[int, int], corner_radius: int) -> Image.Image:
    width, height = size
    scale = 4
    mask = Image.new("L", (width * scale, height * scale), 0)
    draw = ImageDraw.Draw(mask)
    scaled_radius = min(corner_radius, width // 2, height // 2) * scale
    scaled_width = width * scale
    scaled_height = height * scale
    draw.rounded_rectangle((0, 0, scaled_width - 1, scaled_height - 1), radius=scaled_radius, fill=255)
    draw.rectangle((0, scaled_height - scaled_radius, scaled_width - 1, scaled_height - 1), fill=255)
    return mask.resize(size, Image.Resampling.LANCZOS)
