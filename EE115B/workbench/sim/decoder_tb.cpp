#include "Vdecoder_test_top.h"
#include "exercise_support.h"
#include <random>
#include <sstream>

int main(int argc, char** argv) {
    return exercise_main(argc, argv, "decoder", [](const ExerciseOptions& options) {
        VerilatedContext context;
        Vdecoder_test_top dut(&context);
        uint64_t checks = 0;
        auto check = [&](bool en, uint32_t address) {
            dut.en = en;
            dut.address = address;
            evaluate(dut, context);
            const uint32_t full = en && address < 32 ? uint32_t{1} << address : 0;
            const uint32_t five = en && address < 5 ? uint32_t{1} << address : 0;
            const uint32_t two = en ? uint32_t{1} << (address & 1) : 0;
            const uint32_t wrapped = en ? uint32_t{1} << (address & 31) : 0;
            if (dut.decoded_count != full || dut.decoded_five != five ||
                dut.decoded_two != two || dut.decoded_thirty_two != wrapped) {
                std::ostringstream message;
                message << "en=" << en << ", address=" << address
                        << ": decoded outputs do not match the reference";
                throw std::runtime_error(message.str());
            }
            ++checks;
            context.timeInc(1);
        };
        // Test every address with en=0 and en=1. Include invalid addresses.
        for (uint32_t en = 0; en < 2; ++en)
            for (uint32_t address = 0; address < 64; ++address) check(en, address);
        // Change both inputs at random. Check that the output does not keep an old value.
        std::mt19937 random(options.seed);
        for (uint32_t i = 0; i < options.random_cases; ++i) {
            const auto bits = random();
            check((bits & 64) != 0, bits & 63);
        }
        dut.final();
        return checks;
    });
}
