// messages.hpp -- what the robots of the online protocol remember and say to each other.
//
// Units: minutes and laps.  A "phase" is a position on the robot's own loop in laps.  Times inside messages are either
// timetable times or durations from now; no robot ever sends a clock reading, because no two clocks agree.
#pragma once
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <map>
#include <memory>
#include <set>
#include <utility>
#include <vector>

namespace protocol {
using std::vector;

inline double wrap01(double x) { return x - std::floor(x); }     // to [0, 1)
inline double wrap_half(double x) { return x - std::round(x); }  // to [-1/2, 1/2)

// Settings of one robot.  All robots of a team carry the same settings, except for the launch bit.
struct Settings {
  // the timetable
  double K = 4;                 // period in laps of the slowest robot: news waits up to K-1 extra laps, extra speed falls like 1/K
  double region_share = 0;      // 0..1: share of the contact region used as a head start (meet before the closest approach)
  double reserve = 0;           // share of the top speed that the timetable never uses
  double staleness_slack = .5;  // accept timetables up to this many laps staler than the freshest one if they are gentler
  double cluster_laps = 2.7;    // period of the provisional timetable with which a cluster grows, in laps at top speed
  double cluster_spread = .25;  // that period is lengthened by a random share up to this, so that clusters differ
  double sweep = .04;           // slow sweep of the playback rate, see Label
  double retime_bin = 0;        // > 0: preferred speeds enter the map hash in logarithmic bins of this width
  bool exact_rate = false;      // use spare laps to pay back the difference to the preferred long-run lap rate
  // searching for neighbours
  double solo_slowest = .45;                               // a robot alone draws its speed from [solo_slowest, 1] times its top speed ...
  double solo_laps = 3.5;                                  // ... and draws again after about this many laps
  double search_bias = .5;                                 // while the map is changing, aim between preferred (0) and top speed (1)
  double probe = .15, probe_least = .05, probe_end = .35;  // chance that a leg with a spare lap is driven faster to look for robots
  // trouble
  double quiet_periods = 1.5;  // the map must have been quiet for this many periods before a new timetable is issued
  double wait_laps = .12;      // wait at most this long for a partner that is late
  bool wait_for_partner = true;
  int missed_periods = 8;    // after this many periods without a meeting a neighbour is declared lost
  int chance_after = 2;      // second chance: after this many misses in a row both come by once more ... (0 = never)
  double chance_laps = 1.1;  // ... this many laps (of the slowest robot) after the appointment
  // timetables of whole laps for a poor radio (whole_laps.hpp), instead of waves
  double whole_laps = 0;            // 1: every robot drives whole laps between meetings; 2: one common speed, timed the same way (a rival)
  double planned_loss = .2;         // the share of lost meetings the timetable is made for
  double planned_staleness = 1.45;  // allowed mean staleness, in units of that of one common speed, the fastest preferred one
  double draft_steps = 1.5e4;       // steps of the first search on a new map ...
  double search_steps = 2e5;        // ... and of the careful one that follows ...
  double careful_after = 8;         // ... when the map has not changed for this many periods
  double missed_meetings = 36;      // after this many meetings missed in a row a neighbour is declared lost
  double self_test = 0;             // 1: a robot that drives slower than it asks its wheels to says so in its record (self_test.hpp)
  // the optional launch bit (guaranteed discovery)
  double pattern_laps = 0;    // > 0: keep the bit pattern for this many laps after launch
  double pattern_slow = .75;  // speed of the robots with bit 0, as a share of the pattern speed
  double pattern_speed = 0;   // common pattern speed given at launch; 0 = own top speed
  double launch_spread = 0;   // largest difference between two launch times, a mission constant (minutes)
  bool launch_bit = false;
};

struct Neighbour {
  int id;
  double phase;       // where on my loop the other loop is closest
  double half_width;  // how far from there we can still meet when one is early and the other equally late
  bool same_way;      // do we move the same way at the contact? (then the contact region gives no head start)
  bool live;
};

// what robot `id` says about itself; copies travel through the team, the higher sequence number wins
struct Record {
  int id = -1, seq = 0;
  double preferred = 0, lo = 0, hi = 0;
  vector<Neighbour> neighbours;
};
using Map = std::map<int, Record>;

inline const Neighbour* find_neighbour(const Record& r, int id) {
  for (auto& n : r.neighbours)
    if (n.id == id) return &n;
  return nullptr;
}

// times (modulo the period) at which robots u and v meet: the wave travelling u -> v and the wave travelling v -> u
struct TableEdge {
  int u, v;
  double uv, vu;
  bool same;                // one meeting serves both waves
  vector<double> meetings;  // whole-lap timetables: all meetings of a period, each serves both directions (then uv = vu = the first one)
};

struct Table {
  double period, K = 1;
  vector<TableEdge> edges;
  std::map<std::pair<int, int>, int> index;
  std::set<int> robots;
  double staleness = 0, deviation = 0, infeasible = 0, region_share = 0;
  bool draft = false;  // a careful one follows

