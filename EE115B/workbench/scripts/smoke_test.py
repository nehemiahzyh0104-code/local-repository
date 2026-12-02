#!/usr/bin/env python3
"""Check installed tools with an independent, known-good miniature circuit."""

import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import time

from terminal import ArgumentParser, emit, plain_environment
from toolchain import find_opensta


RTL = """`timescale 1ns / 1ps
module tools_probe (
    input wire clk,
    input wire rst,
    input wire en,
    input wire [7:0] data_in,
    output wire [7:0] data_out
);
    reg [7:0] value;
    always @(posedge clk) begin
        if (rst) begin
            value <= 8'd0;
        end else if (en) begin
            value <= data_in + 8'd3;
        end
    end
    assign data_out = value ^ 8'ha5;
endmodule
"""

TB = """`timescale 1ns / 1ps
module tb_tools_probe;
    reg clk;
    reg rst;
    reg en;
    reg [7:0] data_in;
    wire [7:0] data_out;
    tools_probe dut (
        .clk(clk),
        .rst(rst),
        .en(en),
        .data_in(data_in),
        .data_out(data_out)
    );
    task tick;
        begin
            #5 clk = 1'b1;
            #5 clk = 1'b0;
        end
    endtask
    initial begin
        clk = 1'b0;
        rst = 1'b1;
        en = 1'b0;
        data_in = 8'd20;
        tick;
        if (data_out !== 8'ha5) $finish_and_return(1);
        rst = 1'b0;
        en = 1'b1;
        tick;
        if (data_out !== 8'hb2) $finish_and_return(1);
        en = 1'b0;
        data_in = 8'd0;
        tick;
        if (data_out !== 8'hb2) $finish_and_return(1);
        $display("PASS: Icarus synchronous reset, enable, arithmetic");
        $finish;
    end
endmodule
"""

CPP = """#include "Vtools_probe.h"
#include "verilated.h"
#include <iostream>

static void tick(Vtools_probe& dut) {
    dut.clk = 0;
    dut.eval();
    dut.clk = 1;
    dut.eval();
    dut.clk = 0;
    dut.eval();
}

int main(int argc, char** argv) {
    Verilated::commandArgs(argc, argv);
    Vtools_probe dut;
    dut.rst = 1;
    dut.en = 0;
    dut.data_in = 20;
    tick(dut);
    if (dut.data_out != 0xa5) return 1;
    dut.rst = 0;
    dut.en = 1;
    tick(dut);
    if (dut.data_out != 0xb2) return 1;
    dut.en = 0;
    dut.data_in = 0;
    tick(dut);
    if (dut.data_out != 0xb2) return 1;
    dut.final();
    std::cout << "PASS: Verilator C++ harness" << std::endl;
    return 0;
}
"""


def run(command, cwd):
    started = time.monotonic()
    result = subprocess.run(
        command, cwd=cwd, text=True, stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT, timeout=180, check=False, env=plain_environment(),
    )
    if result.returncode:
        raise RuntimeError(
            f"Command failed ({result.returncode}): {' '.join(command)}\n{result.stdout}"
        )
    return {"status": "passed", "seconds": round(time.monotonic() - started, 3)}


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    required = ["python3", "make", "g++", "iverilog", "vvp", "verilator", "yosys", "gtkwave"]
    missing = [name for name in required if shutil.which(name) is None]
    if missing:
        parser.exit(1, f"ERROR: Missing tools: {', '.join(missing)}\n")
    if find_opensta() is None:
        parser.exit(1, "ERROR: Missing OpenSTA. Install the opensta package or set OPENSTA.\n")
    checks = {}
    emit("Checking the course toolchain...", kind="progress", flush=True)
    try:
        version = subprocess.run(["verilator", "--version"], text=True,
                                 stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                 timeout=15, check=True).stdout
        match = re.search(r"Verilator\s+(\d+)\.(\d+)", version)
        if match is None or int(match.group(1)) < 5:
            raise RuntimeError("Verilator 5.0 or newer is required.")
        with tempfile.TemporaryDirectory(prefix="sorter-tools-") as directory:
            root = Path(directory)
            (root / "tools_probe.v").write_text(RTL, encoding="utf-8")
            (root / "tb_tools_probe.v").write_text(TB, encoding="utf-8")
            (root / "probe.cpp").write_text(CPP, encoding="utf-8")
            run(["iverilog", "-g2005", "-Wall", "-s", "tb_tools_probe", "-o", "probe.vvp",
                 "tools_probe.v", "tb_tools_probe.v"], root)
            checks["icarus"] = run(["vvp", "probe.vvp"], root)
            checks["verilator_build"] = run(
                ["verilator", "--cc", "--exe", "--build", "-Wall", "--top-module", "tools_probe",
                 "--Mdir", str(root / "obj_dir"), str(root / "tools_probe.v"), str(root / "probe.cpp")],
                root,
            )
            checks["verilator_cpp"] = run([str(root / "obj_dir" / "Vtools_probe")], root)
            area_rtl = root / "area_rtl"
            area_rtl.mkdir()
            (area_rtl / "sorter.v").write_text(RTL.replace("module tools_probe (", "module sorter ("))
            project = Path(__file__).resolve().parents[1]
            checks["opensta_timing"] = run(
                ["python3", str(project / "scripts/evaluate.py"), "timing",
                 "--rtl-dir", str(area_rtl), "--out", str(root / "timing")], root,
            )
            timing_result = json.loads((root / "timing/summary.json").read_text())
            if timing_result.get("clock_period_ns", 0) <= 0:
                raise RuntimeError("Nangate45 timing evaluation did not produce a positive period.")
            checks["opensta_timing"]["clock_period_ns"] = timing_result["clock_period_ns"]
            checks["nangate45_area"] = run(
                ["python3", str(project / "scripts/evaluate.py"), "area",
                 "--rtl-dir", str(area_rtl), "--out", str(root / "area")], root,
            )
            area_result = json.loads((root / "area/summary.json").read_text())
            if area_result.get("area_um2", 0) <= 0 or area_result.get("area_unit") != "um^2":
                raise RuntimeError("Nangate45 area evaluation did not produce a positive cell area.")
            checks["nangate45_area"]["area_um2"] = area_result["area_um2"]
            checks["gtkwave_version"] = run(["gtkwave", "--version"], root)
    except (RuntimeError, OSError, subprocess.SubprocessError) as error:
        parser.exit(1, f"ERROR: Toolchain smoke test failed: {error}\n")
    report = {
        "status": "passed", "checks": checks,
        "gui_check": "Open make debug in the Ubuntu desktop and inspect GTKWave manually.",
    }
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    labels = {
        "icarus": "Icarus Verilog simulation",
        "verilator_build": "Verilator C++ build",
        "verilator_cpp": "Verilator C++ simulation",
        "opensta_timing": "OpenSTA timing analysis",
        "nangate45_area": "Yosys/ABC Nangate45 area mapping",
        "gtkwave_version": "GTKWave version check",
    }
    for name, result in checks.items():
        emit(f"PASS  {labels[name]:<34} {result['seconds']:>6.2f} s")
    emit("The GTKWave version check runs without opening a waveform.")


if __name__ == "__main__":
    main()
