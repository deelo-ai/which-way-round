// role_based.hpp -- the IROS paper's role-based accommodation (Sec. IV) as an online controller.  A RE-IMPLEMENTATION, not the authors' code.
//
// Taken from the IROS paper: everybody starts nominal; when two nominal robots meet, a random one becomes a courier; a courier replans when a
// neighbour or its role is news; period T = 1 / gcd of the planned neighbours' grid frequencies; the plan is replayed with period T;
// destinations are all (s + m, t + T); cost = -1 per rendezvous + neighbour-frequency penalty + spread * sum of squared advances; a
// courier that meets a courier plans for a virtual nominal robot.
//
// Different: the graph of convex sets is replaced by a dynamic programme over the events, with points x points positions per rectangle
// and convex refinement of the positions afterwards.  On 20 instances its cost was at most 0.06 % above a certified lower bound
// (the solver used for that check is not part of this package).
#pragma once
#include <map>
#include <numeric>

#include "simulator.hpp"

namespace loops {
struct Rectangle {  // own phase interval x other's phase interval; being in it at the same time guarantees contact
  double s0, s1, p0, p1;
};

// The contact region of two loops on the torus of phase pairs: every connected component, reduced to its largest inscribed rectangle.
inline std::vector<Rectangle> contact_rectangles(const Path& a, const Path& b, double radius) {
  const int N = 240, Q = 300;  // raster of the torus, and of the bounding box of one component
  std::vector<double> ax(N), ay(N), bx(N), by(N);
  for (int k = 0; k < N; k++) {
    a.at((double)k / N, ax[k], ay[k]);
    b.at((double)k / N, bx[k], by[k]);
  }
  std::vector<char> near(N * N), seen(N * N, 0);
  double radius2 = radius * radius;
  for (int i = 0; i < N; i++)
    for (int j = 0; j < N; j++) {
      double x = ax[i] - bx[j], y = ay[i] - by[j];
      near[i * N + j] = x * x + y * y <= radius2;
    }
  std::vector<Rectangle> out;
  for (int s = 0; s < N * N; s++) {
    if (!near[s] || seen[s]) continue;
    std::vector<std::pair<int, int>> stack{{s / N, s % N}};
    seen[s] = 1;
    int i0 = 1 << 30, i1 = -i0, j0 = i0, j1 = -i0;
    while (!stack.empty()) {
      auto [i, j] = stack.back();
      stack.pop_back();
      i0 = std::min(i0, i);
      i1 = std::max(i1, i);
      j0 = std::min(j0, j);
      j1 = std::max(j1, j);
      for (int di = -1; di <= 1; di++)
        for (int dj = -1; dj <= 1; dj++) {
          int p = ((i + di) % N + N) % N, q = ((j + dj) % N + N) % N;
          if (near[p * N + q] && !seen[p * N + q]) {
            seen[p * N + q] = 1;
            stack.push_back({i + di, j + dj});
          }
        }
    }
    if (i1 - i0 > 2 * N || j1 - j0 > 2 * N) continue;
    double lo1 = (i0 - 1.) / N, hi1 = (i1 + 1.) / N, lo2 = (j0 - 1.) / N, hi2 = (j1 + 1.) / N, d1 = (hi1 - lo1) / Q, d2 = (hi2 - lo2) / Q;
    double safe = radius - .5 * (a.max_speed * d1 + b.max_speed * d2);  // so that the space between raster points is in range too
    if (safe <= 0) safe = radius * .98;
    std::vector<double> px(Q + 1), py(Q + 1), qx(Q + 1), qy(Q + 1);
    for (int k = 0; k <= Q; k++) {
      a.at(lo1 + k * d1, px[k], py[k]);
      b.at(lo2 + k * d2, qx[k], qy[k]);
    }
    // largest rectangle of ones, row by row with a stack of column heights
    std::vector<int> height(Q + 1, 0), pos, open;
    double best = 0;
    Rectangle r{};
    for (int i = 0; i <= Q; i++) {
      for (int j = 0; j <= Q; j++) {
        double x = px[i] - qx[j], y = py[i] - qy[j];
        height[j] = x * x + y * y <= safe * safe ? height[j] + 1 : 0;
      }
      pos.clear();
      open.clear();
      for (int j = 0; j <= Q + 1; j++) {
        int c = j <= Q ? height[j] : 0, l = j;
        while (!open.empty() && open.back() >= c) {
          int H = open.back();
          l = pos.back();
          open.pop_back();
          pos.pop_back();
          double area = (double)(H - 1) * (j - l - 1);
          if (area > best) {
            best = area;
            r = {lo1 + (i - H + 1) * d1, lo1 + i * d1, lo2 + l * d2, lo2 + (j - 1) * d2};
          }
        }
        open.push_back(c);
        pos.push_back(l);
      }
    }
    if (best > 0) {
      double k = std::floor(r.s0);
      r.s0 -= k;
      r.s1 -= k;
      out.push_back(r);
    }
  }
  return out;
}

struct Rendezvous {  // the courier may be anywhere in [s0, s1] at any time in [t0, t1]
  double s0, s1, t0, t1, reward;
  int neighbour;
};
struct CourierPlan {
  std::vector<double> t, s;  // knots
  double cost = INF, period = 0;
  int laps = 0;
};

// Minimise spread * sum(ds^2) - sum(reward) over paths from (s0, t0) to (s0 + m, t0 + T), all m at once.  No edge longer than `longest`.
inline CourierPlan plan_courier(const std::vector<Rendezvous>& events, double s0, double t0, double T, double lo, double hi, double spread,
                                double longest, int points) {
  struct Point {
    double s, t, reward;
    int event;
  };
  std::vector<Point> X;
  X.push_back({s0, t0, 0, -1});
  for (size_t e = 0; e < events.size(); e++)
    for (int a = 0; a < points; a++)
      for (int b = 0; b < points; b++) {
        const Rendezvous& E = events[e];
        double s = E.s0 + (E.s1 - E.s0) * (points > 1 ? (double)a / (points - 1) : .5),
               t = E.t0 + (E.t1 - E.t0) * (points > 1 ? (double)b / (points - 1) : .5);
        if (t <= t0 || t >= t0 + T || s <= s0) continue;
        double r = (s - s0) / (t - t0);
        if (r < lo - 1e-12 || r > hi + 1e-12) continue;
        X.push_back({s, t, E.reward, (int)e});
      }
  std::sort(X.begin() + 1, X.end(), [](const Point& a, const Point& b) { return a.t < b.t; });
  const int N = X.size();
  std::vector<double> cost(N, INF);
  std::vector<int> from(N, -1);
  cost[0] = 0;
  for (int v = 1; v < N; v++) {
    double best = INF;
    for (int u = v - 1; u >= 0; u--) {
      double dt = X[v].t - X[u].t;
      if (dt > longest && u) {
        u = 1;  // jump to the start
        continue;
      }
      if (dt > longest) break;
      if (dt <= 1e-9 || cost[u] == INF || X[u].event == X[v].event) continue;
      double ds = X[v].s - X[u].s;
      if (ds < lo * dt - 1e-12 || ds > hi * dt + 1e-12) continue;
      double c = cost[u] + spread * ds * ds;
      if (c < best) {
        best = c;
        from[v] = u;
      }
    }
    cost[v] = best - X[v].reward;
  }
  CourierPlan plan;
  plan.period = T;
  for (int m = (int)std::ceil(lo * T - 1e-9); m <= (int)std::floor(hi * T + 1e-9); m++) {
    double s_end = s0 + m, t_end = t0 + T, best = INF;
    int last = -1;
    for (int u = 0; u < N; u++) {
      if (cost[u] == INF) continue;
      double dt = t_end - X[u].t, ds = s_end - X[u].s;
      if (dt > longest || ds < lo * dt - 1e-9 || ds > hi * dt + 1e-9) continue;
      double c = cost[u] + spread * ds * ds;
      if (c < best) {
        best = c;
        last = u;
      }
    }
    if (last < 0) continue;
    std::vector<int> visit;
    for (int u = last; u > 0; u = from[u]) visit.push_back(u);
    std::reverse(visit.begin(), visit.end());
    const int k = visit.size();
    std::vector<double> s(k + 2), t(k + 2);
    s[0] = s0;
    t[0] = t0;
    s[k + 1] = s_end;
    t[k + 1] = t_end;
    for (int i = 0; i < k; i++) {
      s[i + 1] = X[visit[i]].s;
      t[i + 1] = X[visit[i]].t;
    }
    // move one point at a time inside its rectangle: the objective is convex in s, the times only relax the speed limits
    for (int round = 0; round < 40; round++)
      for (int i = 1; i <= k; i++) {
        const Rendezvous& e = events[X[visit[i - 1]].event];
        double best_s = s[i], best_t = t[i], middle = (s[i - 1] + s[i + 1]) / 2, off = std::abs(s[i] - middle);
        for (int g = -1; g <= 4; g++) {
          double tt = g < 0 ? t[i] : e.t0 + (e.t1 - e.t0) * g / 4.;
          if (tt <= t[i - 1] + 1e-9 || tt >= t[i + 1] - 1e-9) continue;
          double a = std::max({e.s0, s[i - 1] + lo * (tt - t[i - 1]), s[i + 1] - hi * (t[i + 1] - tt)}),
                 c = std::min({e.s1, s[i - 1] + hi * (tt - t[i - 1]), s[i + 1] - lo * (t[i + 1] - tt)});
          if (a > c) continue;
          double z = std::min(std::max(middle, a), c);
          if (std::abs(z - middle) < off - 1e-12) {
            off = std::abs(z - middle);
            best_s = z;
            best_t = tt;
          }
        }
        s[i] = best_s;
        t[i] = best_t;
      }
    double c = 0;
    for (int i = 0; i <= k; i++) c += spread * (s[i + 1] - s[i]) * (s[i + 1] - s[i]);
    for (int u : visit) c -= X[u].reward;
    if (c < plan.cost - 1e-12) {
      plan.cost = c;
      plan.t = t;
      plan.s = s;
      plan.laps = m;
    }
  }
  return plan;
}

struct RoleBased : Controller {
  double grid = 1e-4;     // preferred frequencies lie on multiples of this
  double spread = 1;      // weight of the squared advances
  double balance = 0;     // neighbour-frequency penalty
  double longest = INF;   // longest edge of a plan
  double keep = 1;        // share of the events kept at random (the IROS paper's per-neighbour sub-sampling)
  int virtual_speed = 0;  // frequency of the virtual nominal: 0 mean, 1 minimum, 2 maximum, 3 random one of the two
  double replan_off = 0;  // > 0 (our addition): a nominal robot this many laps off its prediction is news
  int plans = 0;