  bool has(int robot) const { return robots.count(robot); }
  const TableEdge* find(int a, int b) const {
    auto i = index.find({std::min(a, b), std::max(a, b)});
    return i == index.end() ? nullptr : &edges[i->second];
  }
  void add(const TableEdge& e) {
    index[{std::min(e.u, e.v), std::max(e.u, e.v)}] = edges.size();
    edges.push_back(e);
  }
};

// Name of a timetable.  When two robots meet under different labels, the better label wins on both.
//
// Slow sweep.  Two finished clusters with equal periods could keep a fixed offset for ever and never meet.  Therefore a
// timetable is not played at rate 1: for `slow_part` minutes of every `2 * half` minutes the clock is stretched by
// 1 + stretch.  Lengths and starting point are a hash of (issuer, version), so everybody holding the label plays it alike,
// and different clusters slide past each other.
struct Label {
  int version = 0, issuer = -1;
  double period = 0;
  std::shared_ptr<const Table> table;
  size_t map_hash = 0;  // hash of the links the table was made for

  size_t size() const { return table ? table->edges.size() : 0; }
  bool better_than(const Label& o) const {  // newer, then larger, then smaller issuer
    return version != o.version ? version > o.version : size() != o.size() ? size() > o.size() : issuer < o.issuer;
  }
  bool same_as(const Label& o) const { return version == o.version && issuer == o.issuer; }

  double stretch = 0, half = 1, slow_part = 1, start = 0;
  void set_sweep(double by, double lap) {
    stretch = by;
    size_t h = ((size_t)(issuer + 1) * 0x9E3779B97F4A7C15ull ^ (size_t)(version + 1) * 0xC2B2AE3D27D4EB4Full) * 0xBF58476D1CE4E5B9ull;
    h ^= h >> 31;
    half = lap * (20 + 25 * ((h >> 8) % 1000) / 1000.);
    start = 2 * half * ((h >> 24) % 1000) / 1000.;
    slow_part = 2 * half * (.1 + .8 * ((h >> 40) % 1000) / 1000.);
  }
  double added(double x) const {
    double n = std::floor(x / (2 * half)), r = x - 2 * half * n;
    return stretch * (n * slow_part + std::min(r, slow_part));
  }
  // timetable time -> minutes on the clock after the table's time zero, and back
  double to_clock(double t) const { return stretch > 0 ? t + added(t + start) - added(start) : t; }
  double to_table(double y) const {
    if (stretch <= 0) return y;
    double z = y + start + added(start), c = 2 * half + stretch * slow_part, n = std::floor(z / c), r = z - n * c;
    double x = 2 * half * n + (r < slow_part * (1 + stretch) ? r / (1 + stretch) : r - stretch * slow_part);
    return x - start;
  }
};

struct Hello {
  int id, parent;
  Label label;
  std::shared_ptr<const Map> map;
  double epoch;  // the table's time zero, in minutes from now
  double stamp;  // how fresh the sender's epoch is, counted in periods by the issuer
};

// "let us meet when the wave comes in to you, and when the opposite wave leaves you" (table times, seen from the receiver)
struct Offer {
  bool ok = false, from_table = false, same = false;
  double in = 0, out = 0;
  double held_in = 0, held_out = 0;  // waiting time already spent on either wave since it left the founder of the cluster
};
}  // namespace protocol
