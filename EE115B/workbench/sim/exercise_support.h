#ifndef EXERCISE_SUPPORT_H
#define EXERCISE_SUPPORT_H

#include <verilated.h>
#include <cstdint>
#include <fstream>
#include <functional>
#include <iostream>
#include <limits>
#include <stdexcept>
#include <string>

// Share argument handling and reports. Each .cpp file checks its own module.
struct ExerciseOptions {
    uint32_t seed = 115;
    uint32_t random_cases = 1000;
    std::string output;
};

inline uint32_t parse_count(const std::string& text) {
    if (text.empty() || text.front() == '-') throw std::runtime_error("Expected a nonnegative integer");
    std::size_t used = 0;
    const auto value = std::stoull(text, &used);
    if (used != text.size() || value > std::numeric_limits<uint32_t>::max())
        throw std::runtime_error("Integer option is out of range");
    return static_cast<uint32_t>(value);
}

inline ExerciseOptions exercise_options(int argc, char** argv) {
    ExerciseOptions options;
    for (int i = 1; i < argc; ++i) {
        const std::string key = argv[i];
        if (i + 1 == argc) throw std::runtime_error("Missing value for " + key);
        const std::string value = argv[++i];
        if (key == "--output") options.output = value;
        else if (key == "--seed") options.seed = parse_count(value);
        else if (key == "--random-cases") options.random_cases = parse_count(value);
        else throw std::runtime_error("Unknown option: " + key);
    }
    if (options.seed == 0 || options.output.empty())
        throw std::runtime_error("A positive seed and --output path are required");
    return options;
}

template<class Model>
void evaluate(Model& dut, VerilatedContext& context) {
    dut.eval();
    if (context.gotFinish()) throw std::runtime_error("DUT terminated simulation before test completion");
}

// A failed test returns nonzero and never writes a passing result file.
inline int exercise_main(int argc, char** argv, const std::string& module,
                         const std::function<uint64_t(const ExerciseOptions&)>& run) {
    try {
        const auto options = exercise_options(argc, argv);
        const uint64_t checks = run(options);
        std::ofstream output(options.output);
        if (!output) throw std::runtime_error("Cannot open result file: " + options.output);
        output << "{\n  \"status\": \"passed\",\n  \"module\": \"" << module
               << "\",\n  \"seed\": " << options.seed
               << ",\n  \"random_cases\": " << options.random_cases
               << ",\n  \"checks\": " << checks << "\n}\n";
        output.close();
        if (!output) throw std::runtime_error("Could not write complete result file");
        std::cout << "PASS exercise: " << module << ", checks=" << checks << '\n';
        return 0;
    } catch (const std::exception& error) {
        std::cerr << "FAIL exercise: " << module << ": " << error.what() << '\n';
        return 1;
    }
}

#endif
