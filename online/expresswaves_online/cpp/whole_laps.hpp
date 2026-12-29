// whole_laps.hpp -- timetables for a poor radio, computed on board from the map of a row of robots.
//
// Every robot drives a whole number of laps per period.  A link has several meetings per period, and each meeting carries news both ways, so a
// lost meeting costs a lap or so and not a period.  The search looks for the least deviation from the preferred speeds subject to
//
//     mean staleness, when the share `loss` of all meetings fails  <=  `staleness` x that of one common speed, the fastest preferred one.
//
// The staleness of a candidate is measured by playing it with the same lost meetings for every candidate.  All random numbers come from the map:
// robots with the same map (and the same program) find the same timetable.  Only rows of up to 40 robots; a ring is cut open; other graphs are
// refused.  So is every timetable that breaks a speed limit, and one that is no better than one common speed gives way to that.
// Inside this file: speed 1 = the fastest preferred speed of the team, time 1 = one lap at that speed.
#pragma once
#include "timetable.hpp"

namespace whole_laps {
using protocol::wrap01;
using std::vector;

const size_t MOST_ROBOTS = 40;  // the time of the search grows like the cube of their number: .7 s for 11 robots, half a minute for 40

struct Random {  // xorshift; not from the standard library, so that every compiler draws the same numbers
  uint64_t state = 88172645463325252ull;
  uint64_t next() {
    state ^= state << 13;
    state ^= state >> 7;
    return state ^= state << 17;
  }
  double uniform() { return (next() >> 11) * 0x1p-53; }
  int below(int n) { return next() % n; }
};

struct Row {
  vector<int> id;  // from one end to the other, the end with the smaller id first
  vector<double> want, lowest, top;
  vector<double> across;  // laps from the contact with the left neighbour to the one with the right neighbour
  double unit = 1;        // fastest preferred speed, laps per minute
  int size() const { return id.size(); }
  int links() const { return id.size() - 1; }
  double longer() const { return std::max(1., links() / 10.); }  // than the 11 robots for which numbers of steps and laps were chosen
};

// Is this tree a row?  Then its robots in order, else nothing.
inline vector<int> in_a_row(const protocol::Tree& tree) {
  vector<int> order;
  for (auto& a : tree) {
    if (a.second.size() > 2) return {};
    if (a.second.size() == 1 && order.empty()) order.push_back(a.first);
  }
  if (order.empty()) return {};
  for (int before = -1; order.size() < tree.size();) {
    int next = -1;
    for (int b : tree.at(order.back()))
      if (b != before) next = b;
    if (next < 0) return {};
    before = order.back();
    order.push_back(next);
  }
  return order;
}

inline Row read_row(const protocol::Map& map, const vector<int>& order, double reserve) {
  Row row;
  row.id = order;
  row.unit = 0;
  for (int i : order) row.unit = std::max(row.unit, map.at(i).preferred);
  for (int i = 0; i < row.size(); i++) {
    const protocol::Record& r = map.at(order[i]);
    row.want.push_back(std::min(r.preferred, r.hi) / row.unit);
    row.lowest.push_back(std::min(r.lo, .9 * r.hi) / row.unit);
    row.top.push_back((1 - reserve) * r.hi / row.unit);
    double laps = .5;
    if (i > 0 && i + 1 < row.size()) {
      laps = wrap01(find_neighbour(r, order[i + 1])->phase - find_neighbour(r, order[i - 1])->phase);
      if (laps < .02) laps += 1;  // two contacts at the same place: a lap in between
    }
    row.across.push_back(laps);
  }
  return row;
}

struct Meetings {
  double period = 1;
  vector<vector<double>> at;  // link -> times in [0, period), ascending
  void tidy(int first, int last) {
    for (int e = first; e <= last; e++) {
      for (double& t : at[e]) t = period * wrap01(t / period);
      std::sort(at[e].begin(), at[e].end());
    }
  }
};

// ---- deviation ---------------------------------------------------------------------------------------------------------------------
const double BROKEN = 3;  // price of a leg that breaks a speed limit; an honest leg costs less than 2

// From one meeting to the next in time dt: the possible number of laps closest to the wish.  Returns the difference, plus a price for broken limits.
inline double leg(const Row& row, int i, double dt, bool from_right, bool to_right) {
  const double laps = from_right == to_right ? 1 : from_right ? 1 - row.across[i] + (row.across[i] > 1) : row.across[i], wish = row.want[i] * dt;
  const double whole = std::max(0., std::floor(wish - laps));
  double best = 1e9;
  for (double driven : {laps + whole, laps + whole + 1}) {
    double broken = std::max(driven - row.top[i] * dt, row.lowest[i] * dt - driven);
    best = std::min(best, std::fabs(driven - wish) + (broken > 1e-9 ? BROKEN + 100 * broken : 0));
  }
  return best;
}

template <class F>  // f(cost of the leg) for every leg of robot i in a period
void for_legs(const Row& row, const Meetings& m, int i, F f) {
  static thread_local vector<std::pair<double, bool>> stops;  // time, with the right neighbour?
  stops.clear();
  if (i > 0)
    for (double t : m.at[i - 1]) stops.push_back({t, false});
  if (i < row.links())
    for (double t : m.at[i]) stops.push_back({t, true});
  std::sort(stops.begin(), stops.end());
  for (size_t k = 0; k < stops.size(); k++) {
    const auto &a = stops[k], &b = stops[(k + 1) % stops.size()];
    f(leg(row, i, b.first - a.first + (k + 1 == stops.size() ? m.period : 0), a.second, b.second));
  }
}

inline double deviation_of(const Row& row, const Meetings& m, int i) {
  double sum = 0;
  for_legs(row, m, i, [&](double cost) { sum += cost; });
  return sum / m.period;
}

inline bool keeps_limits(const Row& row, const Meetings& m) {
  bool all = true;
  for (int i = 0; i < row.size(); i++) for_legs(row, m, i, [&](double cost) { all &= cost < BROKEN; });
  return all;
}

inline double deviation(const Row& row, const Meetings& m) {
  double sum = 0;
  for (int i = 0; i < row.size(); i++) sum += deviation_of(row, m, i);
  return sum;
}

// ---- mean staleness with lost meetings ----------------------------------------------------------------------------------------------
// Eight independent runs at once.  In a row the oldest news is always that of one end robot at the other end.
const int LANES = 8, DRAWS = 1 << 13;
typedef float Lanes __attribute__((vector_size(4 * LANES)));
typedef int Mask __attribute__((vector_size(4 * LANES)));

class Losses {  // which meetings take place: the same draws for every candidate
 public:
  Losses(int links, double loss, uint64_t seed) : works(links, vector<Mask>(DRAWS)) {
    Random random;
    random.state ^= seed * 0x9E3779B97F4A7C15ull;
    for (int k = 0; k < 20; k++) random.next();
    for (auto& link : works)
      for (auto& w : link)
        for (int l = 0; l < LANES; l++) w[l] = random.uniform() >= loss ? -1 : 0;
  }
  double mean_staleness(const Meetings& m, double warm_up, double length, int first_draw = 0) const {
    const int links = works.size(), warm = std::ceil(warm_up / m.period), periods = warm + std::ceil(length / m.period);
    static thread_local vector<std::pair<double, int>> order;
    order.clear();
    for (int e = 0; e < links; e++)
      for (double t : m.at[e]) order.push_back({t, e});
    std::sort(order.begin(), order.end());
    const Lanes zero = {};
    static thread_local vector<Lanes> of_first, of_last;  // at robot i: the time stamp of its news about the first and about the last robot
    static thread_local vector<int> draw;
    of_first.assign(links + 1, zero - 1e6f);
    of_last.assign(links + 1, zero - 1e6f);
    draw.assign(links, first_draw);
    Lanes sum = zero, oldest = zero;
    const float start = warm * m.period;
    float before = start;
    for (int p = 0; p < periods; p++)
      for (auto& [time, e] : order) {
        const Mask works_now = works[e][draw[e]++ & (DRAWS - 1)];
        const float t = p * m.period + time;
        const Lanes now = zero + t;
        Lanes a = larger(e == 0 ? now : of_first[e], of_first[e + 1]), b = larger(e == links - 1 ? now : of_last[e + 1], of_last[e]);
        of_first[e] = works_now ? a : of_first[e];
        of_first[e + 1] = works_now ? a : of_first[e + 1];
        of_last[e + 1] = works_now ? b : of_last[e + 1];
        of_last[e] = works_now ? b : of_last[e];
        if (e == 0 || e == links - 1) {
          if (p >= warm) {
            sum += (t - before) * (.5f * (t + before) - oldest);
            before = t;
          }
          oldest = smaller(of_first[links], of_last[0]);
        }
      }
    double total = 0;
    for (int l = 0; l < LANES; l++) total += sum[l];
    return total / LANES / (before - start);
  }

