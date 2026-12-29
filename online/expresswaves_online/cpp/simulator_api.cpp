// simulator_api.cpp -- plain C interface of the simulator, used by simulator.py through ctypes.
// A path is 9 numbers: cx cy A B a b da db rot (see geometry.hpp).
#include <cstring>
#include <string>

#include "measure.hpp"
#include "role_based.hpp"
#include "rules.hpp"

using namespace loops;

namespace {
Simulator& sim(void* h) { return *static_cast<Simulator*>(h); }
std::vector<Path> paths(const double* q, int n) {
  std::vector<Path> p;
  for (int i = 0; i < n; i++) p.emplace_back(q + 9 * i);
  return p;
}
template <class T, class U>
void copy(const std::vector<T>& from, U* to) {
  std::copy(from.begin(), from.end(), to);
}

typedef void (*Callback)(int kind, int i, int j);  // kind: 0 start, 1 contact, 2 parting, 3 timer (i, tag)
struct Foreign : Controller {                      // a rule written in Python
  Callback call;
  explicit Foreign(Callback f) : call(f) {}
  void start(Simulator&) override { call(0, -1, -1); }
  void contact(Simulator&, int i, int j) override { call(1, i, j); }
  void parting(Simulator&, int i, int j) override { call(2, i, j); }
  void timer(Simulator&, int i, int tag) override { call(3, i, tag); }
};
}  // namespace

