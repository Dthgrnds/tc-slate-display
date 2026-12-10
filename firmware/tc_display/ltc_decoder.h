// ltc_decoder.h - hardware-independent LTC biphase-mark decoder.
// Fed with the interval between edges (in Timer1 ticks, 0.5 us).
// Used by tc_display.ino (from the ISR) and by test/ltc_test.cpp (on the host).
#pragma once
#include <stdint.h>

#ifndef LTC_VOLATILE
#define LTC_VOLATILE volatile
#endif

const uint16_t HALF_MAX_TICKS  = 680;   // < this = half bit
const uint16_t NOISE_MIN_TICKS = 300;   // shorter = noise, reset the decoder
const uint16_t NOISE_MAX_TICKS = 1300;  // longer = gap/noise, reset the decoder

// bits[] holds the last 80 bits received. bit 0 = oldest = first bit of the frame
// once the sync word has just arrived. Bit n is in bits[n/8], bit position n%8 (LSB first).
LTC_VOLATILE uint8_t  ltcBits[10];
LTC_VOLATILE bool     ltcHalfPending;
LTC_VOLATILE uint8_t  ltcBitCount;      // bits received since the last reset, saturates at 80
LTC_VOLATILE uint8_t  ltcFrame[8];      // time part of the latest valid frame (bytes 0..7)
LTC_VOLATILE bool     ltcFrameReady;
LTC_VOLATILE uint32_t ltcFrameCount;

// Clapper freeze: set ltcFreezeArmed at the clap. LTC frame N is sent during frame N and
// completes (sync word) at its end, so the next complete frame is the frame of the clap.
// It is copied to ltcFrozen and ltcFrozenReady is set.
LTC_VOLATILE bool     ltcFreezeArmed;
LTC_VOLATILE uint8_t  ltcFrozen[8];
LTC_VOLATILE bool     ltcFrozenReady;

static inline void ltcShiftInBit(uint8_t b) {
  // Shift the whole 80-bit buffer one step towards bit 0 and put the new bit at bit 79.
  uint8_t carry = b ? 0x80 : 0x00;
  for (int8_t i = 9; i >= 0; i--) {
    uint8_t nextCarry = (ltcBits[i] & 0x01) ? 0x80 : 0x00;
    ltcBits[i] = (ltcBits[i] >> 1) | carry;
    carry = nextCarry;
  }
  if (ltcBitCount < 80) ltcBitCount++;
  // Sync word: bits 64..79 = 0011 1111 1111 1101 -> bits[8] = 0xFC, bits[9] = 0xBF
  // Only accept if all 80 bits arrived without a reset, otherwise the start of the
  // frame is leftover data (power-on, noise, decoding started mid-frame).
  if (ltcBitCount >= 80 && ltcBits[8] == 0xFC && ltcBits[9] == 0xBF) {
    for (uint8_t i = 0; i < 8; i++) ltcFrame[i] = ltcBits[i];
    ltcFrameReady = true;
    ltcFrameCount++;
    if (ltcFreezeArmed) {
      for (uint8_t i = 0; i < 8; i++) ltcFrozen[i] = ltcFrame[i];
      ltcFreezeArmed = false;
      ltcFrozenReady = true;
    }
  }
}

// Call once per edge with the time since the previous edge.
static inline void ltcOnEdge(uint16_t d) {
  if (d < NOISE_MIN_TICKS || d > NOISE_MAX_TICKS) {
    ltcHalfPending = false;
    ltcBitCount = 0;
    return;
  }
  if (d < HALF_MAX_TICKS) {
    if (ltcHalfPending) { ltcHalfPending = false; ltcShiftInBit(1); }
    else                { ltcHalfPending = true; }
  } else {
    if (ltcHalfPending) { ltcHalfPending = false; ltcBitCount = 0; }   // out of phase, resync
    else                { ltcShiftInBit(0); }
  }
}

struct LtcTime { uint8_t hh, mm, ss, ff; bool drop; };

// Decodes the BCD fields. Returns false if a value cannot be timecode.
static inline bool ltcDecode(const uint8_t f[8], LtcTime &t) {
  t.ff = (f[0] & 0x0F) + 10 * (f[1] & 0x03);
  t.ss = (f[2] & 0x0F) + 10 * (f[3] & 0x07);
  t.mm = (f[4] & 0x0F) + 10 * (f[5] & 0x07);
  t.hh = (f[6] & 0x0F) + 10 * (f[7] & 0x03);
  t.drop = f[1] & 0x04;                 // bit 10 = drop frame flag
  return t.ff < 30 && t.ss < 60 && t.mm < 60 && t.hh < 24;
}
