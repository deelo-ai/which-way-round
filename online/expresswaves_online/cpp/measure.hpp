// measure.hpp -- metrics computed from sampled POSITIONS only.
#pragma once
#include "simulator.hpp"

namespace loops {
struct Measured {
  double staleness = 0, staleness_peak = 0, heard = 0, heard_peak = 0, deviation = 0;
  double informed_at = INF, closest = INF, off_path = 0;
  long long contacts = 0;
  std::vector<double> laps;
  std::vector<double> contact_log;  // rows of time, i, j, 1 = begins / 0 = ends
};

// xy[k][i] = position of robot i at time k * dt; straight motion is assumed between samples, so contacts follow from one quadratic per pair
// and sample.  News is propagated naively, O(n^2) per event, on purpose: this shares no code with simulator.hpp and serves as an independent check of it.
// Deviation: phase is recovered by projection on the known loop, |advance / window - preferred| is averaged over windows.
inline Measured measure_positions(int n, int m, double dt, const double* xy, double radius, const std::vector<Path>& path, const double* preferred,
                                  double from, const std::vector<std::pair<int, int>>& pairs, double window) {
  struct Event {
    double t;
    int pair;
    bool begins;
  };
  auto X = [&](int k, int i) { return xy[2 * (k * (size_t)n + i)]; };
  auto Y = [&](int k, int i) { return xy[2 * (k * (size_t)n + i) + 1]; };
  Measured out;
  std::vector<Event> events;
  for (size_t e = 0; e < pairs.size(); e++) {
    const int i = pairs[e].first, j = pairs[e].second;
    double a = X(0, i) - X(0, j), b = Y(0, i) - Y(0, j);
    bool in = a * a + b * b <= radius * radius;
    if (in) events.push_back({0, (int)e, true});
    for (int k = 0; k + 1 < m; k++) {
      double p = X(k + 1, i) - X(k + 1, j), q = Y(k + 1, i) - Y(k + 1, j);
      double u = p - a, v = q - b, A = u * u + v * v, B = a * u + b * v, G = a * a + b * b - radius * radius;
      double nearest = A > 0 ? std::min(1., std::max(0., -B / A)) : 0.;
      out.closest = std::min(out.closest, std::hypot(a + nearest * u, b + nearest * v));
      double D = B * B - A * G;
      if (D > 0 && A > 0) {
        double r1 = (-B - std::sqrt(D)) / A, r2 = (-B + std::sqrt(D)) / A;
        if (!in && r1 >= 0 && r1 <= 1) {
          events.push_back({(k + r1) * dt, (int)e, true});
          in = true;
        }
        if (in && r2 >= 0 && r2 <= 1 && G + 2 * B + A > 0) {
          events.push_back({(k + r2) * dt, (int)e, false});
          in = false;
        }
      }
      a = p;
      b = q;
    }
  }
  std::sort(events.begin(), events.end(), [](const Event& x, const Event& y) { return x.t != y.t ? x.t < y.t : x.begins > y.begins; });

  std::vector<double> newest((size_t)n * n, -INF);
  std::vector<char> in(pairs.size(), 0);
  std::vector<int> group(n);
  auto find_groups = [&] {
    for (int i = 0; i < n; i++) group[i] = i;
    for (bool changed = true; changed;) {
      changed = false;
      for (size_t e = 0; e < pairs.size(); e++) {
        int a = group[pairs[e].first], b = group[pairs[e].second];
        if (!in[e] || a == b) continue;
        for (int& r : group)
          if (r == a || r == b) r = std::min(a, b);
        changed = true;
      }
    }
  };
  auto share = [&] {
    std::vector<double> best((size_t)n * n, -INF);
    for (int i = 0; i < n; i++)
      for (int k = 0; k < n; k++) {
        double& b = best[(size_t)group[i] * n + k];
        b = std::max(b, newest[(size_t)i * n + k]);
      }
    for (int i = 0; i < n; i++)
      for (int k = 0; k < n; k++) newest[(size_t)i * n + k] = best[(size_t)group[i] * n + k];
  };
  find_groups();
  const double end = (m - 1) * dt;
  double t = 0, sum = 0, sum_heard = 0;
  for (size_t p = 0;;) {
    const double until = p < events.size() ? events[p].t : end;  // [t, until]: constant contacts
    double old = INF, heard = INF;
    bool missing = false;
    for (int i = 0; i < n; i++)
      for (int j = 0; j < n; j++)
        if (group[i] != group[j]) {
          double z = newest[(size_t)i * n + j];
          if (z == -INF)
            missing = true;
          else
            heard = std::min(heard, z);
          old = std::min(old, z);
        }
    if (missing) old = 0;
    double a = std::max(t, from);
    if (until > a) {
      double s0 = old == INF ? 0 : a - old, s1 = old == INF ? 0 : until - old, h0 = heard == INF ? 0 : a - heard,
             h1 = heard == INF ? 0 : until - heard;
      sum += (until - a) * (s0 + s1) / 2;
      sum_heard += (until - a) * (h0 + h1) / 2;
      out.staleness_peak = std::max(out.staleness_peak, s1);
      out.heard_peak = std::max(out.heard_peak, h1);
    }
    for (int i = 0; i < n; i++)
      for (int j = 0; j < n; j++)
        if (group[i] == group[j]) newest[(size_t)i * n + j] = until;
    if (!missing && out.informed_at == INF) out.informed_at = t;
    t = until;
    if (p >= events.size()) break;
    for (; p < events.size() && events[p].t == t; p++) {
      const Event& e = events[p];
      in[e.pair] = e.begins;
      out.contacts += e.begins;
      out.contact_log.insert(out.contact_log.end(), {t, (double)pairs[e.pair].first, (double)pairs[e.pair].second, (double)e.begins});
    }
    find_groups();
    share();
  }
  out.staleness = sum / (end - from);
  out.heard = sum_heard / (end - from);

  out.laps.assign(n, 0);
  const int per_window = std::max(1, (int)std::lround(window / dt));
  for (int i = 0; i < n; i++) {
    double phase = 0, best = INF;
    for (int k = 0; k < 4000; k++) {
      double x, y;
      path[i].at(k / 4000., x, y);
      double d = std::hypot(x - X(0, i), y - Y(0, i));
      if (d < best) {
        best = d;
        phase = k / 4000.;
      }
    }
    double begin = phase, last = phase, total = 0;
    int windows = 0;
    for (int k = 0; k < m; k++) {
      double x, y, dx, dy;
      for (int it = 0; it < 6; it++) {  // Newton steps towards the closest point of the loop
        path[i].at(phase, x, y, dx, dy);
        double s = ((X(k, i) - x) * dx + (Y(k, i) - y) * dy) / (dx * dx + dy * dy);
        s = std::max(-.02, std::min(.02, s));
        phase += s;
        if (std::abs(s) < 1e-12) break;
      }
      path[i].at(phase, x, y);
      out.off_path = std::max(out.off_path, std::hypot(x - X(k, i), y - Y(k, i)));
      if (k % per_window == 0) {
        if (k && (k - per_window) * dt >= from - 1e-9) {
          total += std::abs((phase - last) / (per_window * dt) - preferred[i]);
          windows++;
        }
        last = phase;
      }
    }
    out.laps[i] = phase - begin;
    if (windows) out.deviation += total / windows;
  }
  return out;
}
}  // namespace loops
