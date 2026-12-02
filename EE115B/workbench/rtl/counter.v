`timescale 1ns / 1ps
// WIDTH must be at least 1. At a rising edge, rst=1 clears the count before any increment.
// The count stays the same when en=0. It wraps to 0 after the largest value.
// The module that uses this counter decides when to stop.
module counter #(
    parameter WIDTH = 4
) (
    input wire clk,
    input wire rst,
    input wire en,
    output wire [WIDTH-1:0] count
);
    wire [WIDTH-1:0] next_count;
    assign next_count = count + {{(WIDTH - 1) {1'b0}}, 1'b1};

    Reg #(
        .WIDTH(WIDTH)
    ) count_register (
        .clk (clk),
        .rst (rst),
        .din (next_count),
        .dout(count),
        .wen (en)
    );
endmodule
