// robot.hpp -- the controller of one robot in the leaderless online protocol.
//
// INFORMATION BARRIER.  The methods of a Robot receive only its own clock reading, its own phase, and copies of messages sent by a
// robot that is in radio range at that instant.  It never learns the global time, the team size, or whether discovery is complete.
//
//   every control step   tick(clock, phase) -> speed
//   on a meeting         on_hello(its hello), then offer(its hello), then settle(its hello, my offer, its offer)
//
// Story of a start-up: robots drive alone at random speeds until they meet; clusters grow by the hop rule under a provisional timetable;
// when a robot's map of the team has been quiet for a while, the robot at which the first wave should start computes the final timetable
// from the map and spreads it with the news.  Everybody computes the same answer from the same map; the label order settles ties.
#pragma once
#include <random>

#include "self_test.hpp"
#include "timetable.hpp"
#include "whole_laps.hpp"

namespace protocol {
const double PASSING = .12;  // laps at top speed: an appointment is over that long after its time

// a neighbour I have met, and our appointments
struct Link {
  double phase = 0, half_width = 0;
  bool same_way = false;
  double met = -1e9;  // my clock at the last meeting
  int missed = 0;     // appointments in a row without a meeting

  bool agreed = false;                               // do we have appointments? if so:
  Label label;                                       // made under this label
  double epoch = 0;                                  // time zero of that timetable on my clock
  bool same = false;                                 // one meeting serves both waves
  double offset = 0;                                 // head start in the contact region
  double in = 0, out = 0;                            // timetable times: the wave coming in from it, the opposite wave going out to it
  double next_in = 0, next_out = 0;                  // next occurrences on my clock
  double last_in = -1e9, last_out = -1e9;            // the latest ones that have passed since we agreed
  double offered_held_in = 0, offered_held_out = 0;  // what I told it about waiting times, see Offer
  vector<double> meetings, coming;                   // whole-lap timetables: all meetings of a period, and the next one of each on my clock

  double on_clock(double t) const { return epoch + label.to_clock(t); }
  double next(double t, double after) const {
    double p = std::ceil((label.to_table(after - epoch) - t) / label.period - 1e-9), c = on_clock(t + p * label.period);
    while (c <= after) c = on_clock(t + ++p * label.period);
    return c;
  }
  double nearest(double t, double clock) const { return on_clock(t + label.period * std::round((label.to_table(clock - epoch) - t) / label.period)); }
  void agree(const Label& l, double zero, double t_in, double t_out, bool one, double d, double after) {
    agreed = true;
    label = l;
    epoch = zero;
    same = one;
    offset = d;
    in = t_in;
    out = t_out;
    next_in = next(in, after);
    next_out = next(out, after);
    last_in = last_out = -1e9;
    meetings.clear();
    coming.clear();
  }
  void agree_on_meetings(const vector<double>& times, double after) {  // after agree()
    meetings = times;
    for (double t : meetings) coming.push_back(next(t, after));
    find_first();
  }
  void find_first() {
    if (!coming.empty()) next_in = next_out = *std::min_element(coming.begin(), coming.end());
  }
};

class Robot {
 public:
  // ---- what the simulator (or the real robot's driver) may touch
  double clock = 0, phase = 0;  // own clock (minutes) and own unwrapped phase (laps)
  int revision = 0;             // changes whenever there is something new to say to a robot that is still in range
  Label label;                  // the timetable I follow
  int issued = 0;               // timetables issued by me
  vector<int> dropped;          // neighbours declared lost in the last control step

  void init(const Settings& s, int i, double preferred_speed, double lowest, double highest, unsigned seed, double now) {
    set = s;
    id = i;
    preferred = preferred_speed;
    lo = lowest;
    hi = highest;
    rng.seed(seed * 7919u + i * 104729u + 13u);
    map = std::make_shared<Map>();
    Record r;
    r.id = i;
    r.seq = 1;
    r.preferred = preferred;
    r.lo = lo;
    r.hi = hi;
    (*map)[i] = r;
    label = Label();
    label.issuer = i;
    label.period = set.cluster_laps / ((1 - set.reserve) * hi) * (1 + set.cluster_spread * uniform());
    epoch = clock = news = born = map_changed = now;
    stamp = 0;
    links.clear();
    parent = -1;
    held_in = held_out = 0;
    settled_at = -1;
    target_t = -1;
    waiting = false;
    replan = true;
    full_hi = hi;
    full_lo = lo;
    self_test = SelfTest();
    self_test_running = false;
  }
  const Settings& settings() const { return set; }
  double preferred_speed() const { return preferred; }

