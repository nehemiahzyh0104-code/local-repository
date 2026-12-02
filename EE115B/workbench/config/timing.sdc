# Units follow Nangate45 Liberty: ns and fF. Fixed for every submission.
# 100 ns is a reference for slack extraction, not the evaluated clock period.
create_clock -name clk -period 100.0 [get_ports clk]
set_clock_transition 0.05 [get_clocks clk]
# Remove the clock explicitly; remaining inputs include synchronous rst.
set data_inputs [lsearch -all -inline -not -exact [all_inputs] [get_ports clk]]
set_input_delay 0.0 -clock clk $data_inputs
set_input_transition 0.05 $data_inputs
set_output_delay 0.0 -clock clk [all_outputs]
set_load 5.0 [all_outputs]
