// timetable.hpp -- the arithmetic of express-wave timetables, run on board by the robots themselves.
//   best_leg        how to drive from one meeting to the next: whole laps plus the gap, as close as possible to the preferred speed
//   extend          the hop rule: give a new neighbour two meeting times without knowing the size of the cluster
//   peak_staleness  of a periodic timetable on a tree
//   best_table      dynamic programme over the tree of known robots: the gentlest timetable that is almost as fresh as possible
#pragma once
#include <stdexcept>
#include <string>

#include "messages.hpp"

namespace protocol {
using Tree = std::map<int, vector<int>>;  // robot -> neighbours in the spanning tree

struct Waypoint {
  double t, phase;
};
struct Leg {
  double advance, violation;  // laps driven; laps by which the speed limits are broken (0 = feasible)
};

// Drive `gap` laps plus any number of whole laps in time dt; `want` is the advance we would like.
inline Leg best_leg(double gap, double dt, double lo, double hi, double want) {
  Leg best{0, 1e9};
  double best_cost = 1e18;
  int near = (int)std::floor(want - gap) - 1;
  int most = (int)std::floor(hi * dt - gap + 1e-9), least = (int)std::ceil(lo * dt - gap - 1e-9);
  for (int laps : {near + 1, near + 2, most, most + 1, least, least - 1}) {
    double advance = gap + laps;
    if (advance < -1e-6) continue;
    double v = std::max(0., std::max(advance - hi * dt, lo * dt - advance));
    double cost = 1e3 * std::max(0., v - 1e-6) + std::fabs(advance - want);
    if (cost < best_cost) {
      best_cost = cost;
      best = {advance, v};
    }
  }
  return best;
}

inline double gap01(double d) {  // to [0, 1), but a hair below 1 counts as 0
  double b = wrap01(d);
  return b > 1 - 1e-6 ? b - 1 : b;
}

// Violation and deviation (laps per minute) of a robot that visits these waypoints once per period.
inline void periodic_cost(vector<Waypoint> w, double period, double lo, double hi, double preferred, double& violation, double& deviation) {
  violation = deviation = 0;
  for (auto& x : w) x.t -= period * std::floor(x.t / period + 1e-9);
  std::sort(w.begin(), w.end(), [](const Waypoint& a, const Waypoint& b) { return a.t < b.t - 1e-9 || (a.t < b.t + 1e-9 && a.phase < b.phase); });
  int n = w.size();
  for (int i = 0; i < n; i++) {
    const Waypoint &a = w[i], &b = w[(i + 1) % n];
    double dt = b.t - a.t + (i + 1 == n ? period : 0), gap = gap01(b.phase - a.phase);
    if (dt < 1e-6 && gap < 1e-6) continue;
    Leg l = best_leg(gap, dt, lo, hi, preferred * dt);
    violation += std::max(0., l.violation - 1e-6);
    deviation += std::fabs(l.advance - preferred * dt);
  }
  deviation /= period;
}

// ------------------------------------------------------------------------------------------------------------ the hop rule
// The edge through which the waves reach a robot: its phase, head start, the time a wave comes in, the time the opposite wave leaves.
struct ReferenceEdge {
  double phase, offset, in, out, held_in, held_out;
};
struct Extension {
  double there, back;  // meeting times of the wave robot -> newcomer and newcomer -> robot
  bool same;
  double hold;
  bool hold_in;  // was the inward wave held (or the outward one)?
};

// Robot p knows the two wave times at its reference edge and the appointments it already has.  It passes the wave on to the
// newcomer c after its own crossing and takes the opposite wave just in time, with the smallest extra hold that is drivable.
inline Extension extend(const Record& p, const ReferenceEdge& r, const vector<Waypoint>& have, const Record& c, const Neighbour& n, bool c_is_leaf,
                        double period, const Settings& set) {
  double u = (1 - set.reserve) * p.hi, uc = (1 - set.reserve) * c.hi, d = n.same_way ? 0 : set.region_share * n.half_width;
  double x = wrap01(n.phase - r.phase);
  if (x < 1e-6) x = 1e-6;
  Extension best{0, 0, false, 1e8, false};
  double best_cost = 1e18;
  auto attempt = [&](double there, double back, bool same, double hold, bool hold_in) {
    double dd = same ? 0 : d, violation, deviation, bad = 0;
    vector<Waypoint> w = have;
    w.push_back({there, n.phase - dd});
    if (!same) w.push_back({back, n.phase + dd});
    periodic_cost(w, period, p.lo, u, p.preferred, violation, deviation);
    bad += violation;
    if (!same) {  // can the newcomer turn the waves round?
      double a = back - there;
      a -= period * std::floor(a / period);
      double b = period - a;
      if (a < 1e-6 || b < 1e-6) {
        bad += 1;
      } else {
        Leg l = best_leg(gap01(2 * dd), b, c.lo, uc, c.preferred * b);
        bad += std::max(0., l.violation - 1e-6);
        double gap = gap01(-2 * dd);
        if (gap < 1e-6) gap = 1;
        if (c_is_leaf) {
          l = best_leg(gap, a, c.lo, uc, c.preferred * a);
          bad += std::max(0., l.violation - 1e-6);
        } else {
          bad += std::max(0., gap - uc * a - 1e-6);
        }
        if (2 * dd < 1e-6 && b * uc < 1 - 1e-6) bad += 1 - b * uc;
      }
    }
    double cost = bad * 1000 + hold;
    if (cost < best_cost - 1e-9) {
      best_cost = cost;
      best = {there, back, same, hold, hold_in};
    }
    return bad < 2e-6;
  };
  double cross_in = std::max(0., (x - r.offset - d)) / u, cross_out = std::max(0., (1 - x - r.offset - d)) / u;
  bool in_first = r.held_in <= r.held_out;
  {  // one meeting that serves both waves
    double a = r.in + std::max(0., x - r.offset) / u, b = r.out - std::max(0., 1 - x - r.offset) / u, h = b - a;
    h -= period * std::floor(h / period + 1e-9);
    if (h < 1e-7) h = 0;
    if (in_first)
      attempt(a + h, a + h, true, h + 2 * d / u, true);
    else
      attempt(b - h, b - h, true, h + 2 * d / u, false);
  }
  for (int k = 0; k <= 130; k++) {
    double h = k * .01 / u;
    if (h > best_cost) break;
    bool ok = false;
    for (int s = 0; s < 2 && !ok; s++) {
      bool in = (s == 0) == in_first;
      ok = attempt(r.in + cross_in + (in ? h : 0), r.out - cross_out - (in ? 0 : h), false, h, in);
    }
    if (ok) break;
  }
  return best;
}

// ------------------------------------------------------------------------------------------------------- staleness of a table
// Every meeting exchanges news both ways.  For a source s and a first neighbour f follow the two news items that leave s per
// period through the tree and find the longest time a robot goes on with an old one.  (More than `cap` robots: ends only.)
inline double peak_staleness(const Table& table, const Tree& tree, int cap) {
  double period = table.period, worst = 0;
  vector<int> sources;
  for (auto& a : tree) sources.push_back(a.first);
  if ((int)sources.size() > cap) {
    vector<int> ends;
    for (int s : sources)
      if (tree.at(s).size() == 1) ends.push_back(s);
    sources = ends;
  }
  auto next = [&](double t, double event) { return event + period * std::ceil((t - event) / period - 1e-9); };
  struct Item {
    int at, from;
    double a, b;  // arrival times of the two news items
  };
  for (int s : sources)
    for (int f : tree.at(s)) {
      const TableEdge* e = table.find(s, f);
      double sent[2] = {wrap01(e->uv / period) * period, wrap01(e->vu / period) * period};
      if (sent[0] > sent[1]) std::swap(sent[0], sent[1]);
      bool one = sent[1] - sent[0] < 1e-9;
      vector<Item> stack{{f, s, sent[0], sent[1]}};
      while (!stack.empty()) {
        Item q = stack.back();
        stack.pop_back();
        double w;
        if (one)
          w = period + q.a - sent[0];
        else if (q.a >= q.b - 1e-9)
          w = std::max(q.b + period - sent[1], 0.);
        else if (q.b >= q.a + period - 1e-9)
          w = q.a + period - sent[0];
        else
          w = std::max(q.b - sent[0], q.a + period - sent[1]);
        worst = std::max(worst, w);
        for (int c : tree.at(q.at))
          if (c != q.from) {
            const TableEdge* g = table.find(q.at, c);
            auto step = [&](double t) { return std::min(next(t, g->uv), next(t, g->vu)); };
            stack.push_back({c, q.at, step(q.a), step(q.b)});
          }
      }
    }
  return worst;
}

// ---------------------------------------------------------------------------------------------------------- the optimiser
// Dynamic programme over the tree.  State at an edge (p, c): a = (time of the wave c -> p) - (time of the wave p -> c) modulo
// the period, on a grid.  A robot that is reached by the wave at time 0 and must release the opposite wave at time a passes both on
// after its own crossing; a hold of k grid steps, split evenly between the two directions, buys lower deviation at the price
// mu per minute.  One extra choice (k = steps + 1): wait until both waves are at the contact together.
class Optimiser {
 public:
  Optimiser(const Map& map, const Tree& tree, const Settings& set, double period, double step, int grid, int max_hold)
      : map(map), tree(tree), set(set), period(period), step(step), grid(grid), max_hold(max_hold) {}