 private:
  vector<vector<Mask>> works;
  static Lanes larger(Lanes a, Lanes b) { return a > b ? a : b; }
  static Lanes smaller(Lanes a, Lanes b) { return a < b ? a : b; }
};

// ---- the search --------------------------------------------------------------------------------------------------------------------------
class Search {
 public:
  Search(const Row& r, double loss_, double staleness, double steps_)
      : row(r), loss(loss_), allowed(staleness), steps(steps_ * r.longer()), exam(r.links(), loss_, 99) {
    slowest_news = allowed * row.links() * (.5 + loss / (1 - loss));
    for (int i = 0; i < row.size(); i++) random.state ^= (uint64_t)((row.want[i] + i) * 1e6) * 7919ull;
    for (int k = 0; k < 20; k++) random.next();
    reference = examined(common_speed(1, 1));
  }

  // One speed for everybody: as slow as allowed, but not below the median preferred speed, where slower costs deviation again.
  Meetings best_common_speed() const { return common_speed(1, speed()); }

  // `found` = false: neither the search nor one common speed gives a timetable within all speed limits.
  Meetings best_whole_laps(bool& found) {
    const int STARTS = 24, FINALISTS = 4;
    vector<std::pair<double, Meetings>> drafts;
    for (int k = 0; k < STARTS; k++) {
      const double period = k < 3 ? 3 + k + random.uniform() : 3 + 4.5 * random.uniform();
      Meetings start = k == 0 ? common_speed(5, speed()) : by_lap_counts(period, std::max(1.02, allowed * (.86 + .14 * random.uniform())));
      drafts.push_back(anneal(start, .5 / STARTS, .3, .004, 60, 1 + k % 4, false));
    }
    std::stable_sort(drafts.begin(), drafts.end(), [](auto& a, auto& b) { return a.first < b.first; });
    Meetings best = best_common_speed();
    found = keeps_limits(row, best);
    double best_cost = found ? judged(best) : 1e18;  // what the search finds must be better than that
    for (int k = 0; k < FINALISTS; k++) {
      Meetings m = anneal(drafts[k].second, .08, .02, .002, 100, 20 + k, true).second;
      m = anneal(m, .045, .004, .0004, 400, 50 + k, true).second;
      const double c = judged(m);
      if (c < best_cost && keeps_limits(row, m)) {
        best_cost = c;
        best = m;
        found = true;
      }
    }
    return best;
  }

