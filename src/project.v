// SPDX-License-Identifier: Apache-2.0
`default_nettype none

// Geometry is supplied by macros/libokuohai_8bit_8klasse_art.gds and its matching LEF.
// This cell has no circuitry, pins or power connections.
(* blackbox *) (* keep *)
module libokuohai_8bit_8klasse_art ();
endmodule

module tt_um_libokuohai_8bit_8klasse_art (
    input  wire [7:0] ui_in,
    output wire [7:0] uo_out,
    input  wire [7:0] uio_in,
    output wire [7:0] uio_out,
    output wire [7:0] uio_oe,
    input  wire       ena,
    input  wire       clk,
    input  wire       rst_n
);
    (* keep *) libokuohai_8bit_8klasse_art inscription ();

    // No active I/O function is intended. Bidirectional pins are never driven.
    assign uo_out  = 8'b00000000;
    assign uio_out = 8'b00000000;
    assign uio_oe  = 8'b00000000;

    wire _unused = &{ui_in, uio_in, ena, clk, rst_n, 1'b0};
endmodule

`default_nettype wire
