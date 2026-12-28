#include "async_to_sync_driver.h"

/* Bare-metal volatile MMIO accessors (compatible with MicroBlaze / Xilinx xil_io.h) */
static inline void a2s_write32(uintptr_t base, uint32_t offset, uint32_t val) {
    *(volatile uint32_t *)(base + offset) = val;
}

static inline uint32_t a2s_read32(uintptr_t base, uint32_t offset) {
    return *(volatile uint32_t *)(base + offset);
}

void a2s_init(a2s_dev_t *dev, uintptr_t base_addr) {
    dev->base_addr = base_addr;
}

int a2s_is_idle(const a2s_dev_t *dev) {
    return (a2s_read32(dev->base_addr, A2S_REG_AP_CTRL) & A2S_CTRL_AP_IDLE) != 0u;
}

void a2s_irq_enable(const a2s_dev_t *dev, int enable) {
    if (enable) {
        a2s_write32(dev->base_addr, A2S_REG_IER, 0x1u);
        a2s_write32(dev->base_addr, A2S_REG_GIE, 0x1u);
    } else {
        a2s_write32(dev->base_addr, A2S_REG_GIE, 0x0u);
        a2s_write32(dev->base_addr, A2S_REG_IER, 0x0u);
    }
}

void a2s_irq_ack(const a2s_dev_t *dev) {
    /* ISR is Toggle-on-Write (TOW): writing 1 to bit 0 clears ap_done IRQ */
    a2s_write32(dev->base_addr, A2S_REG_ISR, 0x1u);
}

void a2s_start(const a2s_dev_t *dev, const a2s_config_t *cfg) {
    uintptr_t b = dev->base_addr;

    a2s_write32(b, A2S_REG_EVENTS_DDR_LO,  (uint32_t)(cfg->events_ddr_phys_addr & 0xFFFFFFFFULL));
    a2s_write32(b, A2S_REG_EVENTS_DDR_HI,  (uint32_t)(cfg->events_ddr_phys_addr >> 32));
    a2s_write32(b, A2S_REG_NUM_EVENTS,     cfg->num_events);
    a2s_write32(b, A2S_REG_BIN_WIDTH_US,   cfg->bin_width_us);
    a2s_write32(b, A2S_REG_ORIGIN_TIME_LO, (uint32_t)(cfg->origin_time_us & 0xFFFFFFFFULL));
    a2s_write32(b, A2S_REG_ORIGIN_TIME_HI, (uint32_t)(cfg->origin_time_us >> 32));
    a2s_write32(b, A2S_REG_MIN_BINS,       cfg->min_bins);
    a2s_write32(b, A2S_REG_FLAGS,          cfg->flags);

    /* Assert ap_start (bit 0) */
    a2s_write32(b, A2S_REG_AP_CTRL, A2S_CTRL_AP_START);
}

int a2s_wait_done(const a2s_dev_t *dev, a2s_telemetry_t *out, uint32_t timeout_polls) {
    uintptr_t b = dev->base_addr;
    uint32_t polls = 0u;

    while (1) {
        uint32_t ctrl = a2s_read32(b, A2S_REG_AP_CTRL);
        if ((ctrl & A2S_CTRL_AP_DONE) != 0u) {
            break;
        }
        if (timeout_polls != 0u && (++polls >= timeout_polls)) {
            return -1;
        }
    }

    if (out != (a2s_telemetry_t *)0) {
        out->events_emitted     = a2s_read32(b, A2S_REG_EVENTS_EMITTED);
        out->bins_emitted       = a2s_read32(b, A2S_REG_BINS_EMITTED);
        out->empty_bins_emitted = a2s_read32(b, A2S_REG_EMPTY_BINS_EMITTED);
        out->total_tokens       = a2s_read32(b, A2S_REG_TOTAL_TOKENS);
        out->status             = a2s_read32(b, A2S_REG_STATUS);
    }

    return 0;
}

int a2s_run_blocking(const a2s_dev_t *dev, const a2s_config_t *cfg,
                     a2s_telemetry_t *out, uint32_t timeout_polls) {
    a2s_start(dev, cfg);
    return a2s_wait_done(dev, out, timeout_polls);
}
