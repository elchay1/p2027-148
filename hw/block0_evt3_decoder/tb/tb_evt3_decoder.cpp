#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <map>
#include <sstream>
#include <string>
#include <vector>

#ifdef _WIN32
#include <direct.h>
#else
#include <sys/stat.h>
#include <sys/types.h>
#endif

#include "../src/evt3_decoder.h"

#ifndef TEST_VECTORS_DIR
#define TEST_VECTORS_DIR "C:/Users/codac/Desktop/Antigravity_FPGA_Project/blocks/00_evt3_decoder/02_golden_model/test_vectors"
#endif

#ifndef SIM_DUMPS_DIR
#define SIM_DUMPS_DIR "C:/Users/codac/Desktop/Antigravity_FPGA_Project/blocks/00_evt3_decoder/04_verification/sim_dumps"
#endif

struct VerifPacket {
    uint64_t tdata;
    uint32_t meta;
};

static std::string trim_str(const std::string &s) {
    size_t start = 0;
    while (start < s.size() && (s[start] == ' ' || s[start] == '\t' || s[start] == '\r' || s[start] == '\n')) {
        ++start;
    }
    size_t end = s.size();
    while (end > start && (s[end - 1] == ' ' || s[end - 1] == '\t' || s[end - 1] == '\r' || s[end - 1] == '\n')) {
        --end;
    }
    return s.substr(start, end - start);
}

static void make_dir_recursive(const std::string &dir_path) {
    std::string cur;
    for (size_t i = 0; i < dir_path.size(); ++i) {
        char c = dir_path[i];
        cur.push_back(c);
        if ((c == '/' || c == '\\') && cur.size() > 1) {
            if (cur.size() == 3 && cur[1] == ':') {
                continue; /* Drive root like C:/ */
            }
#ifdef _WIN32
            _mkdir(cur.c_str());
#else
            mkdir(cur.c_str(), 0755);
#endif
        }
    }
#ifdef _WIN32
    _mkdir(dir_path.c_str());
#else
    mkdir(dir_path.c_str(), 0755);
#endif
}

static bool parse_meta_file(const std::string &path, std::map<std::string, std::string> &kv) {
    std::ifstream ifs(path.c_str());
    if (!ifs.is_open()) {
        std::cerr << "[ERROR] Cannot open meta file: " << path << std::endl;
        return false;
    }
    std::string line;
    while (std::getline(ifs, line)) {
        line = trim_str(line);
        if (line.empty() || line[0] == '#') {
            continue;
        }
        size_t eq = line.find('=');
        if (eq == std::string::npos) {
            continue;
        }
        std::string key = trim_str(line.substr(0, eq));
        std::string val = trim_str(line.substr(eq + 1));
        kv[key] = val;
    }
    return true;
}

static uint64_t get_u64(const std::map<std::string, std::string> &kv, const std::string &key, bool &ok) {
    std::map<std::string, std::string>::const_iterator it = kv.find(key);
    if (it == kv.end()) {
        std::cerr << "[ERROR] Missing key '" << key << "' in meta file" << std::endl;
        ok = false;
        return 0ULL;
    }
    char *endptr = NULL;
    uint64_t v = std::strtoull(it->second.c_str(), &endptr, 0);
    return v;
}

static bool load_u16_bin(const std::string &path, std::vector<uint16_t> &out) {
    std::ifstream ifs(path.c_str(), std::ios::binary | std::ios::ate);
    if (!ifs.is_open()) {
        std::cerr << "[ERROR] Cannot open input bin file: " << path << std::endl;
        return false;
    }
    std::streamsize sz = ifs.tellg();
    if (sz < 0 || (sz % 2) != 0) {
        std::cerr << "[ERROR] Invalid input bin file size (" << sz << "): " << path << std::endl;
        return false;
    }
    ifs.seekg(0, std::ios::beg);
    size_t count = static_cast<size_t>(sz / 2);
    out.resize(count);
    if (count > 0) {
        ifs.read(reinterpret_cast<char *>(&out[0]), sz);
    }
    return ifs.good() || count == 0;
}

