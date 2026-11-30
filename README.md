# 8-bit für die 8. Klasse

A Tiny Tapeout SKY26d **starter project** for a physical silicon inscription.
The complete GDS macro and previews are included. This is not yet a hardened
or signoff-verified full-tile submission.

![Actual inscription polygons](preview.png)

The three lines preserve the exact text, lowercase letters, hyphen, full stop
and `ü`. The preview shows the actual met4 rectangle geometry. Its colors are
illustrative; they are not a prediction of the fabricated chip's appearance.

## Contents

| File | Purpose |
| --- | --- |
| `generate_art.py` | Deterministic generator with an original pixel font and local geometry checks |
| `macros/libokuohai_8bit_8klasse_art.gds` | Fabrication geometry for the art macro, not a complete tile GDS |
| `macros/libokuohai_8bit_8klasse_art.lef` | Matching macro footprint and metal-4 routing obstruction |
| `preview.svg`, `preview.png` | Previews drawn from precisely the same rectangles |
| `geometry.json` | Dimensions, counts, bounding box and GDS checksum |
| `src/project.v` | Retained art macro and an inactive standard Tiny Tapeout wrapper |
| `src/config.json` | Current SKY template configuration with art-only settings |
| `info.yaml`, `docs/info.md` | Tiny Tapeout project metadata and project documentation |

## Geometry

- **Macro:** 140 × 92 µm; proposed tile placement: (10, 10) µm, orientation N.
- **Art:** GDS layer 71, datatype 20 (`met4.drawing`).
- **Placement boundary:** GDS layer 235, datatype 4 (`prBoundary`).
- **Pixel:** 2 × 2 µm; pitch 2.5 µm; minimum separation 0.5 µm.
- **Units:** 1 µm user units and 1 nm database precision.
- **No text-label dependence:** every visible mark is a manufactured-layer
  polygon. The GDS contains no TEXT elements.

The separate pixels deliberately avoid diagonal corner contacts, delicate
outlines and large solid metal shapes. The generator's assertions verify
these simple geometric properties. They do not evaluate the full SKY130 rule
deck or satisfy density signoff. Final fill and power distribution can also
affect appearance.

## Regenerate

```sh
python -m pip install -r requirements.txt
python generate_art.py
```

Python's standard library writes the GDSII, LEF and SVG. Pillow writes the
PNG. Administrative GDS timestamps are fixed so identical source produces
byte-identical GDS output. The original font is included in the source; no
external typeface or font license is needed.

For an independent file-format check, install `gdstk` and open the macro:

```python
import gdstk
library = gdstk.read_gds("macros/libokuohai_8bit_8klasse_art.gds")
cell = library["libokuohai_8bit_8klasse_art"]
print(library.unit, library.precision, cell.bounding_box())
print(len(cell.polygons))
```

## Before submission

Use the current SKY template and SKY26d workflow to harden the entire tile,
inspect the merged GDS and run the shuttle precheck. Confirm the macro
placement and any halos against that flow. A 140 × 92 µm footprint fits the
nominal tile rectangle; this geometric fact does not prove place-and-route
success. Adjust placement or reduce the macro only if the actual flow needs
more clearance, then regenerate and inspect again.

The macro name, GDS cell, LEF macro and Verilog blackbox all match. The proposed
placement is in `src/config.json`. The base configuration came from the
current official SKY Verilog template; the additions follow Tiny Tapeout's
art-only guide. `RUN_PDN` and `RUN_LVS` are disabled **for this art-only project**
as documented there, and clock-tree synthesis is disabled because the design
has no clocked circuitry. Do not copy those exceptions into the functional
tile. Metal design rules and the shuttle precheck still apply.

No verified full-tile GDS, PDK DRC result, metal-density report, LVS result or
shuttle approval is included. There is no claimed electrical behavior from
the art-only physical design.

## Seeing the manufactured artwork

The packaged chip hides the die. Tiny Tapeout also explains that top-level
power metal and fill obscure the underlying artwork, and documents a
professional delayering/microscopy route for previous shuttles. Do not assume
that a basic microscope or package opening alone will produce a clear image,
or that SKY26d imaging is included. The supplied previews remain inspectable
regardless of the eventual imaging arrangements.

## References

- [Tiny Tapeout: Creating Silicon Art](https://tinytapeout.com/guides/creating-silicon-art/)
- [Official SKY Verilog template](https://github.com/TinyTapeout/ttsky-verilog-template)
- [SKY130 metal rules](https://skywater-pdk.readthedocs.io/en/main/rules/periphery.html)
- [Cross-stitch art reference](https://github.com/bleeptrack/crossstitching01)
