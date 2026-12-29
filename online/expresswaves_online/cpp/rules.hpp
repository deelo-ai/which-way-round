// rules.hpp -- the simple rules: average- and max-consensus as in the IROS paper (Sec. V-C), max-consensus repaired, and playback of a plan.
#pragma once
#include <map>

#include "simulator.hpp"

namespace loops {
// ---------------------------------------------------------------------------------------------------------- the IROS paper's rules
struct Consensus : Controller {
  const bool average;  // else maximum
  explicit Consensus(bool average) : average(average) {}

  double agree(double a, double b) const { return average ? .5 * (a + b) : std::max(a, b); }
  void reset(Simulator& s, int i) override { s.set_speed(i, s.preferred[i]); }
  void contact(Simulator& s, int i, int j) override {
    double v = agree(s.commanded_speed(i), s.commanded_speed(j));
    for (int k : {i, j})
      if (v != s.commanded_speed(k)) s.set_speed(k, v);
    // The rule holds for every pair in range: if a robot changes while still in contact with a third one, that pair updates too.
    for (int round = 0; round < 64; round++) {
      bool changed = false;
      for (int r : {i, j})
        for (int e : s.pairs_of[r]) {
          const auto& p = s.pairs[e];
          if (!p.in) continue;
          double x = s.commanded_speed(p.i), y = s.commanded_speed(p.j);
          if (std::abs(x - y) > 1e-15 * (x + y)) {
            double z = agree(x, y);
            s.set_speed(p.i, z);
            s.set_speed(p.j, z);
            changed = true;
          }
        }
      if (!changed) break;
    }
  }
};

// ----------------------------------------------------------------------------------------------- max-consensus, repaired (ours)
// The strongest simple rule we could build.  Published max-consensus loses teams because two robots can end up equally fast but out of
// phase, and then never meet again.  Four local additions remove most of these cases:
//   spread        robot i enters the agreement with its preferred speed lowered by its own random share, at most `spread` (6 %): no ties
//   trim          whoever was ahead at the last meeting drives slower by half that lead per lap, until they meet again
//   cap           everybody agrees on the smallest top speed heard of, too
//   phase memory  Simulator::phase_memory, held by the robot's own wheel loop: a halted robot returns to its schedule
// Meant for loops with one contact arc per pair.  examples/repaired_consensus.py is the same rule without this simulator.
struct Repaired : Controller {
  double slow = 1;  // everybody drives at this share of the agreed speed
  bool trim = true;
  double spread = .06;
  uint64_t seed = 0;

  void start(Simulator& s) override {
    std::mt19937_64 random(seed + 12345);
    entry.assign(s.n, 1.);
    for (auto& x : entry) x -= spread * std::uniform_real_distribution<>()(random);
    agreed = s.preferred;
    for (int i = 0; i < s.n; i++) agreed[i] *= entry[i];
    cap = s.hi;
    lead.resize(s.n);
    for (int i = 0; i < s.n; i++) drive(s, i);
  }
  void reset(Simulator& s, int i) override {
    agreed[i] = s.preferred[i] * entry[i];
    cap[i] = s.hi[i];
    lead[i].clear();
    drive(s, i);
  }
  void contact(Simulator& s, int i, int j) override {
    if (trim) {
      auto& c = closest(s, i, j);
      double l = wrap(s.phase(i) - c.first) - wrap(s.phase(j) - c.second);
      lead[i][j] = l;
      lead[j][i] = -l;
    }
    std::vector<int> stack{i, j}, linked;  // everybody in touch right now agrees at once
    std::vector<char> seen(s.n, 0);
    seen[i] = seen[j] = 1;
    while (!stack.empty()) {
      int u = stack.back();
      stack.pop_back();
      linked.push_back(u);
      for (int e : s.pairs_of[u])
        if (s.pairs[e].in) {
          int v = s.pairs[e].i ^ s.pairs[e].j ^ u;
          if (!seen[v]) {
            seen[v] = 1;
            stack.push_back(v);
          }
        }
    }
    double fastest = 0, lowest_cap = INF;
    for (int k : linked) {
      fastest = std::max(fastest, agreed[k]);
      lowest_cap = std::min(lowest_cap, cap[k]);
    }
    for (int k : linked) {
      agreed[k] = fastest;
      cap[k] = lowest_cap;
      drive(s, k);
    }
  }

 private:
  std::vector<double> entry, agreed, cap;
  std::vector<std::map<int, double>> lead;                            // laps I was ahead of each neighbour at our last meeting
  std::map<std::pair<int, int>, std::pair<double, double>> closest_;  // phases of closest approach

  static double wrap(double x) { return x - std::round(x); }

