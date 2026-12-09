// tc_display.ino - LTC (SMPTE timecode) reader and display for a film slate.
//
// Hardware: Arduino Nano (ATmega328P, 16 MHz)
//   D8  (ICP1)  <- LTC_DIG, comparator output (LM393 with pull-up)
//   D11 (MOSI)  -> DISP_DIN
//   D13 (SCK)   -> DISP_CLK
//   D10         -> DISP_CS
//   A0          <- BRIGHT, potentiometer wiper (0..5 V)
// Display: 2x FC-16 4-in-1 MAX7219 modules in a chain = 8 modules, 64x8 px.
//
// Decoding: Timer1 input capture, prescaler 8 -> 0.5 us per tick.
// Every edge toggles ICES1, so both edges are captured.
// Biphase mark: a short interval (half bit) twice in a row = 1, one long = 0.
//   24 fps: bit 1042 ticks, half bit 521 ticks
//   30 fps: bit  833 ticks, half bit 417 ticks
//   Threshold 680 ticks lies between the longest half bit and the shortest whole bit.
//
// SPI to the MAX7219 does not disable interrupts, so the decoder keeps running while
// the display updates. Do not use WS2812/NeoPixel: it disables interrupts.

#include <MD_MAX72xx.h>
#include <SPI.h>
#include "ltc_decoder.h"

// ---- Configuration ----------------------------------------------------------
#define HARDWARE_TYPE   MD_MAX72XX::FC16_HW
#define MAX_DEVICES     8
#define PIN_CS          10
#define PIN_BRIGHT      A0

const uint32_t NO_TC_TIMEOUT_MS = 500;

MD_MAX72XX mx = MD_MAX72XX(HARDWARE_TYPE, PIN_CS, MAX_DEVICES);

static uint16_t lastCapture;

ISR(TIMER1_CAPT_vect) {
  uint16_t now = ICR1;
  TCCR1B ^= _BV(ICES1);                 // capture the opposite edge next
  uint16_t d = now - lastCapture;       // uint16 wraps correctly
  lastCapture = now;
  ltcOnEdge(d);
}

static void timerSetup() {
  noInterrupts();
  TCCR1A = 0;
  TCCR1B = _BV(ICNC1) | _BV(CS11);      // noise canceler, prescaler 8, rising edge first
  TCCR1C = 0;
  TIFR1  = _BV(ICF1);                   // clear any pending flag
  TIMSK1 = _BV(ICIE1);                  // input capture interrupt
  interrupts();
}

// ---- Display ------------------------------------------------------------------
static char shown[16] = "";

static void drawText(const char *s) {
  if (strcmp(s, shown) == 0) return;
  strncpy(shown, s, sizeof(shown) - 1);

  uint8_t buf[8];
  // Total width so the text can be centred.
  uint16_t total = 0;
  for (const char *p = s; *p; p++) total += mx.getChar(*p, sizeof(buf), buf) + 1;
  if (total) total--;                   // no gap after the last character

  int16_t cols = mx.getColumnCount();
  int16_t col  = cols - 1 - (cols > (int16_t)total ? (cols - total) / 2 : 0);

  mx.control(MD_MAX72XX::UPDATE, MD_MAX72XX::OFF);
  mx.clear();
  for (const char *p = s; *p && col >= 0; p++) {
    uint8_t w = mx.setChar(col, *p);
    col -= w + 1;
  }
  mx.control(MD_MAX72XX::UPDATE, MD_MAX72XX::ON);
}

static uint8_t brightness = 0xFF;

static void updateBrightness() {
  uint8_t b = analogRead(PIN_BRIGHT) >> 6;   // 0..1023 -> 0..15
  if (b != brightness) {
    brightness = b;
    mx.control(MD_MAX72XX::INTENSITY, b);
  }
}

// ---- Main -----------------------------------------------------------------------
static uint32_t lastFrameMs = 0;
static bool haveTc = false;

void setup() {
  mx.begin();
  updateBrightness();
  drawText("NO TC");
  timerSetup();
}

void loop() {
  uint8_t f[8];
  bool got = false;

  noInterrupts();
  if (ltcFrameReady) {
    for (uint8_t i = 0; i < 8; i++) f[i] = ltcFrame[i];
    ltcFrameReady = false;
    got = true;
  }
  interrupts();

  uint32_t now = millis();

  if (got) {
    LtcTime t;
    // Reject BCD values that cannot be timecode (noise that happened to look like sync).
    if (ltcDecode(f, t)) {
      char txt[16];
      snprintf(txt, sizeof(txt), "%02u:%02u:%02u%c%02u", t.hh, t.mm, t.ss, t.drop ? ';' : ':', t.ff);
      drawText(txt);
      lastFrameMs = now;
      haveTc = true;
    }
  }

  if (haveTc && now - lastFrameMs > NO_TC_TIMEOUT_MS) {
    haveTc = false;
    drawText("NO TC");
  }

  static uint32_t lastPot = 0;
  if (now - lastPot > 100) {
    lastPot = now;
    updateBrightness();
  }
}
