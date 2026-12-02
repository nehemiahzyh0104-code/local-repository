`timescale 1ns / 1ps
// One bubble pass moves the largest value to the last position. Other values may still be out of order.
// Load the vector at the start edge. Compare each pair of neighbors.
// Write the smaller value first, then the larger value.
module bubble_pass #(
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
    wire last_pair;
    wire load_values;
    wire capture_pair;
    wire write_smaller;
    wire write_larger;

    bubble_pass_control control (
        .clk(clk),
        .rst(rst),
        .start(start),
        .last_pair(last_pair),
        .load_values(load_values),
        .capture_pair(capture_pair),
        .write_smaller(write_smaller),
        .write_larger(write_larger),
        .done(done)
    );

    bubble_pass_datapath #(
        .NUMBER_COUNT(NUMBER_COUNT),
        .DATA_WIDTH(DATA_WIDTH)
    ) datapath (
        .clk(clk),
        .rst(rst),
        .data_in(data_in),
        .load_values(load_values),
        .capture_pair(capture_pair),
        .write_smaller(write_smaller),
        .write_larger(write_larger),
        .last_pair(last_pair),
        .data_out(data_out)
    );
endmodule
