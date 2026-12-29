/*
 * Project p-2027-148 — Physical Ultra96-V2 On-Board EVB Loopback Runner
 * Runs bare-metal on Zynq UltraScale+ Cortex-A53 #0 (MMU/caches OFF => coherent DDR).
 * Executes 10 consecutive hardware runs through:
 *   DDR (0x10000000, 120,000 B) -> AXI DMA MM2S -> evt3_decoder (Block 00)
 *   -> FIFO -> async_to_sync_stream (Block 01b) -> FIFO -> axis_24u_to_32_packer
 *   -> AXI DMA S2MM -> DDR (0x11000000)
 * Measures exact 100 MHz PL clock cycles via axi_timer_0 (10 ns resolution).
 */
#include <stdint.h>

#define BASE_A2S        0x80000000UL
#define BASE_EVT3       0x80010000UL
#define BASE_TIMER      0x80020000UL
#define BASE_DMA        0x80040000UL

#define DDR_IN_ADDR     0x10000000UL
#define DDR_OUT_ADDR    0x11000000UL
#define DDR_TLM_ADDR    0x12000000UL

#define IN_BYTES        120000U      /* 60,000 x 16-bit real Sony IMX636 EVT3 words */
#define OUT_MAX_BYTES   65536U       /* 16,384 x 32-bit max output buffer */
#define NUM_RUNS        10U

/* AXI DMA Direct Register Mode offsets */
#define DMA_MM2S_DMACR  0x00U
#define DMA_MM2S_DMASR  0x04U
#define DMA_MM2S_SA     0x18U
#define DMA_MM2S_SA_MSB 0x1CU
#define DMA_MM2S_LENGTH 0x28U

#define DMA_S2MM_DMACR  0x30U
#define DMA_S2MM_DMASR  0x34U
#define DMA_S2MM_DA     0x48U
#define DMA_S2MM_DA_MSB 0x4CU
#define DMA_S2MM_LENGTH 0x58U

/* AXI Timer offsets */
#define TMR_TCSR0       0x00U
#define TMR_TLR0        0x04U
#define TMR_TCR0        0x08U

/* Block 00 (evt3_decoder) offsets */
#define EVT3_AP_CTRL        0x00U
#define EVT3_FLAGS          0x10U
#define EVT3_WORDS_CONSUMED 0x18U
#define EVT3_EVENTS_EMITTED 0x28U
#define EVT3_IGNORED_WORDS  0x38U
#define EVT3_WRAP_COUNT     0x48U
#define EVT3_STATUS         0x58U

/* Block 01b (async_to_sync_stream) offsets */
#define A2S_AP_CTRL         0x00U
#define A2S_BIN_WIDTH_US    0x10U
#define A2S_ORIGIN_LO       0x18U
#define A2S_ORIGIN_HI       0x1CU
#define A2S_MIN_BINS        0x24U
#define A2S_FLAGS           0x2CU
#define A2S_EVENTS_EMITTED  0x34U
#define A2S_BINS_EMITTED    0x44U
#define A2S_EMPTY_BINS      0x54U
#define A2S_TOTAL_TOKENS    0x64U
#define A2S_STATUS          0x74U

static inline void wr32(uintptr_t addr, uint32_t val) {
    *(volatile uint32_t *)addr = val;
    __asm__ volatile("dsb sy" ::: "memory");
}

static inline uint32_t rd32(uintptr_t addr) {
    uint32_t v = *(volatile uint32_t *)addr;
    __asm__ volatile("dsb sy" ::: "memory");
    return v;
}

typedef struct {
    uint32_t magic;              /* 0x50323037 ("P207") when done */
    uint32_t num_runs;
    uint32_t s2mm_bytes;
    uint32_t dma_mm2s_sr;
    uint32_t dma_s2mm_sr;
    /* Block 00 telemetry (5 regs) */
    uint32_t b00_words_consumed;
    uint32_t b00_events_emitted;
    uint32_t b00_ignored_words;
    uint32_t b00_wrap_count;
    uint32_t b00_status;
    /* Block 01b telemetry (5 regs) */
    uint32_t b01_events_emitted;
    uint32_t b01_bins_emitted;
    uint32_t b01_empty_bins;
    uint32_t b01_total_tokens;
    uint32_t b01_status;
    /* Exact 100 MHz PL clock cycles per run */
    uint32_t run_cycles[NUM_RUNS];
    uint32_t min_cycles;
    uint32_t max_cycles;
    uint32_t sum_cycles;
    uint32_t error_code;
} evb_telemetry_t;

