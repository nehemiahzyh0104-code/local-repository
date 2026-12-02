# 32×16-bit Streaming Hardware Sorter

Sort each consecutive frame of **32 unsigned 16-bit integers** in ascending order. The input and output each carry one value per transfer. See the [streaming sorter contract](rtl/sorter_spec.md) for handshake and reset timing.

## Task

Complete all the TODOs in `rtl/`. Then use the tools and scripts in this project to optimize your sorter for performance and area, while making sure passing the correctness tests.

## Start here

If you’ve done the right things, you should now be reading this README inside your VirtualBox virtual machine. Open a terminal and run the following commands to check that the environment is ready.

```bash
cd ~/EE115B/workbench
make tools
```

You should see output like this. The times may be different.

```text
Checking the course toolchain...
PASS  Icarus Verilog simulation            0.00 s
PASS  Verilator C++ build                  1.20 s
PASS  Verilator C++ simulation             0.00 s
PASS  OpenSTA timing analysis              0.34 s
PASS  Yosys/ABC Nangate45 area mapping     0.21 s
PASS  GTKWave version check                0.06 s
The GTKWave version check runs without opening a waveform.
```

If you see an error or fewer than six `PASS` lines, there maybe a problem with your setup. Check the error message and try to fix the problem. If you can’t solve it on your own, ask the TA for help.

## Mini tutorial · a 1-bit register

Open [`rtl/Reg.v`](rtl/Reg.v). With its default parameters, `Reg` stores one bit. At each rising edge, `rst=1` clears `dout` to zero. Otherwise, `wen=1` copies `din` to `dout`, and `wen=0` holds the previous value.

To help you understand how the Makefile works, please run the following commands **line by line** in your terminal and observe the results:

```bash
make help
make tools
make lint  MODULE=Reg
make debug MODULE=Reg
make wave  MODULE=Reg
make test  MODULE=Reg
make syn   MODULE=Reg
make area  MODULE=Reg
make sta   MODULE=Reg
make clean
```

1. **Check the tools and the RTL.** `make help` lists the commands. `make tools` checks your tools. `make lint` checks the syntax of `Reg`.
2. **Read the waveform.** `make debug` runs four clock cycles and saves a VCD file. Add `clk`, `rst`, `wen`, `din`, and `dout` in GTKWave. The values of `dout` after the four rising edges should be `0, 1, 1, 0`. In cycle 3, `wen=0`, so `dout` stays at 1 even when `din` goes to 0. In cycle 4, `rst=1` clears `dout` even though `wen=1`.
3. **Run the functional tests.** `make test` runs the debug check first. It then tests fixed and random inputs. The `PASS` line shows how many checks ran.
4. **Look at the synthesized circuit.** Open `build/syn/Reg/netlist.v`. Find the flip-flop with `dout` connected to its `Q` pin. After `make area`, open `build/area/Reg/summary.md` to see the cells and their total area. After `make sta`, open `build/sta/Reg/summary.md` to see the estimated minimum clock period. In `build/sta/Reg/critical_path.txt`, follow the path from the flip-flop's `Q` pin back to its `D` pin.

`make clean` deletes the whole `build/` directory and all results in it.

## Commands

For `debug`, `wave`, and `test`, use `MODULE=sorter` for the full sorter or select `Reg`, `decoder`, `compare_swap`, or `bubble_pass_control`. For `lint`, `syn`, `area`, and `sta`, use the name of any Verilog module defined in the source files.

| Command                    | Purpose                                                                                       |
| -------------------------- | --------------------------------------------------------------------------------------------- |
| `make lint`              | Run static syntax check with `sorter` as the top module                                     |
| `make lint MODULE=name`  | Run static syntax check with `name` as the top module                                       |
| `make debug`             | Simulate the full sorter and write `build/debug/wave.vcd`                                   |
| `make debug MODULE=name` | Simulate the selected module and write its waveform                                           |
| `make wave`              | Open the full-sorter waveform. Run `make debug` if it is missing or stale                   |
| `make wave MODULE=name`  | Open the selected module's waveform. Run `make debug MODULE=name` if it is missing or stale |
| `make test`              | Run the full sorter's debug check, then its functional tests                                  |
| `make test MODULE=name`  | Run the selected module's debug check, then its functional tests                              |
| `make syn`               | Synthesize the full sorter to a gate-level netlist                                            |
| `make syn MODULE=name`   | Synthesize with `name` as the top module                                                    |
| `make area`              | Report standard-cell area for the full sorter                                                 |
| `make area MODULE=name`  | Report standard-cell area with `name` as the top module                                     |
| `make sta`               | Estimate the full sorter's clock period                                                       |
| `make sta MODULE=name`   | Estimate the selected module's clock period or combinational delay                            |
| `make performance`       | Run `make test`, then measure 10,000 consecutive frames                                     |
| `make clean`             | Remove the `build/` directory                                                               |

