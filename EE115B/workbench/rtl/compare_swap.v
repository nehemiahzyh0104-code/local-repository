`timescale 1ns / 1ps
// Compare two unsigned values. If they are equal, both outputs have that value.
module compare_swap #(
    parameter DATA_WIDTH = 16
) (
    input  wire [DATA_WIDTH-1:0] left_value,
    input  wire [DATA_WIDTH-1:0] right_value,
    output wire [DATA_WIDTH-1:0] smaller,
    output wire [DATA_WIDTH-1:0] larger
);
    // TODO 1: Compare the inputs as unsigned values. Send the smaller value to smaller and the larger one to larger.
    // Replace the two lines below. Keep the same ports and parameters.
    assign smaller = {DATA_WIDTH{1'b0}};
    assign larger  = {DATA_WIDTH{1'b0}};
endmodule
