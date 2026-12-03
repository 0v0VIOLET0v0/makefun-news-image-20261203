"""Sum up 3 December 2026's world news in one image.

Renders a 1024x1024 PNG infographic from the bundled news.json and writes
it to /output/entry.png (or the path given as argv[1]).

Standard library only: no network, no third-party packages, no timestamps in
the output. Running the program twice produces byte-identical output.

Data (news.json) and the bitmap font (font.json) live next to this file and
are read relative to the script's own directory, so the program does not
depend on the working directory.
"""

import base64
import hashlib
import json
import struct
import sys
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent
WIDTH, HEIGHT = 1024, 1024

PAPER = (247, 244, 236)
INK = (20, 32, 46)
MUTED = (107, 101, 88)
CARD_BG = (255, 255, 255)
CARD_BORDER = (216, 210, 196)
RULE_RED = (169, 50, 38)
WHITE = (255, 255, 255)


def hex_rgb(s):
    s = s.lstrip("#")
    return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16))


class Font:
    def __init__(self, data):
        self.ascent = data["ascent"]
        self.descent = data["descent"]
        self.chars = {}
        for ch, g in data["chars"].items():
            px = base64.b64decode(g["px"]) if g["px"] else b""
            self.chars[ch] = (g["adv"], g["w"], g["h"], g["x"], g["y"], px)

    def width(self, text):
        return sum(self.chars[c][0] for c in text)

    def check(self, text, what):
        """Fail fast with a clear message if text uses a glyph this font lacks."""
        missing = sorted({c for c in text if c not in self.chars})
        if missing:
            raise SystemExit(f"{what} uses glyph(s) missing from the font: {missing}")

    def wrap(self, text, max_width):
        """Greedy word wrap; returns a list of lines that fit max_width."""
        lines, cur = [], ""
        for word in text.split(" "):
            trial = word if not cur else cur + " " + word
            if self.width(trial) <= max_width:
                cur = trial
            else:
                if cur:
                    lines.append(cur)
                # A single overlong word is hard-split by characters.
                while self.width(word) > max_width:
                    cut = 0
                    for i in range(1, len(word) + 1):
                        if self.width(word[:i]) > max_width:
                            break
                        cut = i
                    lines.append(word[:cut])
                    word = word[cut:]
                cur = word
        if cur:
            lines.append(cur)
        return lines


class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(bg * (w * h))

    def fill_rect(self, x, y, w, h, color):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + w), min(self.h, y + h)
        for yy in range(y0, y1):
            base = (yy * self.w + x0) * 3
            row = bytes(color) * (x1 - x0)
            self.px[base:base + len(row)] = row

    def draw_text(self, font, x, baseline, text, color):
        cx = x
        for ch in text:
            adv, w, h, xoff, yoff, px = font.chars[ch]
            if w and h:
                gx, gy = cx + xoff, baseline + yoff
                for row in range(h):
                    for col in range(w):
                        a = px[row * w + col]
                        if a == 0:
                            continue
                        ix, iy = gx + col, gy + row
                        if 0 <= ix < self.w and 0 <= iy < self.h:
                            idx = (iy * self.w + ix) * 3
                            if a == 255:
                                self.px[idx:idx + 3] = bytes(color)
                            else:
                                for k in range(3):
                                    old = self.px[idx + k]
                                    self.px[idx + k] = (color[k] * a + old * (255 - a)) // 255
            cx += adv
        return cx


def png_bytes(canvas):
    """Encode RGB bytes as a PNG. No ancillary chunks, so output is stable."""
    raw = bytearray()
    stride = canvas.w * 3
    for y in range(canvas.h):
        raw.append(0)  # filter: None
        raw += canvas.px[y * stride:(y + 1) * stride]
    compressed = zlib.compress(bytes(raw), 9)

    def chunk(kind, data):
        out = struct.pack(">I", len(data)) + kind + data
        return out + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", canvas.w, canvas.h, 8, 2, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", compressed)
        + chunk(b"IEND", b"")
    )


