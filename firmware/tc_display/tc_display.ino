// tc_display.ino - LTC (SMPTE timecode) reader and display for a film slate.
//
// Hardware: Arduino Nano (ATmega328P, 16 MHz)
//   D8  (ICP1)  <- LTC_DIG, comparator output (LM393 with pull-up)
//   D11 (MOSI)  -> DISP_DIN
//   D13 (SCK)   -> DISP_CLK
//   D10         -> DISP_CS
//   A0          <- BRIGHT, potentiometer wiper (0..5 V)
//   D2  (INT0)  <- CLAP, U2 DRV5033 Hall switch on the board (open drain, R9 pull-up): LOW = magnet near = clapper closed
// Display: 2x FC-16 4-in-1 MAX7219 modules in a chain = 8 modules, 64x8 px.
//
// Decoding: Timer1 input capture, prescaler 8 -> 0.5 us per tick.
// Every edge toggles ICES1, so both edges are captured.
// Biphase mark: a short interval (half bit) twice in a row = 1, one long = 0.
//   24 fps: bit 1042 ticks, half bit 521 ticks
//   30 fps: bit  833 ticks, half bit 417 ticks
//   Threshold 680 ticks lies between the longest half bit and the shortest whole bit.
//
// Clapper:
//   open                -> display on, live timecode
//   closes (the clap)   -> timecode of the frame of the clap is frozen on the display
//   closed for 5 s      -> display off (MAX7219 shutdown, draws almost nothing)
//   opens again         -> display on, live timecode
// With no sensor connected the pin stays HIGH, so the display is always on.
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
#define PIN_CLAP        2               // INT0

const uint32_t NO_TC_TIMEOUT_MS    = 500;
const uint32_t OFF_AFTER_CLOSED_MS = 5000;  // display off when the clapper stays closed this long
const uint32_t OPEN_DEBOUNCE_MS    = 50;    // must read open this long before counting as opened

MD_MAX72XX mx = MD_MAX72XX(HARDWARE_TYPE, PIN_CS, MAX_DEVICES);

static uint16_t lastCapture;

ISR(TIMER1_CAPT_vect) {
  uint16_t now = ICR1;
  TCCR1B ^= _BV(ICES1);                 // capture the opposite edge next
  uint16_t d = now - lastCapture;       // uint16 wraps correctly
  lastCapture = now;
  ltcOnEdge(d);
}

// The clap: runs within microseconds of the magnet arriving, so the freeze is frame accurate.
static volatile bool     clapClosed;
static volatile uint32_t closedAtMs;

static void onClap() {
  if (clapClosed) return;               // already closed: ignore chatter
  clapClosed = true;
  closedAtMs = millis();
  ltcFrozenReady = false;
  ltcFreezeArmed = true;                // the decoder copies the frame of the clap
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
static bool frozenShown = false;
static bool displayOff = false;

static void showTime(const uint8_t f[8]) {
  LtcTime t;
  ltcDecode(f, t);
  char txt[16];
  snprintf(txt, sizeof(txt), "%02u:%02u:%02u%c%02u", t.hh, t.mm, t.ss, t.drop ? ';' : ':', t.ff);
  drawText(txt);
}

static void setDisplayOff(bool off) {
  if (off == displayOff) return;
  displayOff = off;
  mx.control(MD_MAX72XX::SHUTDOWN, off ? MD_MAX72XX::ON : MD_MAX72XX::OFF);
}

void setup() {
  pinMode(PIN_CLAP, INPUT_PULLUP);      // R9 on the board is the real pull-up
  mx.begin();
  updateBrightness();
  drawText("NO TC");
  if (digitalRead(PIN_CLAP) == LOW) {   // powered on with the clapper closed: off after 5 s
    clapClosed = true;
    closedAtMs = millis();
  }
  attachInterrupt(digitalPinToInterrupt(PIN_CLAP), onClap, FALLING);
  timerSetup();
}

void loop() {
  uint8_t f[8];
  bool got = false, frozen = false, closed;
  uint32_t closedAt;

  noInterrupts();
  if (ltcFrameReady) {
    for (uint8_t i = 0; i < 8; i++) f[i] = ltcFrame[i];
    ltcFrameReady = false;
    got = true;
  }
  uint8_t fz[8];
  if (ltcFrozenReady) {
    for (uint8_t i = 0; i < 8; i++) fz[i] = ltcFrozen[i];
    ltcFrozenReady = false;
    frozen = true;
  }
  closed = clapClosed;
  closedAt = closedAtMs;
  interrupts();

  uint32_t now = millis();
  LtcTime t;

  // Live timecode. Reject BCD values that cannot be timecode (noise that looked like sync).
  if (got && ltcDecode(f, t)) {
    lastFrameMs = now;
    haveTc = true;
    if (!closed) showTime(f);
  }
  if (haveTc && now - lastFrameMs > NO_TC_TIMEOUT_MS) {
    haveTc = false;
    if (!frozenShown) drawText("NO TC");
  }

  // Clapper.
  static uint32_t lastClosedReadMs = 0;
  if (digitalRead(PIN_CLAP) == LOW) lastClosedReadMs = now;

  if (closed) {
    if (frozen) {
      if (ltcDecode(fz, t)) { showTime(fz); frozenShown = true; }
      else ltcFreezeArmed = true;       // that frame was bad: take the next one
    }
    if (now - closedAt >= OFF_AFTER_CLOSED_MS) setDisplayOff(true);
    if (now - lastClosedReadMs > OPEN_DEBOUNCE_MS && now - closedAt > OPEN_DEBOUNCE_MS) {
      noInterrupts();                   // opened again
      clapClosed = false;
      ltcFreezeArmed = false;
      interrupts();
      frozenShown = false;
      setDisplayOff(false);
      if (!haveTc) drawText("NO TC");   // otherwise the next frame redraws within 40 ms
    }
  }

  static uint32_t lastPot = 0;
  if (now - lastPot > 100) {
    lastPot = now;
    updateBrightness();
  }
}