  void drive(Simulator& s, int i) {
    double v = slow * std::min(agreed[i], cap[i]), l = 0;
    if (trim)
      for (auto& z : lead[i]) l = std::max(l, z.second);
    v = std::max(s.lo[i], v * (1 - .5 * l));
    if (std::abs(v - s.commanded_speed(i)) > 1e-13) s.set_speed(i, v);
  }

  const std::pair<double, double>& closest(Simulator& s, int i, int j) {  // grid search, refined 13 times
    auto key = std::make_pair(i, j);
    auto it = closest_.find(key);
    if (it != closest_.end()) return it->second;
    double a = 0, b = 0, width = .5, best = INF;
    for (int level = 0; level < 14; level++) {
      int m = level ? 4 : 120;
      double a0 = a, b0 = b;
      for (int p = -m; p <= m; p++)
        for (int q = -m; q <= m; q++) {
          double x, y, X, Y, u = a0 + width * p / m, v = b0 + width * q / m;
          s.path[i].at(u, x, y);
          s.path[j].at(v, X, Y);
          double d = std::hypot(x - X, y - Y);
          if (d < best) {
            best = d;
            a = u;
            b = v;
          }
        }
      width = level ? width / 2.5 : width / 60;
    }
    return closest_[key] = {a, b};
  }
};

// ------------------------------------------------------------------------------------------------------- playback of a plan
// Knots (time, unwrapped phase) per robot, constant speed in between.  period > 0: the knots from index `repeat_from` on repeat for ever.
// Robots aim at the next knot from where they really are.  If that would break a speed limit they give up (or insert) a whole lap;
// if that does not help either they drive at the limit and catch up at later knots.
struct Playback : Controller {
  std::vector<std::vector<double>> time, laps;
  std::vector<double> period;
  std::vector<int> repeat_from;

  void start(Simulator& s) override {
    at.assign(s.n, 0);
    shift_t.assign(s.n, 0);
    shift_p.assign(s.n, 0);
    for (int i = 0; i < s.n; i++) {
      if (time[i].size() < 2) throw std::runtime_error("a plan needs at least two knots per robot");
      if (period[i] > 0)  // begin early enough to cover t = 0
        while (time[i][repeat_from[i]] + shift_t[i] > 0 && time[i][0] + shift_t[i] > 0) {
          shift_t[i] -= period[i];
          shift_p[i] -= laps[i].back() - laps[i][repeat_from[i]];
        }
      while (knot_t(i) <= 0 && step(i)) {
      }
      size_t k = at[i];
      double t0 = time[i][k] + shift_t[i], v = (laps[i][k + 1] - laps[i][k]) / (time[i][k + 1] - time[i][k]);
      s.place(i, laps[i][k] + shift_p[i] + v * (0 - t0));
      s.set_speed(i, v);
      s.set_timer(i, knot_t(i));
    }
  }
  bool holds_schedule(int) const override { return false; }
  void timer(Simulator& s, int i, int) override {
    do {
      if (!step(i)) return;
    } while (knot_t(i) <= s.now() + 1e-12);
    double when = knot_t(i), h = when - s.now(), go = laps[i][at[i] + 1] + shift_p[i] - s.phase(i), lo = s.lo[i], hi = s.hi[i];
    if (go > hi * h * (1 + 1e-9)) {
      double k = std::ceil((go - hi * h) - 1e-9);
      if (go - k >= lo * h) {
        go -= k;
        shift_p[i] -= k;
      }
    } else if (go < lo * h * (1 - 1e-9)) {
      double k = std::ceil((lo * h - go) - 1e-9);
      if (go + k <= hi * h) {
        go += k;
        shift_p[i] += k;
      }
    }
    double v = go / h;
    if (v > hi && v <= hi * (1 + 1e-9)) v = hi;
    if (v < lo && v >= lo * (1 - 1e-9)) v = lo;
    s.set_speed(i, std::min(std::max(v, lo), hi));
    s.set_timer(i, when);
  }
  void tick(Simulator& s, int i) override {
    double h = knot_t(i) - s.now();
    if (h > 1e-6) s.set_speed(i, std::min(std::max((laps[i][at[i] + 1] + shift_p[i] - s.phase(i)) / h, s.lo[i]), s.hi[i]));
  }

 private:
  std::vector<size_t> at;  // index of the knot last passed
  std::vector<double> shift_t, shift_p;

  double knot_t(int i) const { return time[i][at[i] + 1] + shift_t[i]; }
  bool step(int i) {
    if (at[i] + 2 < time[i].size()) {
      at[i]++;
      return true;
    }
    if (period[i] <= 0) return false;
    shift_t[i] += period[i];
    shift_p[i] += laps[i].back() - laps[i][repeat_from[i]];
    at[i] = repeat_from[i];
    return true;
  }
};
}  // namespace loops
