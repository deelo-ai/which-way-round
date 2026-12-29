// simulator.hpp -- event-driven simulator of robots on closed loops that exchange news only while they are in radio range.
//
// WORLD      Robot i is at path[i].at(phase_i); its lap rate is piecewise constant between events and never negative.
// CONTACT    Robots i, j are in contact while their distance is at most `radius`.  Beginning and end are found from the positions, by
//            stepping to the root of second-order bounds on the distance g = |D|, D = x_i - x_j, |D''| <= acc:
//                 g(t+h) >= g + g'h - acc h^2/2     and     g(t+h) <= g + g'h + (acc + |D'|^2/g) h^2/2.
//            No contact and no separation can be stepped over, whatever the shape of the contact region (tolerance 1e-9 radius).
// NEWS       newest[i][j] is the newest time stamp robot i holds about robot j.  Robots linked by live contacts share everything at
//            once.  Staleness(t) = max over i != j of (t - newest[i][j]) is therefore an exact sawtooth of slope 1.
//
// The metrics never read a controller's intentions: contacts come from positions, deviations from the phase really driven.
#pragma once
#include <cstdint>
#include <queue>
#include <random>
#include <stdexcept>
#include <utility>
#include <vector>

#include "geometry.hpp"

namespace loops {
struct Simulator;

// A rule that sets speeds.  To respect the information barrier it may touch only the robots named in the call.
struct Controller {
  virtual ~Controller() {}
  virtual void start(Simulator&) {}                          // t = 0; everybody has its preferred speed unless changed here
  virtual void contact(Simulator&, int /*i*/, int /*j*/) {}  // i < j have just come into range (news already exchanged)
  virtual void parting(Simulator&, int /*i*/, int /*j*/) {}  // i < j have just gone out of range
  virtual void timer(Simulator&, int /*i*/, int /*tag*/) {}  // a timer of robot i has fired (held back while i is switched off)
  virtual void tick(Simulator&, int /*i*/) {}                // every noise_dt, for robots that re-aim themselves
  virtual void reset(Simulator&, int /*i*/) {}               // robot i has come back with an empty memory
  // Should robot i's own wheel loop hold it on the integral of its commanded speed?  (false: the rule re-aims at tick())
  virtual bool holds_schedule(int /*i*/) const { return true; }
};

struct Simulator {
  // ---- team
  const int n;
  const double radius;
  const std::vector<Path> path;
  const std::vector<double> preferred;
  std::vector<double> lo, hi;
  struct Pair {
    int i, j;
    bool in = false;
    bool failed = false;   // in radio range, but this meeting is lost: nothing is exchanged until the robots have parted and met again
    uint32_t version = 0;  // outdated events of this pair are recognised by an old version
    double since = 0;
  };
  std::vector<Pair> pairs;
  std::vector<std::vector<int>> pairs_of;

  // ---- options
  double noise = 0;           // relative speed error, standard deviation; drawn anew every noise_dt ...
  double noise_dt = 0;        // (this is also the period of the robots' own wheel loop)
  double noise_time = 0;      // ... or, if > 0, correlated over this time
  double servo_gain = 1;      // the accumulated slip is removed over noise_time (or noise_dt)
  bool saturate = false;      // the true speed never exceeds hi
  bool phase_memory = false;  // robots hold their own phase schedule modulo whole laps: a robot more than .3 lap behind lets that lap
                              // go; the correction is at most 30 % of the speed
  double lost_meetings = 0;   // share of the meetings that fail, drawn once per meeting
  uint64_t seed = 1;
  double measure_from = 0, sample_dt = 0, tolerance = 1e-9;
  bool sample_state = false, log_contacts = false, log_speeds = false;

  // ---- results
  struct Totals {
    double time = 0, staleness = 0, staleness_peak = 0, deviation = 0, deviation_peak = 0, jain = 0, heard = 0, heard_peak = 0;
  } totals;                     // integrals over [measure_from, end]
  double informed_at = INF;     // first time every pair has communicated
  long long pairs_unheard = 0;  // ordered pairs (i, j) in which i has never heard of j
  double limit_slack = INF;     // smallest distance of a commanded speed from its limits (negative: a limit was broken)
  long long n_events = 0, n_steps = 0;
  long long n_contacts = 0, n_failed = 0;  // meetings, and those among them that were lost
  std::vector<double> out_staleness, out_heard, out_deviation, out_jain;
  std::vector<float> out_phase, out_speed;
  struct Contact {
    int i, j;
    double from, until;
  };
  std::vector<Contact> contact_log;
  struct SpeedChange {
    double t;
    int i;
    double phase, speed;
  };
  std::vector<SpeedChange> speed_log;
  struct Drop {
    double t, staleness;  // just before the drop
  };
  std::vector<Drop> drops;