  void set_preferred(double p) {
    preferred = p;
    Record& r = me();
    r.preferred = p;
    r.seq++;
    revision++;
    replan = true;
    settled_at = -1;
    rehash_if_binned();
  }

  void wake_up(double now) {  // switched on again with memory intact
    clock = now;
    replan = true;
    target_t = -1;
    self_test_running = false;
  }

  // ---- a meeting -----------------------------------------------------------------------------------------------------------------
  Hello hello() const { return {id, parent, label, map, epoch - clock, my_stamp()}; }

  // First half.  phase/half_width/same_way: where on MY loop the other loop is in range (both loops are known once we meet).
  void on_hello(const Hello& h, double contact_phase, double half_width, bool same_way) {
    bool links_changed = false;
    Link& e = links[h.id];
    e.phase = contact_phase;
    e.half_width = half_width;
    e.same_way = same_way;
    e.met = clock;
    e.missed = 0;
    const Neighbour* n = find_neighbour((*map)[id], h.id);
    if (!n || !n->live) {
      Record& r = me();
      if (!n)
        r.neighbours.push_back({h.id, contact_phase, half_width, same_way, true});
      else
        mark(r, h.id, true);
      r.seq++;
      links_changed = true;
    }
    {  // it holds a different record of me with my current number: I was rebooted blank, so take a higher number
      auto j = h.map->find(id);
      const Record& r = (*map)[id];
      if (j != h.map->end() && j->second.seq == r.seq && !(j->second.preferred == r.preferred && same_links(j->second, r))) {
        me().seq++;
        revision++;
      }
    }
    for (auto& a : *h.map) {
      auto j = map->find(a.first);
      if (j != map->end() && j->second.seq >= a.second.seq) continue;
      revision++;
      if (a.first == id) {  // an older life of mine is still in circulation: overtake it
        me().seq = a.second.seq + 1;
        continue;
      }
      if (j == map->end() || !same_links(j->second, a.second)) links_changed = true;
      own_map()[a.first] = a.second;
    }
    if (links_changed)
      note_change();
    else
      rehash_if_binned();
    if (h.label.better_than(label)) {
      label = h.label;
      parent = h.id;
      epoch = clock + h.epoch;
      stamp = h.stamp;
      revision++;
      held_in = held_out = 0;
      settled_at = -1;
    } else if (h.label.same_as(label)) {
      if (id != label.issuer && h.stamp > stamp + 1e-9) {  // its correction of the issuer's clock is fresher than mine
        epoch = clock + h.epoch;
        stamp = h.stamp;
        for (auto& a : links) {  // shift all my appointments by the same small amount, so that my own legs stay feasible
          Link& l = a.second;
          if (!l.agreed || !l.label.same_as(label)) continue;
          l.epoch = epoch;
          l.next_in = l.nearest(l.in, l.next_in);
          l.next_out = l.nearest(l.out, l.next_out);
          for (size_t k = 0; k < l.meetings.size(); k++) l.coming[k] = l.nearest(l.meetings[k], l.coming[k]);
          l.find_first();
        }
      }
      if (parent == h.id && h.parent == id && id < h.id) parent = -1;
    }
    replan = true;
  }