  void set_price(double m) {
    mu = m;
    side.clear();
  }

  struct Side {  // cost of everything on c's side of the edge p-c, for every state, and the best hold
    vector<double> cost;
    vector<short> hold;
  };

  const Side& solve(int p, int c) {
    auto it = side.find({p, c});
    if (it != side.end()) return it->second;
    for (int q : tree.at(c))
      if (q != p) solve(c, q);
    vector<Child> apart, together;
    children(p, c, false, apart);
    children(p, c, true, together);
    int choices = apart.empty() ? 1 : max_hold + 2;
    bool head_start = false;
    for (auto& z : apart) head_start |= z.offset > 1e-6;
    vector<double>& own = own_cost[{p, c}];
    if (own.empty()) {
      own.resize(grid * choices);
      for (int a = 0; a < grid; a++)
        for (int k = 0; k < choices; k++) {
          if (k == max_hold + 1) {
            vector<Child> t = a ? apart : together;
            own[a * choices + k] = head_start && join(a * step, a == 0, p, c, t) ? drive_cost(p, c, a, 0, t) : 1e6;
          } else {
            own[a * choices + k] = drive_cost(p, c, a, k, a ? apart : together);
          }
        }
    }
    Side f;
    f.cost.assign(grid, 1e17);
    f.hold.assign(grid, 0);
    for (int a = 0; a < grid; a++) {
      const auto& kids = a ? apart : together;
      for (int k = 0; k < choices; k++) {
        double v = own[a * choices + k];
        if (v > 9e5) continue;
        if (k == max_hold + 1) {
          vector<Child> t = kids;
          join(a * step, a == 0, p, c, t);
          for (auto& z : t) v += side[{c, z.id}].cost[0] + mu * (z.extra + 2 * offset(c, z.id) / (1 - set.reserve) / map.at(c).hi);
        } else {
          v += mu * k * step;
          for (auto& z : kids) {
            int b = a - k - (int)std::lround((z.crossing + z.extra) / step);
            b = ((b % grid) + grid) % grid;
            v += side[{c, z.id}].cost[b] + mu * z.extra;
          }
        }
        if (v < f.cost[a]) {
          f.cost[a] = v;
          f.hold[a] = k;
        }
      }
    }
    return side[{p, c}] = f;
  }

