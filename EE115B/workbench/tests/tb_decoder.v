`timescale 1ns / 1ps
// Run these cases to read the waveform. The C++ test also uses random input changes.
// Check the outputs when en is low and when din is outside the range.
// Also test an output count that is not a power of two.
module tb_decoder;
    reg en = 1'b0;
    reg [5:0] address = 6'd0;
    wire [1:0] decoded_two;
    wire [4:0] decoded_five;
    wire [31:0] decoded_thirty_two;
    wire [31:0] decoded_count;
    reg [31:0] expected;
    integer enable_value;
    integer index;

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

    initial begin
        $dumpfile("wave.vcd");
        $dumpvars(0, tb_decoder);
        for (enable_value = 0; enable_value < 2; enable_value = enable_value + 1) begin
            for (index = 0; index < 64; index = index + 1) begin
                en = enable_value[0];
                address = index[5:0];
                #1;
                expected = en ? (32'd1 << address) : 32'd0;
                if (decoded_count !== expected || decoded_five !== expected[4:0]) begin
                    $display("FAIL: decoder en=%b address=%0d", en, address);
                    $finish_and_return(1);
                end
                if (decoded_two !== (en ? (2'b01 << address[0]) : 2'd0) ||
                    decoded_thirty_two !== (en ? (32'd1 << address[4:0]) : 32'd0)) begin
                    $display("FAIL: decoder parameter configuration");
                    $finish_and_return(1);
                end
            end
        end
        $display("PASS: decoder, 4 configurations, all addresses and enable values");
        $finish;
    end
endmodule
