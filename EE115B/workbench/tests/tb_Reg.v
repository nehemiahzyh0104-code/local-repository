`timescale 1ns / 1ps
// Drive the default one-bit Reg through reset, write, and hold.
module tb_Reg;
    reg clk = 1'b0;
    reg rst = 1'b0;
    reg wen = 1'b0;
    reg din = 1'b0;
    wire dout;

    Reg dut (
        .clk(clk),
        .rst(rst),
        .din(din),
        .dout(dout),
        .wen(wen)
    );

    task check_cycle;
        input reset;
        input write_enable;
        input data_in;
        input expected;
        begin
            rst = reset;
            wen = write_enable;
            din = data_in;
            #5 clk = 1'b1;
            #1;
            if (dout !== expected) begin
                $display("FAIL: rst=%b wen=%b din=%b expected=%b actual=%b",
                         rst, wen, din, expected, dout);
                $finish_and_return(1);
            end
            #4 clk = 1'b0;
        end
    endtask

    initial begin
        $dumpfile("wave.vcd");
        $dumpvars(0, tb_Reg);
        check_cycle(1'b1, 1'b0, 1'b0, 1'b0);
        check_cycle(1'b0, 1'b1, 1'b1, 1'b1);
        check_cycle(1'b0, 1'b0, 1'b0, 1'b1);
        check_cycle(1'b1, 1'b1, 1'b1, 1'b0);
        $display("PASS: Reg reset, write, hold, and reset priority");
        $finish;
    end
endmodule