  // the timetable that starts at edge a-b in state a0
  Table build(int a, int b, int a0) {
    Table table;
    table.period = period;
    table.add({a, b, 0, a0 * step, a0 == 0, {}});
    struct Item {
      int p, c, state;
      double in;
    };
    vector<Item> queue{{a, b, a0, 0.}, {b, a, (grid - a0) % grid, a0 * step}};
    double laps = 0;
    for (size_t i = 0; i < queue.size(); i++) {
      Item z = queue[i];
      int k = solve(z.p, z.c).hold[z.state];
      vector<Child> kids;
      children(z.p, z.c, z.state == 0, kids);
      bool joined = k == max_hold + 1 && !kids.empty();
      if (joined) {
        join(z.state * step, z.state == 0, z.p, z.c, kids);
        k = 0;
      }
      double u = (1 - set.reserve) * map.at(z.c).hi, d0 = z.state == 0 ? 0 : offset(z.c, z.p);
      double cost = drive_cost(z.p, z.c, z.state, k, kids);
      if (cost > 900) table.infeasible += 1;
      laps += cost;
      for (auto& y : kids) {
        double in = z.in + std::max(0., y.ahead - d0 - y.offset) / u + (k * step + y.extra) / 2,
               out = z.in + z.state * step - std::max(0., 1 - y.ahead - d0 - y.offset) / u - (k * step + y.extra) / 2;
        int b2 = z.state - k - (int)std::lround((y.crossing + y.extra) / step);
        b2 = ((b2 % grid) + grid) % grid;
        if (joined) b2 = 0;
        table.add({z.c, y.id, in, out, b2 == 0, {}});
        queue.push_back({z.c, y.id, b2, in});
      }
    }
    table.deviation = laps / period;
    return table;
  }