  RoleBased(int n, uint64_t seed) : courier(n, 0), random(seed), heard(n), plan(n), at(n, 0), shift_t(n, 0), shift_s(n, 0), plan_id(n, 0) {}
  std::vector<int> courier;  // 0 nominal, 1 courier

  // nominal robots hold their nominal schedule, couriers re-aim at every way point
  bool holds_schedule(int i) const override { return !courier[i]; }
  void tick(Simulator& s, int i) override {
    if (!courier[i] || plan[i].t.empty()) return;
    double h = plan[i].t[at[i] + 1] + shift_t[i] - s.now();
    if (h > 1e-6) s.set_speed(i, std::min(std::max((plan[i].s[at[i] + 1] + shift_s[i] - s.phase(i)) / h, s.lo[i]), s.hi[i]));
  }
  void reset(Simulator& s, int i) override {
    courier[i] = 0;
    heard[i].clear();
    plan_id[i]++;
    plan[i] = CourierPlan();
    at[i] = 0;
    shift_t[i] = shift_s[i] = 0;
    s.set_speed(i, s.preferred[i]);
  }
  void timer(Simulator& s, int i, int tag) override {
    if (tag == plan_id[i] && courier[i]) step(s, i);
  }
  void contact(Simulator& s, int i, int j) override {
    if (!courier[i] && !courier[j]) courier[uniform() < .5 ? i : j] = 1;
    if (courier[i] && courier[j]) {
      auto a = heard[i].find(j), b = heard[j].find(i);
      if (a != heard[i].end() && a->second.is_virtual && b != heard[j].end() && b->second.is_virtual) return;  // already agreed
      double wi = s.preferred[i], wj = s.preferred[j], w;
      if (virtual_speed == 0)
        w = grid * std::floor((wi + wj) / 2 / grid + .5 * uniform() + .25);
      else if (virtual_speed == 3)
        w = uniform() < .5 ? wi : wj;
      else
        w = virtual_speed == 1 ? std::min(wi, wj) : std::max(wi, wj);
      heard[i][j] = {s.now(), s.phase(j), w, true};
      heard[j][i] = {s.now(), s.phase(i), w, true};
      replan(s, i);
      replan(s, j);
      return;
    }
    int c = courier[i] ? i : j, o = courier[i] ? j : i;  // courier and nominal robot
    auto a = heard[c].find(o);
    bool news = a == heard[c].end() || a->second.is_virtual;
    if (!news && replan_off > 0) {
      double x = s.phase(o) - a->second.phase - a->second.speed * (s.now() - a->second.t);
      x -= std::round(x);
      news = std::abs(x) > replan_off;
    }
    if (news) {
      heard[c][o] = {s.now(), s.phase(o), s.preferred[o], false};
      replan(s, c);
    }
  }

