"""Dev-time helper: render DejaVu glyphs with Pillow into font.json.

The runtime program (main.py) uses only the Python standard library, so the
bitmap font it draws with is baked into font.json ahead of time. This script
is NOT used at runtime; it only regenerates font.json when the design changes.

Each glyph is stored as a greyscale coverage bitmap (base64), plus its
advance width and its offset from the text baseline. Printable ASCII only.
"""

import base64
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent

VARIANTS = {
    "title": ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 46),
    "date": ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 20),
    "tag": ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 15),
    "head": ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 24),
    "body": ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 17),
    "foot": ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 14),
}

CHARS = [chr(c) for c in range(32, 127)]


def render_glyph(font, ch, size):
    """Render one glyph; return (advance, w, h, xoff, yoff, base64 pixels)."""
    adv = round(font.getlength(ch))
    if ch == " ":
        return adv, 0, 0, 0, 0, ""
    # Draw on a scratch image with the baseline at y=100.
    img = Image.new("L", (300, 200), 255)
    draw = ImageDraw.Draw(img)
    draw.text((50, 100), ch, font=font, fill=0, anchor="ls")
    bbox = img.getbbox()  # bounding box of non-white pixels
    # getbbox on a white image returns the whole image; find dark pixels.
    px = img.load()
    min_x, min_y, max_x, max_y = 300, 200, -1, -1
    for y in range(200):
        for x in range(300):
            if px[x, y] < 128:
                if x < min_x:
                    min_x = x
                if x > max_x:
                    max_x = x
                if y < min_y:
                    min_y = y
                if y > max_y:
                    max_y = y
    if max_x < 0:
        return adv, 0, 0, 0, 0, ""
    w, h = max_x - min_x + 1, max_y - min_y + 1
    # Coverage: 0 (paper) .. 255 (full ink).
    raw = bytearray()
    for y in range(min_y, max_y + 1):
        for x in range(min_x, max_x + 1):
            raw.append(255 - px[x, y])
    return adv, w, h, min_x - 50, min_y - 100, base64.b64encode(bytes(raw)).decode("ascii")


def main():
    out = {}
    for name, (path, size) in VARIANTS.items():
        font = ImageFont.truetype(path, size)
        ascent, descent = font.getmetrics()
        chars = {}
        for ch in CHARS:
            adv, w, h, xoff, yoff, px = render_glyph(font, ch, size)
            chars[ch] = {"adv": adv, "w": w, "h": h, "x": xoff, "y": yoff, "px": px}
        out[name] = {"ascent": ascent, "descent": descent, "chars": chars}
        print(f"{name}: {size}px, ascent {ascent}, descent {descent}")
    dest = ROOT / "font.json"
    dest.write_text(json.dumps(out, separators=(",", ":")), encoding="utf-8")
    print(f"wrote {dest} ({dest.stat().st_size} bytes)")


if __name__ == "__main__":
    sys.exit(main())
