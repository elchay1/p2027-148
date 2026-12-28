#include <cstdint>
#include <cstdlib>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <map>
#include <sstream>
#include <string>
#include <vector>

#include "evt3_decoder.h"
#include "async_to_sync_stream.h"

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
        : std::string("C:/Users/codac/Desktop/Antigravity_FPGA_Project/system_integration/01_evt3_a2s_mb_system/verification/test_vectors");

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
    std::cout << "======================================================================================" << std::endl;
    std::cout << " Chained E2E HLS Hardware Testbench: Block 00 (evt3_decoder) -> Block 01b (a2s_stream)" << std::endl;
    std::cout << "======================================================================================" << std::endl;

    for (size_t c = 0; c < cases.size(); ++c) {
        const std::string &cname = cases[c];
        std::map<std::string, std::string> meta;
        if (!parse_meta(vec_dir + "/" + cname + "_meta.txt", meta)) { failures++; continue; }

        uint32_t num_chunks    = (uint32_t)get_u64(meta, "num_chunks");
        uint32_t bin_width_us  = (uint32_t)get_u64(meta, "bin_width_us");
        uint64_t origin_us     = get_u64(meta, "origin_time_us");
        uint32_t min_bins      = (uint32_t)get_u64(meta, "min_bins");
        uint32_t a2s_flags     = (uint32_t)get_u64(meta, "a2s_flags");

        uint32_t exp_e3_words  = (uint32_t)get_u64(meta, "expected_evt3_words");
        uint32_t exp_e3_events = (uint32_t)get_u64(meta, "expected_evt3_events");
        uint32_t exp_e3_wraps  = (uint32_t)get_u64(meta, "expected_evt3_wraps");
        uint32_t exp_a2s_ev    = (uint32_t)get_u64(meta, "expected_a2s_events");
        uint32_t exp_a2s_bins  = (uint32_t)get_u64(meta, "expected_a2s_bins");
        uint32_t exp_a2s_empty = (uint32_t)get_u64(meta, "expected_a2s_empty_bins");
        uint32_t exp_a2s_toks  = (uint32_t)get_u64(meta, "expected_a2s_tokens");
        uint32_t exp_a2s_stat  = (uint32_t)get_u64(meta, "expected_a2s_status");

        /* Intermediate 64-bit AXI4-Stream connecting Block 00 directly to Block 01b */
        hls::stream<axis_evt3_event_t> mid_fifo_64b("axis_fifo_evt3_to_a2s");
        hls::stream<axis_aoc_out_t>    out_stream_24b("m_axis_to_aoc_v2");

        uint32_t tot_e3_words = 0, tot_e3_events = 0, tot_e3_wraps = 0;

        /* Stage 1: Run Block 00 (evt3_decoder) across all DMA chunks */
        for (uint32_t ci = 0; ci < num_chunks; ++ci) {
            std::ostringstream oss;
            oss << vec_dir << "/" << cname << "_chunk" << ci << ".bin";
            std::ifstream ifs(oss.str().c_str(), std::ios::binary | std::ios::ate);
            std::streamsize sz = ifs.tellg();
            ifs.seekg(0, std::ios::beg);
            size_t nwords = static_cast<size_t>(sz / 2);
            std::vector<uint16_t> raw_w(nwords);
            if (nwords > 0) ifs.read(reinterpret_cast<char *>(&raw_w[0]), sz);

            hls::stream<axis_evt3_word_t> in_16b("s_axis_words");
            for (size_t i = 0; i < nwords; ++i) {
                axis_evt3_word_t pkt;
                pkt.data = ap_uint<16>(raw_w[i]);
                pkt.keep = -1;
                pkt.strb = -1;
                pkt.last = (i + 1 == nwords) ? 1 : 0;
                in_16b.write(pkt);
            }

            uint32_t e3_flags = ((ci == 0) ? EVT3_FLAG_RESET_STATE : 0u) |
                                ((ci + 1 == num_chunks) ? EVT3_FLAG_EMIT_END_PKT : 0u);
            uint32_t w_c = 0, ev_e = 0, ign = 0, wrp = 0, st = 0;
            evt3_decoder(in_16b, mid_fifo_64b, e3_flags, w_c, ev_e, ign, wrp, st);

            tot_e3_words  += w_c;
            tot_e3_events += ev_e;
            tot_e3_wraps  += wrp;
        }

        /* Stage 2: Feed mid_fifo_64b DIRECTLY into Block 01b (async_to_sync_stream) */
        uint32_t act_ev = 0, act_bins = 0, act_empty = 0, act_toks = 0, act_stat = 0;
        async_to_sync_stream(mid_fifo_64b, out_stream_24b, bin_width_us, origin_us, min_bins, a2s_flags,
                             act_ev, act_bins, act_empty, act_toks, act_stat);

        /* Load expected 24-bit+TUSER+TLAST output words */
        std::vector<uint32_t> exp_words(exp_a2s_toks);
        if (exp_a2s_toks > 0) {
            std::ifstream efs((vec_dir + "/" + cname + "_expected.bin").c_str(), std::ios::binary);
            efs.read(reinterpret_cast<char *>(&exp_words[0]), exp_a2s_toks * 4);
        }

        int errs = 0;
        if (!mid_fifo_64b.empty()) { std::cerr << "  [FAIL] mid_fifo_64b not drained!" << std::endl; errs++; }
        if (tot_e3_words != exp_e3_words || tot_e3_events != exp_e3_events || tot_e3_wraps != exp_e3_wraps) {
            std::cerr << "  [FAIL] Block 00 telemetry mismatch on " << cname << std::endl;
            errs++;
        }
        if (act_ev != exp_a2s_ev || act_bins != exp_a2s_bins || act_empty != exp_a2s_empty ||
            act_toks != exp_a2s_toks || act_stat != exp_a2s_stat) {
            std::cerr << "  [FAIL] Block 01b telemetry mismatch on " << cname << std::endl;
            errs++;
        }

        std::vector<uint32_t> act_words;
        while (!out_stream_24b.empty()) {
            axis_aoc_out_t o = out_stream_24b.read();
            act_words.push_back(a2s_pack_verif_word(o.data.to_uint(), o.user.to_uint(), o.last.to_uint()));
        }

        if (act_words.size() != exp_words.size()) {
            std::cerr << "  [FAIL] Output token count " << act_words.size() << " != " << exp_words.size() << std::endl;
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
            std::cout << "[PASS] " << std::left << std::setw(36) << cname << std::right
                      << " | W16=" << std::setw(4) << tot_e3_words
                      << " -> Ev64=" << std::setw(4) << tot_e3_events
                      << " -> Bins=" << std::setw(3) << act_bins
                      << " Empty=" << std::setw(2) << act_empty
                      << " Toks=" << std::setw(4) << act_toks << std::endl;
        } else {
            failures++;
        }
    }

    if (failures == 0) {
        std::cout << "======================================================================================" << std::endl;
        std::cout << "ALL 5 CHAINED E2E SYSTEM CASES PASSED 100% BIT-EXACT (Block 00 -> Block 01b)!" << std::endl;
        return 0;
    }
    return 1;
}