 private:
  std::mt19937_64 random;
  struct Prediction {  // neighbour is at `phase` at time t and moves at `speed`
    double t, phase, speed;
    bool is_virtual;
  };
  std::vector<std::map<int, Prediction>> heard;
  std::vector<CourierPlan> plan;
  std::vector<size_t> at;                // knot last passed
  std::vector<double> shift_t, shift_s;  // periods already replayed
  std::vector<int> plan_id;              // timers of old plans are ignored
  std::map<std::pair<int, int>, std::vector<Rectangle>> rectangles_;

  double uniform() { return std::uniform_real_distribution<>()(random); }
  const std::vector<Rectangle>& rectangles(Simulator& s, int i, int j) {
    auto key = std::make_pair(i, j);
    auto it = rectangles_.find(key);
    if (it == rectangles_.end()) it = rectangles_.emplace(key, contact_rectangles(s.path[i], s.path[j], s.radius)).first;
    return it->second;
  }

  void replan(Simulator& s, int i) {
    long gcd = 0;
    for (auto& x : heard[i]) gcd = std::gcd(gcd, std::lround(x.second.speed / grid));
    if (!gcd) return;
    const double T = 1 / (grid * gcd), here = s.phase(i), now = s.now(), lo = s.lo[i], hi = s.hi[i];
    std::vector<Rendezvous> events;
    std::map<int, int> count;
    for (auto& x : heard[i]) {
      const Prediction& r = x.second;
      std::vector<Rendezvous> own;
      for (const Rectangle& R : rectangles(s, i, x.first)) {
        double other = r.phase + r.speed * (now - r.t);
        for (long k = (long)std::floor(other - R.p1); k <= (long)std::ceil(other + r.speed * T - R.p0); k++) {
          double a = now + (R.p0 + k - other) / r.speed, b = now + (R.p1 + k - other) / r.speed;
          a = std::max(a, now);
          b = std::min(b, now + T);
          if (b <= a + 1e-9) continue;
          for (long m = (long)std::floor(here - R.s1); m <= (long)std::ceil(here + hi * T - R.s0); m++) {
            double c = R.s0 + m, d = R.s1 + m;
            if (d < here + lo * (a - now) || c > here + hi * (b - now)) continue;
            own.push_back({c, d, a, b, 1., x.first});
          }
        }
      }
      if (keep < 1) {
        std::vector<Rendezvous> kept;
        for (auto& e : own)
          if (uniform() < keep) kept.push_back(e);
        if (!kept.empty()) own = kept;
      }
      events.insert(events.end(), own.begin(), own.end());
      count[x.first] = own.size();
    }
    for (auto& e : events) e.reward -= balance * count[e.neighbour] / events.size();
    // large problems: one point per rectangle and an edge-length limit (the IROS paper uses such reductions too)
    const bool large = events.size() > 250;
    const int points = large ? 1 : 3;
    plans++;
    CourierPlan p = plan_courier(events, here, now, T, lo, hi, spread, large ? std::min(longest, T / 4) : longest, points);
    if (p.t.empty()) p = plan_courier(events, here, now, T, lo, hi, spread, INF, points);
    if (p.t.empty()) return;
    plan[i] = p;
    at[i] = 0;
    shift_t[i] = shift_s[i] = 0;
    plan_id[i]++;
    drive(s, i);
  }

  void drive(Simulator& s, int i) {
    double when = plan[i].t[at[i] + 1] + shift_t[i], where = plan[i].s[at[i] + 1] + shift_s[i], lo = s.lo[i], hi = s.hi[i];
    if (when - s.now() < 1e-9) return step(s, i);
    if (s.phase_memory) {  // too far behind: drop a lap
      double h = when - s.now(), g = where - s.phase(i);
      if (g > hi * h * (1 + 1e-9)) {
        double q = std::ceil(g - hi * h - 1e-9);
        if (g - q >= lo * h) {
          shift_s[i] -= q;
          where -= q;
        }
      }
    }
    double v = std::min(std::max((where - s.phase(i)) / (when - s.now()), lo), hi);
    if (std::abs(v - s.commanded_speed(i)) > 1e-12 * v) s.set_speed(i, v);
    s.set_timer(i, when, plan_id[i]);
  }
  void step(Simulator& s, int i) {
    if (++at[i] + 1 >= plan[i].t.size()) {
      at[i] = 0;
      shift_t[i] += plan[i].period;
      shift_s[i] += plan[i].laps;
    }
    drive(s, i);
  }
};
}  // namespace loops