 private:
  const Map& map;
  const Tree& tree;
  const Settings& set;
  double period, step, mu = 0;
  int grid, max_hold;
  std::map<std::pair<int, int>, Side> side;
  std::map<std::pair<int, int>, vector<double>> own_cost;

  struct Child {
    int id;
    double ahead, phase, offset;  // phase ahead of the reference contact; contact phase; head start
    double crossing, extra;       // time to cross there and back; wait added to land on the grid
  };

  double offset(int p, int c) const {
    const Neighbour* n = find_neighbour(map.at(p), c);
    return n->same_way ? 0 : set.region_share * n->half_width;
  }

  // the extra choice: hold until both waves are at the contact together, for all children of c
  bool join(double a, bool single, int p, int c, vector<Child>& kids) const {
    double u = (1 - set.reserve) * map.at(c).hi, d0 = single ? 0 : offset(c, p);
    if (kids.empty()) return false;
    for (auto& z : kids) {
      z.offset = 0;
      z.crossing = (std::max(0., z.ahead - d0) + std::max(0., 1 - z.ahead - d0)) / u;
      double q = a - z.crossing;
      q -= period * std::floor(q / period + 1e-9);
      if (q < 1e-7) q = 0;
      if (q > 1.2 / u) return false;
      z.extra = q;
    }
    return true;
  }

  // children of c seen from p; `single`: both waves pass the edge p-c in one meeting
  void children(int p, int c, bool single, vector<Child>& kids) const {
    const Record& R = map.at(c);
    double u = (1 - set.reserve) * R.hi, d0 = single ? 0 : offset(c, p);
    const Neighbour* b = find_neighbour(R, p);
    kids.clear();
    for (int q : tree.at(c))
      if (q != p) {
        const Neighbour* n = find_neighbour(R, q);
        kids.push_back({q, wrap01(n->phase - b->phase), n->phase, offset(c, q), 0, 0});
      }
    std::sort(kids.begin(), kids.end(), [](const Child& a, const Child& b) { return a.ahead < b.ahead; });
    for (auto& z : kids) {
      z.crossing = (std::max(0., z.ahead - d0 - z.offset) + std::max(0., 1 - z.ahead - d0 - z.offset)) / u;
      double q = z.crossing / step;
      z.extra = (std::ceil(q - 1e-9) - q) * step;
      if (z.extra < 1e-9) z.extra = 0;
    }
  }

