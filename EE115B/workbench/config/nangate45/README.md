# Nangate45 area and timing library

`NangateOpenCellLibrary_typical.lib` is the unmodified Nangate Open Cell Library file from OpenROAD-flow-scripts. The corner is typical, 1.10 V, 25 C. Source URLs and the exact SHA256 are recorded in `source.json`; the evaluator verifies that checksum before synthesis. Keep the upstream copyright notices and the accompanying license when redistributing this directory.

This is a predictive 45 nm library for teaching and research, not a specific foundry process for fabrication. Only the Liberty file is needed for the project's mapped-cell area and OpenSTA timing evaluation. No online download, full PDK installation, or placement/routing is required.

`make area` sums the library area of every mapped cell, in um^2. It does not use the former six-cell area weights. Cell area is not core or die area.

`make sta` uses OpenSTA with the same Nangate45-mapped circuit. `make performance` multiplies mean task cycles by the estimated period in ns. Fixed constraints are in `config/timing.sdc`: 0.05 ns input/clock transitions, 5 fF output loads, zero I/O delays and ideal clocks. No placement, routing or wire parasitics are included. Do not change the library or evaluation configuration for official results.
