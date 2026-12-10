// Host test for ltc_decoder.h: encodes LTC frames as edge intervals and checks the decoded time.
// Build and run: c++ -std=c++17 -O1 -o /tmp/ltc_test ltc_test.cpp && /tmp/ltc_test
#define LTC_VOLATILE
#include "../tc_display/ltc_decoder.h"
#include <cstdio>
#include <cstdlib>
#include <random>
#include <vector>

static std::mt19937 rng(12345);

// Builds the 80 bits of a frame (index 0 = first bit sent).
static std::vector<int> frameBits(int hh, int mm, int ss, int ff, bool drop, uint32_t userBits) {
  std::vector<int> b(80, 0);
  auto put = [&](int pos, int n, int v) { for (int i = 0; i < n; i++) b[pos + i] = (v >> i) & 1; };
  put(0, 4, ff % 10);  put(8, 2, ff / 10);  b[10] = drop;
  put(16, 4, ss % 10); put(24, 3, ss / 10);
  put(32, 4, mm % 10); put(40, 3, mm / 10);
  put(48, 4, hh % 10); put(56, 2, hh / 10);
  const int ubPos[8] = {4, 12, 20, 28, 36, 44, 52, 60};
  for (int i = 0; i < 8; i++) put(ubPos[i], 4, (userBits >> (4 * i)) & 0xF);
  const char *sync = "0011111111111101";
  for (int i = 0; i < 16; i++) b[64 + i] = sync[i] - '0';
  return b;
}

// Biphase mark: transition at the start of every bit, plus one in the middle for a 1.
static void encode(const std::vector<int> &bits, double bitTicks, double jitter, std::vector<double> &out) {
  std::uniform_real_distribution<double> j(-jitter, jitter);
  for (int b : bits) {
    if (b) { out.push_back(bitTicks / 2 * (1 + j(rng))); out.push_back(bitTicks / 2 * (1 + j(rng))); }
    else   { out.push_back(bitTicks * (1 + j(rng))); }
  }
}

static int failures = 0;

static void runCase(const char *name, double fps, int fpsInt, bool drop, double speed, double jitter, int startSkip) {
  ltcFrameCount = 0; ltcHalfPending = false; ltcFrameReady = false; ltcBitCount = 0;
  for (auto &x : ltcBits) x = 0;

  double bitTicks = 2e6 / (fps * 80) / speed;   // 0.5 us ticks
  std::uniform_int_distribution<uint32_t> ub;
  int h = 10, m = 59, s = 58, f = fpsInt - 3;
  int ok = 0, bad = 0, frames = 60;
  std::vector<double> edges;
  std::vector<LtcTime> expect;
  for (int n = 0; n < frames; n++) {
    encode(frameBits(h, m, s, f, drop, ub(rng)), bitTicks, jitter, edges);
    expect.push_back({(uint8_t)h, (uint8_t)m, (uint8_t)s, (uint8_t)f, drop});
    if (++f == fpsInt) { f = 0; if (++s == 60) { s = 0; if (++m == 60) { m = 0; h = (h + 1) % 24; } } }
  }
  // Start partway into the stream (random phase); the first frame is then lost.
  // Collect every decoded frame and check they are consecutive and match `expect`.
  size_t edgeIdx = startSkip;
  std::vector<LtcTime> got;
  for (; edgeIdx < edges.size(); edgeIdx++) {
    ltcOnEdge((uint16_t)(edges[edgeIdx] + 0.5));
    if (ltcFrameReady) {
      ltcFrameReady = false;
      LtcTime t;
      if (ltcDecode((const uint8_t *)ltcFrame, t)) got.push_back(t); else bad++;
    }
  }
  // Align: find first decoded frame in expect.
  size_t off = 0;
  if (!got.empty()) {
    for (off = 0; off < expect.size(); off++)
      if (expect[off].hh == got[0].hh && expect[off].mm == got[0].mm && expect[off].ss == got[0].ss && expect[off].ff == got[0].ff) break;
  }
  for (size_t i = 0; i < got.size(); i++) {
    const LtcTime &e = expect[off + i], &g = got[i];
    if (off + i < expect.size() && e.hh == g.hh && e.mm == g.mm && e.ss == g.ss && e.ff == g.ff && e.drop == g.drop) ok++;
    else bad++;
  }
  bool pass = bad == 0 && ok >= frames - 2 && off <= 1;
  if (!pass) failures++;
  printf("%-34s bit=%6.1f ticks  decoded %2d/%d  bad %d  first@%zu  %s\n", name, bitTicks, ok, frames, bad, off, pass ? "PASS" : "FAIL");
}

