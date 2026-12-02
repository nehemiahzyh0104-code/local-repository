#include "Vbubble_pass_control.h"
#include "exercise_support.h"
#include <random>
#include <sstream>

// The reference phase follows input history, never DUT-internal state.
class ControlTest {
    enum Phase { IDLE, COMPARE, WRITE_SMALLER, WRITE_LARGER, FINISH };
    VerilatedContext context;
    Vbubble_pass_control dut{&context};
    Phase phase = IDLE;
    uint64_t checks = 0;

    void check_outputs() {
        const unsigned expected = phase == IDLE ? unsigned(dut.start) : 1u << unsigned(phase);
        const unsigned actual = unsigned(dut.load_values) | (unsigned(dut.capture_pair) << 1) |
                                (unsigned(dut.write_smaller) << 2) | (unsigned(dut.write_larger) << 3) |
                                (unsigned(dut.done) << 4);
        if (actual != expected) {
            std::ostringstream message;
            message << "check=" << checks << ", reference phase=" << unsigned(phase)
                    << ", expected outputs=" << expected << ", actual outputs=" << actual;
            throw std::runtime_error(message.str());
        }
        ++checks;
    }

public:
    ControlTest() {
        dut.clk = 0; dut.rst = 1; dut.start = 0; dut.last_pair = 0;
        evaluate(dut, context);
        context.timeInc(1);
        dut.clk = 1;
        evaluate(dut, context); // Establish a known state through a real reset edge.
        check_outputs();
        dut.clk = 0;
        evaluate(dut, context);
    }

    void step(bool rst, bool start, bool last_pair) {
        dut.rst = rst; dut.start = start; dut.last_pair = last_pair;
        context.timeInc(1);
        evaluate(dut, context);
        check_outputs(); // A synchronous reset must not update state before the edge.
        context.timeInc(1);
        dut.clk = 1;
        evaluate(dut, context);
        if (rst) phase = IDLE;
        else {
            switch (phase) {
                case IDLE: if (start) phase = COMPARE; break;
                case COMPARE: phase = WRITE_SMALLER; break;
                case WRITE_SMALLER: phase = WRITE_LARGER; break;
                case WRITE_LARGER: phase = last_pair ? FINISH : COMPARE; break;
                case FINISH: phase = IDLE; break;
            }
        }
        check_outputs();
        context.timeInc(1);
        dut.clk = 0;
        evaluate(dut, context);
        check_outputs();
    }

    uint64_t run(const ExerciseOptions& options) {
        step(false, false, false);
        step(false, true, false);
        for (unsigned pair = 0; pair < 31; ++pair) {
            step(false, true, true);  // last_pair is irrelevant in COMPARE.
            step(false, true, true);  // It is also irrelevant in WRITE_SMALLER.
            step(false, true, pair == 30);
        }
        step(false, true, true); // FINISH must return to IDLE, not launch directly.
        step(false, true, false); // A held start now launches the next pass.
        step(true, false, false);
        // Reach each phase, then assert reset and start together.
        for (unsigned target = 0; target < 5; ++target) {
            step(true, false, false);
            if (target >= 1) step(false, true, false);
            if (target >= 2) step(false, false, false);
            if (target >= 3) step(false, false, false);
            if (target >= 4) step(false, false, true);
            step(true, true, true);
        }
        std::mt19937 random(options.seed);
        for (uint32_t i = 0; i < options.random_cases; ++i) {
            const auto bits = random();
            step((bits & 31) == 0, (bits & 256) != 0, (bits & 512) != 0);
        }
        dut.final();
        return checks;
    }
};

int main(int argc, char** argv) {
    return exercise_main(argc, argv, "bubble_pass_control", [](const ExerciseOptions& options) {
        ControlTest test;
        return test.run(options);
    });
}
