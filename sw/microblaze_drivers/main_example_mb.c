/* ============================================================================
 * Block 01 (async_to_sync) — MicroBlaze Bare-Metal Example Firmware
 * Matches Matan's Ultra96-V2 Memory Map (Vivado/Vitis 2022.2):
 *   - DDR Shared Base (S_AXI_LPD) : 0x20000000 (512 MB)
 *   - async_to_sync_0 Control     : 0xA0000000 (64 KB)
 *   - axi_timer_0 (100 MHz)       : 0xA0020000 (64 KB)
 *   - microblaze_0_axi_intc       : 0xA0030000 (64 KB)
 * ============================================================================ */

#include <stdint.h>
#include "async_to_sync_driver.h"

#define A2S_BASE_ADDR           0xA0000000u
#define DDR_EVENTS_BUFFER_ADDR  0x28000000ULL /* Dedicated DDR region inside 0x20000000..0x3FFFFFFF */

/* Example: Prepare a synthetic burst with a 10ms empty gap in DDR and run async_to_sync */
int run_async_to_sync_demo(void) {
    a2s_dev_t dev;
    a2s_init(&dev, (uintptr_t)A2S_BASE_ADDR);

    /* 1. Populate sample packed 64-bit events in shared DDR (or point to pre-loaded EVT3 events) */
    volatile uint64_t *ddr_events = (volatile uint64_t *)(uintptr_t)DDR_EVENTS_BUFFER_ADDR;
    ddr_events[0] = a2s_pack_ddr_event(100, 200, 1, 1000ULL);   /* Bin 0 */
    ddr_events[1] = a2s_pack_ddr_event(101, 200, 1, 1250ULL);   /* Bin 0 */
    ddr_events[2] = a2s_pack_ddr_event(102, 201, 0, 12500ULL);  /* Bin 11 -> injects 10 empty ticks! */

    /* 2. Configure Block 01 via AXI4-Lite (0xA0000000) */
    a2s_config_t cfg;
    cfg.events_ddr_phys_addr = DDR_EVENTS_BUFFER_ADDR;
    cfg.num_events           = 3u;
    cfg.bin_width_us         = A2S_DEFAULT_BIN_WIDTH_US; /* 1000 us = 1 ms */
    cfg.origin_time_us       = 0ULL;                     /* Auto-origin from event 0 */
    cfg.min_bins             = 0u;
    cfg.flags                = A2S_FLAGS_DEFAULT;        /* AUTO_ORIGIN | CLOSE_FINAL_BIN */

    /* 3. Launch & wait for completion (or handle asynchronously via INTC IRQ 0) */
    a2s_telemetry_t tel;
    int rc = a2s_run_blocking(&dev, &cfg, &tel, 1000000u);
    if (rc != 0 || tel.status != A2S_STATUS_OK) {
        return -1;
    }

    /* tel.total_tokens is the exact word_count for downstream aoc-fpga v2!
     * Expected here: events=3, bins=12, empty_bins=10, total_tokens=15. */
    return (tel.events_emitted == 3u && tel.empty_bins_emitted == 10u && tel.total_tokens == 15u) ? 0 : -2;
}
