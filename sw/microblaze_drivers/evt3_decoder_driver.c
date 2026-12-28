#include "evt3_decoder_driver.h"

/* Bare-metal volatile MMIO accessors (MicroBlaze / Xilinx xil_io.h compatible) */
static inline void evt3_write32(uintptr_t base, uint32_t offset, uint32_t val) {
    *(volatile uint32_t *)(base + offset) = val;
}

static inline uint32_t evt3_read32(uintptr_t base, uint32_t offset) {
    return *(volatile uint32_t *)(base + offset);
}

void evt3_init(evt3_dev_t *dev, uintptr_t base_addr) {
    dev->base_addr = base_addr;
}

int evt3_is_idle(const evt3_dev_t *dev) {
    return (evt3_read32(dev->base_addr, EVT3_REG_AP_CTRL) & EVT3_CTRL_AP_IDLE) != 0u;
}

void evt3_irq_enable(const evt3_dev_t *dev, int enable) {
    if (enable) {
        evt3_write32(dev->base_addr, EVT3_REG_IER, 0x1u);
        evt3_write32(dev->base_addr, EVT3_REG_GIE, 0x1u);
    } else {
        evt3_write32(dev->base_addr, EVT3_REG_GIE, 0x0u);
        evt3_write32(dev->base_addr, EVT3_REG_IER, 0x0u);
    }
}

void evt3_irq_ack(const evt3_dev_t *dev) {
    /* ISR is Toggle-on-Write (TOW): writing 1 to bit 0 clears ap_done IRQ */
    evt3_write32(dev->base_addr, EVT3_REG_ISR, 0x1u);
}

void evt3_start(const evt3_dev_t *dev, uint32_t flags) {
    evt3_write32(dev->base_addr, EVT3_REG_FLAGS, flags);
    evt3_write32(dev->base_addr, EVT3_REG_AP_CTRL, EVT3_CTRL_AP_START);
}

int evt3_wait_done(const evt3_dev_t *dev, evt3_telemetry_t *out, uint32_t timeout_polls) {
    uintptr_t b = dev->base_addr;
    uint32_t polls = 0u;

    while (1) {
        uint32_t ctrl = evt3_read32(b, EVT3_REG_AP_CTRL);
        if ((ctrl & EVT3_CTRL_AP_DONE) != 0u) {
            break;
        }
        if (timeout_polls != 0u && (++polls >= timeout_polls)) {
            return -1;
        }
    }

    if (out != (evt3_telemetry_t *)0) {
        out->words_consumed = evt3_read32(b, EVT3_REG_WORDS_CONSUMED);
        out->events_emitted = evt3_read32(b, EVT3_REG_EVENTS_EMITTED);
        out->ignored_words  = evt3_read32(b, EVT3_REG_IGNORED_WORDS);
        out->wrap_count     = evt3_read32(b, EVT3_REG_WRAP_COUNT);
        out->status         = evt3_read32(b, EVT3_REG_STATUS);
    }

    return 0;
}
