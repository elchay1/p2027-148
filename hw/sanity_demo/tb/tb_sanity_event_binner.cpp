#include "../src/sanity_event_binner.h"
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <sstream>
#include <string>
#include <vector>

struct Beat {
    unsigned int data;
    unsigned int user;
    unsigned int last;
};

static bool read_beats(const std::string &path, std::vector<Beat> &beats) {
    std::ifstream ifs(path.c_str());
    if (!ifs.is_open()) {
        std::cerr << "ERROR: cannot open " << path << std::endl;
        return false;
    }
    std::string line;
    while (std::getline(ifs, line)) {
        if (line.empty()) continue;
        Beat b;
        if (std::sscanf(line.c_str(), "%x %u %u", &b.data, &b.user, &b.last) == 3) {
            beats.push_back(b);
        }
    }
    return true;
}

int main(int argc, char **argv) {
    if (argc < 4) {
        std::cerr << "Usage: tb <input_vectors.txt> <golden_expected.txt> <hw_out.txt> [hw_status.json]\n";
        return 1;
    }

    const std::string in_path     = argv[1];
    const std::string exp_path    = argv[2];
    const std::string out_path    = argv[3];
    const std::string status_path = (argc >= 5) ? argv[4] : "";

    std::vector<Beat> inputs, expected;
    if (!read_beats(in_path, inputs) || !read_beats(exp_path, expected)) {
        return 1;
    }

    hls::stream<event_axis_t> s_in("s_in");
    hls::stream<event_axis_t> m_out("m_out");

    for (size_t i = 0; i < inputs.size(); ++i) {
        event_axis_t beat;
        beat.data = inputs[i].data;
        beat.user = inputs[i].user;
        beat.last = inputs[i].last;
        beat.keep = 0xF;
        beat.strb = 0xF;
        s_in.write(beat);
    }

    ap_uint<32> events_seen = 0;
    ap_uint<32> ticks_seen  = 0;
    sanity_event_binner(s_in, m_out, (ap_uint<32>)inputs.size(), events_seen, ticks_seen);

    std::ofstream ofs(out_path.c_str());
    if (!ofs.is_open()) {
        std::cerr << "ERROR: cannot write " << out_path << std::endl;
        return 1;
    }

    size_t idx = 0;
    int mismatches = 0;
    while (!m_out.empty()) {
        event_axis_t ob = m_out.read();
        unsigned int d = (unsigned int)ob.data;
        unsigned int u = (unsigned int)ob.user;
        unsigned int l = (unsigned int)ob.last;

        char buf[64];
        std::snprintf(buf, sizeof(buf), "%08x %u %u\n", d, u, l);
        ofs << buf;

        if (idx >= expected.size() ||
            d != expected[idx].data ||
            u != expected[idx].user ||
            l != expected[idx].last) {
            if (mismatches < 10) {
                std::cerr << "MISMATCH at beat " << idx
                          << " got=(" << std::hex << d << "," << std::dec << u << "," << l << ")";
                if (idx < expected.size()) {
                    std::cerr << " exp=(" << std::hex << expected[idx].data << "," << std::dec
                              << expected[idx].user << "," << expected[idx].last << ")";
                }
                std::cerr << std::endl;
            }
            mismatches++;
        }
        idx++;
    }
    ofs.close();

    if (idx != expected.size()) {
        std::cerr << "ERROR: output count " << idx << " != expected " << expected.size() << std::endl;
        mismatches++;
    }

    if (!status_path.empty()) {
        std::ofstream sfs(status_path.c_str());
        sfs << "{\n"
            << "  \"beats_out\": " << idx << ",\n"
            << "  \"events_seen\": " << (unsigned int)events_seen << ",\n"
            << "  \"ticks_seen\": " << (unsigned int)ticks_seen << "\n"
            << "}\n";
    }

    if (mismatches == 0) {
        std::cout << "C-SIM PASS: " << idx << " beats bit-exact (events="
                  << (unsigned int)events_seen << ", ticks=" << (unsigned int)ticks_seen << ")\n";
        return 0;
    }
    std::cerr << "C-SIM FAIL: " << mismatches << " mismatches.\n";
    return 1;
}
