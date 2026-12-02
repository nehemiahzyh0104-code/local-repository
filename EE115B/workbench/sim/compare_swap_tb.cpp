#include "Vcompare_swap_test_top.h"
#include "exercise_support.h"
#include <algorithm>
#include <array>
#include <random>
#include <sstream>

int main(int argc, char** argv) {
    return exercise_main(argc, argv, "compare_swap", [](const ExerciseOptions& options) {
        VerilatedContext context;
        Vcompare_swap_test_top dut(&context);
        uint64_t checks = 0;
        auto check = [&](uint16_t a, uint16_t b) {
            dut.left_value = a;
            dut.right_value = b;
            evaluate(dut, context);
            const auto a8 = static_cast<uint8_t>(a), b8 = static_cast<uint8_t>(b);
            if (dut.smaller != std::min(a, b) || dut.larger != std::max(a, b) ||
                dut.smaller_byte != std::min(a8, b8) || dut.larger_byte != std::max(a8, b8) ||
                dut.smaller_bit != ((a & 1) & (b & 1)) ||
                dut.larger_bit != ((a & 1) | (b & 1))) {
                std::ostringstream message;
                message << "left=" << a << ", right=" << b << ": incorrect compare-and-swap result";
                throw std::runtime_error(message.str());
            }
            ++checks;
            context.timeInc(1);
        };
        constexpr std::array<uint16_t, 8> edges = {0, 1, 255, 256, 32767, 32768, 65534, 65535};
        for (auto a : edges) for (auto b : edges) check(a, b);
        // Test every 8-bit pair and every 16-bit pair with equal values.
        for (uint32_t a = 0; a < 256; ++a)
            for (uint32_t b = 0; b < 256; ++b) check(a, b);
        for (uint32_t a = 0; a < 65536; ++a) check(a, a);
        std::mt19937 random(options.seed);
        for (uint32_t i = 0; i < options.random_cases; ++i) {
            const auto bits = random();
            check(static_cast<uint16_t>(bits), static_cast<uint16_t>(bits >> 16));
        }
        dut.final();
        return checks;
    });
}
