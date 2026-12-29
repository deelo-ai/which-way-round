// protocol_world.cpp -- the world in which the online protocol and its simple rivals are compared.
//
// True time, true positions, true staleness.  Every contact is between two unit circles whose centres are 2 + gap apart, drawn in its own
// frame; robots are in range while their distance is at most `radius`.  Fixed time step (0.05 min by default).  Wave robots see only
// what robot.hpp lets them see, mirror robots what mirror.hpp lets them see.  The consensus rules are applied to every pair in range.
//
// A mirror robot may turn round.  Its phase is therefore its position on the loop, counted counter-clockwise whichever way it turns, and all
// links must be given with same_way = 0.  Every other robot always drives forward; its phase grows.
//
// Every robot of every method drives at most at its own limit and holds its own phase schedule modulo whole laps (`phase_memory`), so a
// speed error does not add up for ever.  Published max-consensus has no such memory: switch it off to see the difference.
#include "mirror.hpp"
#include "robot.hpp"

using protocol::Robot;
using protocol::Settings;
using protocol::wrap_half;
using std::vector;

namespace {
const double NEVER = -1e9;  // "has not heard"
const double ARC = .16;     // laps around a contact outside which two robots cannot be in range (radius up to about .7)

enum Method { AVERAGE = 0, MAXIMUM = 1, WAVES = 2, REPAIRED = 3, MIRROR = 4 };
enum EventKind { HALT = 1, LOST = 2, RETURN = 3, FIRST_LAUNCH = 4, NEW_PREFERENCE = 5 };

struct Options {
  double method = WAVES, T = 3000, dt = .05, radius = .25, gap = .02;
  double measure_from = 2000, record_every = 0;  // statistics start here; record phases every so many steps (0 = never)
  // disturbances
  double noise = 0, noise_time = 5;         // speed error: standard deviation (share of the speed) and correlation time
  double bias = 0;                          // constant speed error, uniform up to +-bias
  double clock_drift = 0;                   // clock rate error, uniform up to +-clock_drift
  double lost_meetings = 0, one_sided = 0;  // share of meetings that fail; that only one side hears
  double burst = 0;                         // > 0: meetings fail in spells of this mean length (minutes, per link), not independently
  double phase_error = 0, phase_error_time = 5;
  double enforce_limits = 1;
  // consensus rules
  double phase_memory = 1;   // hold the own phase schedule modulo whole laps
  double spread = 0;         // robot i enters with its preferred speed times 1 - spread * (own random number)
  double slow = 1;           // everybody drives at this share of the agreed speed
  double common_cap = 0;     // agree on the smallest top speed too
  double trim_used_up = 0;   // > 0: a phase correction ends once this share of the lead has been given back
  double trim_gain = .5;     // whoever is ahead drives slower by this share of its lead per lap
  double start_pattern = 0;  // drive the launch-bit pattern for the first 4.1 laps
  Settings robot;
  mirror::Settings mirror;  // its `reserve` is the one of `robot`
};

bool set_option(Options& o, const std::string& name, double v) {
#define WORLD(x) \
  { #x, &Options::x }
  static const std::map<std::string, double Options::*> world = {WORLD(method),
                                                                 WORLD(T),
                                                                 WORLD(dt),
                                                                 WORLD(radius),
                                                                 WORLD(gap),
                                                                 WORLD(measure_from),
                                                                 WORLD(record_every),
                                                                 WORLD(noise),
                                                                 WORLD(noise_time),
                                                                 WORLD(bias),
                                                                 WORLD(clock_drift),
                                                                 WORLD(lost_meetings),
                                                                 WORLD(one_sided),
                                                                 WORLD(burst),
                                                                 WORLD(phase_error),
                                                                 WORLD(phase_error_time),
                                                                 WORLD(enforce_limits),
                                                                 WORLD(phase_memory),
                                                                 WORLD(spread),
                                                                 WORLD(slow),
                                                                 WORLD(common_cap),
                                                                 WORLD(trim_used_up),
                                                                 WORLD(trim_gain),
                                                                 WORLD(start_pattern)};
#undef WORLD
#define ROBOT(x) \
  { #x, &Settings::x }
  static const std::map<std::string, double Settings::*> robot = {ROBOT(K),
                                                                  ROBOT(region_share),
                                                                  ROBOT(reserve),
                                                                  ROBOT(staleness_slack),
                                                                  ROBOT(cluster_laps),
                                                                  ROBOT(cluster_spread),
                                                                  ROBOT(sweep),
                                                                  ROBOT(retime_bin),
                                                                  ROBOT(solo_slowest),
                                                                  ROBOT(solo_laps),
                                                                  ROBOT(search_bias),
                                                                  ROBOT(probe),
                                                                  ROBOT(probe_least),
                                                                  ROBOT(probe_end),
                                                                  ROBOT(quiet_periods),
                                                                  ROBOT(wait_laps),
                                                                  ROBOT(pattern_laps),
                                                                  ROBOT(pattern_slow),
                                                                  ROBOT(pattern_speed),
                                                                  ROBOT(launch_spread),
                                                                  ROBOT(chance_laps),
                                                                  ROBOT(whole_laps),
                                                                  ROBOT(planned_loss),
                                                                  ROBOT(planned_staleness),
                                                                  ROBOT(draft_steps),
                                                                  ROBOT(search_steps),
                                                                  ROBOT(careful_after),
                                                                  ROBOT(missed_meetings),
                                                                  ROBOT(self_test)};
#undef ROBOT
#define MIRROR_RULE(x) \
  { #x, &mirror::Settings::x }
  static const std::map<std::string, double mirror::Settings::*> mirror = {
      MIRROR_RULE(farewell_laps), MIRROR_RULE(miss_laps),  MIRROR_RULE(search_chance),  MIRROR_RULE(searches),
      MIRROR_RULE(lone_laps),     MIRROR_RULE(turn_alike), MIRROR_RULE(told_directions)};
#undef MIRROR_RULE
  if (auto i = world.find(name); i != world.end()) return o.*(i->second) = v, true;
  if (auto i = robot.find(name); i != robot.end()) return o.robot.*(i->second) = v, true;
  if (auto i = mirror.find(name); i != mirror.end()) return o.mirror.*(i->second) = v, true;
  if (name == "exact_rate") return o.robot.exact_rate = v != 0, true;
  if (name == "wait_for_partner") return o.robot.wait_for_partner = v != 0, true;
  if (name == "missed_periods") return o.robot.missed_periods = (int)v, true;
  if (name == "chance_after") return o.robot.chance_after = (int)v, true;
  return false;
}

// squared distance of two robots that are a and b laps from their contact phases (both counted "upwards" along the contact)
double distance2(double a, double b, double gap) {
  const double k = 2 * M_PI;
  double x = 2 + gap - std::cos(k * a) - std::cos(k * b), y = std::sin(k * a) + std::sin(k * b);
  return x * x + y * y;
}

template <class F>
double largest(double lo, double hi, F ok) {
  for (int k = 0; k < 50; k++) {
    double q = .5 * (lo + hi);
    (ok(q) ? lo : hi) = q;
  }
  return lo;
}

struct Consensus {  // state of a robot under one of the consensus rules
  double speed, cap;
  double schedule = 0, commanded = 0;  // where it would be without speed errors and halts
  std::map<int, double> lead;          // how far it was ahead of each neighbour at their last meeting
};

struct Fault {  // the meeting that is going on
  enum { NONE, LOST_MEETING, ONLY_A_HEARS, ONLY_B_HEARS };
};
}  // namespace

extern "C" {
// events: rows (time, kind, robot, a, b), sorted by time.
//   HALT a minutes at the share b of the speed (radio stays on) | LOST | RETURN at phase a, memory kept if b = 1
//   FIRST_LAUNCH at phase a (absent before) | NEW_PREFERENCE a
// staleness, deviation: one value per minute.  Returns their number, or -1 - k if option k is unknown.
int protocol_run(int n, const double* preferred, const double* lo, const double* hi, const double* start, int links, const int* link_a,
                 const int* link_b, const double* phase_a, const double* phase_b, const int* same_way, const int* launch_bit, int n_options,
                 const char* const* names, const double* values, int seed, int n_events, const double* events, double* staleness, double* deviation,
                 int room, double* out, double* phases) {
  Options opt;
  for (int k = 0; k < n_options; k++)
    if (!set_option(opt, names[k], values[k])) return -1 - k;
  const int method = (int)opt.method;
  const double dt = opt.dt, C2 = opt.radius * opt.radius;
  const double b1 = std::exp(-dt / std::max(1e-9, opt.phase_error_time)), b2 = std::sqrt(1 - b1 * b1);
  const double a1 = std::exp(-dt / std::max(1e-9, opt.noise_time)), a2 = std::sqrt(1 - a1 * a1);
  // how far one robot may be early and the other equally late: motion against each other / the same way at the contact
  const double half_against = largest(0, .5, [&](double q) { return opt.gap + 2 * (1 - std::cos(2 * M_PI * q)) <= opt.radius; });
  const double half_same = largest(0, .25, [&](double q) { return distance2(q, 0, opt.gap) <= C2; });

  std::mt19937 g(seed * 31u + 7u);
  std::normal_distribution<double> normal;
  std::uniform_real_distribution<double> uniform;

  vector<Robot> robot(n);
  vector<mirror::Robot> mirrored(method == MIRROR ? n : 0);
  vector<double> way(n, 1);  // -1: drives towards smaller phases
  vector<Consensus> rule(n);
  vector<double> s(start, start + n), want(preferred, preferred + n), v(n, 0), error(n), clock0(n), drift(n), bias(n);
  vector<double> halted_until(n, -1), halted_at(n, 0), entry(n, 1), phase_error(n, 0);
  vector<char> on(n, 1);
  auto clock = [&](int i, double t) { return clock0[i] + t * (1 + drift[i]); };
  for (int i = 0; i < n; i++) {
    clock0[i] = 1000 + uniform(g) * 500;
    drift[i] = opt.clock_drift * (2 * uniform(g) - 1);
    bias[i] = opt.bias * (2 * uniform(g) - 1);
    Settings set = opt.robot;
    set.launch_bit = launch_bit[i];
    robot[i].init(set, i, preferred[i], lo[i], hi[i], seed, clock0[i]);
    rule[i] = {preferred[i], hi[i], s[i], std::min(preferred[i], hi[i]), {}};
    error[i] = opt.noise * normal(g);
  }
  vector<vector<double>> contacts(n);
  for (int e = 0; e < links; e++) {
    contacts[link_a[e]].push_back(phase_a[e]);
    contacts[link_b[e]].push_back(phase_b[e]);
  }
  auto launch_mirror_robot = [&](int i, double t, unsigned seed_) {
    mirror::Settings set = opt.mirror;
    set.reserve = opt.robot.reserve;
    const int direction = set.told_directions > 0 && launch_bit[i] ? -1 : 1;
    mirrored[i].init(set, i, want[i], lo[i], hi[i], contacts[i], half_against, direction, seed_, clock(i, t), s[i] + phase_error[i]);
  };
  if (opt.spread > 0)
    for (int i = 0; i < n; i++) {
      entry[i] = 1 - opt.spread * uniform(g);
      rule[i].speed *= entry[i];
    }
  if (opt.phase_error > 0)
    for (auto& x : phase_error) x = opt.phase_error * normal(g);
  if (method == MIRROR)
    for (int i = 0; i < n; i++) launch_mirror_robot(i, 0, seed);

  // newest[i * n + j]: time stamp of the newest news robot i holds about robot j
  vector<double> newest((size_t)n * n, NEVER);
  for (int i = 0; i < n; i++) newest[i * n + i] = 0;
  auto forget = [&](int i) {
    for (int j = 0; j < n; j++) newest[i * n + j] = j == i ? newest[i * n + i] : NEVER;
  };
  vector<int> part(n);  // robots separated by a lost robot are not counted against each other
  auto find_parts = [&]() {
    for (int i = 0; i < n; i++) part[i] = i;
    for (int r = 0; r < n; r++)
      for (int e = 0; e < links; e++)
        if (on[link_a[e]] && on[link_b[e]]) part[link_a[e]] = part[link_b[e]] = std::min(part[link_a[e]], part[link_b[e]]);
  };
  int not_launched = 0;
  for (int k = 0; k < n_events; k++)
    if (events[5 * k + 1] == FIRST_LAUNCH) {
      int i = (int)events[5 * k + 2];
      not_launched++;
      on[i] = 0;
      for (int j = 0; j < n; j++) newest[i * n + j] = NEVER;
    }
  find_parts();

  vector<char> in_range(links, 0), fault(links, Fault::NONE), seen(links, 0);
  vector<int> told_a(links, -1), told_b(links, -1);  // revisions already exchanged in this contact
  vector<double> last_contact(links, -1);
  vector<char> dead_spell(links, 0);  // bursts of lost meetings: is the link in a dead spell, and until when
  vector<double> spell_ends(links, -1);
  auto meeting_fails_in_a_burst = [&](int e, double t) {
    const double p = opt.lost_meetings;
    while (spell_ends[e] <= t) {
      dead_spell[e] = spell_ends[e] < 0 ? uniform(g) < p : !dead_spell[e];
      const double mean = dead_spell[e] ? opt.burst : opt.burst * (1 - p) / p;
      spell_ends[e] = std::max(0., spell_ends[e]) - mean * std::log(1 - uniform(g));
    }
    return dead_spell[e] != 0;
  };
  const int steps = (int)(opt.T / dt), per_minute = (int)std::lround(1 / dt), record = (int)opt.record_every;
  int rows = 0, samples = 0, met_links = 0, meetings = 0, event = 0;
  double informed_at = -1, extra_when_informed = 0, extra = 0, all_met_at = -1, longest_silence = 0;
  double released_at = -1;
  int wrongly_dropped = 0;
  double sum_s = 0, peak_s = 0, sum_d = 0, rate_from = -1, rate_until = 0;
  vector<double> rate_start(n, 0), rate_end(n, 0);

  for (int step = 0; step < steps; step++) {
    const double t = step * dt;
    // ---- events
    for (; event < n_events && events[5 * event] <= t; event++) {
      const double* e = events + 5 * event;
      const int kind = (int)e[1], i = (int)e[2];
      if (kind == HALT) {
        halted_until[i] = t + e[3];
        halted_at[i] = e[4];
      } else if (kind == LOST) {
        on[i] = 0;
        find_parts();
      } else if (kind == RETURN || kind == FIRST_LAUNCH) {
        on[i] = 1;
        not_launched -= kind == FIRST_LAUNCH;
        s[i] = std::floor(s[i]) + e[3];
        find_parts();
        if (e[4] == 0 || kind == FIRST_LAUNCH) {  // blank
          rule[i] = {want[i] * entry[i], hi[i], s[i], rule[i].commanded, {}};
          robot[i].init(robot[i].settings(), i, robot[i].preferred_speed(), lo[i], hi[i], seed + 977, clock(i, t));
          forget(i);
          if (method == MIRROR) launch_mirror_robot(i, t, seed + 977);
        } else if (method == MIRROR) {
          mirrored[i].wake_up(clock(i, t), s[i] + phase_error[i]);
        } else {
          robot[i].wake_up(clock(i, t));
        }
      } else if (kind == NEW_PREFERENCE) {
        want[i] = e[3];
        robot[i].set_preferred(e[3]);
        if (method == MIRROR) mirrored[i].set_preferred(e[3]);
        rule[i].speed = method == AVERAGE ? e[3] * entry[i] : std::max(rule[i].speed, e[3] * entry[i]);
      }
    }
    // ---- radio
    for (int e = 0; e < links; e++) {
      const int a = link_a[e], b = link_b[e];
      double x = 0, y = 0;
      bool near = on[a] && on[b] && std::fabs(x = wrap_half(s[a] - phase_a[e])) <= ARC && std::fabs(y = wrap_half(s[b] - phase_b[e])) <= ARC &&
                  distance2(x, same_way[e] ? -y : y, opt.gap) <= C2;
      if (!near) {
        in_range[e] = 0;
        continue;
      }
      const bool first = !in_range[e];
      in_range[e] = 1;
      if (first && opt.burst > 0 && opt.lost_meetings > 0) {
        fault[e] = meeting_fails_in_a_burst(e, t) ? Fault::LOST_MEETING : Fault::NONE;
      } else if (first && opt.lost_meetings + opt.one_sided > 0) {
        double u = uniform(g), p = opt.lost_meetings, q = opt.one_sided;
        fault[e] = u < p ? Fault::LOST_MEETING : u < p + q / 2 ? Fault::ONLY_A_HEARS : u < p + q ? Fault::ONLY_B_HEARS : Fault::NONE;
      }
      if (fault[e] == Fault::LOST_MEETING) continue;
      const bool a_hears = fault[e] != Fault::ONLY_B_HEARS, b_hears = fault[e] != Fault::ONLY_A_HEARS;
      if (last_contact[e] >= 0 && t >= opt.measure_from) longest_silence = std::max(longest_silence, t - last_contact[e]);
      last_contact[e] = t;
      if (first) {
        meetings++;
        if (!seen[e]) {
          seen[e] = 1;
          if (++met_links == links) all_met_at = t;
        }
      }
      double *p = &newest[(size_t)a * n], *q = &newest[(size_t)b * n];
      p[a] = t;
      q[b] = t;
      for (int k = 0; k < n; k++) {
        double z = p[k] > q[k] ? p[k] : q[k];
        if (a_hears) p[k] = z;
        if (b_hears) q[k] = z;
      }
      if (method == WAVES) {
        Robot &A = robot[a], &B = robot[b];
        if (!first && A.revision == told_a[e] && B.revision == told_b[e]) continue;  // nothing new to say
        A.clock = clock(a, t);
        A.phase = s[a] + phase_error[a];
        B.clock = clock(b, t);
        B.phase = s[b] + phase_error[b];
        const double half = same_way[e] ? half_same : half_against;
        protocol::Hello from_a = A.hello(), from_b = B.hello();
        if (a_hears) A.on_hello(from_b, phase_a[e], half, same_way[e]);
        if (b_hears) B.on_hello(from_a, phase_b[e], half, same_way[e]);
        if (a_hears && b_hears) {
          from_a = A.hello();
          from_b = B.hello();
          protocol::Offer of_a = A.offer(from_b), of_b = B.offer(from_a);
          A.settle(from_b, of_a, of_b);
          B.settle(from_a, of_b, of_a);
        }
        told_a[e] = A.revision;
        told_b[e] = B.revision;
      } else if (method == MIRROR) {
        mirror::Robot &A = mirrored[a], &B = mirrored[b];
        if (first || A.revision != told_a[e] || B.revision != told_b[e]) {
          const auto news_a = A.say_news(), news_b = B.say_news();
          if (a_hears) A.hear_news(news_b);
          if (b_hears) B.hear_news(news_a);
          told_a[e] = A.revision;
          told_b[e] = B.revision;
        }
        const mirror::Message from_a = A.message(), from_b = B.message();
        if (a_hears) A.on_message(from_b, phase_a[e], phase_b[e], first);
        if (b_hears) B.on_message(from_a, phase_b[e], phase_a[e], first);
      } else {
        Consensus &A = rule[a], &B = rule[b];
        double speed = method == AVERAGE ? .5 * (A.speed + B.speed) : std::max(A.speed, B.speed), cap = std::min(A.cap, B.cap);
        double lead = x + phase_error[a] - y - phase_error[b];
        for (int side = 0; side < 2; side++) {
          if (!(side ? b_hears : a_hears)) continue;
          Consensus& c = side ? B : A;
          c.speed = speed;
          c.cap = cap;
          if (method == REPAIRED && first) c.lead[side ? a : b] = side ? -lead : lead;
        }
      }
    }
    // ---- motion
    double dev = 0;
    for (int i = 0; i < n; i++) {
      if (opt.phase_error > 0) phase_error[i] = b1 * phase_error[i] + b2 * opt.phase_error * normal(g);
      Consensus& r = rule[i];
      if (!on[i]) {
        r.schedule += r.commanded * dt;
        continue;
      }
      if (opt.noise > 0) error[i] = a1 * error[i] + a2 * opt.noise * normal(g);
      double c;
      if (method == WAVES) {
        c = robot[i].tick(clock(i, t), s[i] + phase_error[i]);
        for (int j : robot[i].dropped) {
          if (on[j])
            wrongly_dropped++;
          else
            released_at = t;
        }
      } else if (method == MIRROR) {
        c = mirrored[i].tick(clock(i, t), s[i] + phase_error[i]);
        way[i] = mirrored[i].direction;
      } else {
        c = std::min(opt.slow * (opt.common_cap > 0 ? std::min(r.speed, r.cap) : r.speed), hi[i]);
        if (method == REPAIRED && !r.lead.empty()) {  // phase trim: whoever was ahead drives slower by half its lead (trim_gain) per lap
          double l = 0;
          for (auto& z : r.lead) l = std::max(l, z.second);
          double trimmed = std::max(lo[i], c * (1 - opt.trim_gain * l));
          if (opt.trim_used_up > 0 && l > 0)
            for (auto& z : r.lead) z.second -= (c - trimmed) * dt / opt.trim_used_up;
          c = trimmed;
        }
        if (opt.start_pattern > 0 && t < 4.1 / hi[i]) c = hi[i] * (launch_bit[i] ? 1. : .75);
        r.commanded = c;
        if (opt.phase_memory > 0) {  // steer back to the own schedule; more than .3 lap behind: let that lap go
          double ahead = s[i] + phase_error[i] - r.schedule;
          ahead -= std::floor(ahead + .3);
          c -= std::max(-.3 * c, std::min(.3 * c, ahead / 5));
        }
        r.schedule += r.commanded * dt;
      }
      if (halted_until[i] > t) c *= halted_at[i];
      v[i] = std::max(0., c * (1 + error[i] + bias[i]));
      if (opt.enforce_limits > 0) v[i] = std::min(v[i], hi[i]);
      dev += std::fabs(v[i] - want[i]);
      newest[(size_t)i * n + i] = t;
    }
    // ---- statistics
    extra += dev * dt;
    const bool minute = step % per_minute == 0;
    if (minute || (informed_at < 0 && step % 4 == 0)) {
      double oldest = 1e18;
      for (int i = 0; i < n; i++)
        if (on[i])
          for (int j = 0; j < n; j++)
            if (on[j] && part[i] == part[j]) oldest = std::min(oldest, newest[(size_t)i * n + j]);
      if (informed_at < 0 && oldest >= 0 && !not_launched) {
        informed_at = t;
        extra_when_informed = extra;
      }
      double age = t - std::max(0., oldest);  // robots never heard of count from t = 0
      if (minute && rows < room) {
        staleness[rows] = age;
        deviation[rows] = dev / 60;
        rows++;
      }
      if (minute && t >= opt.measure_from) {
        if (rate_from < 0) {
          rate_from = t;
          rate_start = s;
        }
        sum_s += age;
        peak_s = std::max(peak_s, age);
        sum_d += dev / 60;
        samples++;
      }
    }
    if (record > 0 && step % record == 0)
      for (int i = 0; i < n; i++) phases[(size_t)(step / record) * n + i] = on[i] ? s[i] : NAN;
    for (int i = 0; i < n; i++)
      if (on[i]) s[i] += way[i] * v[i] * dt;
    if (rate_from >= 0) {
      rate_until = t + dt;
      rate_end = s;
    }
  }

  // ---- summary, in the order of protocol.SUMMARY in protocol.py
  double rate_deviation = 0;
  if (rate_from >= 0)
    for (int i = 0; i < n; i++) rate_deviation += std::fabs((rate_end[i] - rate_start[i]) / (rate_until - rate_from) - want[i]);
  for (int e = 0; e < links; e++)
    if (last_contact[e] >= 0 && on[link_a[e]] && on[link_b[e]]) longest_silence = std::max(longest_silence, opt.T - last_contact[e]);
  int version = 0, issued = 0, smallest_table = n;
  bool agree = true;
  double table_s = 0, table_d = 0, table_bad = 0;
  for (auto& r : robot) {
    const auto& table = r.label.table;
    version = std::max(version, r.label.version);
    issued += r.issued;
    agree &= r.label.same_as(robot[0].label);
    smallest_table = std::min(smallest_table, table ? (int)table->edges.size() + 1 : 0);
    if (table) {
      table_s = table->staleness;
      table_d = table->deviation / 60;
      table_bad = table->infeasible;
    }
  }
  if (method == MIRROR) agree = true;
  double u_turns = 0, u_turns_most = 0;
  for (int i = 0; i < (int)mirrored.size(); i++) {
    u_turns += (double)mirrored[i].u_turns / n;
    u_turns_most = std::max(u_turns_most, (double)mirrored[i].u_turns);
    agree &= !on[i] || !on[0] || mirrored[i].plan.same_as(mirrored[0].plan);
  }
  const int m = std::max(1, samples);
  const double summary[] = {informed_at,
                            extra_when_informed / 60,
                            sum_s / m,
                            peak_s,
                            sum_d / m,
                            rate_deviation / 60,
                            (double)meetings,
                            (double)version,
                            (double)issued,
                            table_s,
                            table_d,
                            table_bad,
                            (double)agree,
                            all_met_at,
                            (double)smallest_table,
                            longest_silence,
                            released_at,
                            (double)wrongly_dropped,
                            u_turns,
                            u_turns_most};
  std::copy(std::begin(summary), std::end(summary), out);
  return rows;
}

// The timetable of whole laps that every robot of a row computes from the map.  Robot i has the contacts left[i] and right[i] with its neighbours.
// options: kind (1 or 2), planned loss, planned staleness, reserve, steps.  summary: period, mean staleness, deviation (minutes, laps per minute).
// Writes the times of the meetings of link after link, counts[e] of them; returns their number, or -1 if there is no room for them,
// or -2 if no timetable keeps all speed limits.
int whole_laps_plan(int n, const double* preferred, const double* lo, const double* hi, const double* left, const double* right,
                    const double* options, double* summary, int* counts, double* times, int room) {
  protocol::Map map;
  protocol::Tree tree;
  for (int i = 0; i < n; i++) {
    protocol::Record& r = map[i];
    r.id = i;
    r.preferred = preferred[i];
    r.lo = lo[i];
    r.hi = hi[i];
    for (int j : {i - 1, i + 1})
      if (j >= 0 && j < n) {
        r.neighbours.push_back({j, j < i ? left[i] : right[i], 0, false, true});
        tree[i].push_back(j);
      }
  }
  Settings set;
  set.whole_laps = options[0];
  set.planned_loss = options[1];
  set.planned_staleness = options[2];
  set.reserve = options[3];
  const protocol::Best best = whole_laps::best_table(map, tree, set, options[4]);
  if (!best.ok) return -2;
  const protocol::Table& table = best.table;
  summary[0] = table.period;
  summary[1] = table.staleness;
  summary[2] = table.deviation;
  int written = 0;
  for (int e = 0; e + 1 < n; e++) {
    counts[e] = table.edges[e].meetings.size();
    for (double t : table.edges[e].meetings) {
      if (written == room) return -1;
      times[written++] = t;
    }
  }
  return written;
}
}
