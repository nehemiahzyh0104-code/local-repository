`timescale 1ns / 1ps
// Datapath: one value vector, one compare-and-swap unit, and one temporary result pair.
// Save both results before any write. Write one value per cycle.
// NUMBER_COUNT >= 2, DATA_WIDTH >= 1.
module bubble_pass_datapath #(
    parameter NUMBER_COUNT = 32,
    parameter DATA_WIDTH = 16
) (
    input wire clk,
    input wire rst,
    input wire [DATA_WIDTH*NUMBER_COUNT-1:0] data_in,
    input wire load_values,
    input wire capture_pair,
    input wire write_smaller,
    input wire write_larger,
    output wire last_pair,
    output wire [DATA_WIDTH*NUMBER_COUNT-1:0] data_out
);
    localparam INDEX_WIDTH = $clog2(NUMBER_COUNT);
    localparam LAST_PAIR = NUMBER_COUNT - 2;
    localparam VECTOR_WIDTH = DATA_WIDTH * NUMBER_COUNT;

    // pair_index is the left position. right_index is pair_index + 1.
    wire [INDEX_WIDTH-1:0] pair_index;
    wire [INDEX_WIDTH-1:0] right_index;
    wire [DATA_WIDTH-1:0] left_value;
    wire [DATA_WIDTH-1:0] right_value;
    wire [DATA_WIDTH-1:0] smaller;
    wire [DATA_WIDTH-1:0] larger;
    wire [2*DATA_WIDTH-1:0] saved_pair;

    // Use one write address and one write-data bus. The write enable selects which register to update.
    reg [INDEX_WIDTH-1:0] write_index;
    reg [DATA_WIDTH-1:0] write_value;
    reg [VECTOR_WIDTH-1:0] next_values;
    wire [NUMBER_COUNT-1:0] selected_write_enable;
    wire [NUMBER_COUNT-1:0] write_enable;

    assign right_index = pair_index + {{(INDEX_WIDTH-1){1'b0}}, 1'b1};
    assign last_pair = (pair_index == LAST_PAIR[INDEX_WIDTH-1:0]);
    assign left_value = data_out[DATA_WIDTH*pair_index +: DATA_WIDTH];
    assign right_value = data_out[DATA_WIDTH*right_index +: DATA_WIDTH];

    counter #(.WIDTH(INDEX_WIDTH)) pair_counter (
        .clk(clk),
        .rst(rst || load_values),
        .en(write_larger && !last_pair),
        .count(pair_index)
    );

    compare_swap #(.DATA_WIDTH(DATA_WIDTH)) comparison (
        .left_value(left_value),
        .right_value(right_value),
        .smaller(smaller),
        .larger(larger)
    );

    Reg #(.WIDTH(2*DATA_WIDTH)) pair_register (
        .clk(clk),
        .rst(rst),
        .din({larger, smaller}),
        .dout(saved_pair),
        .wen(capture_pair)
    );

    always @(*) begin
        case (write_smaller)
            1'b1: begin
                write_index = pair_index;
                write_value = saved_pair[DATA_WIDTH-1:0];
            end
            default: begin
                write_index = right_index;
                write_value = saved_pair[2*DATA_WIDTH-1:DATA_WIDTH];
            end
        endcase
        case (load_values)
            1'b1: next_values = data_in;
            default: next_values = {NUMBER_COUNT{write_value}};
        endcase
    end

    decoder #(
        .INDEX_WIDTH(INDEX_WIDTH),
        .OUTPUT_COUNT(NUMBER_COUNT)
    ) write_decoder (
        .en(write_smaller || write_larger),
        .din(write_index),
        .dout(selected_write_enable)
    );
    assign write_enable = {NUMBER_COUNT{load_values}} | selected_write_enable;

    register_bank #(
        .DATA_WIDTH(DATA_WIDTH),
        .REGISTER_COUNT(NUMBER_COUNT)
    ) numbers (
        .clk(clk),
        .rst(rst),
        .write_enable(write_enable),
        .data_in(next_values),
        .data_out(data_out)
    );
endmodule
