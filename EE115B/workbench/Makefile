PYTHON ?= python3
# auto enables color only on a terminal; NO_COLOR overrides this setting.
COLOR ?= auto
export COLOR
VERBOSE ?= 0
export VERBOSE
Q = $(if $(filter 1,$(VERBOSE)),,@)
RTL_DIR ?= $(CURDIR)/rtl
BUILD_DIR ?= $(CURDIR)/build
JOBS ?= 2
TEST_CASES ?= 1000
SEED ?= 115
TIMEOUT_CYCLES ?= 100000
EXPECTED_INTERVAL ?= 0
MODULE ?= sorter
FULL_WAVE ?= 0
GUI ?= 0
# An empty VECTOR uses the default descending input 31..0. Accepts up to 128 hex digits or 32 comma-separated integers.
VECTOR ?=
RUN = $(PYTHON) scripts/run.py
COMMON = --rtl-dir "$(RTL_DIR)" --build-dir "$(BUILD_DIR)"
SIM = --timeout-cycles $(TIMEOUT_CYCLES) --expected-interval $(EXPECTED_INTERVAL) --jobs $(JOBS)
TB_ARG = $(if $(strip $(TB)),--tb "$(TB)",)
DEBUG_INPUTS = $(TB_ARG) $(COMMON) $(SIM) --module $(MODULE) $(if $(strip $(VECTOR)),--vector '$(VECTOR)',) $(if $(filter 1,$(FULL_WAVE)),--full-wave,)

.PHONY: help lint test performance syn area sta debug wave tools clean
help:
	@echo 'make lint         Static syntax check (MODULE=Verilog module name, default: sorter)'
	@echo 'make test         Run debug, then Verilator+C++ functional tests for MODULE'
	@echo 'make performance  Run test, then measure 10000 consecutive frames'
	@echo 'make syn          Run lint and synthesize to Nangate45 (optional MODULE=Verilog module name)'
	@echo 'make area         Run syn, then report Nangate45 area (optional MODULE=Verilog module name)'
	@echo 'make sta          Run syn, then estimate Nangate45 timing (optional MODULE=Verilog module name)'
	@echo 'make debug        Run lint, then Icarus debug and VCD for MODULE (TB=path/to/my_tb.v selects your testbench)'
	@echo 'make wave         Open the waveform, running debug if it is missing or stale'
	@echo 'make tools        Check tools using an end-to-end miniature circuit'
	@echo 'VERBOSE=1         Show full lint and simulation commands and output'
	@echo 'The supplied RTL has three TODOs; lint/test failures are expected until they are completed.'
lint:
	$(Q)$(RUN) lint $(COMMON) --module "$(MODULE)"
test: override TB :=
test: debug
	$(Q)$(RUN) test $(COMMON) $(SIM) --module $(MODULE) --random-cases $(TEST_CASES) --seed $(SEED)
performance: test
	$(Q)$(RUN) performance $(COMMON) $(SIM) --module $(MODULE) --seed 115
syn: lint
	$(Q)$(PYTHON) scripts/evaluate.py syn --module "$(MODULE)" --rtl-dir "$(RTL_DIR)" --out "$(BUILD_DIR)/syn"
area: syn
	$(Q)$(PYTHON) scripts/evaluate.py area --module "$(MODULE)" --rtl-dir "$(RTL_DIR)" --syn-dir "$(BUILD_DIR)/syn" --out "$(BUILD_DIR)/area"
sta: syn
	$(Q)$(PYTHON) scripts/evaluate.py timing --module "$(MODULE)" --rtl-dir "$(RTL_DIR)" --syn-dir "$(BUILD_DIR)/syn" --out "$(BUILD_DIR)/sta"
debug: lint
	$(Q)$(RUN) debug $(DEBUG_INPUTS) $(if $(filter 1,$(GUI)),--gui,)
wave:
	$(Q)$(RUN) wave $(DEBUG_INPUTS) --check-wave || $(MAKE) --no-print-directory debug GUI=0
	$(Q)$(RUN) wave $(DEBUG_INPUTS)
tools:
	$(Q)$(PYTHON) scripts/smoke_test.py
clean:
	$(Q)$(PYTHON) scripts/clean.py --build-dir "$(BUILD_DIR)"