  Simulator(std::vector<Path> paths, double range, std::vector<double> preferred_speeds, std::vector<double> phases)
      : n(paths.size()),
        radius(range),
        path(std::move(paths)),
        preferred(preferred_speeds),
        lo(n, 0.),
        hi(n, INF),
        pairs_of(n),
        commanded(preferred_speeds),
        speed(preferred_speeds),
        phase0(phases),
        time0(n, 0.),
        schedule(phases),
        schedule_t(n, 0.),
        error(n, 0.),
        factor(n, 1.),
        off(n, 0),
        dev(n, 0.) {
    if ((int)preferred.size() != n || (int)phases.size() != n) throw std::runtime_error("one preferred speed and one phase per robot");
  }

  void add_pair(int i, int j) {
    if (i > j) std::swap(i, j);
    pairs_of[i].push_back(pairs.size());
    pairs_of[j].push_back(pairs.size());
    pairs.push_back({i, j});
  }

  // all pairs whose loops ever come within range, and perhaps a few more (sampling plus a Lipschitz margin; sweep over bounding boxes)
  void find_pairs(int samples = 96) {
    const int N = samples;
    std::vector<double> X(n * N), Y(n * N), x0(n, INF), x1(n, -INF), y0(n, INF), y1(n, -INF);
    for (int i = 0; i < n; i++) {
      for (int k = 0; k < N; k++) {
        double x, y;
        path[i].at((double)k / N, x, y);
        X[i * N + k] = x;
        Y[i * N + k] = y;
        x0[i] = std::min(x0[i], x);
        x1[i] = std::max(x1[i], x);
        y0[i] = std::min(y0[i], y);
        y1[i] = std::max(y1[i], y);
      }
      double margin = path[i].max_speed / 2 / N;
      x0[i] -= margin;
      x1[i] += margin;
      y0[i] -= margin;
      y1[i] += margin;
    }
    auto close = [&](int i, int j) {
      if (y0[j] > y1[i] + radius || y0[i] > y1[j] + radius) return false;
      double lim = radius + (path[i].max_speed + path[j].max_speed) / 2 / N;
      lim *= lim;
      for (int k = 0; k < N; k++)
        for (int l = 0; l < N; l++) {
          double dx = X[i * N + k] - X[j * N + l], dy = Y[i * N + k] - Y[j * N + l];
          if (dx * dx + dy * dy <= lim) return true;
        }
      return false;
    };
    std::vector<int> order(n);
    for (int i = 0; i < n; i++) order[i] = i;
    std::sort(order.begin(), order.end(), [&](int a, int b) { return x0[a] < x0[b]; });
    std::vector<std::pair<int, int>> found;
    for (int a = 0; a < n; a++)
      for (int b = a + 1; b < n && x0[order[b]] <= x1[order[a]] + radius; b++)
        if (close(order[a], order[b])) found.push_back(std::minmax(order[a], order[b]));
    std::sort(found.begin(), found.end());
    for (auto& e : found) add_pair(e.first, e.second);
  }

  // ---- faults, to be announced before run()
  void switch_off_at(int i, double when) { push(when, OFF, i); }  // radio and wheels stop
  // phase >= 0: it reappears there; blank: its memory is lost
  void switch_on_at(int i, double when, double phase, bool blank) {
    returns.push_back({phase, blank});
    push(when, ON, i, returns.size() - 1);
  }
  // from now on the wheels turn at this fraction of the speed (0 = halted); the radio works
  void slow_at(int i, double when, double fraction) {
    fractions.push_back(fraction);
    push(when, SLOW, i, fractions.size() - 1);
  }

  // ---- for controllers --------------------------------------------------------------------------------------------------------------
  double now() const { return t; }
  double phase(int i) const { return phase(i, t); }
  double commanded_speed(int i) const { return commanded[i]; }
  double true_speed(int i) const { return speed[i]; }
  double distance(int i, int j) const { return distance(i, j, t); }
  double knows(int i, int j) const {  // newest time stamp i holds about j (-inf: never heard)
    return i == j || group[i] == group[j] ? t : newest[(size_t)i * n + j];
  }
  void set_speed(int i, double v) {
    limit_slack = std::min(limit_slack, std::min(v - lo[i], hi[i] - v));
    schedule[i] = rule && rule->holds_schedule(i) ? schedule[i] + commanded[i] * (t - schedule_t[i]) : phase(i);
    schedule_t[i] = t;
    commanded[i] = v;
    apply(i, real_speed(i));
  }
  void set_timer(int i, double when, int tag = 0) { push(std::max(when, t), TIMER, i, tag); }
  void place(int i, double at_phase) {  // only from Controller::start
    phase0[i] = at_phase;
    time0[i] = 0;
  }

