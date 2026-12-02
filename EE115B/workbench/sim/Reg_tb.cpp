#include "VReg.h"
#include "exercise_support.h"
#include <random>

int main(int argc, char** argv) {
    return exercise_main(argc, argv, "Reg", [](const ExerciseOptions& options) {
        VerilatedContext context;
        VReg dut(&context);
        uint64_t checks = 0;
        bool expected = false;
        auto check = [&](bool reset, bool write_enable, bool data_in) {
            dut.clk = 0;
            dut.rst = reset;
            dut.wen = write_enable;
            dut.din = data_in;
            evaluate(dut, context);
            if (checks != 0 && dut.dout != expected)
                throw std::runtime_error("Reg changed without a rising edge");
            context.timeInc(1);
            dut.clk = 1;
            evaluate(dut, context);
            if (reset) expected = false;
            else if (write_enable) expected = data_in;
            if (dut.dout != expected)
                throw std::runtime_error("Reg output mismatch at clock edge " + std::to_string(checks + 1));
            ++checks;
            context.timeInc(1);
        };

        check(true, false, false);
        check(false, true, true);
        check(false, false, false);
        check(true, true, true);
        std::mt19937 random(options.seed);
        for (uint32_t i = 0; i < options.random_cases; ++i) {
            const auto bits = random();
            check(bits & 1u, bits & 2u, bits & 4u);
        }
        dut.final();
        return checks;
    });
}
