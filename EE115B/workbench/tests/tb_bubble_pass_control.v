`timescale 1ns / 1ps
// Use this testbench to read the waveform. The C++ test runs more cases.
// Use past inputs to predict the outputs. Check the module through its ports.
module tb_bubble_pass_control;
    reg clk = 1'b0;
    reg rst = 1'b1;
    reg start = 1'b0;
    reg last_pair = 1'b0;
    wire load_values;
    wire capture_pair;
    wire write_smaller;
    wire write_larger;
    wire done;
    integer phase = 0;
    integer steps = 0;
    integer index;
    reg [4:0] expected;
    reg [31:0] rng = 32'd115;
    bubble_pass_control dut (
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
    always #5 clk = !clk;

    task check_outputs;
        begin
            expected = 5'b00001 << phase;
            if (phase == 0) begin
                expected = {4'd0, start};
            end
            if ({done, write_larger, write_smaller, capture_pair, load_values} !== expected) begin
                $display("FAIL: control step=%0d phase=%0d", steps, phase);
                $finish_and_return(1);
            end
        end
    endtask

    task step;
        input reg reset_value;
        input reg start_value;
        input reg last_value;
        begin
            @(negedge clk);
            rst = reset_value;
            start = start_value;
            last_pair = last_value;
            #1;
            check_outputs;
            @(posedge clk);
            if (rst) begin
                phase = 0;
            end else begin
                case (phase)
                    0: if (start) phase = 1;
                    1: phase = 2;
                    2: phase = 3;
                    3: if (last_pair) phase = 4;
                       else phase = 1;
                    4: phase = 0;
                endcase
            end
            #1;
            check_outputs;
            steps = steps + 1;
        end
    endtask

    initial begin
        $dumpfile("wave.vcd");
        $dumpvars(0, tb_bubble_pass_control);
        @(posedge clk);
        #1;
        check_outputs;
        step(0, 0, 0);
        step(0, 1, 0);
        // Finish after the last pair. Keep start high to check that it does not restart a busy pass.
        for (index = 0; index < 31; index = index + 1) begin
            step(0, 1, 0);
            step(0, 1, 0);
            step(0, 1, index == 30);
        end
        step(0, 0, 1);
        // Reset in every state and test consecutive starts.
        for (index = 0; index < 5; index = index + 1) begin
            step(1, 0, 0);
            if (index >= 1) step(0, 1, 0);
            if (index >= 2) step(0, 0, 0);
            if (index >= 3) step(0, 0, 0);
            if (index >= 4) step(0, 0, 1);
            step(1, 1, 1);
        end
        for (index = 0; index < 20; index = index + 1) begin
            rng = rng ^ (rng << 13);
            rng = rng ^ (rng >> 17);
            rng = rng ^ (rng << 5);
            step(rng[4:0] == 0, rng[8], rng[9]);
        end
        $display("PASS: bubble_pass_control, %0d steps, transitions/outputs/reset", steps);
        $finish;
    end
endmodule