  // ---- run ------------------------------------------------------------------------------------------------------------------------------
  void run(double until, Controller* controller) {
    end = until;
    rule = controller;
    forget_everything();
    double fastest = 0;
    for (double x : speed) fastest = std::max(fastest, x);
    look_ahead = 1.5 / std::max(fastest, 1e-300);
    random.seed(seed);
    if (pairs.empty()) find_pairs();
    if (log_speeds)
      for (int i = 0; i < n; i++) speed_log.push_back({0, i, phase0[i], speed[i]});
    rule->start(*this);
    running = true;
    if ((noise > 0 || phase_memory) && noise_dt > 0)
      for (int i = 0; i < n; i++) push(0, TICK, i);
    for (auto& p : pairs)  // robots already in range
      if (distance(p.i, p.j, 0) <= radius) {
        n_contacts++;
        if (meeting_fails(p)) continue;
        p.in = true;
        merge(p.i, p.j);
      }
    for (auto& p : pairs)
      if (p.in) rule->contact(*this, p.i, p.j);
    for (size_t e = 0; e < pairs.size(); e++) schedule_pair(e);
    while (!queue.empty() && queue.top().t <= end) {
      Event e = queue.top();
      queue.pop();
      if (e.kind == PAIR && e.version != pairs[e.a].version) continue;
      n_events++;
      double before = oldest();
      advance(e.t);
      handle(e);
      if (oldest() > before && before > -INF) drops.push_back({t, t - before});
    }
    advance(end);
    for (auto& p : pairs)
      if (p.in && log_contacts) contact_log.push_back({p.i, p.j, p.since, end});
    running = false;
  }

  // time after which staleness never again exceeds the threshold (inf: it does so at the end)
  double settled_below(double threshold) const {
    double last = 0;
    for (auto& x : drops)
      if (x.staleness > threshold) last = x.t;
    return oldest() != INF && t - oldest() > threshold ? INF : last;
  }

 private:
  double t = 0, end = 0, look_ahead = 0;
  bool running = false;
  Controller* rule = nullptr;
  std::mt19937_64 random;
  // motion: phase = phase0 + speed * (t - time0)
  std::vector<double> commanded, speed, phase0, time0;
  std::vector<double> schedule, schedule_t;  // where the robot would be without errors, and when that was computed
  std::vector<double> error, factor;         // current relative speed error; fault factor
  std::vector<char> off;

  // ---- events
  enum { PAIR, TIMER, TICK, OFF, ON, SLOW };
  struct Event {
    double t;
    int kind, a, b;
    uint32_t version;
    uint64_t order;
    bool operator<(const Event& o) const { return t != o.t ? t > o.t : order > o.order; }
  };
  std::priority_queue<Event> queue;
  uint64_t order = 0;
  struct Return {
    double phase;
    bool blank;
  };
  std::vector<Return> returns;
  std::vector<double> fractions;
  std::vector<std::pair<int, int>> held_timers;  // timers (robot, tag) that fired while the robot was off

  void push(double when, int kind, int a, int b = 0, uint32_t version = 0) { queue.push({when, kind, a, b, version, order++}); }