static bool load_expected_packets(const std::string &path, std::vector<VerifPacket> &out) {
    std::ifstream ifs(path.c_str(), std::ios::binary | std::ios::ate);
    if (!ifs.is_open()) {
        std::cerr << "[ERROR] Cannot open expected bin file: " << path << std::endl;
        return false;
    }
    std::streamsize sz = ifs.tellg();
    if (sz < 0 || (sz % 12) != 0) {
        std::cerr << "[ERROR] Invalid expected bin file size (" << sz << ", expected multiple of 12): " << path << std::endl;
        return false;
    }
    ifs.seekg(0, std::ios::beg);
    size_t count = static_cast<size_t>(sz / 12);
    out.resize(count);
    for (size_t i = 0; i < count; ++i) {
        uint64_t tdata = 0;
        uint32_t meta  = 0;
        ifs.read(reinterpret_cast<char *>(&tdata), 8);
        ifs.read(reinterpret_cast<char *>(&meta), 4);
        if (!ifs.good()) {
            std::cerr << "[ERROR] Failed reading record " << i << " from: " << path << std::endl;
            return false;
        }
        out[i].tdata = tdata;
        out[i].meta  = meta;
    }
    return true;
}

static bool dump_actual_packets(const std::string &path, const std::vector<VerifPacket> &pkts) {
    std::ofstream ofs(path.c_str(), std::ios::binary | std::ios::trunc);
    if (!ofs.is_open()) {
        std::cerr << "[ERROR] Cannot write actual bin file: " << path << std::endl;
        return false;
    }
    for (size_t i = 0; i < pkts.size(); ++i) {
        uint64_t tdata = pkts[i].tdata;
        uint32_t meta  = pkts[i].meta;
        ofs.write(reinterpret_cast<const char *>(&tdata), 8);
        ofs.write(reinterpret_cast<const char *>(&meta), 4);
    }
    return ofs.good();
}

