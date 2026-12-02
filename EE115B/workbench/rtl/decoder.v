`timescale 1ns / 1ps
// If en is 1 and din is a valid address, only dout[din] is 1.
// Otherwise, all output bits are 0.
module decoder #(
    parameter INDEX_WIDTH = 5,
    parameter OUTPUT_COUNT = 32
) (
    input wire en,
    input wire [INDEX_WIDTH-1:0] din,
    output wire [OUTPUT_COUNT-1:0] dout
);
    // TODO 2: Write a decoder with no clock. Use INDEX_WIDTH and OUTPUT_COUNT.
    // OUTPUT_COUNT can be a number like 5. Set dout to 0 if din is outside the output range.
    // Replace the line below. Keep the same ports and parameters.
    assign dout = {OUTPUT_COUNT{1'b0}};
endmodule