  void handle(const Event& e) {
    const int i = e.a;
    switch (e.kind) {
      case PAIR:
        return change_contact(e.a, e.b == 1);
      case TIMER:
        if (off[i])
          held_timers.push_back({i, e.b});
        else
          rule->timer(*this, i, e.b);
        return;
      case TICK: {
        double z = noise * std::normal_distribution<>()(random);
        if (noise_time > 0 && t > 0) {
          double a = std::exp(-noise_dt / noise_time);
          z = a * error[i] + std::sqrt(1 - a * a) * z;
        }
        error[i] = std::max(-.9, z);
        if (!off[i]) {
          apply(i, real_speed(i));
          if (phase_memory || noise_time > 0) rule->tick(*this, i);
        }
        return push(t + noise_dt, TICK, i);
      }
      case OFF:
        if (off[i]) return;
        for (int k : pairs_of[i])
          if (pairs[k].in) lose_contact(pairs[k]);
        off[i] = 1;
        apply(i, 0);
        for (int k : pairs_of[i]) {
          pairs[k].version++;
          pairs[k].failed = false;
        }
        return;
      case ON: {
        if (!off[i]) return;
        off[i] = 0;
        Return r = returns[e.b];
        if (r.phase >= 0) {
          phase0[i] = std::floor(phase(i)) + r.phase;
          time0[i] = t;
        }
        if (r.blank) {
          forget(i);
          rule->reset(*this, i);
        }
        if (!phase_memory || r.blank) restart_schedule(i);
        apply(i, real_speed(i));
        for (int k : pairs_of[i]) schedule_pair(k);
        std::vector<std::pair<int, int>> held;
        held.swap(held_timers);
        for (auto& x : held) {
          if (x.first == i)
            rule->timer(*this, i, x.second);
          else
            held_timers.push_back(x);
        }
        return;
      }
      case SLOW:
        factor[i] = fractions[e.b];
        if (!phase_memory) restart_schedule(i);
        return apply(i, real_speed(i));
    }
  }

  void restart_schedule(int i) {
    schedule[i] = phase(i);
    schedule_t[i] = t;
  }

  // ---- motion
  double phase(int i, double when) const { return phase0[i] + speed[i] * (when - time0[i]); }

  double real_speed(int i) const {  // command, own phase correction, speed error, limit, fault
    if (off[i]) return 0.;
    double v = commanded[i];
    if ((noise > 0 || phase_memory) && noise_dt > 0 && rule && rule->holds_schedule(i)) {
      double slip = schedule[i] + commanded[i] * (t - schedule_t[i]) - phase(i), over = noise_time > 0 ? noise_time : noise_dt;
      if (phase_memory) slip -= std::ceil(slip - .3);
      double c = servo_gain * slip / over;
      if (phase_memory) c = std::max(-.3 * v, std::min(.3 * v, c));
      v += c;
    }
    v = std::max(0., v * (1 + error[i]));
    if (saturate) v = std::min(v, hi[i]);
    return v * factor[i];
  }

  void apply(int i, double v) {
    phase0[i] = phase(i);
    time0[i] = t;
    if (v == speed[i]) return;
    speed[i] = v;
    double x = std::abs(v - preferred[i]);
    if (x < 1e-13 * std::abs(preferred[i])) x = 0;
    dev_sum += x - dev[i];
    dev_sum2 += x * x - dev[i] * dev[i];
    dev[i] = x;
    if (++dev_updates > 4 * n + 64) {  // against accumulated rounding
      dev_updates = 0;
      dev_sum = dev_sum2 = 0;
      for (double z : dev) {
        dev_sum += z;
        dev_sum2 += z * z;
      }
    }
    if (log_speeds) speed_log.push_back({t, i, phase0[i], v});
    if (running)
      for (int e : pairs_of[i]) schedule_pair(e);
  }

  // ---- contacts
  double distance(int i, int j, double when) const {
    double a, b, c, d;
    path[i].at(phase(i, when), a, b);
    path[j].at(phase(j, when), c, d);
    return std::hypot(a - c, b - d);
  }

  // next time after T at which a pair that is now in (out of) range leaves (enters) it; INF if not before `limit`
  double transition(const Pair& p, bool in, double T, double limit) {
    const int i = p.i, j = p.j;
    const double wi = speed[i], wj = speed[j], tol = tolerance * radius;
    const double acc = wi * wi * path[i].max_accel + wj * wj * path[j].max_accel, v = wi * path[i].max_speed + wj * path[j].max_speed;
    if (v <= 0) return INF;
    const double smallest_step = 1e-10 / v;
    bool first = true;
    while (T < limit) {
      n_steps++;
      double x, y, dx, dy, X, Y, DX, DY;
      path[i].at(phase(i, T), x, y, dx, dy);
      path[j].at(phase(j, T), X, Y, DX, DY);
      double ex = x - X, ey = y - Y, ux = wi * dx - wj * DX, uy = wi * dy - wj * DY;
      double g = std::sqrt(ex * ex + ey * ey), over = g - radius, h;
      double rate = g > 0 ? (ex * ux + ey * uy) / g : std::sqrt(ux * ux + uy * uy);
      if (!in) {
        if (over <= tol && (!first || rate <= 0 || over < -tol)) return T;
        double D = rate * rate + 2 * acc * over;
        h = D > 0 ? (rate + std::sqrt(D)) / std::max(acc, 1e-300) : 0;
        h = std::max(h, over / v);
      } else {
        if (over >= -tol && (!first || rate > 0 || over > tol)) return T;
        double q = acc + (ux * ux + uy * uy) / std::max(g, 1e-12 * radius), D = rate * rate - 2 * q * over;
        h = D > 0 ? (-rate + std::sqrt(D)) / std::max(q, 1e-300) : 0;
        h = std::max(h, -over / v);
      }
      T += std::max(h, smallest_step);
      first = false;
    }
    return INF;
  }

