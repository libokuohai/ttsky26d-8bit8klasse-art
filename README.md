# 8-bit für die 8. Klasse

A silicon inscription by Aaron Libokuohai Bovensiepen for one Tiny Tapeout
SKY26d tile. The German title means “8-bit for the eighth grade.” The letters
are made of 225 squares on the fourth metal layer. The hyphen in `8-bit`,
the two dots over the `ü`, and the period after the second `8` are all metal.

![Layout preview of the three lines “8-bit”, “für die” and “8. Klasse”](docs/preview.png)

## Inspect the layout

Open the macro in KLayout and display GDS layer 71, datatype 20
(`met4.drawing`) to read the inscription. Layer 235, datatype 4 shows the
140 × 92 µm placement boundary. Each metal square measures 2 × 2 µm on a
2.5 µm grid, leaving 0.5 µm between adjacent pixels. [GDS macro](macros/libokuohai_8bit_8klasse_art.gds) · [SVG preview](preview.svg)

The matching LEF blocks metal-4 routing across the macro footprint. The Verilog wrapper
retains one instance named `inscription`. Its configured lower-left corner
is at (10, 10) µm in the tile, in orientation N. The wrapper drives the
dedicated outputs low and leaves the bidirectional pins in high impedance.
[LEF macro](macros/libokuohai_8bit_8klasse_art.lef) · [Placement configuration](src/config.json) · [Datasheet](docs/info.md)

## Reproduce the artwork

Run these commands from the repository root to render the files again.
The generator contains the original pixel font and writes the GDSII, LEF,
previews and geometry manifest from one list of rectangles.

```sh
python3 -m pip install -r requirements.txt
python3 generate_art.py
```

The GDS writer uses fixed timestamps. The manifest records its SHA-256
digest, rectangle count and bounding box. [Geometry manifest](geometry.json)

## Verify the artwork

The following check regenerates the assets in a temporary directory and
reads the GDS back independently. Run it from the repository root.

```sh
python3 -m pip install -r test/requirements.txt
python3 test/verify_art.py
```

For a hardened tile, pass the GDSII or OASIS file from the **tt_submission**
artifact to the same checker. It compares the metal area of the letters and
the clear space between them against the source, at their final tile coordinates.

```sh
python3 test/verify_art.py --tile-gds /path/to/tt_um_libokuohai_8bit_8klasse_art.gds
```

The GDS workflow hardens the tile with the SKY130A process and runs the
shuttle precheck. RTL and post-route simulations check all 524,288 binary
input combinations for low dedicated outputs and disabled bidirectional
drivers. The configuration enables power-grid generation and
layout-versus-schematic checks. It places the tile’s power and ground rails
to the left of the art macro. Review the merged layout on layer 71/20
before selecting the build for submission. [GDS workflow](.github/workflows/gds.yaml) · [Tiny Tapeout silicon-art guide](https://tinytapeout.com/guides/creating-silicon-art/)

The preview colors distinguish the metal from the background. On a physical
die, upper-layer power rails and fill can cover the lettering. Tiny Tapeout
shows how delayering and microscopy revealed metal art on an earlier SKY130
shuttle. [Imaging examples](https://tinytapeout.com/guides/creating-silicon-art/#what-the-manufactured-chip-looks-like)