def build():
    news = json.loads((ROOT / "news.json").read_text(encoding="utf-8"))
    font_data = json.loads((ROOT / "font.json").read_text(encoding="utf-8"))
    fonts = {name: Font(data) for name, data in font_data.items()}

    # The layout is 2 columns x 3 rows, and a missing glyph would otherwise
    # raise a bare KeyError mid-render; validate up front instead.
    if len(news["stories"]) != 6:
        raise SystemExit(f"expected 6 stories, got {len(news['stories'])}")
    fonts["title"].check(news["title"], "title")
    fonts["date"].check(news["dateline"], "dateline")
    fonts["date"].check(news["subtitle"], "subtitle")
    fonts["foot"].check(news["footer"], "footer")
    for story in news["stories"]:
        fonts["tag"].check(story["tag"], "tag")
        fonts["head"].check(story["headline"], "headline")
        fonts["body"].check(story["body"], "body")

    cv = Canvas(WIDTH, HEIGHT, PAPER)
    margin = 36
    inner = WIDTH - 2 * margin

    # ---- Masthead -------------------------------------------------------
    title_f, date_f = fonts["title"], fonts["date"]
    title_base = margin + title_f.ascent
    cv.draw_text(title_f, margin, title_base, news["title"], INK)
    date_w = date_f.width(news["dateline"])
    cv.draw_text(date_f, WIDTH - margin - date_w, title_base, news["dateline"], MUTED)
    sub_f = fonts["date"]
    sub_base = title_base + 34
    cv.draw_text(sub_f, margin, sub_base, news["subtitle"], MUTED)
    rule_y = sub_base + 16
    cv.fill_rect(margin, rule_y, inner, 4, RULE_RED)

    # ---- Story cards: 2 columns x 3 rows -------------------------------
    gap = 24
    card_w = (inner - gap) // 2
    card_h = 250
    top = rule_y + 20
    tag_f, head_f, body_f = fonts["tag"], fonts["head"], fonts["body"]
    for i, story in enumerate(news["stories"]):
        col, row = i % 2, i // 2
        x = margin + col * (card_w + gap)
        y = top + row * (card_h + gap)
        cv.fill_rect(x, y, card_w, card_h, CARD_BG)
        # 1px border
        cv.fill_rect(x, y, card_w, 1, CARD_BORDER)
        cv.fill_rect(x, y + card_h - 1, card_w, 1, CARD_BORDER)
        cv.fill_rect(x, y, 1, card_h, CARD_BORDER)
        cv.fill_rect(x + card_w - 1, y, 1, card_h, CARD_BORDER)

        # Tag chip
        tag_color = hex_rgb(story["color"])
        tag = story["tag"]
        chip_w = tag_f.width(tag) + 20
        chip_h = 26
        cv.fill_rect(x + 18, y + 18, chip_w, chip_h, tag_color)
        cv.draw_text(tag_f, x + 18 + 10, y + 18 + 19, tag, WHITE)

        # Headline (max 2 lines) and body (max 4 lines)
        text_w = card_w - 36
        head_lines = head_f.wrap(story["headline"], text_w)
        body_lines = body_f.wrap(story["body"], text_w)
        if len(head_lines) > 2:
            raise SystemExit(f"headline too long: {story['headline']!r}")
        if len(body_lines) > 4:
            raise SystemExit(f"body too long: {story['headline']!r}")
        hy = y + 18 + chip_h + 14 + head_f.ascent
        for line in head_lines:
            cv.draw_text(head_f, x + 18, hy, line, INK)
            hy += 30
        by = hy + 10 + body_f.ascent
        for line in body_lines:
            cv.draw_text(body_f, x + 18, by, line, (38, 48, 62))
            by += 23

    # ---- Footer ---------------------------------------------------------
    foot_f = fonts["foot"]
    footer = news["footer"]
    fw = foot_f.width(footer)
    cv.draw_text(foot_f, (WIDTH - fw) // 2, HEIGHT - 30, footer, MUTED)

    return png_bytes(cv)


def main(argv):
    out_path = Path(argv[1]) if len(argv) > 1 else Path("/output/entry.png")
    data = build()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(data)
    digest = hashlib.sha256(data).hexdigest()
    print(f"wrote {out_path} ({len(data)} bytes, sha256 {digest})")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
