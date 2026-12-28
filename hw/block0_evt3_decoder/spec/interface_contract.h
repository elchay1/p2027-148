#ifndef BLOCK00_EVT3_INTERFACE_CONTRACT_H
#define BLOCK00_EVT3_INTERFACE_CONTRACT_H

#include <stdint.h>

/* ============================================================================
 * Block 00: evt3_decoder — Shared Interface Contract (HLS + MicroBlaze + TB)
 * ============================================================================ */

/* EVT3 4-bit Word Types (TDATA[15:12]) */
#define EVT3_TYPE_ADDR_Y         0x0u
#define EVT3_TYPE_ADDR_X         0x2u
#define EVT3_TYPE_VECT_BASE_X    0x3u
#define EVT3_TYPE_VECT_12        0x4u
#define EVT3_TYPE_VECT_8         0x5u
#define EVT3_TYPE_TIME_LOW       0x6u
#define EVT3_TYPE_TIME_HIGH      0x8u

/* Timestamp Constants (40-bit unsigned arithmetic) */
#define EVT3_TIME_LOW_MOD        4096ULL
#define EVT3_TIME_FULL_MOD       16777216ULL       /* 2^24 us = 16.777216 s */
#define EVT3_TIME_40BIT_MASK     0xFFFFFFFFFFULL

/* Output 64-bit Event Word Bitfields (identical to Block 01 async_to_sync DDR input) */
#define EVT3_OUT_X_SHIFT         0u
#define EVT3_OUT_X_MASK          0x7FFULL          /* bits [10:0]  (11 bits) */
#define EVT3_OUT_Y_SHIFT         11u
#define EVT3_OUT_Y_MASK          0x7FFULL          /* bits [21:11] (11 bits) */
#define EVT3_OUT_P_SHIFT         22u
#define EVT3_OUT_P_MASK          0x1ULL            /* bit  [22]    (1 bit)   */
#define EVT3_OUT_T_SHIFT         23u
#define EVT3_OUT_T_MASK          0xFFFFFFFFFFULL   /* bits [62:23] (40 bits) */

/* Configuration Flags (AXI-Lite 'flags' register) */
#define EVT3_FLAG_RESET_STATE    (1u << 0)
#define EVT3_FLAG_EMIT_END_PKT   (1u << 1)
#define EVT3_FLAGS_FIRST_CHUNK   (EVT3_FLAG_RESET_STATE | EVT3_FLAG_EMIT_END_PKT)
#define EVT3_FLAGS_NEXT_CHUNK    (EVT3_FLAG_EMIT_END_PKT)
#define EVT3_FLAGS_STREAM_CONT   (0u)

/* Status Flags (AXI-Lite 'status_o' register) */
#define EVT3_STATUS_SHIFT_VALID  (1u << 0)
#define EVT3_STATUS_WRAP_SEEN    (1u << 1)
#define EVT3_STATUS_END_EMITTED  (1u << 2)

/* Verification binary record (12 bytes per output packet: uint64 data + uint32 meta)
 *   meta bit 0 = TUSER[0] (1 = end packet, 0 = normal event)
 *   meta bit 1 = TLAST
 *   meta bits 31:2 = 0
 */
#define EVT3_VERIF_TUSER_BIT     0u
#define EVT3_VERIF_TLAST_BIT     1u

/* Inline helper to pack a 64-bit event word */
static inline uint64_t evt3_pack_event64(uint16_t x, uint16_t y, uint8_t p, uint64_t t_us) {
    return ((uint64_t)(x & 0x7FFu) << EVT3_OUT_X_SHIFT) |
           ((uint64_t)(y & 0x7FFu) << EVT3_OUT_Y_SHIFT) |
           ((uint64_t)(p & 0x1u)   << EVT3_OUT_P_SHIFT) |
           ((t_us & EVT3_OUT_T_MASK) << EVT3_OUT_T_SHIFT);
}

#endif /* BLOCK00_EVT3_INTERFACE_CONTRACT_H */
