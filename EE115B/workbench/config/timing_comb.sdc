# Use a virtual clock to constrain input-to-output paths without a physical clock.
create_clock -name io_ref -period 100.0
set_input_delay 0.0 -clock io_ref [all_inputs]
set_input_transition 0.05 [all_inputs]
set_output_delay 0.0 -clock io_ref [all_outputs]
set_load 5.0 [all_outputs]
