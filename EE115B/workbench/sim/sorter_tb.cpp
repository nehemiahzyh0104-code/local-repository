// Drive and check the sorter through its top-level ports.
// Use exactly 10,000 tasks to measure performance.
#include "Vsorter.h"
#include "verilated.h"
#include <algorithm>
#include <array>
#include <chrono>
#include <cstdint>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <memory>
#include <random>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>

using Values = std::array<uint16_t, 32>;

static std::string quote(const std::string& value) {
    std::string out = "\"";
    for (char c : value) {
        if (c == '\\' || c == '"') out += '\\';
        if (c == '\n') out += "\\n";
        else out += c;
    }
    return out + '"';
}

struct Stats {
    uint64_t total = 0;
    uint32_t minimum = UINT32_MAX;
    uint32_t maximum = 0;
    uint32_t count = 0;
    void add(uint32_t cycles) {
        total += cycles;
        minimum = std::min(minimum, cycles);
        maximum = std::max(maximum, cycles);
        ++count;
    }
};

class Bench {
    std::unique_ptr<VerilatedContext> context{new VerilatedContext};
    std::unique_ptr<Vsorter> dut{new Vsorter{context.get()}};
    uint32_t timeout;
    uint32_t expected_interval;
    std::mt19937 stalls{37};
public:
    explicit Bench(uint32_t limit, uint32_t expected) : timeout(limit), expected_interval(expected) {}
    ~Bench() { dut->final(); }
    void settle() {
        dut->clk = 0;
        dut->eval();
    }
    void tick() {
        settle();
        context->timeInc(1);
        dut->clk = 1;
        dut->eval();
        context->timeInc(1);
        if (context->gotFinish()) throw std::runtime_error("unexpected simulation finish");
    }
    void reset() {
        dut->rst = 1;
        dut->in_valid = 1;
        dut->in_data = 65535;
        dut->out_ready = 1;
        tick();
        dut->rst = 0;
        dut->in_valid = 0;
        settle();
        if (dut->out_valid) throw std::runtime_error("output survived reset");
    }
    void reset_after(unsigned words, bool wait_for_output) {
        reset();
        dut->in_valid = 1;
        dut->out_ready = 0;
        unsigned accepted = 0;
        for (unsigned cycle = 0; accepted < words && cycle < timeout; ++cycle) {
            settle();
            if (dut->in_ready) ++accepted;
            tick();
        }
        if (accepted != words) throw std::runtime_error("input timeout before reset");
        dut->in_valid = 0;
        if (wait_for_output) {
            settle();
            for (unsigned cycle = 0; !dut->out_valid && cycle < timeout; ++cycle) tick();
            if (!dut->out_valid) throw std::runtime_error("valid waited for ready");
        }
        reset();
    }
    Stats stream(const std::vector<Values>& frames, bool stress) {
        auto expected = frames;
        for (auto& frame : expected) std::sort(frame.begin(), frame.end());
        const size_t words = frames.size() * 32;
        size_t sent = 0, received = 0;
        uint64_t cycle = 0, last_frame = 0;
        bool holding_input = false, stalled_output = false;
        uint16_t held_data = 0;
        unsigned boundary_pause = 0;
        Stats stats;
        while (received < words) {
            ++cycle;
            if (cycle - last_frame > timeout) throw std::runtime_error("frame timeout at output word " + std::to_string(received));
            dut->in_valid = sent < words && (holding_input || !stress || stalls() % 4 != 0);
            dut->in_data = sent < words ? frames[sent / 32][sent % 32] : 0;
            // Hold the first frame's last word for several cycles.
            const bool pause = stress && received == 31 && boundary_pause < 5;
            dut->out_ready = !pause && (!stress || stalls() % 3 != 0);
            settle();
            if (pause && dut->out_valid) ++boundary_pause;
            if (stalled_output && (!dut->out_valid || dut->out_data != held_data))
                throw std::runtime_error("output changed under backpressure");
            holding_input = dut->in_valid && !dut->in_ready;
            if (dut->out_valid) {
                if (received / 32 >= sent / 32)
                    throw std::runtime_error("output before all 32 inputs were accepted");
                if (dut->out_data != expected[received / 32][received % 32])
                    throw std::runtime_error("incorrect output word " + std::to_string(received));
            }
            if (dut->in_valid && dut->in_ready) ++sent;
            stalled_output = dut->out_valid && !dut->out_ready;
            held_data = dut->out_data;
            if (dut->out_valid && dut->out_ready && ++received % 32 == 0) {
                if (last_frame) {
                    const uint32_t interval = cycle - last_frame;
                    if (!stress && expected_interval && interval != expected_interval)
                        throw std::runtime_error("unexpected frame interval");
                    stats.add(interval);
                }
                last_frame = cycle;
            }
            tick();
        }
        dut->in_valid = 0;
        dut->out_ready = 1;
        for (int i = 0; i < 32; ++i) {
            settle();
            if (dut->out_valid) throw std::runtime_error("extra output after final frame");
            tick();
        }
        return stats;
    }
};

