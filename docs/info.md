## How it works

**8-bit für die 8. Klasse** means “8-bit for the eighth grade.” The words
occupy three centered lines on the fourth metal layer of a SKY130 tile.
Each pixel is a 2 × 2 µm square of metal, including the two dots over the
`ü`. There are 225 squares in total, with 0.5 µm of space between adjacent
pixels.

![Layout preview showing “8-bit”, “für die” and “8. Klasse” on three lines](preview.png)

The inscription has no electrical connections. The tile wrapper drives all
eight dedicated outputs low and leaves all eight bidirectional pins in high
impedance. Reading the inscription requires no clock or input sequence.

## How to test

Open the project GDS in a layout viewer such as KLayout. Select drawing
layer 71, datatype 20 (`met4`), and zoom to the inscription. Read the
lines from top to bottom as `8-bit`, `für die`, and `8. Klasse`. In the
standalone macro, layer 235, datatype 4 outlines the 140 × 92 µm footprint.
In the full tile, its configured lower-left corner is at (10, 10) µm.

## External hardware

The digital layout can be viewed on a computer. For a physical view the
die must be exposed, and upper-layer power rails and fill can obscure the
inscription. Tiny Tapeout documents microscopy after removing the top
metal on an earlier SKY130 chip. [Silicon-art imaging](https://tinytapeout.com/guides/creating-silicon-art/#what-the-manufactured-chip-looks-like)
