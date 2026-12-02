`timescale 1ns / 1ps
// Both parameters must be at least 1. Each register has its own write enable. Reset comes before a write.
// Register i occupies [DATA_WIDTH*i +: DATA_WIDTH] in the packed vector.
module register_bank #(
    parameter DATA_WIDTH = 16,
    parameter REGISTER_COUNT = 32
) (
    input wire clk,
    input wire rst,
    input wire [REGISTER_COUNT-1:0] write_enable,
    input wire [DATA_WIDTH*REGISTER_COUNT-1:0] data_in,
    output wire [DATA_WIDTH*REGISTER_COUNT-1:0] data_out
);
    genvar i;
    generate
        for (i = 0; i < REGISTER_COUNT; i = i + 1) begin : registers
            Reg #(.WIDTH(DATA_WIDTH)) value_register (
                .clk(clk),
                .rst(rst),
                .din(data_in[DATA_WIDTH*i +: DATA_WIDTH]),
                .dout(data_out[DATA_WIDTH*i +: DATA_WIDTH]),
                .wen(write_enable[i])
            );
        end
    endgenerate
endmodule