  double examined(const Meetings& m) const {  // mean staleness on draws that the annealing does not use
    double sum = 0;
    for (int k = 0; k < 4; k++) sum += exam.mean_staleness(m, warm_up(60), 2000, k * 1999);
    return sum / 4;
  }

 private:
  const Row& row;
  const double loss, allowed, steps;
  Losses exam;
  Random random;
  double slowest_news;  // laps that news needs from one end of the row to the other in a timetable that is just allowed, roughly
  double reference;

  // Laps before the measurement of staleness begins, `usual` of them in rows of 11.  In long rows news needs longer to reach the other end.
  double warm_up(double usual) const { return std::max(usual, usual / 14 * slowest_news); }

  double judged(const Meetings& m) const { return cost(deviation(row, m), examined(m) / reference); }
  double cost(double dev, double relative) const { return dev + 25 * std::max(0., relative - allowed) + .05 * relative; }

  double speed() const {
    vector<double> want = row.want;
    std::sort(want.begin(), want.end());
    const double middle = std::max(want[want.size() / 2], *std::max_element(row.lowest.begin(), row.lowest.end()));
    return std::min(*std::min_element(row.top.begin(), row.top.end()), std::max(middle, 1 / allowed));
  }

  Meetings common_speed(int laps, double v) const {  // news from the first robot to the last never waits
    Meetings m;
    m.period = laps / v;
    m.at.resize(row.links());
    double phase = 0;
    for (int e = 0; e < row.links(); e++) {
      for (int k = 0; k < laps; k++) m.at[e].push_back((k + phase) / v);
      phase += row.across[e + 1];
    }
    m.tidy(0, row.links() - 1);
    return m;
  }