  // Second half: our two meeting times, if it is for me to give them.
  Offer offer(const Hello& h) {
    Offer o;
    Link& e = links[h.id];
    if (const TableEdge* t = label.table ? label.table->find(id, h.id) : nullptr) {
      o.ok = o.from_table = true;  // we both know the timetable and agree on its time zero
      o.same = t->same;
      o.in = t->u == id ? t->uv : t->vu;
      o.out = t->u == id ? t->vu : t->uv;
      return o;
    }
    bool mine_to_give = h.label.same_as(label) ? h.parent == id : label.better_than(h.label);
    if (!mine_to_give || loop_closing(h.id)) return o;
    if (e.agreed && e.label.same_as(label)) {  // keep what we have
      o.ok = true;
      o.same = e.same;
      o.in = e.out;
      o.out = e.in;
      o.held_in = e.offered_held_in;
      o.held_out = e.offered_held_out;
      return o;
    }
    const Record &me = map->at(id), &them = h.map->at(h.id);
    const Neighbour* n = find_neighbour(me, h.id);
    double before_in = 0, before_out = 0;
    const Extension x = [&] {
      const Link* r = nullptr;  // reference: the link to my parent, else the link met last
      if (parent >= 0 && parent != h.id && follows_label(parent)) {
        r = &links[parent];
        before_in = held_in;
        before_out = held_out;
      } else {
        for (auto& a : links)
          if (a.first != h.id && a.second.agreed && a.second.label.same_as(label) && (!r || a.second.met > r->met)) r = &a.second;
      }
      if (!r) return found_cluster(me, them, *n);
      vector<Waypoint> have;
      for (auto& a : links) {
        const Link& l = a.second;
        if (a.first == h.id || !l.agreed || !l.label.same_as(label)) continue;
        have.push_back({l.out, l.phase - (l.same ? 0 : l.offset)});
        if (!l.same) have.push_back({l.in, l.phase + l.offset});
      }
      return extend(me, {r->phase, r->same ? 0 : r->offset, r->in, r->out, before_in, before_out}, have, them, *n, them.neighbours.size() <= 1,
                    label.period, set);
    }();
    o.ok = true;
    o.same = x.same;
    o.in = x.there;
    o.out = x.back;
    o.held_in = e.offered_held_in = before_in + (x.hold_in ? x.hold : 0);
    o.held_out = e.offered_held_out = before_out + (x.hold_in ? 0 : x.hold);
    return o;
  }

  // Both robots end with the same two meeting times (or with none, if the link only closes a loop).
  void settle(const Hello& h, const Offer& mine, const Offer& theirs) {
    Link& e = links[h.id];
    auto agree = [&](double in, double out, bool same) {
      double share = label.table ? label.table->region_share : set.region_share;
      e.agree(label, epoch, in, out, same, e.same_way ? 0 : share * e.half_width, clock + PASSING / hi);
      if (const TableEdge* t = label.table ? label.table->find(id, h.id) : nullptr) e.agree_on_meetings(t->meetings, clock + PASSING / hi);
    };
    if (theirs.ok && !mine.from_table) {
      agree(theirs.in, theirs.out, theirs.same);
      if (parent == h.id) {
        held_in = theirs.held_in;
        held_out = theirs.held_out;
      }
    } else if (mine.ok) {
      agree(mine.out, mine.in, mine.same);
    } else {
      e.agreed = false;
    }
    replan = true;
  }

  // ---- one control step: returns the commanded speed ------------------------------------------------------------------------------
  double tick(double now, double where) {
    if (set.self_test <= 0) return steer(now, where);
    if (!self_test_running) self_test.start(now, where);
    self_test_running = true;
    if (self_test.step(now, where, asked)) {  // tell the others my new limits, as if I had met a new neighbour: they need a new timetable
      hi = full_hi * self_test.health;
      lo = full_lo * self_test.health;
      Record& r = me();
      r.hi = hi;
      r.lo = lo;
      r.seq++;
      clock = now;
      note_change();
      replan = true;
    }
    return asked = std::min(full_hi, steer(now, where) / self_test.health);
  }

 private:
  Settings set;
  int id = -1;
  double preferred = 0, lo = 0, hi = 0;
  std::mt19937 rng;
  SelfTest self_test;
  bool self_test_running = false;
  double full_hi = 0, full_lo = 0, asked = 0;  // my limits in good health, and what I ask my wheels for

