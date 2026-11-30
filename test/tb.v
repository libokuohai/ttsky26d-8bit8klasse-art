// SPDX-License-Identifier: Apache-2.0
`timescale 1ns/1ps
`default_nettype none

`ifdef GL_TEST
// The inscription is a physical macro with no signal or power pins.
module libokuohai_8bit_8klasse_art ();
endmodule
`endif

module tb;
    reg [7:0] ui_in, uio_in;
    reg ena, clk, rst_n;
    wire [7:0] uo_out, uio_out, uio_oe;
`ifdef GL_TEST
    supply1 VPWR;
    supply0 VGND;
`endif
    tt_um_libokuohai_8bit_8klasse_art dut (.*);

    integer pattern;
    initial begin
        for (pattern = 0; pattern < (1 << 19); pattern = pattern + 1) begin
            {ui_in, uio_in, ena, clk, rst_n} = pattern[18:0];
            #20;
            if ({uo_out, uio_out, uio_oe} !== 24'h0)
                $fatal(1, "Inputs %05h: uo_out=%h uio_out=%h uio_oe=%h",
                       pattern, uo_out, uio_out, uio_oe);
        end
        $display("PASS: zero outputs and disabled bidirectional drivers for all 524288 input combinations");
        $finish;
    end
endmodule
`default_nettype wire
