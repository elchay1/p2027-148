#ifndef EVT3_DECODER_DRIVER_H
#define EVT3_DECODER_DRIVER_H

#include <stdint.h>
#include "../01_spec/interface_contract.h"

#ifdef __cplusplus
extern "C" {
#endif

/* ============================================================================
 * AXI4-Lite Register Offsets (matches Vivado-generated xevt3_decoder_hw.h)
 * Recommended Base Address in Matan's MicroBlaze Map: 0xA0010000 (64 KiB)
 * ============================================================================ */
#define EVT3_REG_AP_CTRL         0x00u
#define EVT3_REG_GIE             0x04u
#define EVT3_REG_IER             0x08u
#define EVT3_REG_ISR             0x0Cu
#define EVT3_REG_FLAGS           0x10u
#define EVT3_REG_WORDS_CONSUMED  0x18u
#define EVT3_REG_EVENTS_EMITTED  0x28u
#define EVT3_REG_IGNORED_WORDS   0x38u
#define EVT3_REG_WRAP_COUNT      0x48u
#define EVT3_REG_STATUS          0x58u

/* AP_CTRL Bits */
#define EVT3_CTRL_AP_START       (1u << 0)
#define EVT3_CTRL_AP_DONE        (1u << 1) /* Clear-on-Read */
#define EVT3_CTRL_AP_IDLE        (1u << 2)
#define EVT3_CTRL_AP_READY       (1u << 3) /* Clear-on-Read */
#define EVT3_CTRL_AUTO_RESTART   (1u << 7)

typedef struct {
    uintptr_t base_addr;
} evt3_dev_t;

typedef struct {
    uint32_t words_consumed;
    uint32_t events_emitted;
    uint32_t ignored_words;
    uint32_t wrap_count;
    uint32_t status;
} evt3_telemetry_t;

/* Initialize driver handle with AXI4-Lite base address (e.g., 0xA0010000) */
void evt3_init(evt3_dev_t *dev, uintptr_t base_addr);

/* Check if IP is idle */
int evt3_is_idle(const evt3_dev_t *dev);

/* Enable/disable ap_done interrupt on IP IRQ line */
void evt3_irq_enable(const evt3_dev_t *dev, int enable);

/* Acknowledge (clear) ap_done interrupt in ISR */
void evt3_irq_ack(const evt3_dev_t *dev);

/* Start decoding a DMA chunk:
 *   - First chunk of recording: flags = EVT3_FLAG_RESET_STATE | EVT3_FLAG_EMIT_END_PKT (or EVT3_FLAG_RESET_STATE for seamless stream)
 *   - Subsequent DMA chunks:    flags = EVT3_FLAG_EMIT_END_PKT (or 0u for seamless stream) -> preserves decoder state!
 * Note: Start evt3_decoder BEFORE triggering AXI DMA MM2S transfer. */
void evt3_start(const evt3_dev_t *dev, uint32_t flags);

/* Poll ap_done (or timeout) and read back all 5 telemetry registers.
 * Returns 0 on success, -1 on timeout. */
int evt3_wait_done(const evt3_dev_t *dev, evt3_telemetry_t *out, uint32_t timeout_polls);

#ifdef __cplusplus
}
#endif

#endif /* EVT3_DECODER_DRIVER_H */
