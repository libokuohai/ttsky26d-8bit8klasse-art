## How it works

The exact inscription **8-bit für die 8. Klasse** is drawn directly into
SKY130 metal 4 as three centered lines:

- `8-bit`
- `für die`
- `8. Klasse`

Each lit font pixel is a separate 2 × 2 µm metal rectangle. The 2.5 µm pixel
pitch leaves 0.5 µm gaps. The two dots in `ü` are actual metal polygons.
No name, year or additional inscription is included in the artwork.

The artwork is a 140 × 92 µm GDS/LEF macro, placed at (10, 10) µm in a nominal
161 × 111.52 µm SKY tile. The matching GDS placement boundary is on 235/4;
the artwork is on met4.drawing, 71/20. The top-level Verilog only retains this
macro and supplies an inactive Tiny Tapeout interface.

## How to test

There is no intended electrical function. View `preview.svg`, `preview.png`
or the GDS in a layout viewer. Regenerate with `python generate_art.py`.
The PNG and SVG contain the same physical rectangles as the macro.

Local checks cover polygon dimensions, gaps, grid alignment and footprint.
They do **not** replace foundry DRC, metal-density checks, full-tile hardening
or the Tiny Tapeout shuttle precheck. Those checks still have to be completed.

## External hardware

No external hardware is needed for the artwork. The normal packaged chip
does not expose a view of the die. Even on an exposed die, upper power metal
and fill can obscure met4. A clearly visible manufactured photograph may
require professional delayering and microscopy. Imaging for SKY26d is not
promised by this project.
