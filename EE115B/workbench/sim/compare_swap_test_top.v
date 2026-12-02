`timescale 1ns / 1ps
// Test-only adapter: test 1-, 8-, and 16-bit comparisons together.
module compare_swap_test_top (
    input wire [15:0] left_value,
    input wire [15:0] right_value,
    output wire [15:0] smaller,
    output wire [15:0] larger,
    output wire smaller_bit,
    output wire larger_bit,
    output wire [7:0] smaller_byte,
    output wire [7:0] larger_byte
);
    compare_swap #(.DATA_WIDTH(16)) word_pair (
        .left_value(left_value),
        .right_value(right_value),
        .smaller(smaller),
        .larger(larger)
    );
    compare_swap #(.DATA_WIDTH(1)) bit_pair (
        .left_value(left_value[0]),
        .right_value(right_value[0]),
        .smaller(smaller_bit),
        .larger(larger_bit)
    );
    compare_swap #(.DATA_WIDTH(8)) byte_pair (
        .left_value(left_value[7:0]),
        .right_value(right_value[7:0]),
        .smaller(smaller_byte),
        .larger(larger_byte)
    );
endmodule
