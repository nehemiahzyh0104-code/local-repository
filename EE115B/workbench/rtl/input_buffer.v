`timescale 1ns / 1ps
// Store each accepted word at the next frame index. Hold frame_full until clear_count.
module input_buffer #(
    parameter NUMBER_COUNT = 32,
    parameter DATA_WIDTH   = 16
) (
    input wire clk,
    input wire rst,
    input wire accept_word,
    input wire clear_count,
    input wire [DATA_WIDTH-1:0] data_in,
    output wire [DATA_WIDTH*NUMBER_COUNT-1:0] frame_data,
    output wire frame_full
);
    localparam COUNT_WIDTH = $clog2(NUMBER_COUNT + 1);
    wire [COUNT_WIDTH-1:0] loaded_count;
    wire [NUMBER_COUNT-1:0] input_write_enable;

    assign frame_full = (loaded_count == NUMBER_COUNT[COUNT_WIDTH-1:0]);

    counter #(
        .WIDTH(COUNT_WIDTH)
    ) load_counter (
        .clk(clk),
        .rst(rst || clear_count),
        .en(accept_word),
        .count(loaded_count)
    );

    // All registers get the same data. The address selects which register stores it.
    decoder #(
        .INDEX_WIDTH (COUNT_WIDTH),
        .OUTPUT_COUNT(NUMBER_COUNT)
    ) input_decoder (
        .en  (accept_word),
        .din (loaded_count),
        .dout(input_write_enable)
    );

    register_bank #(
        .DATA_WIDTH(DATA_WIDTH),
        .REGISTER_COUNT(NUMBER_COUNT)
    ) input_registers (
        .clk(clk),
        .rst(rst),
        .write_enable(input_write_enable),
        .data_in({NUMBER_COUNT{data_in}}),
        .data_out(frame_data)
    );
endmodule
