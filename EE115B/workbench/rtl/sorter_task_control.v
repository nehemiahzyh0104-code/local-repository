`timescale 1ns / 1ps
// Schedule one frame from its first input transfer through its final output transfer.
module sorter_task_control (
    input  wire clk,
    input  wire rst,
    input  wire frame_full,
    input  wire sort_done,
    input  wire frame_sent,
    output reg  in_ready,
    output reg  start_sort,
    output reg  start_output
);
    localparam COLLECT = 2'd0;
    localparam SORT = 2'd1;
    localparam OUTPUT = 2'd2;
    reg [1:0] state;
    reg [1:0] next_state;

    // Process 1: Store the current state. Reset starts a new frame.
    always @(posedge clk) begin
        if (rst) state <= COLLECT;
        else state <= next_state;
    end

    // Process 2: Hold the current state until its completion condition is met.
    always @(*) begin
        next_state = state;
        case (state)
            COLLECT: if (frame_full) next_state = SORT;
            SORT:    if (sort_done)  next_state = OUTPUT;
            OUTPUT:  if (frame_sent) next_state = COLLECT;
            default: next_state = COLLECT;
        endcase
    end

    // Process 3: Decode the current state and inputs into control outputs.
    always @(*) begin
        in_ready = 1'b0;
        start_sort = 1'b0;
        start_output = 1'b0;
        case (state)
            COLLECT: begin
                in_ready   = !frame_full;
                start_sort = frame_full;
            end
            SORT: start_output = sort_done;
            default: begin
                // During OUTPUT, wait for frame_sent with all controls low.
            end
        endcase
    end
endmodule