  double steer(double now, double where) {
    dropped.clear();
    clock = now;
    phase = where;
    keep_house();
    if (target_t > 0 && !replan && clock >= target_t) {  // a planned meeting time has come
      const Link& e = links.at(target_link);
      bool met = !e.agreed || e.met > target_t - .35 / hi;
      if (met || !set.wait_for_partner) {
        replan = true;
      } else {  // it is late: wait inside the contact arc, but only as long as the appointment after this one can still be reached
        if (!waiting) {
          waiting = true;
          waiting_since = clock;
        }
        double past = wrap_half(phase - e.phase), must_go = after_t - (target_phase + after_advance - phase) / hi;
        if (clock - waiting_since > set.wait_laps / hi || clock > must_go || past > std::max(.04, e.half_width) + .01 || past < -.3)
          replan = true;
        else
          return past < -(e.same ? 0 : e.offset) - .01 ? hi : lo;
      }
    }
    if (replan) plan();
    if (target_t < 0) {  // alone
      if (clock >= solo_until && set.pattern_laps > 0 && solo_until > 0 && !links.empty() && clock < pattern_end() + 2 / hi) {
        solo_until = -1;
        plan();
        if (target_t >= 0) return solo_speed;
      }
      if (clock >= solo_until) {
        solo_until = clock + set.solo_laps / hi * uniform(.75, 1.25);
        solo_speed = std::max(lo, std::min(hi, hi * uniform(set.solo_slowest, 1.)));
      }
      return solo_speed;
    }
    bool via = via_t > 0 && clock < via_t;
    double t = via ? via_t : target_t, p = via ? via_phase : target_phase;
    return std::max(lo, std::min(hi, (p - phase) / std::max(1e-4, t - clock)));
  }

  std::shared_ptr<Map> map;  // shared with the hellos I have sent, therefore copied before writing
  std::map<int, Link> links;
  int parent = -1;                   // the robot that brought me my label
  double epoch = 0, stamp = 0;       // my clock reading at the table's time zero, and how fresh that is
  double held_in = 0, held_out = 0;  // see Offer
  double born = 0, news = 0, map_changed = 0;
  size_t map_hash = 0;           // hash of the live links I know
  size_t tried = 0, failed = 0;  // issuing: map I have tried to issue for, and (map, label) of the last attempt
  int tries = 0;
  double failed_at = 0;

  bool replan = true;
  double target_t = -1, target_phase = 0;  // next meeting: clock and phase (target_t < 0: none, drive alone)
  int target_link = -1;
  double after_t = 1e18, after_advance = 0;  // the meeting after it
  double via_t = -1, via_phase = 0;          // point inside the leg at which the speed changes
  bool waiting = false;
  double waiting_since = 0;
  double solo_until = -1, solo_speed = 0;
  double settled_at = -1, settled_phase = 0;

  double uniform(double a = 0, double b = 1) { return a + (b - a) * (rng() / 4294967296.0); }

  // ---- the map
  Map& own_map() {
    if (map.use_count() > 1) map = std::make_shared<Map>(*map);
    return *map;
  }
  Record& me() { return own_map()[id]; }
  static void mark(Record& r, int neighbour, bool live) {
    for (auto& n : r.neighbours)
      if (n.id == neighbour) n.live = live;
  }
  static bool same_links(const Record& a, const Record& b) {
    if (a.neighbours.size() != b.neighbours.size() || a.hi != b.hi) return false;
    for (size_t k = 0; k < a.neighbours.size(); k++)
      if (a.neighbours[k].id != b.neighbours[k].id || a.neighbours[k].live != b.neighbours[k].live) return false;
    return true;
  }
  static size_t mix(size_t x) {
    x ^= x >> 30;
    x *= 0xBF58476D1CE4E5B9ull;
    x ^= x >> 27;
    x *= 0x94D049BB133111EBull;
    return x ^ (x >> 31);
  }
  size_t hash_of_map() const {  // a sum, so that the order in which robots were met does not matter
    size_t h = 0;
    for (auto& a : *map) {
      for (auto& n : a.second.neighbours)
        if (n.live) h += mix((size_t)a.first * 1000003u + n.id + 1);
      if (set.self_test > 0) h += mix(((size_t)a.first << 40) + (size_t)std::lround(a.second.hi * 1e7) + 3);
      if (set.retime_bin > 0) h += mix(((size_t)a.first << 32) + (size_t)(std::lround(std::log(a.second.preferred) / set.retime_bin) + 1000) + 7);
    }
    return h;
  }
  void note_change() {
    news = map_changed = clock;
    map_hash = hash_of_map();
    revision++;
  }
  void rehash_if_binned() {
    if (set.retime_bin <= 0) return;
    size_t q = hash_of_map();
    if (q != map_hash) {
      map_hash = q;
      map_changed = clock;
    }
  }
  int live_neighbours() const {
    int k = 0;
    for (auto& n : map->at(id).neighbours) k += n.live;
    return k;
  }

