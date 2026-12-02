`timescale 1ns / 1ps
// WIDTH must be at least 1. RESET_VAL has WIDTH bits.
// At a rising edge, reset comes before write enable.
module Reg #(
    parameter WIDTH = 1,
    parameter [WIDTH-1:0] RESET_VAL = {WIDTH{1'b0}}
) (
    input wire clk,
    input wire rst,
    input wire [WIDTH-1:0] din,
    output reg [WIDTH-1:0] dout,
    input wire wen
);
    always @(posedge clk) begin
        if (rst) begin
            dout <= RESET_VAL;
        end else if (wen) begin
            dout <= din;
        end
    end
endmodule
