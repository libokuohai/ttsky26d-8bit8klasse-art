# SPDX-License-Identifier: Apache-2.0
"""Check the source artwork, its generated views, and optionally a hardened tile."""
import argparse
import hashlib
import json
import re
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
from xml.etree import ElementTree

import gdstk
from PIL import Image
import yaml


ROOT = Path(__file__).resolve().parents[1]
CELL = "libokuohai_8bit_8klasse_art"
MACRO = Path("macros") / CELL
PNG = Path("docs/preview.png")
MET4 = (71, 20)
BOUNDARY = (235, 4)
TITLE = "8-Bit für die 8. Klasse"
PIXEL_COUNT = 229
# Digest of the lower-left corners in the approved lettering, sorted and
# encoded in nanometres as pairs of signed big-endian 32-bit integers.
LETTERING_SHA256 = "15e41d60676fc7af137a6f9f30f96ffe13db32f9aee364ffb3eb675c55ed46fb"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def check_regeneration():
    with tempfile.TemporaryDirectory() as directory:
        temp = Path(directory)
        (temp / "docs").mkdir()
        script = temp / "generate_art.py"
        shutil.copyfile(ROOT / script.name, script)
        subprocess.run([sys.executable, script], check=True, cwd=temp, stdout=subprocess.DEVNULL)
        for view in (MACRO.with_suffix(".gds"), MACRO.with_suffix(".lef"), "geometry.json", "preview.svg"):
            require((temp / view).read_bytes() == (ROOT / view).read_bytes(), f"Regenerate {view}")
        # Different PNG encoders can emit different compressed bytes for the same pixels.
        with Image.open(temp / PNG) as fresh, Image.open(ROOT / PNG) as saved:
            require(fresh.size == saved.size and fresh.convert("RGB").tobytes() == saved.convert("RGB").tobytes(),
                    f"Regenerate {PNG}")


def pixel_origins(polygons):
    """Return lower-left corners of complete 2 µm square metal components."""
    origins = set()
    for polygon in polygons:
        (x0, y0), (x1, y1) = polygon.bounding_box()
        if abs(x1 - x0 - 2) < 1e-6 and abs(y1 - y0 - 2) < 1e-6 and abs(polygon.area() - 4) < 1e-6:
            origins.add((round(x0 * 1000), round(y0 * 1000)))
    return origins


def check_macro():
    lib = gdstk.read_gds(ROOT / MACRO.with_suffix(".gds"))
    require(abs(lib.precision - 1e-9) < 1e-15 and abs(lib.unit - 1e-6) < 1e-15, "Unexpected GDS units")
    require(lib.name == "LIBOKUOHAI_SILICON_ART", "Unexpected GDS library name")
    require([cell.name for cell in lib.cells] == [CELL], "Unexpected GDS structure name or cell count")
    cell = lib[CELL]
    require(not (cell.labels or cell.paths or cell.references), "Expected a polygon-only macro")
    border = cell.get_polygons(layer=BOUNDARY[0], datatype=BOUNDARY[1])
    require(len(border) == 1 and border[0].bounding_box() == ((0, 0), (140, 92))
            and border[0].area() == 140 * 92, "Expected a 140 × 92 µm placement boundary")
    metal = cell.get_polygons(layer=MET4[0], datatype=MET4[1])
    pixels = pixel_origins(metal)
    require(len(pixels) == len(metal) == PIXEL_COUNT and len(cell.polygons) == PIXEL_COUNT + 1,
            f"Expected {PIXEL_COUNT} met4 squares and one boundary")
    positions = b"".join(struct.pack(">ii", x, y) for x, y in sorted(pixels))
    require(hashlib.sha256(positions).hexdigest() == LETTERING_SHA256, "Metal differs from the approved inscription")

    lef = (ROOT / MACRO.with_suffix(".lef")).read_text()
    for statement in (rf"MACRO\s+{CELL}\b", rf"FOREIGN\s+{CELL}\s+0\s+0\s*;", rf"END\s+{CELL}\b"):
        require(re.search(statement, lef), f"Missing LEF macro name {CELL}")
    size = re.search(r"\bSIZE\s+([\d.]+)\s+BY\s+([\d.]+)\s*;", lef)
    require(size and tuple(map(float, size.groups())) == (140, 92), "Wrong LEF macro size")
    obstruction = re.search(r"\bOBS\s+LAYER\s+met4\s*;\s+RECT\s+([\d.\s]+);\s*END\b", lef)
    require(obstruction and list(map(float, obstruction[1].split())) == [0, 0, 140, 92],
            "LEF should obstruct routing on met4 across the macro footprint")
    return pixels