  // Time reference = the robot that issued the timetable.  Its count of periods travels with every exchange; whoever holds the fresher
  // count hands over its clock correction, so corrections can never run in a circle.
  double my_stamp() const { return id == label.issuer ? (clock - epoch) / label.period : stamp; }

  // both of us are in the timetable, but our link is not: it only closes a loop
  bool loop_closing(int other) const { return label.table && label.table->has(id) && label.table->has(other) && !label.table->find(id, other); }
  bool follows_label(int other) const {
    auto i = links.find(other);
    return i != links.end() && i->second.agreed && i->second.label.same_as(label);
  }

  // Two single robots meet: choose the split between the two waves that costs least extra speed.
  Extension found_cluster(const Record& me, const Record& them, const Neighbour& n) const {
    double their_phase = find_neighbour(them, id)->phase, period = label.period, d = n.same_way ? 0 : set.region_share * n.half_width;
    int grid = std::max(4, (int)std::lround(20 * set.cluster_laps));
    Extension best{};
    double best_cost = 1e18;
    for (int k = 0; k < grid; k++) {
      double a = period * k / grid;
      bool same = k == 0;
      double dd = same ? 0 : d, v1, v2, d1, d2;
      vector<Waypoint> mine{{0, n.phase - dd}}, theirs{{0, their_phase + dd}};
      if (!same) {
        mine.push_back({a, n.phase + dd});
        theirs.push_back({a, their_phase - dd});
      }
      periodic_cost(mine, period, me.lo, me.hi * (1 - set.reserve), search_speed(), v1, d1);
      periodic_cost(theirs, period, them.lo, them.hi * (1 - set.reserve), them.preferred, v2, d2);
      double cost = 1e3 * (v1 + v2) + d1 + d2 + (same ? .3 : 0);
      if (cost < best_cost - 1e-12) {
        best_cost = cost;
        double now = label.to_table(clock - epoch);
        best = {now, now + a, same, 0, false};
      }
    }
    return best;
  }

  // ---- housekeeping: count misses, declare a neighbour lost, issue a new timetable when the map has been quiet
  void keep_house() {
    double passed = std::max(PASSING / hi, set.wait_laps / lo * .5);
    bool lost_somebody = false;
    take_from_table();
    for (auto& a : links) {
      Link& e = a.second;
      if (!e.agreed) continue;
      for (size_t k = 0; k < e.meetings.size(); k++) {
        if (e.coming[k] + passed >= clock) continue;
        if (e.met < e.coming[k] - 3 * passed) e.missed++;
        e.coming[k] = e.next(e.meetings[k], e.coming[k] + .01);
        e.find_first();
      }
      for (int s = 0; s < 2 && e.meetings.empty(); s++) {
        double& next = s ? e.next_out : e.next_in;
        if (next + passed >= clock) continue;
        if (e.met < next - 3 * passed) e.missed++;
        (s ? e.last_out : e.last_in) = next;
        next = e.next(s ? e.out : e.in, next + .01);
      }
      if (e.missed >= 2 && !e.label.same_as(label) && loop_closing(a.first)) {  // the new timetable does not use this link: not a loss
        e.agreed = false;
        e.missed = 0;
        replan = true;
      } else if (e.missed >= (e.meetings.empty() ? 2 * set.missed_periods : set.missed_meetings)) {
        e.agreed = false;
        e.missed = 0;
        Record& r = me();
        mark(r, a.first, false);
        r.seq++;
        dropped.push_back(a.first);
        lost_somebody = true;
        if (parent == a.first) parent = -1;
      }
    }
    if (lost_somebody) {
      note_change();
      replan = true;
    }
    if (clock - map_changed > set.quiet_periods * label.period && map->size() > 1 && (!label.table || label.map_hash != map_hash) &&
        (failed != attempt_key() || clock - failed_at > 2 * set.quiet_periods * label.period) && !links.empty())
      issue(false);
    if (label.table && label.table->draft && label.issuer == id && label.map_hash == map_hash &&
        clock - map_changed > set.careful_after * label.period)
      issue(true);
  }

