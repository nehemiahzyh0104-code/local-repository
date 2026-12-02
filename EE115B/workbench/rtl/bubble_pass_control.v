`timescale 1ns / 1ps
// Exercise 3: Run one bubble pass from left to right.
// Compare each pair. Write the smaller value first, then the larger value.
// The datapath sets last_pair. Set done to 1 for one cycle after the last write.
module bubble_pass_control (
    input wire clk,
    input wire rst,
    input wire start,
    input wire last_pair,
    output reg load_values,
    output reg capture_pair,
    output reg write_smaller,
    output reg write_larger,
    output reg done
);
    localparam IDLE = 3'd0;
    localparam COMPARE = 3'd1;
    localparam WRITE_SMALLER = 3'd2;
    localparam WRITE_LARGER = 3'd3;
    localparam FINISH = 3'd4;
    reg [2:0] state;
    reg [2:0] next_state;

    // TODO 3: Write the controller for Exercise 3.
    // You can use a three-process FSM. See sorter_task_control.v for an example.
    // Process 1: Store the state. At a rising edge, go to IDLE if rst is 1.
    always @(posedge clk) begin
        // TODO 3a: implement the state register.
    end

    // Process 2: Use the current state and inputs to choose the next state.
    // Ignore start while active.
    always @(*) begin
        // TODO 3b: Give next_state a default value. Then handle each state.
    end

    // Process 3: Give each output a default value. Then set the outputs for the current state.
    always @(*) begin
        // TODO 3c: Set every output in every case to avoid latches.
    end
endmodule