  // A start for the annealing: laps per period for each robot by a dynamic programme along the row, meetings evenly spaced.
  // Expected wait at a link that meets c times per period: (1/2 + loss / (1 - loss)) * period / c.
  Meetings by_lap_counts(double period, double relative) {
    const int n = row.size(), most = std::max(1, (int)std::floor(period + 1e-9));
    const double wait = (.5 + loss / (1 - loss)) * period, target = row.links() * wait / period * relative;
    auto own = [&](int laps, int i) { return std::fabs(laps / period - row.want[i]) + (laps > row.top[i] * period ? 5 : 0); };
    vector<int> best(n, most);
    double low = 1e-4, high = 30;  // price of waiting
    for (int round = 0; round < 30; round++) {
      const double price = std::sqrt(low * high);
      vector<vector<int>> from(n, vector<int>(most + 1));
      vector<double> value(most + 1);
      for (int c = 1; c <= most; c++) value[c] = own(c, 0);
      for (int i = 1; i < n; i++) {
        vector<double> next(most + 1, 1e18);
        for (int c = 1; c <= most; c++) {
          for (int b = 1; b <= most; b++) {
            const double v = value[b] + price * wait / std::min(b, c);
            if (v < next[c]) {
              next[c] = v;
              from[i][c] = b;
            }
          }
          next[c] += own(c, i);
        }
        value = next;
      }
      vector<int> laps(n);
      laps[n - 1] = std::min_element(value.begin() + 1, value.end()) - value.begin();
      for (int i = n - 1; i > 0; i--) laps[i - 1] = from[i][laps[i]];
      double waits = 0;
      for (int e = 0; e < row.links(); e++) waits += wait / std::min(laps[e], laps[e + 1]);
      if (waits > target) {
        low = price;
      } else {
        high = price;
        best = laps;
      }
    }
    Meetings m;
    m.period = period;
    m.at.resize(row.links());
    double t = random.uniform() * period;
    for (int e = 0; e < row.links(); e++) {
      const int c = std::min(best[e], best[e + 1]);
      for (int k = 0; k < c; k++) m.at[e].push_back(t + k * period / c);
      t += .5 * period / c;
    }
    m.tidy(0, row.links() - 1);
    return m;
  }

  // One random change; returns the links it touches, or an empty range if it is impossible.
  std::pair<int, int> change(Meetings& m, bool counts_too) {
    static const double ALL[] = {.6, .7, .76, .82, .9, .96}, KEEP_COUNTS[] = {.75, .825, .825, .825, .875, 1};
    const double *up_to = counts_too ? ALL : KEEP_COUNTS, kind = random.uniform();
    const int links = row.links(), e = random.below(links);
    auto& at = m.at[e];
    auto spread = [&](double x) { return (random.uniform() - .5) * x; };
    if (kind < up_to[0]) {  // move one meeting
      const double size = random.uniform() < .3 ? 2 : random.uniform() < .5 ? .3 : .05;
      at[random.below(at.size())] += spread(size);
      return {e, e};
    }
    if (kind < up_to[1]) {  // move all meetings of some links in a row
      const int last = e + random.below(links - e);
      const double by = spread(.4);
      for (int k = e; k <= last; k++)
        for (double& t : m.at[k]) t += by;
      return {e, last};
    }
    if (kind < up_to[3]) {  // one meeting more or less
      if (kind < up_to[2])
        at.push_back(random.uniform() * m.period);
      else if (at.size() > 1)
        at.erase(at.begin() + random.below(at.size()));
      else
        return {0, -1};
      return {e, e};
    }
    if (kind < up_to[4]) {  // stretch everything
      const double by = 1 + spread(.06) * random.uniform();
      m.period *= by;
      for (auto& link : m.at)
        for (double& t : link) t *= by;
      return {0, links - 1};
    }
    if (kind < up_to[5]) {  // move the meetings along the path of a message
      const int last = e + random.below(links - e);
      const double slope = random.next() & 1 ? .5 : -.5, by = spread(.5);
      double t = random.uniform() * m.period;
      for (int k = e; k <= last; k++) {
        if (k > e) t += slope;
        double* nearest = nullptr;
        double distance = .3;
        for (double& x : m.at[k])
          if (double d = std::fabs(std::remainder(x - t, m.period)); d < distance) {
            distance = d;
            nearest = &x;
          }
        if (nearest) {
          t = *nearest;
          *nearest += by;
        }
      }
      return {e, last};
    }
    const double cut = random.uniform() * m.period, by = spread(.6);  // put in or take out some time
    if (m.period + by < 1.05) return {0, -1};
    for (auto& link : m.at)
      for (double& t : link)
        if (t > cut) t = std::max(cut, t + by);
    m.period += by;
    return {0, links - 1};
  }