  void schedule_pair(int e) {
    Pair& p = pairs[e];
    p.version++;
    if (off[p.i] || off[p.j]) return;
    double limit = std::min(end, t + look_ahead), when = transition(p, p.in || p.failed, t, limit);
    if (when != INF)
      push(when, PAIR, e, 0, p.version);
    else if (limit < end)
      push(limit, PAIR, e, 1, p.version);  // look again
  }

  bool meeting_fails(Pair& p) {
    if (lost_meetings <= 0 || std::uniform_real_distribution<>()(random) >= lost_meetings) return false;
    n_failed++;
    return p.failed = true;
  }

  void change_contact(int e, bool only_look_again) {
    Pair& p = pairs[e];
    if (only_look_again) return schedule_pair(e);
    if (p.in) {
      lose_contact(p);
      schedule_pair(e);
      return rule->parting(*this, p.i, p.j);
    }
    if (p.failed) {  // the end of a lost meeting; nobody notices
      p.failed = false;
      return schedule_pair(e);
    }
    n_contacts++;
    if (meeting_fails(p)) return schedule_pair(e);
    p.in = true;
    p.since = t;
    schedule_pair(e);
    merge(p.i, p.j);
    rule->contact(*this, p.i, p.j);
  }

  void lose_contact(Pair& p) {
    if (log_contacts) contact_log.push_back({p.i, p.j, p.since, t});
    p.in = false;
    split(p.i, p.j);
  }

  // ---- news ----------------------------------------------------------------------------------------------------------------------------
  // Robots linked by live contacts form a group and hold the same news; group ids are robot numbers of members, so they never clash.
  std::vector<double> newest;  // n x n; the diagonal is INF
  std::vector<int> group, unheard;
  std::vector<std::vector<int>> members;
  // smallest stamp per robot, over all others (never heard = -INF) and over those it has heard of; tournament trees give the minimum
  std::vector<double> row_oldest, row_heard, tree_oldest, tree_heard;
  int leaves = 1;

  double oldest() const { return pairs_unheard ? 0. : tree_oldest[1]; }  // robots never heard of count from t = 0

  void forget_everything() {
    const size_t N = n;
    newest.assign(N * N, -INF);
    for (int i = 0; i < n; i++) newest[i * N + i] = INF;
    row_oldest.assign(n, -INF);
    row_heard.assign(n, INF);
    unheard.assign(n, n - 1);
    pairs_unheard = (long long)n * (n - 1);
    group.resize(n);
    members.assign(n, {});
    for (int i = 0; i < n; i++) {
      group[i] = i;
      members[i] = {i};
    }
    leaves = 1;
    while (leaves < n) leaves *= 2;
    tree_oldest.assign(2 * leaves, INF);
    tree_heard.assign(2 * leaves, INF);
    for (int i = 0; i < n; i++) tree_oldest[leaves + i] = -INF;
    for (int i = leaves - 1; i; i--) tree_oldest[i] = std::min(tree_oldest[2 * i], tree_oldest[2 * i + 1]);
  }
  void forget(int i) {
    for (int k = 0; k < n; k++)
      if (k != i) newest[(size_t)i * n + k] = -INF;
    pairs_unheard += n - 1 - unheard[i];
    unheard[i] = n - 1;
    set_row(i, -INF, INF);
  }
  void set_row(int i, double old, double heard) {
    row_oldest[i] = old;
    row_heard[i] = heard;
    update(tree_oldest, i, old);
    update(tree_heard, i, heard);
  }
  void update(std::vector<double>& tree, int i, double v) {
    i += leaves;
    tree[i] = v;
    for (i >>= 1; i; i >>= 1) tree[i] = std::min(tree[2 * i], tree[2 * i + 1]);
  }

