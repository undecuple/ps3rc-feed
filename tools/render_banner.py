#!/usr/bin/env python3
"""Render the README banner (docs/assets/banner.png and banner@2x.png).

Python standard library only. The glyph outlines come from the IBM Plex Mono file in site/fonts (SIL OFL 1.1);
the text is filled by a small scanline rasteriser with 8x8 supersampling and written as an 8-bit RGB PNG with
fixed zlib settings, so the same inputs always give the same bytes.

    python3 tools/render_banner.py            # write both files
    python3 tools/render_banner.py --check    # exit 1 if the files in docs/assets differ from a fresh render
"""

import argparse
import hashlib
import os
import struct
import sys
import zlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT = os.path.join(ROOT, "site", "fonts", "IBMPlexMono-SemiBold.ttf")
FONT_REGULAR = os.path.join(ROOT, "site", "fonts", "IBMPlexMono-Regular.ttf")
OUT = os.path.join(ROOT, "docs", "assets")

WIDTH, HEIGHT = 1280, 320
SAMPLES = 8

BACKGROUND = (13, 17, 23)  # the page's screen colour
BORDER = (48, 54, 61)
TITLE = (230, 237, 243)
PROMPT = (126, 231, 135)  # the page's accent green
SUBTITLE = (201, 209, 217)

TITLE_TEXT = "ps3rc-feed"
SUBTITLE_TEXT = "automated, unofficial PS3 recompilation activity feed"
TITLE_SIZE = 120  # px; lower-case height is about 63 px, capital height about 84 px
SUBTITLE_SIZE = 32


class Font:
    """The parts of a TrueType file this script needs: outlines of simple glyphs, advances, a format 4 cmap."""

    def __init__(self, path):
        with open(path, "rb") as fh:
            self.data = fh.read()
        count = struct.unpack_from(">H", self.data, 4)[0]
        self.tables = {}
        for i in range(count):
            tag, _, offset, length = struct.unpack_from(">4sIII", self.data, 12 + 16 * i)
            self.tables[tag.decode("ascii")] = (offset, length)
        self.units = struct.unpack_from(">H", self.data, self.tables["head"][0] + 18)[0]
        self.long_loca = struct.unpack_from(">h", self.data, self.tables["head"][0] + 50)[0] == 1
        self.glyph_count = struct.unpack_from(">H", self.data, self.tables["maxp"][0] + 4)[0]
        self.metric_count = struct.unpack_from(">H", self.data, self.tables["hhea"][0] + 34)[0]
        self.cmap = self._read_cmap()

    def _read_cmap(self):
        base = self.tables["cmap"][0]
        count = struct.unpack_from(">H", self.data, base + 2)[0]
        for i in range(count):
            platform, encoding, offset = struct.unpack_from(">HHI", self.data, base + 4 + 8 * i)
            if (platform, encoding) in ((3, 1), (0, 3), (0, 4)):
                start = base + offset
                if struct.unpack_from(">H", self.data, start)[0] == 4:
                    return self._cmap4(start)
        raise SystemExit("no format 4 cmap in the font")

    def _cmap4(self, start):
        segs = struct.unpack_from(">H", self.data, start + 6)[0] // 2
        ends = struct.unpack_from(">%dH" % segs, self.data, start + 14)
        starts = struct.unpack_from(">%dH" % segs, self.data, start + 16 + 2 * segs)
        deltas = struct.unpack_from(">%dh" % segs, self.data, start + 16 + 4 * segs)
        range_base = start + 16 + 6 * segs
        ranges = struct.unpack_from(">%dH" % segs, self.data, range_base)
        table = {}
        for i in range(segs):
            for code in range(starts[i], ends[i] + 1):
                if code == 0xFFFF:
                    continue
                if ranges[i] == 0:
                    glyph = (code + deltas[i]) & 0xFFFF
                else:
                    pos = range_base + 2 * i + ranges[i] + 2 * (code - starts[i])
                    glyph = struct.unpack_from(">H", self.data, pos)[0]
                    if glyph:
                        glyph = (glyph + deltas[i]) & 0xFFFF
                table[code] = glyph
        return table

    def advance(self, glyph):
        index = min(glyph, self.metric_count - 1)
        return struct.unpack_from(">H", self.data, self.tables["hmtx"][0] + 4 * index)[0]

    def _glyph_range(self, glyph):
        loca = self.tables["loca"][0]
        if self.long_loca:
            a, b = struct.unpack_from(">II", self.data, loca + 4 * glyph)
        else:
            a, b = struct.unpack_from(">HH", self.data, loca + 2 * glyph)
            a, b = a * 2, b * 2
        return self.tables["glyf"][0] + a, self.tables["glyf"][0] + b, a == b

    def contours(self, char):
        """Closed polygons in font units for one character (curves flattened), y up."""
        glyph = self.cmap.get(ord(char), 0)
        start, _, empty = self._glyph_range(glyph)
        if empty:
            return []
        d = self.data
        count = struct.unpack_from(">h", d, start)[0]
        if count < 0:
            raise SystemExit("composite glyph for %r is not supported" % char)
        ends = struct.unpack_from(">%dH" % count, d, start + 10)
        pos = start + 10 + 2 * count
        pos += 2 + struct.unpack_from(">H", d, pos)[0]
        points = ends[-1] + 1 if count else 0
        flags = []
        while len(flags) < points:
            flag = d[pos]
            pos += 1
            flags.append(flag)
            if flag & 8:
                flags.extend([flag] * d[pos])
                pos += 1
        coords = []
        for short_bit, same_bit in ((2, 16), (4, 32)):
            value, out = 0, []
            for flag in flags:
                if flag & short_bit:
                    delta = d[pos]
                    pos += 1
                    value += delta if flag & same_bit else -delta
                elif not flag & same_bit:
                    value += struct.unpack_from(">h", d, pos)[0]
                    pos += 2
                out.append(value)
            coords.append(out)
        xs, ys = coords
        polygons, first = [], 0
        for end in ends:
            pts = [(xs[i], ys[i], bool(flags[i] & 1)) for i in range(first, end + 1)]
            polygons.append(_flatten(pts))
            first = end + 1
        return polygons


