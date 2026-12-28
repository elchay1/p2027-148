#ifndef ASYNC_TO_SYNC_DRIVER_H
#define ASYNC_TO_SYNC_DRIVER_H

#include <stdint.h>
#include "../01_spec/interface_contract.h"

#ifdef __cplusplus
extern "C" {
#endif

/* ============================================================================
 * AXI4-Lite Register Offsets (matches Vivado-generated xasync_to_sync_hw.h)
 * ============================================================================ */
#define A2S_REG_AP_CTRL            0x00u
#define A2S_REG_GIE                0x04u
#define A2S_REG_IER                0x08u
#define A2S_REG_ISR                0x0Cu
#define A2S_REG_EVENTS_DDR_LO      0x10u
#define A2S_REG_EVENTS_DDR_HI      0x14u
#define A2S_REG_NUM_EVENTS         0x1Cu
#define A2S_REG_BIN_WIDTH_US       0x24u
#define A2S_REG_ORIGIN_TIME_LO     0x2Cu
#define A2S_REG_ORIGIN_TIME_HI     0x30u
#define A2S_REG_MIN_BINS           0x38u
#define A2S_REG_FLAGS              0x40u
#define A2S_REG_EVENTS_EMITTED     0x48u
#define A2S_REG_BINS_EMITTED       0x58u
#define A2S_REG_EMPTY_BINS_EMITTED 0x68u
#define A2S_REG_TOTAL_TOKENS       0x78u
#define A2S_REG_STATUS             0x88u

/* AP_CTRL Bits */
#define A2S_CTRL_AP_START          (1u << 0)
#define A2S_CTRL_AP_DONE           (1u << 1) /* Clear-on-Read */
#define A2S_CTRL_AP_IDLE           (1u << 2)
#define A2S_CTRL_AP_READY          (1u << 3) /* Clear-on-Read */
#define A2S_CTRL_AUTO_RESTART      (1u << 7)

typedef struct {
    uintptr_t base_addr;
} a2s_dev_t;

typedef struct {
    uint64_t events_ddr_phys_addr;
    uint32_t num_events;
    uint32_t bin_width_us;
    uint64_t origin_time_us;
    uint32_t min_bins;
    uint32_t flags;
} a2s_config_t;

typedef struct {
    uint32_t events_emitted;
    uint32_t bins_emitted;
    uint32_t empty_bins_emitted;
    uint32_t total_tokens;
    uint32_t status;
} a2s_telemetry_t;

/* Initialize driver handle with AXI4-Lite base address (e.g., XPAR_ASYNC_TO_SYNC_0_S_AXI_CONTROL_BASEADDR) */
void a2s_init(a2s_dev_t *dev, uintptr_t base_addr);

/* Check if IP is idle */
int a2s_is_idle(const a2s_dev_t *dev);

/* Enable/disable ap_done interrupt on IP IRQ line */
void a2s_irq_enable(const a2s_dev_t *dev, int enable);

/* Acknowledge (clear) ap_done interrupt in ISR */
void a2s_irq_ack(const a2s_dev_t *dev);

/* Program configuration registers and assert ap_start (non-blocking) */
void a2s_start(const a2s_dev_t *dev, const a2s_config_t *cfg);

/* Poll ap_done (or timeout) and read back all 5 telemetry registers.
 * Returns 0 on success, -1 on timeout. */
int a2s_wait_done(const a2s_dev_t *dev, a2s_telemetry_t *out, uint32_t timeout_polls);

/* Convenience blocking call: start + wait_done */
int a2s_run_blocking(const a2s_dev_t *dev, const a2s_config_t *cfg,
                     a2s_telemetry_t *out, uint32_t timeout_polls);

#ifdef __cplusplus
}
#endif

#endif /* ASYNC_TO_SYNC_DRIVER_H */
