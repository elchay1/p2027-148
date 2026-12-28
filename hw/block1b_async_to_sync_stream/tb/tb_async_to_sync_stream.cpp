#include <cstdint>
#include <cstdlib>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <map>
#include <string>
#include <vector>

#include "../src/async_to_sync_stream.h"

static std::string trim_s(const std::string &s) {
    size_t a = 0;
    while (a < s.size() && (s[a] == ' ' || s[a] == '\t' || s[a] == '\r' || s[a] == '\n')) ++a;
    size_t b = s.size();
    while (b > a && (s[b - 1] == ' ' || s[b - 1] == '\t' || s[b - 1] == '\r' || s[b - 1] == '\n')) --b;
    return s.substr(a, b - a);
}

static bool parse_meta(const std::string &path, std::map<std::string, std::string> &kv) {
    std::ifstream ifs(path.c_str());
    if (!ifs.is_open()) return false;
    std::string line;
    while (std::getline(ifs, line)) {
        line = trim_s(line);
        if (line.empty() || line[0] == '#') continue;
        size_t eq = line.find('=');
        if (eq == std::string::npos) continue;
        kv[trim_s(line.substr(0, eq))] = trim_s(line.substr(eq + 1));
    }
    return true;
}

static uint64_t get_u64(const std::map<std::string, std::string> &kv, const std::string &k) {
    std::map<std::string, std::string>::const_iterator it = kv.find(k);
    return (it == kv.end()) ? 0ULL : std::strtoull(it->second.c_str(), NULL, 0);
}

int main(int argc, char **argv) {
    std::string vec_dir = (argc >= 2 && argv[1] && argv[1][0]) ? std::string(argv[1])
        : std::string("C:/Users/codac/Desktop/Antigravity_FPGA_Project/blocks/01_async_to_sync/02_golden_model/test_vectors");

    std::ifstream cf((vec_dir + "/cases.txt").c_str());
    if (!cf.is_open()) {
        std::cerr << "[ERROR] Cannot open cases.txt in " << vec_dir << std::endl;
        return 1;
    }

    std::vector<std::string> cases;
    std::string line;
    while (std::getline(cf, line)) {
        line = trim_s(line);
        if (!line.empty() && line[0] != '#') cases.push_back(line);
    }

    int failures = 0;
    std::cout << "========================================================================" << std::endl;
    std::cout << " Block 01b (async_to_sync_stream) Bit-Exact TB — 9 Golden Cases" << std::endl;
    std::cout << "========================================================================" << std::endl;

    for (size_t c = 0; c < cases.size(); ++c) {
        const std::string &cname = cases[c];
        std::map<std::string, std::string> meta;
        if (!parse_meta(vec_dir + "/" + cname + "_meta.txt", meta)) { failures++; continue; }

        uint32_t num_events   = (uint32_t)get_u64(meta, "num_events");
        uint32_t bin_width_us = (uint32_t)get_u64(meta, "bin_width_us");
        uint64_t origin_us    = get_u64(meta, "origin_time_us");
        uint32_t min_bins     = (uint32_t)get_u64(meta, "min_bins");
        uint32_t flags        = (uint32_t)get_u64(meta, "flags");

        uint32_t exp_ev    = (uint32_t)get_u64(meta, "expected_events_emitted");
        uint32_t exp_bins  = (uint32_t)get_u64(meta, "expected_bins_emitted");
        uint32_t exp_empty = (uint32_t)get_u64(meta, "expected_empty_bins_emitted");
        uint32_t exp_toks  = (uint32_t)get_u64(meta, "expected_total_tokens");
        uint32_t exp_stat  = (uint32_t)get_u64(meta, "expected_status");

        std::vector<uint64_t> in_words(num_events);
        if (num_events > 0) {
            std::ifstream ifs((vec_dir + "/" + cname + "_input.bin").c_str(), std::ios::binary);
            ifs.read(reinterpret_cast<char *>(&in_words[0]), num_events * 8);
        }

        std::vector<uint32_t> exp_words(exp_toks);
        if (exp_toks > 0) {
            std::ifstream efs((vec_dir + "/" + cname + "_expected.bin").c_str(), std::ios::binary);
            efs.read(reinterpret_cast<char *>(&exp_words[0]), exp_toks * 4);
        }

        /* Feed events over 64-bit AXI4-Stream followed by evt3_decoder's TUSER=1, TLAST=1 end marker! */
        hls::stream<axis_evt3_in_t> s_in("s_in");
        hls::stream<axis_aoc_out_t> m_out("m_out");

        for (uint32_t i = 0; i < num_events; ++i) {
            axis_evt3_in_t pkt;
            pkt.data = ap_uint<64>(in_words[i]);
            pkt.keep = -1;
            pkt.strb = -1;
            pkt.user = 0;
            pkt.last = 0;
            s_in.write(pkt);
        }
        /* Explicit evt3_decoder end packet */
        axis_evt3_in_t end_pkt;
        end_pkt.data = 0;
        end_pkt.keep = -1;
        end_pkt.strb = -1;
        end_pkt.user = 1;
        end_pkt.last = 1;
        s_in.write(end_pkt);

        uint32_t act_ev = 0, act_bins = 0, act_empty = 0, act_toks = 0, act_stat = 0;
        async_to_sync_stream(s_in, m_out, bin_width_us, origin_us, min_bins, flags,
                             act_ev, act_bins, act_empty, act_toks, act_stat);

        int errs = 0;
        if (!s_in.empty()) { std::cerr << "  [FAIL] s_in not drained!" << std::endl; errs++; }
        if (act_ev != exp_ev || act_bins != exp_bins || act_empty != exp_empty ||
            act_toks != exp_toks || act_stat != exp_stat) {
            std::cerr << "  [FAIL] telemetry mismatch on " << cname << std::endl;
            errs++;
        }

        std::vector<uint32_t> act_words;
        while (!m_out.empty()) {
            axis_aoc_out_t o = m_out.read();
            uint32_t packed = a2s_pack_verif_word(o.data.to_uint(), o.user.to_uint(), o.last.to_uint());
            act_words.push_back(packed);
        }

        if (act_words.size() != exp_words.size()) {
            std::cerr << "  [FAIL] token count " << act_words.size() << " != " << exp_words.size() << std::endl;
            errs++;
        } else {
            for (size_t i = 0; i < act_words.size(); ++i) {
                if (act_words[i] != exp_words[i]) {
                    std::cerr << "  [FAIL] " << cname << " idx=" << i
                              << " act=0x" << std::hex << act_words[i]
                              << " exp=0x" << exp_words[i] << std::dec << std::endl;
                    errs++;
                    break;
                }
            }
        }

        if (errs == 0) {
            std::cout << "[PASS] " << std::left << std::setw(32) << cname << std::right
                      << " | Ev=" << std::setw(4) << act_ev
                      << " Bins=" << std::setw(3) << act_bins
                      << " Empty=" << std::setw(3) << act_empty
                      << " Toks=" << std::setw(4) << act_toks
                      << " Stat=" << act_stat << std::endl;
        } else {
            failures++;
        }
    }

    if (failures == 0) {
        std::cout << "========================================================================" << std::endl;
        std::cout << "ALL 9 STREAMING TEST CASES PASSED 100% BIT-EXACT!" << std::endl;
        return 0;
    }
    return 1;
}
