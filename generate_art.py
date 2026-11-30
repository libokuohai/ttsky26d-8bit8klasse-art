#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Aaron Libokuohai Bovensiepen
# SPDX-License-Identifier: Apache-2.0
"""Generate the exact inscription as physical SKY130 met4 polygons.

GDSII, LEF and SVG use only Python's standard library. The PNG preview needs
Pillow. All output derives from the same rectangle list; no font installation,
text primitive or image tracing is involved. This is NOT a foundry DRC tool.
"""

from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
import struct
from xml.sax.saxutils import escape


ROOT = Path(__file__).resolve().parent
CELL_NAME = "libokuohai_8bit_8klasse_art"
INSCRIPTION = "8-bit für die 8. Klasse"
LINES = ("8-bit", "für die", "8. Klasse")
WIDTH, HEIGHT = 140.0, 92.0
PIXEL, PITCH = 2.0, 2.5
LINE_STEP = 28.0
ART_LAYER, ART_DATATYPE = 71, 20
BOUNDARY_LAYER, BOUNDARY_DATATYPE = 235, 4
DBU_UM = 0.001

# Original, deliberately simple 5-column pixel font. Every glyph has nine rows.
# Lowercase is preserved. The ü has two physical dot squares in row zero.
FONT = {
    "8": ("00000", "01110", "10001", "10001", "01110", "10001", "10001", "01110", "00000"),
    "-": ("000", "000", "000", "000", "111", "000", "000", "000", "000"),
    "b": ("00000", "10000", "10000", "10110", "11001", "10001", "10001", "11110", "00000"),
    "i": ("00000", "00100", "00000", "01100", "00100", "00100", "00100", "01110", "00000"),
    "t": ("00000", "01000", "01000", "11100", "01000", "01000", "01001", "00110", "00000"),
    "f": ("00000", "00110", "01001", "01000", "11100", "01000", "01000", "01000", "00000"),
    "ü": ("01010", "00000", "00000", "10001", "10001", "10001", "10011", "01101", "00000"),
    "r": ("00000", "00000", "00000", "10110", "11001", "10000", "10000", "10000", "00000"),
    " ": ("000",) * 9,
    "d": ("00000", "00001", "00001", "01101", "10011", "10001", "10001", "01111", "00000"),
    "e": ("00000", "00000", "00000", "01110", "10001", "11111", "10000", "01110", "00000"),
    ".": ("0", "0", "0", "0", "0", "0", "0", "1", "0"),
    "K": ("00000", "10001", "10010", "10100", "11000", "10100", "10010", "10001", "00000"),
    "l": ("00000", "01100", "00100", "00100", "00100", "00100", "00100", "01110", "00000"),
    "a": ("00000", "00000", "00000", "01110", "00001", "01111", "10001", "01111", "00000"),
    "s": ("00000", "00000", "00000", "01111", "10000", "01110", "00001", "11110", "00000"),
}


def make_geometry():
    rectangles = []
    line_info = []
    canvas_height = 9 * PITCH - (PITCH - PIXEL) + 2 * LINE_STEP
    top = (HEIGHT + canvas_height) / 2
    for line_number, line in enumerate(LINES):
        columns = sum(len(FONT[c][0]) for c in line) + len(line) - 1
        line_width = columns * PITCH - (PITCH - PIXEL)
        left = (WIDTH - line_width) / 2
        y_top = top - line_number * LINE_STEP
        x = left
        start_count = len(rectangles)
        for char in line:
            glyph = FONT[char]
            assert len(glyph) == 9 and len({len(row) for row in glyph}) == 1
            for row_number, row in enumerate(glyph):
                for column, value in enumerate(row):
                    if value == "1":
                        x0 = x + column * PITCH
                        y1 = y_top - row_number * PITCH
                        rectangles.append((x0, y1 - PIXEL, x0 + PIXEL, y1))
            x += (len(glyph[0]) + 1) * PITCH
        line_info.append({"text": line, "left_um": left, "width_um": line_width,
                          "top_um": y_top, "metal_rectangles": len(rectangles) - start_count})
    return rectangles, line_info


def check_geometry(rectangles):
    """Simple numerical checks only; no PDK rule deck is evaluated here."""
    minimum_gap = math.inf
    for i, (x0, y0, x1, y1) in enumerate(rectangles):
        assert 0 < x0 < x1 < WIDTH and 0 < y0 < y1 < HEIGHT
        assert x1 - x0 >= 1.0 and y1 - y0 >= 1.0
        for coordinate in (x0, y0, x1, y1):
            assert abs(coordinate / DBU_UM - round(coordinate / DBU_UM)) < 1e-6
        for bx0, by0, bx1, by1 in rectangles[:i]:
            dx = max(x0 - bx1, bx0 - x1, 0.0)
            dy = max(y0 - by1, by0 - y1, 0.0)
            distance = math.hypot(dx, dy)
            assert distance >= 0.5 - 1e-9, "Metal pixels overlap or are too close"
            minimum_gap = min(minimum_gap, distance)
    return minimum_gap


def record(kind, datatype, payload=b""):
    assert len(payload) % 2 == 0
    return struct.pack(">HBB", len(payload) + 4, kind, datatype) + payload


def string_record(kind, text):
    payload = text.encode("ascii")
    return record(kind, 6, payload + b"\0" * (len(payload) % 2))


def real8(value):
    """Encode the GDSII base-16 eight-byte real format."""
    if value == 0:
        return b"\0" * 8
    sign = 0x80 if value < 0 else 0
    fraction, exponent = abs(value), 64
    while fraction >= 1:
        fraction /= 16
        exponent += 1
    while fraction < 1 / 16:
        fraction *= 16
        exponent -= 1
    mantissa = round(fraction * (1 << 56))
    if mantissa == (1 << 56):
        mantissa >>= 4
        exponent += 1
    assert 0 <= exponent <= 127
    return bytes([sign | exponent]) + mantissa.to_bytes(7, "big")


