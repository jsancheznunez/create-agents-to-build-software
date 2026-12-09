"""Generated abstract demo photos (WP-015). Shapes and the text "Demo photo" only.

No person, no number plate and no real place is drawn. The bytes go through
``photos.services.process_image_bytes`` like any upload, so the stored file has no metadata.
"""

from __future__ import annotations

import io

from PIL import Image, ImageDraw

WIDTH = 640
HEIGHT = 480
LABEL = "Demo photo"
_PALETTE = (
    ((222, 235, 247), (49, 130, 189)),
    ((229, 245, 224), (49, 163, 84)),
    ((254, 230, 206), (230, 85, 13)),
    ((239, 237, 245), (117, 107, 177)),
)


def demo_photo_bytes(seed: int) -> bytes:
    """A PNG with a pale background, a few shapes and the label. Same ``seed``, same picture."""
    background, accent = _PALETTE[seed % len(_PALETTE)]
    image = Image.new("RGB", (WIDTH, HEIGHT), background)
    draw = ImageDraw.Draw(image)
    shift = (seed * 37) % 120
    draw.rectangle((60 + shift, 90, 300 + shift, 260), fill=accent)
    draw.ellipse((330, 120 + shift // 2, 560, 350 + shift // 2), outline=accent, width=8)
    draw.line((40, 400, 600, 330 - shift), fill=accent, width=6)
    draw.text((WIDTH // 2 - 40, HEIGHT - 50), LABEL, fill=(60, 60, 60))
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()
