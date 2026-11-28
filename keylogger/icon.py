"""The tray icon image, drawn at runtime.

Drawing the icon in code rather than shipping a PNG keeps the repository free
of binary assets and makes the two visual states trivially consistent.
"""

from __future__ import annotations

from PIL import Image, ImageDraw

__all__ = ["ACTIVE_COLOR", "PAUSED_COLOR", "make_icon_image"]

#: Blue while capture is active.
ACTIVE_COLOR = (30, 136, 229)

#: Grey while capture is paused.
PAUSED_COLOR = (158, 158, 158)


def make_icon_image(active: bool, size: int = 64) -> Image.Image:
    """Return the tray icon image for the given capture state."""
    color = ACTIVE_COLOR if active else PAUSED_COLOR
    image = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    margin = max(1, size // 8)
    draw.ellipse(
        [margin, margin, size - margin - 1, size - margin - 1],
        fill=color + (255,),
    )
    return image