def _flatten(points):
    """Quadratic outline (on and off curve points) to a polygon."""
    n = len(points)
    if n == 0:
        return []
    # Start at an on-curve point; make one from two off-curve neighbours if there is none.
    start = next((i for i, p in enumerate(points) if p[2]), None)
    if start is None:
        a, b = points[0], points[1]
        points = [((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, True)] + points
        start = 0
    pts = points[start:] + points[:start]
    pts.append(pts[0])
    poly = [(pts[0][0], pts[0][1])]
    i = 1
    cur = (pts[0][0], pts[0][1])
    while i < len(pts):
        x, y, on = pts[i]
        if on:
            poly.append((x, y))
            cur = (x, y)
            i += 1
            continue
        nx, ny, non = pts[i + 1]
        end = (nx, ny) if non else ((x + nx) / 2, (y + ny) / 2)
        for step in range(1, 9):
            t = step / 8
            u = 1 - t
            poly.append((u * u * cur[0] + 2 * u * t * x + t * t * end[0], u * u * cur[1] + 2 * u * t * y + t * t * end[1]))
        cur = end
        i += 2 if non else 1
    return poly


class Canvas:
    def __init__(self, width, height, fill):
        self.width, self.height = width, height
        self.rows = [bytearray(bytes(fill) * width) for _ in range(height)]

    def fill_polygons(self, polygons, color):
        """Non-zero winding fill with SAMPLES x SAMPLES supersampling, blended over what is there."""
        edges = []
        for poly in polygons:
            for i in range(len(poly)):
                (x0, y0), (x1, y1) = poly[i], poly[(i + 1) % len(poly)]
                if y0 != y1:
                    edges.append((x0, y0, x1, y1))
        if not edges:
            return
        top = max(0, int(min(min(e[1], e[3]) for e in edges)))
        bottom = min(self.height - 1, int(max(max(e[1], e[3]) for e in edges)) + 1)
        for row in range(top, bottom + 1):
            cover = {}
            for sub in range(SAMPLES):
                y = row + (sub + 0.5) / SAMPLES
                crossings = []
                for x0, y0, x1, y1 in edges:
                    if (y0 <= y < y1) or (y1 <= y < y0):
                        crossings.append((x0 + (y - y0) * (x1 - x0) / (y1 - y0), 1 if y1 > y0 else -1))
                crossings.sort()
                winding = 0
                for k, (x, direction) in enumerate(crossings[:-1]):
                    winding += direction
                    if winding != 0:
                        _span(cover, x, crossings[k + 1][0], self.width)
            line = self.rows[row]
            for px, amount in cover.items():
                a = min(1.0, amount / SAMPLES)
                o = px * 3
                for c in range(3):
                    line[o + c] = int(round(line[o + c] * (1 - a) + color[c] * a))


def _span(cover, x0, x1, width):
    x0, x1 = max(0.0, x0), min(float(width), x1)
    if x1 <= x0:
        return
    first, last = int(x0), int(x1)
    if first == last:
        cover[first] = cover.get(first, 0.0) + (x1 - x0)
        return
    cover[first] = cover.get(first, 0.0) + (first + 1 - x0)
    for px in range(first + 1, last):
        cover[px] = cover.get(px, 0.0) + 1.0
    if last < width:
        cover[last] = cover.get(last, 0.0) + (x1 - last)


def rectangle(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def text_polygons(font, text, size, x, baseline, scale):
    """Polygons for a line of text; returns them and the x after the last glyph (device pixels)."""
    factor = size * scale / font.units
    out = []
    pen = x
    for char in text:
        for poly in font.contours(char):
            out.append([(pen + px * factor, baseline - py * factor) for px, py in poly])
        pen += font.advance(font.cmap.get(ord(char), 0)) * factor
    return out, pen


def render(scale):
    bold, regular = Font(FONT), Font(FONT_REGULAR)
    canvas = Canvas(WIDTH * scale, HEIGHT * scale, BORDER)
    inset = 2 * scale
    canvas.fill_polygons([rectangle(inset, inset, WIDTH * scale - inset, HEIGHT * scale - inset)], BACKGROUND)
    left = 72 * scale
    title_base = 168 * scale
    prompt, pen = text_polygons(bold, "$ ", TITLE_SIZE, left, title_base, scale)
    canvas.fill_polygons(prompt, PROMPT)
    title, pen = text_polygons(bold, TITLE_TEXT, TITLE_SIZE, pen, title_base, scale)
    canvas.fill_polygons(title, TITLE)
    # A static cursor block the height of a capital letter.
    cursor_x = pen + 8 * scale
    cap = TITLE_SIZE * 0.698 * scale
    canvas.fill_polygons([rectangle(cursor_x, title_base - cap, cursor_x + 0.6 * TITLE_SIZE * scale * 0.7, title_base)], PROMPT)
    sub, _ = text_polygons(regular, SUBTITLE_TEXT, SUBTITLE_SIZE, left, 244 * scale, scale)
    canvas.fill_polygons(sub, SUBTITLE)
    return canvas


def png_bytes(canvas):
    raw = b"".join(b"\x00" + bytes(row) for row in canvas.rows)

    def chunk(kind, body):
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body) & 0xFFFFFFFF)

    header = struct.pack(">IIBBBBB", canvas.width, canvas.height, 8, 2, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b"")


def outputs():
    return {"banner.png": png_bytes(render(1)), "banner@2x.png": png_bytes(render(2))}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="compare with docs/assets instead of writing")
    args = parser.parse_args(argv)
    files = outputs()
    bad = False
    for name, data in files.items():
        path = os.path.join(OUT, name)
        digest = hashlib.sha256(data).hexdigest()
        if args.check:
            with open(path, "rb") as fh:
                same = fh.read() == data
            print("%s %s sha256 %s" % (name, "matches" if same else "DIFFERS", digest[:16]))
            bad = bad or not same
        else:
            with open(path, "wb") as fh:
                fh.write(data)
            print("wrote %s (%d bytes, sha256 %s)" % (path, len(data), digest[:16]))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