  void merge(int a, int b) {
    int ga = group[a], gb = group[b];
    if (ga == gb) return;
    const size_t N = n;
    for (int c : {ga, gb})
      for (int m : members[c])
        for (int k : members[c])
          if (m != k) newest[m * N + k] = t;
    if (members[ga].size() < members[gb].size()) std::swap(ga, gb);
    const int ra = members[ga][0], rb = members[gb][0];
    double *A = &newest[ra * N], *B = &newest[rb * N];
    A[ra] = t;
    B[rb] = t;
    for (int k = 0; k < n; k++) A[k] = A[k] > B[k] ? A[k] : B[k];
    for (int m : members[gb]) {
      group[m] = ga;
      members[ga].push_back(m);
    }
    members[gb].clear();
    for (int m : members[ga]) A[m] = INF;
    double old = INF, heard = INF;
    int missing = 0;
    for (int k = 0; k < n; k++) {
      old = A[k] < old ? A[k] : old;
      missing += A[k] == -INF;
      double z = A[k] == -INF ? INF : A[k];
      heard = z < heard ? z : heard;
    }
    for (int m : members[ga]) A[m] = t;
    for (int m : members[ga]) {
      if (m != ra) std::copy(A, A + n, &newest[m * N]);
      newest[m * N + m] = INF;
      pairs_unheard += missing - unheard[m];
      unheard[m] = missing;
      set_row(m, old, heard);
    }
    if (pairs_unheard == 0 && informed_at == INF) informed_at = t;
  }

  // the contact a-b has just ended: find the groups that remain; robots now in different groups know each other as of t
  void split(int a, int b) {
    const int g = group[a];
    if (g != group[b]) return;
    const size_t N = n;
    std::vector<int> old = members[g], stack;
    for (int m : old) group[m] = -1;
    members[g].clear();
    int parts = 0;
    for (int s : old) {
      if (group[s] >= 0) continue;
      parts++;
      group[s] = s;
      members[s].assign(1, s);
      stack.assign(1, s);
      while (!stack.empty()) {
        int u = stack.back();
        stack.pop_back();
        for (int e : pairs_of[u])
          if (pairs[e].in) {
            int v = pairs[e].i ^ pairs[e].j ^ u;
            if (group[v] >= 0) continue;
            group[v] = s;
            members[s].push_back(v);
            stack.push_back(v);
          }
      }
    }
    if (parts == 1) return;
    for (int m : old) {
      for (int k : old)
        if (m != k) newest[m * N + k] = t;
      set_row(m, std::min(row_oldest[m], t), std::min(row_heard[m], t));
    }
  }

  // ---- metrics -------------------------------------------------------------------------------------------------------------------------
  std::vector<double> dev;  // |speed - preferred| per robot, its sum and sum of squares
  double dev_sum = 0, dev_sum2 = 0;
  int dev_updates = 0;
  int sample = 0;

  double jain() const { return dev_sum2 > 1e-28 && dev_sum > 0 ? std::min(1., dev_sum * dev_sum / (n * dev_sum2)) : 1.; }

  // `staleness` counts robots never heard of from t = 0; `heard` leaves them out, as the IROS paper's Fig. 8(a) seems to do
  void advance(double until) {
    const double old = oldest(), heard = tree_heard[1];
    auto staleness_at = [&](double x) { return old == INF ? 0. : x - old; };
    auto heard_at = [&](double x) { return heard == INF ? 0. : x - heard; };
    if (sample_dt > 0)
      for (; sample * sample_dt <= until && sample * sample_dt <= end + 1e-9; sample++) {
        double x = sample * sample_dt;
        out_staleness.push_back(staleness_at(x));
        out_heard.push_back(heard_at(x));
        out_deviation.push_back(dev_sum);
        out_jain.push_back(jain());
        if (sample_state)
          for (int i = 0; i < n; i++) {
            out_phase.push_back(phase(i, x));
            out_speed.push_back(speed[i]);
          }
      }
    double a = std::max(t, measure_from);
    if (until > a) {
      double h = until - a;
      totals.time += h;
      totals.staleness += h * (staleness_at(a) + staleness_at(until)) / 2;
      totals.staleness_peak = std::max(totals.staleness_peak, staleness_at(until));
      totals.heard += h * (heard_at(a) + heard_at(until)) / 2;
      totals.heard_peak = std::max(totals.heard_peak, heard_at(until));
      totals.deviation += h * dev_sum;
      totals.deviation_peak = std::max(totals.deviation_peak, dev_sum);
      totals.jain += h * jain();
    }
    t = until;
  }
};
}  // namespace loops