// Clap in the middle of frame k: the frozen frame must be frame k (not k-1, the last one decoded).
static void runFreeze(double fps, int fpsInt, int clapFrame, double clapAt) {
  ltcFrameCount = 0; ltcHalfPending = false; ltcFrameReady = false; ltcBitCount = 0;
  ltcFreezeArmed = false; ltcFrozenReady = false;
  for (auto &x : ltcBits) x = 0;
  double bitTicks = 2e6 / (fps * 80);
  std::vector<double> edges;
  std::vector<size_t> frameStart;
  int s = 0, f = 0;
  for (int n = 0; n < 40; n++) {
    frameStart.push_back(edges.size());
    encode(frameBits(1, 2, s, f, false, 0), bitTicks, 0.05, edges);
    if (++f == fpsInt) { f = 0; s++; }
  }
  size_t clapEdge = frameStart[clapFrame] + (size_t)((frameStart[clapFrame + 1] - frameStart[clapFrame]) * clapAt);
  for (size_t i = 0; i < edges.size(); i++) {
    if (i == clapEdge) ltcFreezeArmed = true;
    ltcOnEdge((uint16_t)(edges[i] + 0.5));
  }
  LtcTime t;
  bool pass = ltcFrozenReady && ltcDecode((const uint8_t *)ltcFrozen, t) &&
              t.ss == clapFrame / fpsInt && t.ff == clapFrame % fpsInt;
  if (!pass) failures++;
  printf("freeze %2d fps, clap %3.0f%% into frame %2d  got %02u:%02u  %s\n", fpsInt, clapAt * 100, clapFrame,
         ltcFrozenReady ? t.ss : 99, ltcFrozenReady ? t.ff : 99, pass ? "PASS" : "FAIL");
}

int main() {
  runFreeze(25, 25, 20, 0.02);
  runFreeze(25, 25, 20, 0.97);
  runFreeze(30, 30, 31, 0.5);

  runCase("24 fps", 24, 24, false, 1.0, 0.05, 7);
  runCase("25 fps", 25, 25, false, 1.0, 0.05, 3);
  runCase("29.97 fps drop frame", 29.97, 30, true, 1.0, 0.05, 11);
  runCase("30 fps", 30, 30, false, 1.0, 0.05, 0);
  runCase("23.976 fps, 10% jitter", 23.976, 24, false, 1.0, 0.10, 5);
  runCase("30 fps, 10% jitter", 30, 30, false, 1.0, 0.10, 2);
  runCase("24 fps, played 10% slow", 24, 24, false, 0.9, 0.03, 1);
  runCase("30 fps, played 10% fast", 30, 30, false, 1.1, 0.03, 1);

  // Noise only: random intervals must not produce frames (sync + BCD check).
  ltcFrameCount = 0;
  std::uniform_int_distribution<int> nd(100, 2000);
  int noiseFrames = 0;
  for (int i = 0; i < 2000000; i++) {
    ltcOnEdge(nd(rng));
    if (ltcFrameReady) { ltcFrameReady = false; LtcTime t; if (ltcDecode((const uint8_t *)ltcFrame, t)) noiseFrames++; }
  }
  printf("%-34s accepted %d of %u sync matches in 2M random edges\n", "random noise", noiseFrames, ltcFrameCount);

  printf(failures ? "\n%d FAILED\n" : "\nall passed\n", failures);
  return failures ? 1 : 0;
}