  // On a loop, two robots can both learn a table from their other sides without meeting each other.  A link that the table uses and that has
  // no appointment (or only an old one that has failed twice) is scheduled straight from the table; both know it, so both do the same.
  void take_from_table() {
    if (!label.table) return;
    for (auto& a : links) {
      Link& e = a.second;
      if (e.agreed && (e.label.same_as(label) || e.missed < 2)) continue;
      const TableEdge* t = label.table->find(id, a.first);
      if (!t) continue;
      const Neighbour* n = find_neighbour(map->at(id), a.first);
      if (!n || !n->live) continue;
      e.agree(label, epoch, t->u == id ? t->vu : t->uv, t->u == id ? t->uv : t->vu, t->same,
              e.same_way ? 0 : label.table->region_share * e.half_width, clock + PASSING / hi);
      e.agree_on_meetings(t->meetings, clock + PASSING / hi);
      replan = true;
    }
  }

  size_t attempt_key() const { return map_hash ^ (label.version * 1000003u + label.issuer * 7919u + 1); }

  // breadth-first tree over the links that both ends call live
  Tree spanning_tree(int root) const {
    Tree tree;
    tree[root];
    vector<int> queue{root};
    for (size_t h = 0; h < queue.size(); h++) {
      int u = queue[h];
      vector<int> next;
      for (auto& n : map->at(u).neighbours)
        if (n.live) next.push_back(n.id);
      std::sort(next.begin(), next.end());
      for (int v : next) {
        if (tree.count(v)) continue;
        auto j = map->find(v);
        if (j == map->end()) continue;
        const Neighbour* back = find_neighbour(j->second, u);
        if (!back || !back->live) continue;
        tree[u].push_back(v);
        tree[v].push_back(u);
        queue.push_back(v);
      }
    }
    return tree;
  }

  // careful: a better timetable for the same map, from me alone, once a draft of mine is in use (whole laps only)
  void issue(bool careful) {
    Tree tree = spanning_tree(id);
    failed = attempt_key();
    failed_at = clock;
    if (tree.size() < 2) return;
    if (tree.begin()->first != id) tree = spanning_tree(tree.begin()->first);  // everybody starts from the smallest id
    std::shared_ptr<const Best> best;
    if (set.whole_laps > 0) best = whole_laps::best_table_cached(*map, tree, set, careful ? set.search_steps : set.draft_steps);
    if (!best || !best->ok) best = best_table_cached(*map, tree, set);  // waves, also on graphs that are not a row
    if (!best->ok) return;
    if (tried != map_hash) {
      tried = map_hash;
      tries = 0;
    }
    tries++;
    // The robot at which the first wave starts issues the timetable.  If nothing has come after two retries, that robot may be the lost
    // one, and anyone may.
    if (!careful && best->first != id && (tries < 3 || uniform() > .3)) return;
    auto table = std::make_shared<Table>(best->table);
    for (auto& e : table->edges) {
      table->robots.insert(e.u);
      table->robots.insert(e.v);
    }
    table->draft = set.whole_laps == 1 && !careful && !table->edges[0].meetings.empty();
    int carrier = -1;  // the new wave rides on the old one: it leaves with my next outgoing meeting on this link
    if (best->first == id && links.count(best->second))
      carrier = best->second;
    else
      for (auto& a : links)
        if (table->find(id, a.first) && a.second.agreed && (carrier < 0 || a.second.met > links[carrier].met)) carrier = a.first;
    label.version++;
    label.issuer = id;
    label.period = table->period;
    label.table = table;
    label.map_hash = map_hash;
    label.set_sweep(set.sweep, table->period / std::max(1., table->K));
    double leaves = clock, table_time = 0;
    if (carrier >= 0 && links[carrier].agreed) {
      leaves = links[carrier].next_out;
      const TableEdge* e = table->find(id, carrier);
      table_time = e->u == id ? e->uv : e->vu;
    }
    epoch = leaves - label.to_clock(table_time);
    stamp = 0;
    parent = -1;
    revision++;
    issued++;
    settled_at = -1;
    replan = true;
  }

