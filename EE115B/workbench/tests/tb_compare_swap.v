`timescale 1ns / 1ps
// Run a few cases to read the waveform. The C++ test runs more cases.
module tb_compare_swap;
    reg [15:0] left_value = 16'd0;
    reg [15:0] right_value = 16'd0;
    wire [15:0] smaller;
    wire [15:0] larger;
    wire smaller_bit;
    wire larger_bit;
    wire [7:0] smaller_byte;
    wire [7:0] larger_byte;
    reg [31:0] rng = 32'd115;
    reg [15:0] edge_values[0:7];
    integer left;
    integer right;
    integer index;
    integer cases = 0;

    compare_swap dut (
        .left_value(left_value),
        .right_value(right_value),
        .smaller(smaller),
        .larger(larger)
    );
    compare_swap #(.DATA_WIDTH(1)) one_bit (
        .left_value(left_value[0]),
        .right_value(right_value[0]),
        .smaller(smaller_bit),
        .larger(larger_bit)
    );
    compare_swap #(.DATA_WIDTH(8)) one_byte (
        .left_value(left_value[7:0]),
        .right_value(right_value[7:0]),
        .smaller(smaller_byte),
        .larger(larger_byte)
    );

    task check_pair;
        input reg [15:0] a;
        input reg [15:0] b;
        begin
            left_value = a;
            right_value = b;
            #1;
            if (smaller !== ((a <= b) ? a : b) ||
                larger !== ((a <= b) ? b : a) ||
                smaller_bit !== (a[0] & b[0]) ||
                larger_bit !== (a[0] | b[0]) ||
                smaller_byte !== ((a[7:0] <= b[7:0]) ? a[7:0] : b[7:0]) ||
                larger_byte !== ((a[7:0] <= b[7:0]) ? b[7:0] : a[7:0])) begin
                $display("FAIL: compare_swap left=%0d right=%0d", a, b);
                $finish_and_return(1);
            end
            cases = cases + 1;
        end
    endtask

    initial begin
        $dumpfile("wave.vcd");
        $dumpvars(0, tb_compare_swap);
        edge_values[0] = 16'h0000;
        edge_values[1] = 16'h0001;
        edge_values[2] = 16'h00ff;
        edge_values[3] = 16'h0100;
        edge_values[4] = 16'h7fff;
        edge_values[5] = 16'h8000;
        edge_values[6] = 16'hfffe;
        edge_values[7] = 16'hffff;
        for (left = 0; left < 8; left = left + 1) begin
            for (right = 0; right < 8; right = right + 1) begin
                check_pair(edge_values[left], edge_values[right]);
            end
        end
        // A few equal values keep the waveform small enough to inspect manually.
        for (index = 0; index < 8; index = index + 1) begin
            check_pair(edge_values[index], edge_values[index]);
        end
        for (index = 0; index < 16; index = index + 1) begin
            rng = rng ^ (rng << 13);
            rng = rng ^ (rng >> 17);
            rng = rng ^ (rng << 5);
            check_pair(rng[15:0], rng[31:16]);
        end
        $display("PASS: compare_swap, %0d pairs, widths 1/8/16", cases);
        $finish;
    end
endmodule