> [!TIP]
> **The difference between `make debug` and `make test`**
>
> - **`make debug`** runs a short simulation and writes a VCD waveform. It is to help you debug. Use it to inspect individual clock cycles in GTKWave. For the full sorter, it checks one input vector. Set `VECTOR` to try a specific input.
> - **`make test`** first runs `make debug` for the same module. If that check passes, it runs a larger set of functional tests, including edge cases and random inputs. It is to test your correctness. **The TA will use the same behavioral simulation script for grading. This means that, if you pass local testing, you will also pass the TA's behavioral simulation tests. Don't worry about the case that you pass the tests locally while failing during grading.**

### Command dependencies

Each arrow points to a prerequisite.

```mermaid
flowchart LR
    wave["make wave"] --> debug["make debug"]
    debug --> lint["make lint"]
    test["make test"] --> debug
    area["make area"] --> syn["make syn"]
    sta["make sta"] --> syn
    syn --> lint
    performance["make performance"] --> test
```

`TEST_CASES` and `SEED` control functional tests only. Performance drives 10,000 consecutive random frames with seed 115 and holds output ready high. Corner-case checks run separately before measurement. The mean interval is the cycle difference between the last and first frame completions divided by 9,999. Multiply by the Nangate45 clock period for ns/frame. Throughput in million values/s is 32,000 divided by ns/frame. Area is the sum of mapped standard-cell areas in um^2. OpenSTA uses the same library and mapped circuit, accounting for cell load and slew before placement and routing.

The synthesis flow uses basic Yosys cleanup and the short ABC script in `config/abc_fast.script`.

**Do not change the synthesis or evaluation settings. If you change them, your local results may be different from the grading results. If you want to change them, please contact the TA.**

Synthesis, area, and timing use the selected `MODULE`. Performance evaluates the full sorter. Synthesis writes `netlist.v` and `synth.log` to `build/syn/` for the full sorter or `build/syn/<module>/` for other modules. Run `make area sta MODULE=Reg` to generate both reports from one synthesis run.

Standalone module estimates use the module's default parameter values. Timing requires a single one-bit `clk` input for sequential designs. For a combinational module without `clk`, such as a completed `compare_swap`, `make sta MODULE=compare_swap` reports the maximum input-to-output delay. Module reports are saved under `build/area/<module>/` and `build/sta/<module>/`.

## Run your own testbench

Save your Verilog testbench in `tests/`. Give the file the same name as its top module. For example, if `tests/my_reg_tb.v` defines `module my_reg_tb` and instantiates `Reg`, run:

```bash
make debug MODULE=Reg TB=tests/my_reg_tb.v
make wave  MODULE=Reg TB=tests/my_reg_tb.v
```

Use `$dumpfile("wave.vcd");` followed by `$dumpvars(0, my_reg_tb);` in an initial block to record the waveform. Use `$finish;` to end the simulation or `$finish_and_return(1);` to report a failed check. For the full sorter, omit `MODULE=Reg`.

## Directory structure

```text
workbench/
├── Makefile           Commands for checking, simulating, and evaluating RTL
├── rtl/               Design files and exercise templates
│   ├── ...
│   └── sorter.v       Top-level module
├── tests/             Verilog testbenches used by make debug
├── sim/               C++ functional tests and test-only wrappers used by make test
├── scripts/           Scripts that run the commands
├── config/            Synthesis scripts, timing constraints, and the Nangate45 library
└── build/             Generated files, created as commands run
```

Edit the design in `rtl/`. The table shows where to find the default outputs:

| Output                 | Full sorter                | Example with `MODULE=Reg`              |
| ---------------------- | -------------------------- | ---------------------------------------- |
| Waveform               | `build/debug/wave.vcd`   | `build/exercises/Reg/debug/wave.vcd`   |
| Functional test result | `build/test/result.json` | `build/exercises/Reg/test/result.json` |
| Mapped netlist         | `build/syn/netlist.v`    | `build/syn/Reg/netlist.v`              |
| Area report            | `build/area/summary.md`  | `build/area/Reg/summary.md`            |
| Timing report          | `build/sta/summary.md`   | `build/sta/Reg/summary.md`             |

The full sorter's performance report is in `build/performance/performance.txt`.

**It's strongly suggested that before you optimize the sorter, you should save a separate copy of your completed Part A files for submission !**