  // ---- motion ------------------------------------------------------------------------------------------------------------------------
  double pattern_speed() const { return set.pattern_speed > 0 ? std::min(set.pattern_speed, hi) : hi; }
  // end of the launch pattern (plus some laps): pattern_laps after my own launch plus the largest launch spread
  double pattern_end(double laps = 0) const {
    return born + ((set.pattern_laps + laps) / pattern_speed() + (set.pattern_laps > 0 ? set.launch_spread : 0));
  }
  void drive_pattern() {
    target_t = -1;
    solo_until = pattern_end();
    solo_speed = std::max(lo, pattern_speed() * (set.launch_bit ? 1. : set.pattern_slow));
  }
  double search_speed() const { return preferred + set.search_bias * (hi - preferred); }
  bool searching() const {
    double quiet = clock - news;
    return quiet < set.quiet_periods * label.period || !label.table ||
           (label.map_hash != map_hash && (set.retime_bin <= 0 || quiet < 3 * set.quiet_periods * label.period));
  }

  struct Appointment {
    double t, phase, weight;
    int link;
  };

  // Missed it twice in a row?  Then both of us come by once more, about one lap after the appointment, unless that costs another appointment
  // (weight 1.5: less than any regular one).  We compute the same time, because we hold the same timetable.  Returns 0 if there is nothing to do.
  double second_chance(const Link& e, bool in) const {
    if (set.chance_after <= 0 || !e.meetings.empty() || !e.label.table || e.label.table->K < 2.5)
      return 0;  // with shorter periods the next appointment comes as soon
    double next = in ? e.next_in : e.next_out;
    bool now = next <= clock + 1e-9;  // I am at the meeting point and it is not there
    double appointment = now ? next : in ? e.last_in : e.last_out, t = appointment + set.chance_laps * e.label.period / e.label.table->K;
    bool missed = e.met < appointment - .4 / hi && e.missed + (now ? 1 + e.same : 0) >= set.chance_after;
    return missed && t > clock + .1 / hi ? t : 0;
  }

  vector<Appointment> appointments() const {
    vector<Appointment> all;
    double horizon = 0;
    for (auto& a : links)
      if (a.second.agreed) horizon = std::max(horizon, 1.55 * a.second.label.period);
    for (auto& a : links) {
      const Link& e = a.second;
      if (!e.agreed) continue;
      bool old = !e.label.same_as(label), unused = old && loop_closing(a.first);
      for (size_t k = 0; k < e.meetings.size(); k++)
        for (double t = e.coming[k]; t < clock + horizon; t = e.next(e.meetings[k], t + .01)) {
          if (t <= clock + 1e-9 || (set.pattern_laps > 0 && t < pattern_end(1))) continue;
          double weight = old ? (t < e.next_in + 1e-9 ? 30 : 1) : 10 / (1 + .3 * (t - clock) / e.label.period);
          all.push_back({t, e.phase, weight, a.first});
        }
      for (int s = 0; s < (e.same ? 1 : 2) && e.meetings.empty(); s++) {
        double t = s ? e.next_in : e.next_out, ph = e.same ? e.phase : (s ? e.phase + e.offset : e.phase - e.offset);
        if (double chance = second_chance(e, s)) all.push_back({chance, ph, 1.5, a.first});
        int k = 0;
        for (; t < clock + horizon; t = e.next(s ? e.in : e.out, t + .01), k++) {
          if (t <= clock + 1e-9 || (set.pattern_laps > 0 && t < pattern_end(1))) continue;
          double weight = unused ? .5 : old ? (k == 0 ? 30 : 1) : (e.missed >= 2 ? 2 : 10) / (1 + .3 * k);
          all.push_back({t, ph, weight, a.first});
        }
      }
    }
    std::sort(all.begin(), all.end(), [](const Appointment& a, const Appointment& b) { return a.t < b.t; });
    return all;
  }

