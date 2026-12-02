`timescale 1ns / 1ps
// Simulate and verify one input vector while recording the waveform.
module tb_sorter_debug;
    reg clk = 1'b0;
    reg rst = 1'b0;
    reg in_valid;
    wire in_ready;
    reg [15:0] in_data;
    wire out_valid;
    reg out_ready;
    wire [15:0] out_data;
    reg [511:0] sorted_data;
    integer received;
    reg [511:0] vector_in;
    integer timeout_cycles = 100000;
    integer parsed;
    integer index;
    integer cycles;

    task check_sorted_result;
        input [511:0] input_vector;
        input [511:0] result_vector;
        reg [15:0] expected [0:31];
        reg [15:0] swap_value;
        integer i;
        integer j;
        begin
            for (i = 0; i < 32; i = i + 1)
                expected[i] = input_vector[16*i +: 16];
            for (i = 0; i < 31; i = i + 1) begin
                for (j = i + 1; j < 32; j = j + 1) begin
                    if (expected[i] > expected[j]) begin
                        swap_value = expected[i];
                        expected[i] = expected[j];
                        expected[j] = swap_value;
                    end
                end
            end
            for (i = 0; i < 32; i = i + 1) begin
                if (result_vector[16*i +: 16] !== expected[i]) begin
                    $display("FAIL: sorted_data[%0d] expected=%0d actual=%0d",
                             i, expected[i], result_vector[16*i +: 16]);
                    $finish_and_return(1);
                end
            end
        end
    endtask

    sorter dut (
        .clk(clk),
        .rst(rst),
        .in_valid(in_valid), .in_ready(in_ready), .in_data(in_data),
        .out_valid(out_valid), .out_ready(out_ready), .out_data(out_data)
    );

    task tick;
        begin
            #5;
            clk = 1'b1;
            #1;
            #4;
            clk = 1'b0;
        end
    endtask

    initial begin
        // The default input order is 31, 30, ..., 0. Load the lowest 16 bits first.
        for (index = 0; index < 32; index = index + 1) begin
            vector_in[16*index +: 16] = 16'd31 - index[15:0];
        end
        parsed = $value$plusargs("vector=%h", vector_in);
        parsed = $value$plusargs("timeout_cycles=%d", timeout_cycles);
        if (timeout_cycles < 1) $finish_and_return(1);
        $dumpfile("wave.vcd");
        if ($test$plusargs("full_wave")) $dumpvars(0, tb_sorter_debug);
        else $dumpvars(1, tb_sorter_debug);
        $display("DEBUG input=%h; word0 (low 16 bits) is loaded first", vector_in);
        in_valid = 0;
        out_ready = 1;
        in_data = 0;
        rst = 1;
        tick;
        rst = 0;
        index = 0;
        received = 0;
        cycles = 0;
        while (received < 32 && cycles < timeout_cycles) begin
            in_valid = index < 32;
            if (in_valid) in_data = vector_in[16*index +: 16];
            #1;
            if (in_valid && in_ready) index = index + 1;
            if (out_valid && out_ready) begin
                sorted_data[16*received +: 16] = out_data;
                received = received + 1;
            end
            tick;
            cycles = cycles + 1;
        end
        if (index != 32 || received != 32) begin
            $display("FAIL: stream timeout");
            $finish_and_return(1);
        end
        check_sorted_result(vector_in, sorted_data);
        $display("DONE cycles=%0d sorted_data=%h", cycles, sorted_data);
        $write("Ascending values: ");
        for (index = 0; index < 32; index = index + 1) $write("%0d ", sorted_data[16*index +: 16]);
        $display("");
        in_valid = 0;
        repeat (4) begin
            #1;
            if (out_valid) begin
                $display("FAIL: extra output after 32 values, out_data=%0d", out_data);
                $finish_and_return(1);
            end
            tick;
        end
        $display("DEBUG complete; sorted result matches the input vector");
        $finish;
    end
endmodule
