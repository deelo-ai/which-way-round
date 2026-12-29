// One inner robot of the row, for s9_limits.py: is there a way of moving that costs less than `share` per time step?
//
// All numbers are 64-bit whole numbers.  The robot has just met its neighbour on side s (0 left, 1 right).  Its state is
//   a  age of the news coming from side s, as this robot now holds it,
//   o  age of the same news as its other neighbour holds it (a <= o),
//   b  age of the news coming from the other side; it has just been handed over, so both robots hold it.
// After dt steps it meets the same neighbour again or crosses to the other one.  V starts at 0 and is lowered until
//   V(state) + share * dt <= cost of the drive + price of the meeting + V(next state)     for every possible drive.
// If that comes to an end, no endless sequence of drives costs less than share * time minus a constant.
#include <algorithm>
#include <cstdint>
#include <vector>
using Int = int64_t;
static const Int NEVER = Int(1) << 60;

struct Side {                  // what a meeting on this side costs, tables of size N x N
  const Int *before, *after, *in, *out;
  int in_low, in_high;         // possible ages of the news arriving here, as this robot holds it
  int out_low, out_high;       // possible ages of the news handed over here, as the neighbour holds it
  Int sign;                    // the two partners of a meeting pay the same price with opposite signs
};

// drive[s][has news for the other side][crosses][dt].  Returns the number of rounds needed, or -1.
extern "C" int no_cheaper_motion(int N, const Int* drive, const Int* tables, const int* window, Int share, int rounds) {
  Side side[2];
  for (int s = 0; s < 2; s++) {
    const Int* t = tables + 4 * s * Int(N) * N;
    const int* w = window + 4 * s;
    side[s] = {t, t + Int(N) * N, t + 2 * Int(N) * N, t + 3 * Int(N) * N, w[0], w[1], w[2], w[3], s ? -1 : 1};
  }
  struct Box {
    int a, na, o, no, b, nb;   // lowest value and number of values
    std::vector<Int> V, back, cross;
    size_t at(int o_, int b_, int a_) const { return (size_t(o_ - o) * nb + (b_ - b)) * na + (a_ - a); }
  } box[2];
  for (int s = 0; s < 2; s++) {
    const Side &here = side[s], &there = side[1 - s];
    box[s] = {here.in_low, here.in_high - here.in_low + 1, there.out_low, there.out_high - there.out_low + 1,
              here.out_low, there.in_high - here.out_low + 1, {}, {}, {}};
    size_t size = size_t(box[s].na) * box[s].no * box[s].nb;
    box[s].V.assign(size, 0), box[s].back.resize(size), box[s].cross.resize(size);
  }
  // cheapest meeting on side s: news arriving has age `in`, the neighbour's copy of the other news `out`, ours `ours`
  auto meet = [&](int s, int in, int out, int ours, int o_next) {
    const Side& S = side[s];
    const Box& B = box[s];
    if (in < S.in_low || in > S.in_high || out < S.out_low || out > S.out_high || ours < S.out_low || ours > out) return NEVER;
    if (o_next < B.o || o_next >= B.o + B.no || ours >= B.b + B.nb) return NEVER;
    const Int fixed = S.sign * (S.before[in * N + out] + S.out[out * N + ours]), *v = &B.V[B.at(o_next, ours, B.a)];
    Int best = NEVER;
    for (int now = S.in_low; now <= std::min(in, o_next); now++)
      best = std::min(best, fixed + S.sign * (S.in[in * N + now] - S.after[now * N + ours]) + v[now - B.a]);
    return best;
  };
  for (int round = 1; round <= rounds; round++) {
    bool changed = false;
    for (int s = 0; s < 2; s++) {
      Box& B = box[s];
      for (int o = B.o; o < B.o + B.no; o++)      // the ages at the end of the drive decide what the meeting costs
        for (int b = B.b; b < B.b + B.nb; b++)
          for (int a = B.a; a < B.a + B.na; a++) {
            B.back[B.at(o, b, a)] = a <= o ? meet(s, a, b, b, o) : NEVER;
            B.cross[B.at(o, b, a)] = a <= o ? meet(1 - s, b, o, a, b) : NEVER;
          }
      std::vector<Int> best(B.na);
      for (int o = B.o; o < B.o + B.no; o++)
        for (int b = B.b; b < B.b + B.nb; b++) {
          std::fill(best.begin(), best.end(), NEVER);
          for (int dt = 1; o + dt < B.o + B.no && b + dt < B.b + B.nb && dt < B.na; dt++)
            for (int cross = 0; cross < 2; cross++) {
              const Int* end = &(cross ? B.cross : B.back)[B.at(o + dt, b + dt, B.a)] + dt;
              const int last = std::min(o - B.a, B.na - 1 - dt);
              const Int c = drive[((s * 2 + 1) * 2 + cross) * N + dt] - share * dt;       // with fresher news than over there
              for (int a = 0; a <= last; a++) best[a] = std::min(best[a], c + end[a]);
              if (o - B.a <= last)                                                        // equally old, as far as whole steps tell
                best[o - B.a] = std::min(best[o - B.a], drive[(s * 4 + cross) * N + dt] - share * dt + end[o - B.a]);
            }
          Int* v = &B.V[B.at(o, b, B.a)];
          for (int a = 0; a < B.na; a++)
            if (best[a] < v[a]) v[a] = best[a], changed = true;
        }
    }
    if (!changed) return round;
  }
  return -1;
}