  // Keep the heaviest chain of appointments that can be reached one after the other; choose the laps in between.
  void plan() {
    replan = false;
    waiting = false;
    via_t = -1;
    vector<Appointment> N = appointments();
    bool search = searching(), probe = false;
    double want = search ? std::min(hi, search_speed()) : preferred;
    double age = std::max(1., (clock - news) / label.period / set.quiet_periods);
    if (!search && set.probe > 0 && uniform() < std::max(live_neighbours() <= 1 ? set.probe_end : set.probe_least, set.probe / age * 3)) {
      probe = true;  // drive the next spare lap faster, in case there is somebody we have never met
      want = preferred > .85 * hi ? uniform(.6, 1) * hi : uniform(preferred, hi);
    } else if (search && want > .85 * hi) {
      want = uniform(.6, 1) * hi;
    }
    if (!search && settled_at < 0) {
      settled_at = clock;
      settled_phase = phase;
    }
    if (N.empty()) {
      target_t = -1;
      if (clock < pattern_end()) drive_pattern();
      return;
    }
    int n = N.size();
    vector<double> value(n, -1e18), first_advance(n), advance(n);
    vector<int> from(n, -1);
    double debt = (set.exact_rate && !search) ? std::max(-1., std::min(1., preferred * (clock - settled_at) - (phase - settled_phase))) : 0;
    auto go = [&](double t0, double p0, const Appointment& b, double extra, double& laps) -> double {
      double dt = b.t - t0, gap = wrap01(b.phase - p0);
      if (gap > .97) gap -= 1;
      Leg l = best_leg(gap, dt, lo, hi, want * dt + extra);
      if (gap < 0) {
        Leg m = best_leg(gap + 1, dt, lo, hi, want * dt + extra);
        if (m.violation < l.violation - 1e-9) l = m;
      }
      laps = l.advance;
      if (l.violation > .12) return -1e18;
      return -60 * std::max(0., l.violation - .01) - .3 * std::fabs(l.advance - want * dt);
    };
    int last = -1;
    double best = -1e17;
    for (int i = 0; i < n; i++) {
      double laps;
      double c = go(clock, phase, N[i], debt, laps);
      if (c > -1e17) {
        value[i] = c + N[i].weight;
        first_advance[i] = laps;
      }
      for (int j = 0; j < i; j++)
        if (value[j] > -1e17) {
          c = go(N[j].t, N[j].phase, N[i], 0, laps);
          if (c > -1e17 && value[j] + c + N[i].weight > value[i]) {
            value[i] = value[j] + c + N[i].weight;
            from[i] = j;
            advance[i] = laps;
          }
        }
      if (value[i] > best) {
        best = value[i];
        last = i;
      }
    }
    if (last < 0) {
      target_t = -1;
      solo_until = -1;
      return;
    }
    int after = -1;
    while (from[last] >= 0) {
      after = last;
      last = from[last];
    }
    after_t = after >= 0 ? N[after].t : 1e18;
    after_advance = after >= 0 ? advance[after] : 0;
    if (clock < pattern_end()) {
      solo_until = pattern_end();
      if (clock < solo_until - 1e-9) return drive_pattern();
    }
    target_t = N[last].t;
    target_phase = phase + first_advance[last];
    target_link = N[last].link;
    if (first_advance[last] > .8 && target_t - clock > 0) spread_laps(first_advance[last], target_t - clock, search || probe);
  }

  // A leg with spare laps: place them at random inside the leg, so that robots nobody has met yet cannot be missed for ever.
  void spread_laps(double laps, double dt, bool search) {
    double f = uniform(.25, .75), fastest = hi * (1 - std::max(set.reserve, .03));
    if (search) {
      double a = std::max(lo * f * dt, laps - fastest * (1 - f) * dt), b = std::min(hi * f * dt, laps - lo * 1.03 * (1 - f) * dt);
      if (b > a) {
        double u = uniform();
        u = .5 + .5 * std::copysign(std::sqrt(std::fabs(2 * u - 1)), 2 * u - 1);  // the extremes more often than the middle
        via_t = clock + f * dt;
        via_phase = phase + a + u * (b - a);
      }
      return;
    }
    // one part at the preferred speed, the rest on the same side of it: this costs no extra deviation
    double mean = laps / dt, pref = std::max(lo * 1.03, std::min(fastest, preferred));
    if (std::fabs(mean - pref) > 1e-3 * pref && mean > lo && mean < hi) {
      bool first = uniform() < .5;
      double limit = mean > pref ? fastest : lo * 1.03;
      double most = 1 - (mean - pref) / (limit - pref);
      f = uniform(0, std::max(0., std::min(.9, most)));
      via_t = first ? clock + f * dt : clock + (1 - f) * dt;
      via_phase = first ? phase + pref * f * dt : phase + laps - pref * f * dt;
    }
  }
};
}  // namespace protocol