  std::pair<double, Meetings> anneal(const Meetings& start, double share, double hot, double cold, double length, int seed, bool counts_too) {
    const Losses losses(row.links(), loss, seed);
    const double warm = warm_up(40);
    length *= row.longer();
    const double unit = losses.mean_staleness(common_speed(1, 1), warm, length);
    Meetings now = start, best = start;
    vector<double> each(row.size());
    double sum = 0;
    for (int i = 0; i < row.size(); i++) sum += each[i] = deviation_of(row, now, i);
    double c = cost(sum, losses.mean_staleness(now, warm, length) / unit), best_cost = c;
    const int rounds = std::max(1., share * steps);
    for (int k = 0; k < rounds; k++) {
      const double temperature = hot * std::pow(cold / hot, (double)k / rounds);
      Meetings trial = now;
      const auto [first, last] = change(trial, counts_too);
      if (last < first) continue;
      trial.tidy(first, last);
      vector<double> each_then = each;
      double sum_then = sum;
      for (int i = first; i <= last + 1; i++) {
        each_then[i] = deviation_of(row, trial, i);
        sum_then += each_then[i] - each[i];
      }
      const double limit = c - temperature * std::log(random.uniform() + 1e-300);
      if (sum_then > limit) continue;  // staleness can only add to the cost, and it takes most of the time
      const double c_then = cost(sum_then, losses.mean_staleness(trial, warm, length) / unit);
      if (c_then >= limit) continue;
      now = trial;
      each = each_then;
      sum = sum_then;
      c = c_then;
      if (c < best_cost) {
        best_cost = c;
        best = now;
      }
    }
    return {best_cost, best};
  }
};

// ---- the timetable in the form that robots exchange ------------------------------------------------------------------------------------
inline protocol::Best best_table(const protocol::Map& map, const protocol::Tree& tree, const protocol::Settings& set, double steps) {
  protocol::Best best;
  const vector<int> order = in_a_row(tree);
  if (order.size() < 2 || order.size() > MOST_ROBOTS) return best;
  const Row row = read_row(map, order, set.reserve);
  Search search(row, set.planned_loss, set.planned_staleness, steps);
  Meetings m = search.best_common_speed();
  bool found = keeps_limits(row, m);
  if (set.whole_laps != 2) m = search.best_whole_laps(found);
  if (!found) return best;
  protocol::Table& table = best.table;
  table.period = m.period / row.unit;
  table.K = m.period;
  table.staleness = search.examined(m) / row.unit;
  table.deviation = deviation(row, m) * row.unit;
  for (int e = 0; e < row.links(); e++) {
    protocol::TableEdge link{order[e], order[e + 1], m.at[e][0] / row.unit, m.at[e][0] / row.unit, true, {}};
    for (double t : m.at[e]) link.meetings.push_back(t / row.unit);
    table.add(link);
  }
  best.first = order[0];
  best.second = order[1];
  best.ok = true;
  return best;
}

inline std::shared_ptr<const protocol::Best> best_table_cached(const protocol::Map& map, const protocol::Tree& tree, const protocol::Settings& set,
                                                               double steps) {
  static thread_local std::map<vector<double>, std::shared_ptr<const protocol::Best>> cache;  // saves time in the simulator, changes nothing
  vector<double> key{set.whole_laps, set.planned_loss, set.planned_staleness, set.reserve, steps};
  for (auto& a : tree) {
    const protocol::Record& r = map.at(a.first);
    key.insert(key.end(), {(double)a.first, r.preferred, r.lo, r.hi});
    for (int b : a.second) key.insert(key.end(), {-b - 1., find_neighbour(r, b)->phase});
  }
  auto& found = cache[key];
  if (!found) found = std::make_shared<protocol::Best>(best_table(map, tree, set, steps));
  return found;
}
}  // namespace whole_laps