  // laps per period by which robot c leaves its preferred speed (plus 1000 and more if it breaks a limit), wave in at 0, out at a, hold k
  double drive_cost(int p, int c, int state, int k, const vector<Child>& kids) const {
    const Record& R = map.at(c);
    double u = (1 - set.reserve) * R.hi, phase = find_neighbour(R, p)->phase, a = state * step, h = k * step;
    bool single = state == 0;
    double d0 = single ? 0 : offset(c, p);
    Waypoint w[40];
    if (kids.size() > 19) throw std::length_error("a robot with more than 20 neighbours");
    int n = 0;
    w[n++] = {0, phase + d0};
    if (!single) w[n++] = {a, phase - d0};
    for (auto& z : kids) {
      double in = std::max(0., z.ahead - d0 - z.offset) / u + (h + z.extra) / 2,
             out = a - std::max(0., 1 - z.ahead - d0 - z.offset) / u - (h + z.extra) / 2;
      double t = in - period * std::floor(in / period + 1e-9), o = out - period * std::floor(out / period + 1e-9);
      double apart = std::fabs(wrap_half((t - o) / period)) * period;
      if (apart < 1e-6 && z.offset > 1e-6) return 1e6;
      w[n++] = {t, z.phase - z.offset};
      if (apart > 1e-6) w[n++] = {o, z.phase + z.offset};
    }
    for (int i = 1; i < n; i++) {  // insertion sort: by time, then phase
      Waypoint x = w[i];
      int j = i;
      while (j > 0 && (w[j - 1].t > x.t + 1e-9 || (w[j - 1].t > x.t - 1e-9 && w[j - 1].phase > x.phase))) {
        w[j] = w[j - 1];
        j--;
      }
      w[j] = x;
    }
    double s = 0;
    for (int i = 0; i < n; i++) {
      const Waypoint &A = w[i], &B = w[(i + 1) % n];
      double dt = B.t - A.t + (i + 1 == n ? period : 0), gap = gap01(B.phase - A.phase);
      if (n > 1 && dt < 1e-6 && gap < 1e-6) continue;
      if (dt < 1e-6) return 1e6;
      Leg l = best_leg(gap, dt, R.lo, u, R.preferred * dt);
      if (l.violation > 2e-6) s += 1000 + 1000 * l.violation;
      s += std::fabs(l.advance - R.preferred * dt);
    }
    return s;
  }
};

struct Best {
  Table table;
  int first = -1, second = -1;  // the first wave starts at robot `first` and goes to `second`
  bool ok = false;
};

// least deviation among timetables whose peak staleness is within staleness_slack laps of the best one found
inline Best best_table_once(const Map& map, const Tree& tree, const Settings& set) {
  double lap = 0;  // of the slowest robot
  bool chain = true;
  for (auto& a : tree) {
    lap = std::max(lap, 1 / ((1 - set.reserve) * map.at(a.first).hi));
    if (a.second.size() > 2) chain = false;
  }
  int n = tree.size(), cells = n <= 30 ? 40 : 20;  // grid steps per lap
  if (set.region_share == 0 && chain) cells = 20;
  int grid = (int)std::lround(set.K * cells);
  double period = set.K * lap, step = lap / cells;

  vector<std::pair<int, int>> starts;  // where the first wave may start: ends of the tree, in small teams any edge
  int ends = 0;
  for (auto& a : tree)
    if (a.second.size() == 1) {
      if (!chain || ends < 2) starts.push_back({a.first, a.second[0]});
      ends++;
    }
  if (!chain && n <= 16)
    for (auto& a : tree)
      for (int b : a.second)
        if (a.first < b && a.second.size() > 1 && tree.at(b).size() > 1) starts.push_back({a.first, b});

  struct Candidate {
    double staleness, deviation, mu;
    int a, b, state;
    bool bad;
  };
  vector<Candidate> found;
  double freshest = 1e18;
  Optimiser o(map, tree, set, period, step, grid, cells);
  for (double mu : {.03, .15, .5, 2., 10.}) {
    o.set_price(mu);
    for (auto& c : starts) {
      const auto &f = o.solve(c.first, c.second), &h = o.solve(c.second, c.first);
      vector<std::pair<double, int>> v;
      for (int a = 0; a < grid; a++) v.push_back({f.cost[a] + h.cost[(grid - a) % grid], a});
      std::sort(v.begin(), v.end());
      int top = std::min((int)v.size(), chain ? 6 : 40);
      for (int i = 0; i < top && v[i].first <= 1e16; i++) {
        Table t = o.build(c.first, c.second, v[i].second);
        double s = peak_staleness(t, tree, n <= 40 ? 1000 : 1);
        found.push_back({s, t.deviation, mu, c.first, c.second, v[i].second, t.infeasible > 0});
        if (!t.infeasible) freshest = std::min(freshest, s);
      }
    }
  }
  Best best;
  if (found.empty()) return best;
  bool any = false;
  for (auto& r : found) any |= !r.bad;
  double limit = freshest + set.staleness_slack * lap;
  const Candidate* b = nullptr;
  for (auto& r : found)
    if ((!any || (!r.bad && r.staleness <= limit + 1e-6)) && (!b || r.deviation < b->deviation - 1e-9)) b = &r;
  o.set_price(b->mu);
  best.table = o.build(b->a, b->b, b->state);
  best.table.staleness = b->staleness;
  best.table.K = set.K;
  best.table.infeasible = b->bad;
  best.table.region_share = set.region_share;
  best.first = b->a;
  best.second = b->b;
  best.ok = true;
  return best;
}

// If no timetable fits every robot's speed range: first give up the head start, then lengthen the period.
inline Best best_table(const Map& map, const Tree& tree, const Settings& set) {
  Best best = best_table_once(map, tree, set);
  Settings s = set;
  for (int k = 0; k < 5 && best.ok && best.table.infeasible > 0; k++) {
    if (k == 0 && set.region_share > 0)
      s.region_share = 0;
    else
      s.K += .5;
    Best q = best_table_once(map, tree, s);
    if (q.ok) best = q;
  }
  return best;
}

// Speeds up the simulation only: equal inputs give equal outputs, so robots with the same map share one computation.  Nothing leaks
// from robot to robot, because the key is the complete input.
inline std::shared_ptr<const Best> best_table_cached(const Map& map, const Tree& tree, const Settings& set) {
  static thread_local std::map<std::string, std::shared_ptr<const Best>> cache;
  std::string key;
  auto put = [&](double x) { key.append((const char*)&x, sizeof x); };
  for (double x : {set.K, set.region_share, set.reserve, set.staleness_slack}) put(x);
  for (auto& a : tree) {
    const Record& r = map.at(a.first);
    for (double x : {(double)a.first, r.preferred, r.lo, r.hi}) put(x);
    for (auto& n : r.neighbours)
      if (n.live)
        for (double x : {(double)n.id, n.phase, (double)n.same_way, n.half_width}) put(x);
    for (int b : a.second) put(-b - 1);
  }
  auto i = cache.find(key);
  if (i != cache.end()) return i->second;
  if (cache.size() > 3000) cache.clear();
  return cache[key] = std::make_shared<Best>(best_table(map, tree, set));
}
}  // namespace protocol
