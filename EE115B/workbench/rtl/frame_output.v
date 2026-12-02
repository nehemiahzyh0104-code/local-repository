`timescale 1ns / 1ps
// Read the completed frame one word per output handshake.
module frame_output (
    input wire clk,
    input wire rst,
    input wire start_output,
    input wire [511:0] sorted_frame,
    output reg out_valid,
    input wire out_ready,
    output wire [15:0] out_data,
    output wire frame_sent
);
    reg [4:0] output_index;

    // The bubble chain holds its final register bank until the next sort.
    assign out_data = sorted_frame[16*output_index +: 16];

    assign frame_sent = out_valid && out_ready && output_index == 5'd31;

    always @(posedge clk) begin
        if (rst)
            out_valid <= 1'b0;
        else if (start_output)
            out_valid <= 1'b1;
        else if (frame_sent)
            out_valid <= 1'b0;
        else
            out_valid <= out_valid;
    end

    always @(posedge clk) begin
        if (rst || start_output)
            output_index <= 5'd0;
        else if (out_valid && out_ready)
            output_index <= output_index + 5'd1;
        else
            output_index <= output_index;
    end
endmodule
