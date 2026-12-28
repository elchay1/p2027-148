#ifndef BLOCK01_INTERFACE_CONTRACT_H
#define BLOCK01_INTERFACE_CONTRACT_H

#include <stdint.h>

/* ============================================================================
 * Block 01: async_to_sync — Shared Interface Contract (HLS + MicroBlaze + TB)
 * ============================================================================ */

/* Default temporal bin width in microseconds (1 ms = 1000 us) */
#define A2S_DEFAULT_BIN_WIDTH_US 1000u

/* Sensor coordinate limits (Sony IMX636 1280x720) */
#define A2S_SENSOR_WIDTH         1280u
#define A2S_SENSOR_HEIGHT        720u

/* Input 64-bit DDR Event Word Bitfields (evt3-fpga compatible) */
#define A2S_IN_X_SHIFT           0u
#define A2S_IN_X_MASK            0x7FFULL          /* bits [10:0]  (11 bits) */
#define A2S_IN_Y_SHIFT           11u
#define A2S_IN_Y_MASK            0x7FFULL          /* bits [21:11] (11 bits) */
#define A2S_IN_P_SHIFT           22u
#define A2S_IN_P_MASK            0x1ULL            /* bit  [22]    (1 bit)   */
#define A2S_IN_T_SHIFT           23u
#define A2S_IN_T_MASK            0xFFFFFFFFFFULL   /* bits [62:23] (40 bits) */

/* Output 24-bit AXI4-Stream TDATA Bitfields (aoc-fpga v2 compatible) */
#define A2S_OUT_X_SHIFT          0u
#define A2S_OUT_X_MASK           0x7FFu            /* bits [10:0]  (11 bits) */
#define A2S_OUT_Y_SHIFT          11u
#define A2S_OUT_Y_MASK           0x3FFu            /* bits [20:11] (10 bits) */
#define A2S_OUT_P_SHIFT          21u
#define A2S_OUT_P_MASK           0x1u              /* bit  [21]    (1 bit)   */

/* Output packed 32-bit verification record (for TB / Golden Model dumps)
 *   bits [23:0]  = TDATA
 *   bit  [24]    = TUSER[0] (1 = closing/empty tick, 0 = event)
 *   bit  [25]    = TLAST
 *   bits [31:26] = 0
 */
#define A2S_VERIF_TUSER_BIT      24u
#define A2S_VERIF_TLAST_BIT      25u

/* Configuration Flags (AXI-Lite 'flags' register) */
#define A2S_FLAG_AUTO_ORIGIN     (1u << 0)
#define A2S_FLAG_CLOSE_FINAL_BIN (1u << 1)
#define A2S_FLAGS_DEFAULT        (A2S_FLAG_AUTO_ORIGIN | A2S_FLAG_CLOSE_FINAL_BIN)

/* Status Flags (AXI-Lite 'status_o' register) */
#define A2S_STATUS_OK            0u
#define A2S_STATUS_INVALID_CFG   (1u << 0)
#define A2S_STATUS_BEFORE_ORIGIN (1u << 1)
#define A2S_STATUS_OUT_OF_ORDER  (1u << 2)

/* Inline helper to pack a 64-bit DDR event word (host / TB / MicroBlaze) */
static inline uint64_t a2s_pack_ddr_event(uint16_t x, uint16_t y, uint8_t p, uint64_t timestamp_us) {
    return ((uint64_t)(x & 0x7FFu) << A2S_IN_X_SHIFT) |
           ((uint64_t)(y & 0x7FFu) << A2S_IN_Y_SHIFT) |
           ((uint64_t)(p & 0x1u)   << A2S_IN_P_SHIFT) |
           ((timestamp_us & A2S_IN_T_MASK) << A2S_IN_T_SHIFT);
}

/* Inline helper to pack a 32-bit verification word from AXI-Stream beat */
static inline uint32_t a2s_pack_verif_word(uint32_t tdata24, uint8_t tuser, uint8_t tlast) {
    return (tdata24 & 0xFFFFFFu) |
           ((uint32_t)(tuser & 0x1u) << A2S_VERIF_TUSER_BIT) |
           ((uint32_t)(tlast & 0x1u) << A2S_VERIF_TLAST_BIT);
}

#endif /* BLOCK01_INTERFACE_CONTRACT_H */
