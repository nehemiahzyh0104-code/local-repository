`timescale 1ns / 1ps
// Run NUMBER_COUNT - 1 full bubble passes. Each pass starts after the previous one ends.
// Each pass has its own registers and controller.
// Each pass checks the full range. The sorter always runs all passes.
// With the default settings, it compares 31 * 31 = 961 pairs.
module bubble_sorter #(
    parameter NUMBER_COUNT = 32,
    parameter DATA_WIDTH = 16
) (
    input wire clk,
    input wire rst,
    input wire start,
    input wire [DATA_WIDTH*NUMBER_COUNT-1:0] data_in,
    output wire [DATA_WIDTH*NUMBER_COUNT-1:0] data_out,
    output wire done
);
    localparam VECTOR_WIDTH = DATA_WIDTH * NUMBER_COUNT;
    wire [VECTOR_WIDTH-1:0] stage_values[0:NUMBER_COUNT-1];
    wire [NUMBER_COUNT-1:0] stage_start;
    assign stage_values[0] = data_in;
    assign stage_start[0] = start;
    assign data_out = stage_values[NUMBER_COUNT-1];
    assign done = stage_start[NUMBER_COUNT-1];

    genvar pass_index;
    generate
        for (pass_index = 0; pass_index < NUMBER_COUNT-1; pass_index = pass_index + 1) begin : passes
            bubble_pass #(
                .NUMBER_COUNT(NUMBER_COUNT),
                .DATA_WIDTH(DATA_WIDTH)
            ) pass_unit (
                .clk(clk),
                .rst(rst),
                .start(stage_start[pass_index]),
                .data_in(stage_values[pass_index]),
                .data_out(stage_values[pass_index+1]),
                .done(stage_start[pass_index+1])
            );
        end
    endgenerate
endmodule