extern "C" {
void* sim_new(int n, const double* path, double radius, const double* preferred, const double* phase) {
  return new Simulator(paths(path, n), radius, std::vector<double>(preferred, preferred + n), std::vector<double>(phase, phase + n));
}
void sim_free(void* h) { delete static_cast<Simulator*>(h); }

int sim_option(void* h, const char* name, double v) {
  Simulator& s = sim(h);
  const std::string k = name;
  static const std::map<std::string, double Simulator::*> numbers = {
      {"noise", &Simulator::noise},           {"noise_dt", &Simulator::noise_dt},           {"noise_time", &Simulator::noise_time},
      {"servo_gain", &Simulator::servo_gain}, {"lost_meetings", &Simulator::lost_meetings}, {"measure_from", &Simulator::measure_from},
      {"sample_dt", &Simulator::sample_dt},   {"tolerance", &Simulator::tolerance}};
  static const std::map<std::string, bool Simulator::*> switches = {{"saturate", &Simulator::saturate},
                                                                    {"phase_memory", &Simulator::phase_memory},
                                                                    {"sample_state", &Simulator::sample_state},
                                                                    {"log_contacts", &Simulator::log_contacts},
                                                                    {"log_speeds", &Simulator::log_speeds}};
  if (auto i = numbers.find(k); i != numbers.end())
    s.*(i->second) = v;
  else if (auto j = switches.find(k); j != switches.end())
    s.*(j->second) = v != 0;
  else if (k == "seed")
    s.seed = (uint64_t)v;
  else
    return -1;
  return 0;
}
void sim_limits(void* h, const double* lo, const double* hi) {
  Simulator& s = sim(h);
  s.lo.assign(lo, lo + s.n);
  s.hi.assign(hi, hi + s.n);
}
void sim_add_pair(void* h, int i, int j) { sim(h).add_pair(i, j); }
int sim_find_pairs(void* h) {
  sim(h).find_pairs();
  return sim(h).pairs.size();
}
void sim_pairs(void* h, int* out) {
  for (auto& p : sim(h).pairs) {
    *out++ = p.i;
    *out++ = p.j;
  }
}
void sim_switch_off(void* h, int i, double t) { sim(h).switch_off_at(i, t); }
void sim_switch_on(void* h, int i, double t, double phase, int blank) { sim(h).switch_on_at(i, t, phase, blank); }
void sim_slow(void* h, int i, double t, double fraction) { sim(h).slow_at(i, t, fraction); }

// ---- run under a rule
void run_constant(void* h, double T) {
  Controller c;
  sim(h).run(T, &c);
}
void run_consensus(void* h, double T, int average) {
  Consensus c(average);
  sim(h).run(T, &c);
}
void run_repaired(void* h, double T, double slow, int trim, double spread, double seed) {
  Repaired c;
  c.slow = slow;
  c.trim = trim;
  c.spread = spread;
  c.seed = (uint64_t)seed;
  sim(h).run(T, &c);
}
void run_plan(void* h, double T, const int* knots, const double* time, const double* laps, const double* period, const int* repeat_from) {
  Simulator& s = sim(h);
  Playback c;
  for (int i = 0; i < s.n; i++) {
    c.time.emplace_back(time, time + knots[i]);
    c.laps.emplace_back(laps, laps + knots[i]);
    time += knots[i];
    laps += knots[i];
  }
  c.period.assign(period, period + s.n);
  c.repeat_from.assign(repeat_from, repeat_from + s.n);
  s.run(T, &c);
}
int run_role_based(void* h, double T, double grid, double spread, double balance, double longest, double keep, int virtual_speed, double replan_off,
                   double seed, int* courier) {
  RoleBased c(sim(h).n, (uint64_t)seed);
  c.grid = grid;
  c.spread = spread;
  c.balance = balance;
  c.longest = longest > 0 ? longest : INF;
  c.keep = keep;
  c.virtual_speed = virtual_speed;
  c.replan_off = replan_off;
  sim(h).run(T, &c);
  copy(c.courier, courier);
  return c.plans;
}
void run_foreign(void* h, double T, Callback f) {
  Foreign c(f);
  sim(h).run(T, &c);
}

// ---- for rules written in Python
double sim_now(void* h) { return sim(h).now(); }
double sim_phase(void* h, int i) { return sim(h).phase(i); }
double sim_speed(void* h, int i) { return sim(h).true_speed(i); }
double sim_distance(void* h, int i, int j) { return sim(h).distance(i, j); }
double sim_knows(void* h, int i, int j) { return sim(h).knows(i, j); }
void sim_set_speed(void* h, int i, double v) { sim(h).set_speed(i, v); }
void sim_set_timer(void* h, int i, double t, int tag) { sim(h).set_timer(i, t, tag); }

// ---- results, in the order of simulator.SUMMARY
void sim_summary(void* h, double* out) {
  const Simulator& s = sim(h);
  const auto& t = s.totals;
  const double T = t.time > 0 ? t.time : 1;
  for (double x : {t.staleness / T, t.staleness_peak, t.heard / T, t.heard_peak, t.deviation / T, t.deviation_peak, t.jain / T, s.informed_at,
                   (double)s.pairs_unheard, (double)s.n_contacts, (double)s.n_events, (double)s.n_steps, s.limit_slack, (double)s.n_failed})
    *out++ = x;
}
double sim_settled(void* h, double threshold) { return sim(h).settled_below(threshold); }
int sim_samples(void* h) { return sim(h).out_staleness.size(); }
void sim_series(void* h, double* staleness, double* heard, double* deviation, double* jain) {
  const Simulator& s = sim(h);
  copy(s.out_staleness, staleness);
  copy(s.out_heard, heard);
  copy(s.out_deviation, deviation);
  copy(s.out_jain, jain);
}
void sim_state(void* h, float* phase, float* speed) {
  copy(sim(h).out_phase, phase);
  copy(sim(h).out_speed, speed);
}
int sim_n_contacts(void* h) { return sim(h).contact_log.size(); }
void sim_contacts(void* h, double* out) {
  for (auto& c : sim(h).contact_log)
    for (double x : {(double)c.i, (double)c.j, c.from, c.until}) *out++ = x;
}
int sim_n_speeds(void* h) { return sim(h).speed_log.size(); }
void sim_speeds(void* h, double* out) {
  for (auto& c : sim(h).speed_log)
    for (double x : {c.t, (double)c.i, c.phase, c.speed}) *out++ = x;
}
void sim_final(void* h, double* phase, double* speed) {
  for (int i = 0; i < sim(h).n; i++) {
    phase[i] = sim(h).phase(i);
    speed[i] = sim(h).true_speed(i);
  }
}

// ---- geometry
void path_info(const double* path, double* out) {
  Path p(path);
  out[0] = p.length();
  out[1] = p.fastest_point();
}
void path_positions(const double* path, int m, const double* phase, double* xy) {
  Path p(path);
  for (int k = 0; k < m; k++) p.at(phase[k], xy[2 * k], xy[2 * k + 1]);
}
int rectangles(const double* a, const double* b, double radius, int room, double* out) {
  auto r = contact_rectangles(Path(a), Path(b), radius);
  for (size_t k = 0; k < r.size() && (int)k < room; k++)
    for (double x : {r[k].s0, r[k].s1, r[k].p0, r[k].p1}) *out++ = x;
  return r.size();
}

// ---- positions only.  Returns the number of contact events; at most `room` of them are copied.
int measure(int n, int m, double dt, const double* xy, double radius, const double* path, const double* preferred, double from, int n_pairs,
            const int* pairs, double window, double* out, double* laps, double* log, int room) {
  std::vector<std::pair<int, int>> q;
  for (int k = 0; k < n_pairs; k++) q.push_back({pairs[2 * k], pairs[2 * k + 1]});
  Measured r = measure_positions(n, m, dt, xy, radius, paths(path, n), preferred, from, q, window);
  for (double x : {r.staleness, r.staleness_peak, r.heard, r.heard_peak, r.deviation, r.informed_at, r.closest, r.off_path, (double)r.contacts})
    *out++ = x;
  copy(r.laps, laps);
  const size_t k = std::min((size_t)room * 4, r.contact_log.size());
  std::copy(r.contact_log.begin(), r.contact_log.begin() + k, log);
  return r.contact_log.size() / 4;
}
}