def check_previews(pixels):
    svg = ElementTree.parse(ROOT / "preview.svg").getroot()
    ns = {"s": "http://www.w3.org/2000/svg"}
    require(svg.findtext("s:title", namespaces=ns) == TITLE, "Unexpected SVG title")
    group = svg.find("s:g", ns)
    require(group is not None and group.get("transform") == "translate(0 92) scale(1 -1)", "Unexpected SVG orientation")
    svg_pixels = set()
    for rect in group.findall("s:rect", ns):
        require(float(rect.get("width")) == float(rect.get("height")) == 2, "Unexpected SVG pixel size")
        svg_pixels.add((round(float(rect.get("x")) * 1000), round(float(rect.get("y")) * 1000)))
    require(svg_pixels == pixels, "SVG pixels differ from met4 geometry")

    with Image.open(ROOT / PNG) as preview:
        require(preview.size == (1680, 1104), "Unexpected PNG dimensions")
        expected = Image.new("RGB", preview.size, "#f4f1e8")
        for x, y in pixels:
            left = round(x * 12 / 1000)
            bottom = 1104 - round(y * 12 / 1000)
            expected.paste("#25372f", (left, bottom - 24, left + 24, bottom))
        require(expected.tobytes() == preview.convert("RGB").tobytes(), "PNG pixels differ from met4 geometry")


def check_placement():
    project = yaml.safe_load((ROOT / "info.yaml").read_text())["project"]
    require(project["title"] == TITLE, "Unexpected datasheet title")
    require(project["top_module"] == f"tt_um_{CELL}", "Unexpected project top module")
    config = json.loads((ROOT / "src/config.json").read_text())
    macro = config["MACROS"][CELL]
    for ext in ("gds", "lef"):
        require(macro[ext] == [f"dir::../{MACRO}.{ext}"], f"Wrong {ext.upper()} path in src/config.json")
    instance = macro["instances"]["inscription"]
    placement = json.loads((ROOT / "geometry.json").read_text())["proposed_tile_placement_um"]
    require(instance["location"] == placement == [10, 10] and instance["orientation"] == "N",
            "Expected inscription at (10, 10) µm, orientation N")
    return project["top_module"], placement


def check_tile(path, top_name, placement, pixels):
    read_layout = gdstk.read_oas if path.suffix.lower() in (".oas", ".oasis") else gdstk.read_gds
    lib = read_layout(path, unit=1e-6)
    require(top_name in [cell.name for cell in lib.top_level()], f"Hardened tile lacks top-level {top_name}")
    # get_polygons follows references, repetitions and transforms into tile coordinates.
    metal = lib[top_name].get_polygons(layer=MET4[0], datatype=MET4[1])
    dx, dy = placement
    translated = [(x / 1000 + dx, y / 1000 + dy) for x, y in pixels]
    expected = [gdstk.rectangle((x, y), (x + 2, y + 2)) for x, y in translated]
    xs, ys = zip(*translated)
    # The smallest rectangle containing all lettering also covers the spaces
    # within and between glyphs. Other tile metal can lie outside this window.
    window = gdstk.rectangle((min(xs), min(ys)), (max(xs) + 2, max(ys) + 2))
    actual = gdstk.boolean(metal, window, "and", precision=0.001)
    difference = gdstk.boolean(expected, actual, "xor", precision=0.001)
    if difference:
        area = sum(p.area() for p in difference)
        raise ValueError(f"Inscription differs by {area:.6f} µm² of met4; "
                         f"first difference bounds in µm: {difference[0].bounding_box()}")
    print(f"Verified {len(pixels)} inscription pixels and intervening spaces in {path} at ({dx}, {dy}) µm")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tile-gds", type=Path, help="also check the merged tile GDS or OASIS")
    args = parser.parse_args()
    check_regeneration()
    pixels = check_macro()
    check_previews(pixels)
    top, placement = check_placement()
    print(f"Verified regeneration, {len(pixels)} met4 pixels, LEF, previews and placement configuration")
    if args.tile_gds:
        check_tile(args.tile_gds, top, placement, pixels)


if __name__ == "__main__":
    main()
