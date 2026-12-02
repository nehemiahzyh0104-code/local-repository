`timescale 1ns / 1ps
// Test-only adapter: observe several legal parameter configurations in one executable.
module decoder_test_top (
    input wire en,
    input wire [5:0] address,
    output wire [1:0] decoded_two,
    output wire [4:0] decoded_five,
    output wire [31:0] decoded_thirty_two,
    output wire [31:0] decoded_count
);
    decoder #(.INDEX_WIDTH(1), .OUTPUT_COUNT(2)) two (
        .en(en),
        .din(address[0]),
        .dout(decoded_two)
    );
    decoder #(.INDEX_WIDTH(6), .OUTPUT_COUNT(5)) five (
        .en(en),
        .din(address),
        .dout(decoded_five)
    );
    decoder #(.INDEX_WIDTH(5), .OUTPUT_COUNT(32)) thirty_two (
        .en(en),
        .din(address[4:0]),
        .dout(decoded_thirty_two)
    );
    decoder #(.INDEX_WIDTH(6), .OUTPUT_COUNT(32)) count_address (
        .en(en),
        .din(address),
        .dout(decoded_count)
    );
endmodule
