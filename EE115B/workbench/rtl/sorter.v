`timescale 1ns / 1ps
// Collect one frame, sort it, then send the sorted words in order.
module sorter (
    input wire clk,
    input wire rst,
    input wire in_valid,
    output wire in_ready,
    input wire [15:0] in_data,
    output wire out_valid,
    input wire out_ready,
    output wire [15:0] out_data
);
    wire frame_full;
    wire [511:0] input_frame;
    wire start_sort;
    wire sort_done;
    wire [511:0] sorted_frame;
    wire start_output;
    wire frame_sent;

    input_buffer inputs (
        .clk(clk),
        .rst(rst),
        .accept_word(in_valid && in_ready),
        .clear_count(frame_sent),
        .data_in(in_data),
        .frame_data(input_frame),
        .frame_full(frame_full)
    );

    sorter_task_control task_control (
        .clk(clk),
        .rst(rst),
        .frame_full(frame_full),
        .sort_done(sort_done),
        .frame_sent(frame_sent),
        .in_ready(in_ready),
        .start_sort(start_sort),
        .start_output(start_output)
    );

    bubble_sorter sort_chain (
        .clk(clk),
        .rst(rst),
        .start(start_sort),
        .data_in(input_frame),
        .data_out(sorted_frame),
        .done(sort_done)
    );

    frame_output output_stream (
        .clk(clk),
        .rst(rst),
        .start_output(start_output),
        .sorted_frame(sorted_frame),
        .out_valid(out_valid),
        .out_ready(out_ready),
        .out_data(out_data),
        .frame_sent(frame_sent)
    );
endmodule
