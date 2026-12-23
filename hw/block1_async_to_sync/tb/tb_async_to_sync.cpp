#include "../src/async_to_sync_ddr_reader.h"
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <iostream>
#include <sstream>
#include <string>
#include <vector>

struct CaseSpec {
    std::string name;
    unsigned int event_count;
    unsigned int bin_period_us;
    unsigned int min_bins;
    unsigned int exp_origin;
    unsigned int exp_beats;
    unsigned int exp_bins;
    unsigned int exp_empty;
    unsigned int exp_flags;
};

struct Beat {
    unsigned int data;
    unsigned int user;
    unsigned int last;
};

static bool load_ddr_words(const std::string &path, std::vector<ap_uint<64> > &words) {
    std::ifstream ifs(path.c_str());
    if (!ifs.is_open()) {
        std::cerr << "ERROR: cannot open " << path << std::endl;
        return false;
    }
    std::string line;
    while (std::getline(ifs, line)) {
        if (line.empty()) continue;
        unsigned long long v = 0;
        if (std::sscanf(line.c_str(), "%llx", &v) == 1) {
            words.push_back((ap_uint<64>)v);
        }
    }
    return true;
}

static bool load_expected(const std::string &path, std::vector<Beat> &beats) {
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
    if (argc < 3) {
        std::cerr << "Usage: tb <vec_dir> <tag>\n";
        return 1;
    }

    const std::string vec_dir = argv[1];
    const std::string tag     = argv[2];
    const std::string cases_path = vec_dir + "/cases.txt";

    std::ifstream cfs(cases_path.c_str());
    if (!cfs.is_open()) {
        std::cerr << "ERROR: cannot open " << cases_path << std::endl;
        return 1;
    }

    std::vector<CaseSpec> cases;
    std::string line;
    while (std::getline(cfs, line)) {
        if (line.empty()) continue;
        std::istringstream iss(line);
        CaseSpec c;
        if (iss >> c.name >> c.event_count >> c.bin_period_us >> c.min_bins
                >> c.exp_origin >> c.exp_beats >> c.exp_bins >> c.exp_empty >> c.exp_flags) {
            cases.push_back(c);
        }
    }

    // Fixed-size DDR memory array matching m_axi depth=1024 for clean RTL Co-Sim
    static ap_uint<64> ddr_mem[MAX_DDR_EVENTS];
    int total_mismatches = 0;
    unsigned int total_beats_checked = 0;

    for (size_t ci = 0; ci < cases.size(); ++ci) {
        const CaseSpec &c = cases[ci];
        std::vector<ap_uint<64> > words;
        std::vector<Beat> expected;
        if (!load_ddr_words(vec_dir + "/" + c.name + "_in.txt", words) ||
            !load_expected(vec_dir + "/" + c.name + "_exp.txt", expected)) {
            return 1;
        }

        if (words.size() > MAX_DDR_EVENTS) {
            std::cerr << "ERROR: case " << c.name << " exceeds MAX_DDR_EVENTS\n";
            return 1;
        }
        for (unsigned int i = 0; i < MAX_DDR_EVENTS; ++i) {
            ddr_mem[i] = (i < words.size()) ? words[i] : (ap_uint<64>)0;
        }

        hls::stream<aoc_axis_t> m_out("m_out");
        ap_uint<32> origin_out = 0;
        ap_uint<32> beats_out  = 0;
        ap_uint<32> bins_out   = 0;
        ap_uint<32> empty_out  = 0;
        ap_uint<32> flags_out  = 0;

        async_to_sync_ddr_reader(
            ddr_mem, m_out,
            (ap_uint<32>)words.size(),
            (ap_uint<32>)c.bin_period_us,
            (ap_uint<32>)c.min_bins,
            origin_out, beats_out, bins_out, empty_out, flags_out
        );

        std::ofstream ofs((vec_dir + "/" + c.name + "_" + tag + "_out.txt").c_str());
        size_t idx = 0;
        int case_err = 0;
        while (!m_out.empty()) {
            aoc_axis_t ob = m_out.read();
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
                if (case_err < 5) {
                    std::cerr << "MISMATCH [" << c.name << "] beat " << idx
                              << " got=(" << std::hex << d << "," << std::dec << u << "," << l << ")";
                    if (idx < expected.size()) {
                        std::cerr << " exp=(" << std::hex << expected[idx].data << "," << std::dec
                                  << expected[idx].user << "," << expected[idx].last << ")";
                    }
                    std::cerr << std::endl;
                }
                case_err++;
            }
            idx++;
        }
        ofs.close();

        if (idx != expected.size()) {
            std::cerr << "ERROR [" << c.name << "]: beat count " << idx << " != " << expected.size() << "\n";
            case_err++;
        }
        if ((unsigned int)origin_out != c.exp_origin ||
            (unsigned int)beats_out  != c.exp_beats  ||
            (unsigned int)bins_out   != c.exp_bins   ||
            (unsigned int)empty_out  != c.exp_empty  ||
            (unsigned int)flags_out  != c.exp_flags) {
            std::cerr << "MISMATCH [" << c.name << "] status registers!\n";
            case_err++;
        }

        std::ofstream sfs((vec_dir + "/" + c.name + "_" + tag + "_status.json").c_str());
        sfs << "{\n"
            << "  \"origin_us_out\": "      << (unsigned int)origin_out << ",\n"
            << "  \"beats_emitted\": "      << (unsigned int)beats_out  << ",\n"
            << "  \"bins_closed\": "        << (unsigned int)bins_out   << ",\n"
            << "  \"empty_bins_emitted\": " << (unsigned int)empty_out  << ",\n"
            << "  \"status_flags\": "       << (unsigned int)flags_out  << "\n"
            << "}\n";
        sfs.close();

        total_beats_checked += (unsigned int)idx;
        total_mismatches += case_err;
        std::cout << "[" << tag << "] " << c.name << ": " << idx << " beats, "
                  << (unsigned int)bins_out << " bins (" << (unsigned int)empty_out
                  << " empty) -> " << (case_err == 0 ? "PASS" : "FAIL") << "\n";
    }

    if (total_mismatches == 0) {
        std::cout << "ALL " << cases.size() << " CASES PASS (" << total_beats_checked << " beats bit-exact)\n";
        return 0;
    }
    std::cerr << "TESTBENCH FAIL: " << total_mismatches << " total mismatches\n";
    return 1;
}