def boundary(rectangle, layer, datatype):
    x0, y0, x1, y1 = rectangle
    coordinates = ((x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0))
    xy = [round(v / DBU_UM) for point in coordinates for v in point]
    return b"".join((record(8, 0), record(13, 2, struct.pack(">h", layer)),
                     record(14, 2, struct.pack(">h", datatype)),
                     record(16, 3, struct.pack(">10i", *xy)), record(17, 0)))


def write_gds(path, rectangles):
    # Fixed administrative timestamps make repeated generation byte-for-byte reproducible.
    timestamp = struct.pack(">12h", *((2000, 1, 1, 0, 0, 0) * 2))
    chunks = [record(0, 2, struct.pack(">h", 600)), record(1, 2, timestamp),
              string_record(2, "LIBOKUOHAI_SILICON_ART"), record(3, 5, real8(DBU_UM) + real8(1e-9)),
              record(5, 2, timestamp), string_record(6, CELL_NAME),
              boundary((0, 0, WIDTH, HEIGHT), BOUNDARY_LAYER, BOUNDARY_DATATYPE)]
    chunks.extend(boundary(rect, ART_LAYER, ART_DATATYPE) for rect in rectangles)
    chunks.extend((record(7, 0), record(4, 0)))
    path.write_bytes(b"".join(chunks))


def write_lef(path):
    path.write_text(f"""VERSION 5.8 ;
NAMESCASESENSITIVE ON ;
DIVIDERCHAR "/" ;
BUSBITCHARS "[]" ;
UNITS
  DATABASE MICRONS 1000 ;
END UNITS
MACRO {CELL_NAME}
  CLASS BLOCK ;
  FOREIGN {CELL_NAME} 0 0 ;
  ORIGIN 0 0 ;
  SIZE {WIDTH:.3f} BY {HEIGHT:.3f} ;
  SYMMETRY X Y ;
  OBS
    LAYER met4 ;
      RECT 0 0 {WIDTH:.3f} {HEIGHT:.3f} ;
  END
END {CELL_NAME}
END LIBRARY
""", encoding="ascii")


def write_svg(path, rectangles):
    elements = [f'<svg xmlns="http://www.w3.org/2000/svg" width="1400" height="920" viewBox="0 0 {WIDTH:g} {HEIGHT:g}">',
                f"<title>{escape(INSCRIPTION)}</title>",
                "<desc>Actual met4 polygon geometry. Preview colors are illustrative, not silicon colors.</desc>",
                f'<rect width="{WIDTH:g}" height="{HEIGHT:g}" fill="#f4f1e8"/>',
                f'<g fill="#25372f" transform="translate(0 {HEIGHT:g}) scale(1 -1)">']
    for x0, y0, x1, y1 in rectangles:
        elements.append(f'<rect x="{x0:g}" y="{y0:g}" width="{x1-x0:g}" height="{y1-y0:g}"/>')
    elements.extend(("</g>", "</svg>"))
    path.write_text("\n".join(elements) + "\n", encoding="utf-8")


def write_png(path, rectangles):
    from PIL import Image, ImageDraw
    scale = 12  # Integer pixels per micrometre; every coordinate lands on an exact pixel.
    image = Image.new("RGB", (round(WIDTH * scale), round(HEIGHT * scale)), "#f4f1e8")
    draw = ImageDraw.Draw(image)
    for x0, y0, x1, y1 in rectangles:
        draw.rectangle((round(x0 * scale), round((HEIGHT - y1) * scale),
                        round(x1 * scale) - 1, round((HEIGHT - y0) * scale) - 1), fill="#25372f")
    image.save(path, optimize=True)


def main():
    rectangles, line_info = make_geometry()
    minimum_gap = check_geometry(rectangles)
    macro_dir = ROOT / "macros"
    macro_dir.mkdir(exist_ok=True)
    gds_path = macro_dir / f"{CELL_NAME}.gds"
    write_gds(gds_path, rectangles)
    write_lef(macro_dir / f"{CELL_NAME}.lef")
    write_svg(ROOT / "preview.svg", rectangles)
    docs_dir = ROOT / "docs"
    docs_dir.mkdir(exist_ok=True)
    write_png(docs_dir / "preview.png", rectangles)
    manifest = {
        "inscription": INSCRIPTION, "cell_name": CELL_NAME,
        "macro_size_um": [WIDTH, HEIGHT], "proposed_tile_placement_um": [10, 10],
        "metal_layer_datatype": [ART_LAYER, ART_DATATYPE],
        "boundary_layer_datatype": [BOUNDARY_LAYER, BOUNDARY_DATATYPE],
        "pixel_size_um": PIXEL, "pixel_pitch_um": PITCH,
        "minimum_pixel_gap_um": minimum_gap,
        "metal_rectangles": len(rectangles), "metal_area_um2": len(rectangles) * PIXEL ** 2,
        "macro_metal_coverage_percent": 100 * len(rectangles) * PIXEL ** 2 / (WIDTH * HEIGHT),
        "metal_bounding_box_um": [min(r[0] for r in rectangles), min(r[1] for r in rectangles),
                                  max(r[2] for r in rectangles), max(r[3] for r in rectangles)],
        "gds_sha256": hashlib.sha256(gds_path.read_bytes()).hexdigest(),
        "lines": line_info,
    }
    (ROOT / "geometry.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