static Values random_values(std::mt19937& random) {
    Values values{};
    // Take the lowest 16 bits from mt19937 so different C++ libraries give the same inputs.
    for (auto& value : values) value = static_cast<uint16_t>(random());
    return values;
}

static uint32_t functional_suite(Bench& bench, uint32_t seed, uint32_t random_cases) {
    for (unsigned words : {15u, 32u}) {
        bench.reset_after(words, false);
        bench.stream({Values{}}, true);
    }
    bench.reset_after(32, true);
    std::vector<Values> frames;
    Values high{};
    high.fill(65535);
    frames.push_back(high);
    frames.push_back(Values{});
    const uint16_t boundaries[] = {0, 1, 2, 32767, 32768, 65534, 65535};
    for (auto v : boundaries) {
        Values values{};
        values.fill(v);
        frames.push_back(values);
    }
    for (unsigned kind = 0; kind < 6; ++kind) {
        Values values{};
        for (size_t i = 0; i < values.size(); ++i) {
            switch (kind) {
                case 0: values[i] = i; break;
                case 1: values[i] = 31 - i; break;
                case 2: values[i] = 65535 - i; break;
                case 3: values[i] = 65504 + i; break;
                case 4: values[i] = i % 2 ? 65535 : 0; break;
                default: values[i] = i % 2 ? 0 : 65535; break;
            }
        }
        frames.push_back(values);
    }
    for (size_t position = 0; position < 32; ++position) {
        for (int high = 0; high < 2; ++high) {
            Values values{};
            values.fill(high ? 65535 : 0);
            values[position] = high ? 0 : 65535;
            frames.push_back(values);
        }
    }
    std::mt19937 random(seed ^ 0x9e3779b9u);
    for (uint32_t i = 0; i < random_cases; ++i) {
        Values values = random_values(random);
        if (i % 4 == 1) for (auto& v : values) v = v & 1 ? 65535 : 0;
        if (i % 4 == 2) for (auto& v : values) v &= 3;
        if (i % 4 == 3) { values[0] = 0; values[31] = 65535; }
        frames.push_back(values);
    }
    bench.stream(frames, true);
    return frames.size() + 2;
}

int main(int argc, char** argv) {
    std::string mode = "test";
    std::string output = "cpp_result.json";
    uint32_t seed = 115, timeout = 100000, random_cases = 1000, expected_interval = 0;
    try {
        for (int i = 1; i < argc; ++i) {
            const std::string key = argv[i];
            if (++i >= argc) throw std::runtime_error("missing argument after " + key);
            const std::string value = argv[i];
            if (key == "--mode") mode = value;
            else if (key == "--output") output = value;
            else if (key == "--seed") seed = std::stoul(value);
            else if (key == "--timeout") timeout = std::stoul(value);
            else if (key == "--random-cases") random_cases = std::stoul(value);
            else if (key == "--expected-interval") expected_interval = std::stoul(value);
            else throw std::runtime_error("unknown argument: " + key);
        }
        if ((mode != "test" && mode != "performance") || !timeout) throw std::runtime_error("invalid mode/timeout");
        if (mode == "performance" && seed != 115) throw std::runtime_error("performance seed is fixed at 115");
        const auto started = std::chrono::steady_clock::now();
        Bench bench(timeout, expected_interval);
        uint32_t functional_cases = 0;
        Stats stats;
        if (mode == "test") {
            functional_cases = functional_suite(bench, seed, random_cases);
        } else {
            bench.reset();
            std::mt19937 random(115);
            std::vector<Values> frames(10000);
            for (auto& frame : frames) frame = random_values(random);
            stats = bench.stream(frames, false);
        }
        const double elapsed = std::chrono::duration<double>(std::chrono::steady_clock::now() - started).count();
        std::ofstream file(output);
        if (!file) throw std::runtime_error("cannot write result file");
        file << "{\n  \"status\": \"passed\",\n  \"mode\": " << quote(mode)
             << ",\n  \"seed\": " << seed << ",\n  \"functional_cases\": " << functional_cases
             << ",\n  \"random_cases\": " << (stats.count ? stats.count + 1 : 0) << ",\n  \"measured_intervals\": " << stats.count << ",\n  \"total_cycles\": " << stats.total
             << ",\n  \"average_cycles\": " << std::setprecision(12) << (stats.count ? double(stats.total) / stats.count : 0)
             << ",\n  \"min_cycles\": " << (stats.count ? stats.minimum : 0)
             << ",\n  \"max_cycles\": " << stats.maximum
             << ",\n  \"simulation_seconds\": " << elapsed << "\n}\n";
        std::cout << "PASS " << mode << ": functional_cases=" << functional_cases
                  << ", measured_cases=" << stats.count << ", average_cycles="
                  << (stats.count ? double(stats.total) / stats.count : 0) << '\n';
        return 0;
    } catch (const std::exception& error) {
        std::ofstream file(output);
        file << "{\"status\":\"failed\",\"error\":" << quote(error.what()) << "}\n";
        std::cerr << "FAIL: " << error.what() << '\n';
        return 1;
    }
}