int main(int argc, char **argv) {
    std::string vectors_dir = (argc >= 2 && argv[1] && argv[1][0] != '\0') ? std::string(argv[1]) : std::string(TEST_VECTORS_DIR);
    std::string dumps_dir   = (argc >= 3 && argv[2] && argv[2][0] != '\0') ? std::string(argv[2]) : std::string(SIM_DUMPS_DIR);

    make_dir_recursive(dumps_dir);

    std::string cases_file = vectors_dir + "/cases.txt";
    std::ifstream cf(cases_file.c_str());
    if (!cf.is_open()) {
        std::cerr << "[ERROR] Cannot open cases list: " << cases_file << std::endl;
        return 1;
    }

    std::vector<std::string> case_names;
    std::string line;
    while (std::getline(cf, line)) {
        line = trim_str(line);
        if (!line.empty() && line[0] != '#') {
            case_names.push_back(line);
        }
    }

    if (case_names.empty()) {
        std::cerr << "[ERROR] No test cases found in: " << cases_file << std::endl;
        return 1;
    }

    std::cout << "========================================================================" << std::endl;
    std::cout << " Block 00 (evt3_decoder) Self-Checking C++ Testbench" << std::endl;
    std::cout << " Vectors Dir : " << vectors_dir << std::endl;
    std::cout << " Dumps Dir   : " << dumps_dir << std::endl;
    std::cout << " Total Cases : " << case_names.size() << std::endl;
    std::cout << "========================================================================" << std::endl;

    int total_failures = 0;

    for (size_t c = 0; c < case_names.size(); ++c) {
        const std::string &cname = case_names[c];
        std::string meta_path = vectors_dir + "/" + cname + "_meta.txt";
        std::string in_path   = vectors_dir + "/" + cname + "_input.bin";
        std::string exp_path  = vectors_dir + "/" + cname + "_expected.bin";

        std::map<std::string, std::string> meta;
        if (!parse_meta_file(meta_path, meta)) {
            total_failures++;
            continue;
        }

        bool meta_ok = true;
        uint32_t flags              = static_cast<uint32_t>(get_u64(meta, "flags", meta_ok));
        uint32_t exp_words_consumed = static_cast<uint32_t>(get_u64(meta, "expected_words_consumed", meta_ok));
        uint32_t exp_events_emitted = static_cast<uint32_t>(get_u64(meta, "expected_events_emitted", meta_ok));
        uint32_t exp_ignored_words  = static_cast<uint32_t>(get_u64(meta, "expected_ignored_words", meta_ok));
        uint32_t exp_wrap_count     = static_cast<uint32_t>(get_u64(meta, "expected_wrap_count", meta_ok));
        uint32_t exp_status         = static_cast<uint32_t>(get_u64(meta, "expected_status", meta_ok));

        if (!meta_ok) {
            total_failures++;
            continue;
        }

        std::vector<uint16_t> in_words;
        std::vector<VerifPacket> exp_pkts;
        if (!load_u16_bin(in_path, in_words) || !load_expected_packets(exp_path, exp_pkts)) {
            total_failures++;
            continue;
        }

        if (meta.find("num_words") != meta.end()) {
            bool nw_ok = true;
            uint32_t num_words = static_cast<uint32_t>(get_u64(meta, "num_words", nw_ok));
            if (in_words.size() != static_cast<size_t>(num_words)) {
                std::cerr << "[ERROR] " << cname << ": input bin count (" << in_words.size()
                          << ") != meta num_words (" << num_words << ")" << std::endl;
                total_failures++;
                continue;
            }
        }

        if (in_words.empty()) {
            std::cerr << "[ERROR] " << cname << ": input bin has 0 words (EVT3 stream requires >= 1 word with TLAST=1)" << std::endl;
            total_failures++;
            continue;
        }

        hls::stream<axis_evt3_word_t>  s_axis_words("s_axis_words");
        hls::stream<axis_evt3_event_t> m_axis_events("m_axis_events");

        for (size_t i = 0; i < in_words.size(); ++i) {
            axis_evt3_word_t w_pkt;
            w_pkt.data = ap_uint<16>(in_words[i]);
            w_pkt.keep = -1;
            w_pkt.strb = -1;
            w_pkt.last = (i == in_words.size() - 1) ? ap_uint<1>(1) : ap_uint<1>(0);
            s_axis_words.write(w_pkt);
        }

        uint32_t act_words_consumed = 0xDEADBEEFu;
        uint32_t act_events_emitted = 0xDEADBEEFu;
        uint32_t act_ignored_words  = 0xDEADBEEFu;
        uint32_t act_wrap_count     = 0xDEADBEEFu;
        uint32_t act_status         = 0xDEADBEEFu;

        /* Call DUT (preserving static decoder state across cases unless EVT3_FLAG_RESET_STATE is set) */
        evt3_decoder(
            s_axis_words,
            m_axis_events,
            flags,
            act_words_consumed,
            act_events_emitted,
            act_ignored_words,
            act_wrap_count,
            act_status
        );

        int case_errors = 0;

        if (!s_axis_words.empty()) {
            std::cerr << "  [FAIL] " << cname << ": s_axis_words was not completely drained!" << std::endl;
            case_errors++;
        }

        /* Drain output stream and check AXI-Stream sidebands */
        std::vector<VerifPacket> act_pkts;
        while (!m_axis_events.empty()) {
            axis_evt3_event_t pkt = m_axis_events.read();
            uint64_t tdata = static_cast<uint64_t>(pkt.data.to_uint64());
            uint32_t tuser = static_cast<uint32_t>(pkt.user.to_uint());
            uint32_t tlast = static_cast<uint32_t>(pkt.last.to_uint());
            uint32_t tkeep = static_cast<uint32_t>(pkt.keep.to_uint());
            uint32_t tstrb = static_cast<uint32_t>(pkt.strb.to_uint());

            if (tkeep != 0xFFu || tstrb != 0xFFu) {
                if (case_errors < 10) {
                    std::cerr << "  [FAIL] " << cname << " pkt[" << act_pkts.size()
                              << "]: TKEEP=0x" << std::hex << tkeep
                              << " TSTRB=0x" << tstrb
                              << " (expected 0xFF/0xFF)" << std::dec << std::endl;
                }
                case_errors++;
            }

            VerifPacket vp;
            vp.tdata = tdata;
            vp.meta  = ((tuser & 1u) << EVT3_VERIF_TUSER_BIT) | ((tlast & 1u) << EVT3_VERIF_TLAST_BIT);
            act_pkts.push_back(vp);
        }

        /* Dump actual binary packets and meta for independent Verification Agent */
        std::string act_bin_path  = dumps_dir + "/" + cname + "_actual.bin";
        std::string act_meta_path = dumps_dir + "/" + cname + "_actual_meta.txt";
        if (!dump_actual_packets(act_bin_path, act_pkts)) {
            case_errors++;
        }
        {
            std::ofstream mofs(act_meta_path.c_str(), std::ios::trunc);
            if (!mofs.is_open()) {
                std::cerr << "[ERROR] Cannot write actual meta file: " << act_meta_path << std::endl;
                case_errors++;
            } else {
                mofs << "case_name=" << cname << "\n";
                mofs << "num_words=" << in_words.size() << "\n";
                mofs << "flags=" << flags << "\n";
                mofs << "words_consumed=" << act_words_consumed << "\n";
                mofs << "events_emitted=" << act_events_emitted << "\n";
                mofs << "ignored_words=" << act_ignored_words << "\n";
                mofs << "wrap_count=" << act_wrap_count << "\n";
                mofs << "status=" << act_status << "\n";
                mofs << "packets_emitted=" << act_pkts.size() << "\n";
            }
        }

        /* Compare all 5 telemetry outputs */
        if (act_words_consumed != exp_words_consumed) {
            std::cerr << "  [FAIL] " << cname << ": words_consumed_o=" << act_words_consumed
                      << " != expected=" << exp_words_consumed << std::endl;
            case_errors++;
        }
        if (act_events_emitted != exp_events_emitted) {
            std::cerr << "  [FAIL] " << cname << ": events_emitted_o=" << act_events_emitted
                      << " != expected=" << exp_events_emitted << std::endl;
            case_errors++;
        }
        if (act_ignored_words != exp_ignored_words) {
            std::cerr << "  [FAIL] " << cname << ": ignored_words_o=" << act_ignored_words
                      << " != expected=" << exp_ignored_words << std::endl;
            case_errors++;
        }
        if (act_wrap_count != exp_wrap_count) {
            std::cerr << "  [FAIL] " << cname << ": wrap_count_o=" << act_wrap_count
                      << " != expected=" << exp_wrap_count << std::endl;
            case_errors++;
        }
        if (act_status != exp_status) {
            std::cerr << "  [FAIL] " << cname << ": status_o=" << act_status
                      << " != expected=" << exp_status << std::endl;
            case_errors++;
        }

        /* Compare packet count and every packet bit-exact */
        size_t expected_pkt_from_telem = static_cast<size_t>(act_events_emitted) +
                                         (((act_status & EVT3_STATUS_END_EMITTED) != 0u) ? 1u : 0u);
        if (act_pkts.size() != expected_pkt_from_telem) {
            std::cerr << "  [FAIL] " << cname << ": actual stream length=" << act_pkts.size()
                      << " != events_emitted + end_pkt (" << expected_pkt_from_telem << ")" << std::endl;
            case_errors++;
        }
        if (act_pkts.size() != exp_pkts.size()) {
            std::cerr << "  [FAIL] " << cname << ": actual stream length=" << act_pkts.size()
                      << " != expected=" << exp_pkts.size() << std::endl;
            case_errors++;
        }

        size_t cmp_len = (act_pkts.size() < exp_pkts.size()) ? act_pkts.size() : exp_pkts.size();
        int pkt_mismatches = 0;
        for (size_t k = 0; k < cmp_len; ++k) {
            if (act_pkts[k].tdata != exp_pkts[k].tdata || act_pkts[k].meta != exp_pkts[k].meta) {
                if (pkt_mismatches < 10) {
                    std::cerr << "  [FAIL] " << cname << " pkt[" << k << "]: "
                              << "actual=(tdata=0x" << std::hex << std::setw(16) << std::setfill('0') << act_pkts[k].tdata
                              << ", tuser=" << ((act_pkts[k].meta >> EVT3_VERIF_TUSER_BIT) & 1u)
                              << ", tlast=" << ((act_pkts[k].meta >> EVT3_VERIF_TLAST_BIT) & 1u) << ") != "
                              << "expected=(tdata=0x" << std::setw(16) << std::setfill('0') << exp_pkts[k].tdata
                              << ", tuser=" << ((exp_pkts[k].meta >> EVT3_VERIF_TUSER_BIT) & 1u)
                              << ", tlast=" << ((exp_pkts[k].meta >> EVT3_VERIF_TLAST_BIT) & 1u) << ")"
                              << std::dec << std::setfill(' ') << std::endl;
                }
                pkt_mismatches++;
                case_errors++;
            }
        }

        if (case_errors == 0) {
            std::cout << "[PASS] " << std::left << std::setw(32) << cname << std::right
                      << " | Words=" << std::setw(5) << act_words_consumed
                      << " EvOut=" << std::setw(5) << act_events_emitted
                      << " Ign=" << std::setw(4) << act_ignored_words
                      << " Wrap=" << std::setw(2) << act_wrap_count
                      << " Pkts=" << std::setw(5) << act_pkts.size()
                      << " Stat=" << act_status << std::endl;
        } else {
            std::cout << "[FAIL] " << cname << " (" << case_errors << " error(s))" << std::endl;
            total_failures++;
        }
    }

    std::cout << "========================================================================" << std::endl;
    if (total_failures == 0) {
        std::cout << "ALL " << case_names.size() << " TEST CASES PASSED 100% BIT-EXACT!" << std::endl;
        return 0;
    } else {
        std::cerr << "FAILED: " << total_failures << " of " << case_names.size() << " test cases failed!" << std::endl;
        return 1;
    }
}