int main(void) {
    volatile evb_telemetry_t *tlm = (volatile evb_telemetry_t *)DDR_TLM_ADDR;
    tlm->magic = 0x11111111U; /* In-progress marker */
    tlm->num_runs = NUM_RUNS;
    tlm->error_code = 0U;

    uint32_t min_c = 0xFFFFFFFFU;
    uint32_t max_c = 0U;
    uint32_t sum_c = 0U;

    for (uint32_t r = 0U; r < NUM_RUNS; r++) {
        /* 1. Soft-reset AXI DMA MM2S and S2MM */
        wr32(BASE_DMA + DMA_MM2S_DMACR, 0x00000004U);
        wr32(BASE_DMA + DMA_S2MM_DMACR, 0x00000004U);
        while ((rd32(BASE_DMA + DMA_MM2S_DMACR) & 0x4U) != 0U) {}
        while ((rd32(BASE_DMA + DMA_S2MM_DMACR) & 0x4U) != 0U) {}

        /* Clear destination buffer on final run so we verify fresh silicon writes */
        if (r == (NUM_RUNS - 1U)) {
            volatile uint32_t *outp = (volatile uint32_t *)DDR_OUT_ADDR;
            for (uint32_t i = 0U; i < 4096U; i++) {
                outp[i] = 0x00000000U;
            }
            __asm__ volatile("dsb sy" ::: "memory");
        }

        /* 2. Arm AXI DMA S2MM (Destination = 0x11000000) */
        wr32(BASE_DMA + DMA_S2MM_DMACR, 0x00000001U); /* RS=1 */
        wr32(BASE_DMA + DMA_S2MM_DA, (uint32_t)DDR_OUT_ADDR);
        wr32(BASE_DMA + DMA_S2MM_DA_MSB, 0U);
        wr32(BASE_DMA + DMA_S2MM_LENGTH, OUT_MAX_BYTES);

        /* 3. Configure & Start Block 01b (async_to_sync_stream: bin=1000us, flags=3) */
        wr32(BASE_A2S + A2S_BIN_WIDTH_US, 1000U);
        wr32(BASE_A2S + A2S_ORIGIN_LO, 0U);
        wr32(BASE_A2S + A2S_ORIGIN_HI, 0U);
        wr32(BASE_A2S + A2S_MIN_BINS, 0U);
        wr32(BASE_A2S + A2S_FLAGS, 3U);
        wr32(BASE_A2S + A2S_AP_CTRL, 1U); /* ap_start=1 */

        /* 4. Configure & Start Block 00 (evt3_decoder: flags=3) */
        wr32(BASE_EVT3 + EVT3_FLAGS, 3U);
        wr32(BASE_EVT3 + EVT3_AP_CTRL, 1U); /* ap_start=1 */

        /* 5. Reset & Load AXI Timer 0 (Up-counter from 0 @ 100 MHz) */
        wr32(BASE_TIMER + TMR_TLR0, 0U);
        wr32(BASE_TIMER + TMR_TCSR0, 0x00000020U); /* LOAD0=1 */
        wr32(BASE_TIMER + TMR_TCSR0, 0x00000000U); /* Clear LOAD0 */

        /* 6. Arm AXI DMA MM2S (Source = 0x10000000, Length = 120,000 bytes) */
        wr32(BASE_DMA + DMA_MM2S_DMACR, 0x00000001U); /* RS=1 */
        wr32(BASE_DMA + DMA_MM2S_SA, (uint32_t)DDR_IN_ADDR);
        wr32(BASE_DMA + DMA_MM2S_SA_MSB, 0U);

        /* Start hardware cycle counter right as MM2S fires! */
        wr32(BASE_TIMER + TMR_TCSR0, 0x00000080U); /* ENT0=1 */
        wr32(BASE_DMA + DMA_MM2S_LENGTH, IN_BYTES);

        /* 7. Tight-poll S2MM Idle (bit 1) + Block 01b ap_done (bit 1) */
        uint32_t timeout = 50000000U;
        while (((rd32(BASE_DMA + DMA_S2MM_DMASR) & 0x2U) == 0U) && (timeout > 0U)) {
            timeout--;
        }
        uint32_t end_cycles = rd32(BASE_TIMER + TMR_TCR0);
        wr32(BASE_TIMER + TMR_TCSR0, 0x00000000U); /* Stop timer */

        if (timeout == 0U) {
            tlm->error_code = 0xDEAD0001U + r;
            tlm->dma_mm2s_sr = rd32(BASE_DMA + DMA_MM2S_DMASR);
            tlm->dma_s2mm_sr = rd32(BASE_DMA + DMA_S2MM_DMASR);
            tlm->magic = 0xBAD00000U;
            return 1;
        }

        /* Wait briefly for Block 00 & Block 01b ap_idle/ap_done */
        while ((rd32(BASE_A2S + A2S_AP_CTRL) & 0x4U) == 0U) {}
        while ((rd32(BASE_EVT3 + EVT3_AP_CTRL) & 0x4U) == 0U) {}

        tlm->run_cycles[r] = end_cycles;
        if (end_cycles < min_c) min_c = end_cycles;
        if (end_cycles > max_c) max_c = end_cycles;
        sum_c += end_cycles;

        /* Capture telemetry on final run */
        if (r == (NUM_RUNS - 1U)) {
            tlm->s2mm_bytes         = rd32(BASE_DMA + DMA_S2MM_LENGTH);
            tlm->dma_mm2s_sr        = rd32(BASE_DMA + DMA_MM2S_DMASR);
            tlm->dma_s2mm_sr        = rd32(BASE_DMA + DMA_S2MM_DMASR);

            tlm->b00_words_consumed = rd32(BASE_EVT3 + EVT3_WORDS_CONSUMED);
            tlm->b00_events_emitted = rd32(BASE_EVT3 + EVT3_EVENTS_EMITTED);
            tlm->b00_ignored_words  = rd32(BASE_EVT3 + EVT3_IGNORED_WORDS);
            tlm->b00_wrap_count     = rd32(BASE_EVT3 + EVT3_WRAP_COUNT);
            tlm->b00_status         = rd32(BASE_EVT3 + EVT3_STATUS);

            tlm->b01_events_emitted = rd32(BASE_A2S + A2S_EVENTS_EMITTED);
            tlm->b01_bins_emitted   = rd32(BASE_A2S + A2S_BINS_EMITTED);
            tlm->b01_empty_bins     = rd32(BASE_A2S + A2S_EMPTY_BINS);
            tlm->b01_total_tokens   = rd32(BASE_A2S + A2S_TOTAL_TOKENS);
            tlm->b01_status         = rd32(BASE_A2S + A2S_STATUS);
        }
    }

    tlm->min_cycles = min_c;
    tlm->max_cycles = max_c;
    tlm->sum_cycles = sum_c;
    __asm__ volatile("dsb sy" ::: "memory");
    tlm->magic = 0x50323037U; /* "P207" — DONE! */
    return 0;
}
