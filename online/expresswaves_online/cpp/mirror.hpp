// mirror.hpp -- the controller of one robot under the mirror rule: loops on a grid find opposite turning, and their phases, by meetings alone.
//
// INFORMATION BARRIER, as in robot.hpp.  A robot receives only its own clock reading, its own position, and copies of messages sent by a robot
// that is in range at that instant.  At launch it knows its loop, its speeds, and at which angles of its loop there is a neighbour.
//
//   every control step   tick(clock, angle) -> speed; the member `direction` says which way round
//   on a meeting         on_message(message, my contact angle, its contact angle, first), hear_news(news)
//
// All angles are counted counter-clockwise in laps, whichever way the robot turns; `direction` is +1 or -1.
// The idea: a robot does not steer by its neighbours but towards its own *place*, a point that goes round its loop at an agreed pace by the own
// clock.  Two neighbours are in order when their places are mirror images in the line between their loops.  Then they turn opposite ways and
// meet every lap.  Mirroring round any four neighbouring loops of a square grid leads back to the start, so all pairs can be in order at once.
#pragma once
#include <algorithm>
#include <cmath>
#include <random>
#include <vector>

namespace mirror {
using std::vector;

struct Settings {
  double reserve = .05;         // share of the agreed speed that the place does not use; about twice the speed noise
  double farewell_laps = 1;     // stay this long with the old partners before following a better plan, so that they hear it too
  double miss_laps = 2.5;       // a neighbour is missing after this many laps in place without a meeting
  double search_chance = .125;  // then drop back one lap with this chance per try ...
  double searches = 2;          // ... at most this many times in a row for one neighbour
  double lone_laps = 12;        // nobody with my plan met for so long: start afresh
  double told_directions = 0;   // 1: directions are given at launch (chessboard); then no robot ever makes a U-turn
  double turn_alike = 0;        // 1: a rival: the same start-up, but everybody turns the same way and neighbours meet in the middle of their contact
};

const double IN_PLACE = .04;      // laps from my place within which I count as being there
const double STEER = .1;          // laps over which a distance from my place changes the speed by the pace itself
const double LET_GO = .3;         // more laps behind than this: let that lap go and fall back to the place behind
const double ONE_PLACE = .1;      // two robots of one plan that disagree by more laps than this hold two plans of one name
const double FRESH_LAPS = 4;      // news of this age still says whether a neighbour follows my plan
const double ABILITY_LAPS = .8;   // time over which a robot averages what its wheels really do
const double WHEEL_MARGIN = .93;  // a slow robot plans with this share of the speed it reaches

inline double wrap01(double x) { return x - std::floor(x); }
inline double wrap_half(double x) { return x - std::round(x); }

// What a group of robots has agreed upon, seen from one robot: the speed, and where its own place is.
// `born` and `at` are readings of the own clock; in a message they are counted from the moment of sending, so no clock reading is ever sent.
struct Plan {
  double speed = 0;    // the fastest preferred speed heard of
  double born = 0;     // when the name was drawn
  long long name = 0;  // drawn at random
  double angle = 0;    // the place at the time `at`
  double at = 0;
  int direction = 1;

  bool same_as(const Plan& o) const { return name == o.name; }
  bool better_than(const Plan& o) const {  // faster, then older, then by name
    if (same_as(o)) return false;
    if (speed != o.speed) return speed > o.speed;
    return std::fabs(born - o.born) > 1e-6 ? born < o.born : name > o.name;
  }
  Plan later(double by) const {
    Plan p = *this;
    p.born += by;
    p.at += by;
    return p;
  }
};

struct Message {
  int from = -1;
  Plan plan, best;  // the plan I follow; the one I shall follow after my farewell lap (or the same)
  bool alone = false, in_place = false;
};

struct News {  // about one robot: when it last spoke for itself, and the name of the plan it followed then
  double heard = -1e9;
  long long name = 0;
};

class Robot {
 public:
  Plan plan;
  int direction = 1;
  int u_turns = 0;
  int revision = 0;  // changes with the plan: there is something new to say to a robot that is still in range

  // contacts: the angles of my loop at which there is a neighbour; arc: how far from there the two can be in range
  void init(const Settings& s, int i, double preferred_speed, double lowest, double highest, const vector<double>& contacts, double arc_laps,
            int direction_at_launch, unsigned seed, double now, double angle_now) {
    set = s;
    id = i;
    preferred = preferred_speed;
    lo = lowest;
    hi = highest;
    arc = arc_laps;
    rng.seed(seed * 7919u + i * 104729u + 29u);
    clock = now;
    angle = angle_now;
    direction = direction_at_launch;
    news.clear();
    sides.clear();
    for (double c : contacts) sides.push_back({c});
    commanded = 0;
    ability = 1;
    slow = false;
    first_leg = true;
    start_afresh(preferred);
  }

  void set_preferred(double p) {  // a faster wish makes a new plan with the old places; a slower one changes nothing, as in max-consensus
    preferred = p;
    if (p <= best().speed) return;
    plan.angle = place();
    plan.at = clock;
    rename(p, clock);
    leaving = false;
  }

  void wake_up(double now, double angle_now) {  // switched on again with memory intact: the place has gone on by my clock
    clock = now;
    angle = angle_now;
    commanded = 0;
    partner_met = now;
    if (!alone) take_place();
  }

  // ---- a meeting ------------------------------------------------------------------------------------------------------------------------
  Message message() const {
    Plan now = plan;
    now.angle = place();
    now.at = clock;
    return {id, now.later(-clock), leaving ? next_at_now().later(-clock) : now.later(-clock), alone,
            !alone && !slow && std::fabs(ahead()) < IN_PLACE};
  }

  void on_message(const Message& m, double my_contact, double its_contact, bool first) {
    const int k = side_at(my_contact);
    Side& side = sides[k];
    side.met = clock;
    side.searches = 0;
    side.neighbour = m.from;
    if (searching == k) searching = -1;
    const Plan its = seen_from_here(m.plan, my_contact, its_contact), its_best = seen_from_here(m.best, my_contact, its_contact);
    const bool was_alone = alone;
    if (its_best.better_than(best())) {
      if (!leaving) change_at = !alone && met_other_partner(k) ? clock + set.farewell_laps * lap() : clock;
      leaving = true;
      next = its_best;
      revision++;
    } else if (alone && !leaving && plan.better_than(its_best)) {  // it will follow me
      alone = false;
      partner_met = clock;
      expect_everybody();
    }
    if (!its.same_as(plan)) return;
    side.partner_met = clock;
    if (leaving) return;
    partner_met = clock;
    alone = false;
    if (first) compare_places(its, its_best, m, was_alone);
  }

  vector<News> say_news() {
    if ((int)news.size() <= id) news.resize(id + 1);
    news[id] = {clock, best().name};
    vector<News> copy = news;
    for (auto& x : copy) x.heard -= clock;
    return copy;
  }

  void hear_news(const vector<News>& its) {
    if (news.size() < its.size()) news.resize(its.size());
    for (size_t j = 0; j < its.size(); j++)
      if (its[j].heard + clock > news[j].heard) news[j] = {its[j].heard + clock, its[j].name};
  }

  // ---- every control step ---------------------------------------------------------------------------------------------------------------
  double tick(double now, double angle_now) {
    const double driven = direction * (angle_now - angle);
    measure_ability(driven, now - clock);
    clock = now;
    angle = angle_now;
    leg_left -= driven;
    if (leaving && clock >= change_at) follow(next);
    if (!alone && clock - partner_met > set.lone_laps * lap()) start_afresh(plan.speed);
    if (!alone) notice_slowness();
    commanded = alone ? drive_alone() : slow ? drive_slowly() : drive_in_place();
    return commanded = std::clamp(commanded, lo, hi);
  }

 private:
  struct Side {  // one neighbour
    double contact;
    int neighbour = -1;  // its id, once we have met
    double met = 0, partner_met = -1e9, next_try = 0;
    int searches = 0;
  };

  Settings set;
  int id = 0;
  double preferred = 0, lo = 0, hi = 0, arc = 0;
  std::mt19937_64 rng;
  double clock = 0, angle = 0;
  vector<Side> sides;
  vector<News> news;  // by robot id

  bool alone = true;  // nobody follows my plan but me
  double partner_met = 0;
  bool leaving = false;  // a better plan is known: `next`, from the time `change_at` on
  Plan next;
  double change_at = 0;
  double in_place_since = 0;
  int searching = -1;  // the side for which I am dropping back a lap

  double commanded = 0, ability = 1;  // what I asked for; share of it that the wheels do
  bool slow = false;                  // too slow for the pace
  double leg_speed = 0, leg_left = 0;
  bool first_leg = true;
  double redraw_at = 0;

  double uniform() { return std::uniform_real_distribution<double>()(rng); }
  const Plan& best() const { return leaving ? next : plan; }
  double pace(const Plan& p) const { return (1 - set.reserve) * p.speed; }
  double pace() const { return pace(plan); }
  double lap() const { return 1 / pace(); }
  double place() const { return plan.angle + plan.direction * pace() * (clock - plan.at); }
  double ahead() const { return direction * (angle - place()); }  // laps I am ahead of my place; whole laps count
  Plan next_at_now() const {
    Plan p = next;
    p.angle += p.direction * pace(p) * (clock - p.at);
    p.at = clock;
    return p;
  }

  int side_at(double contact) const {
    int k = 0;
    for (int j = 1; j < (int)sides.size(); j++)
      if (std::fabs(wrap_half(sides[j].contact - contact)) < std::fabs(wrap_half(sides[k].contact - contact))) k = j;
    return k;
  }
  bool met_other_partner(int k) const {
    for (int j = 0; j < (int)sides.size(); j++)
      if (j != k && clock - sides[j].partner_met < 1.6 * lap()) return true;
    return false;
  }

  // THE RULE.  Its place says where mine is: the mirror image in the line between our loops, going round the other way.
  Plan seen_from_here(const Plan& sent, double my_contact, double its_contact) const {
    Plan p = sent.later(clock);
    if (set.turn_alike > 0) {
      p.angle += my_contact - its_contact;
    } else {
      p.angle = my_contact + its_contact - p.angle;
      p.direction = -p.direction;
    }
    return p;
  }

  void compare_places(const Plan& its, const Plan& its_best, const Message& m, bool was_alone) {
    const double d = direction * wrap_half(its.angle - place());
    if (std::fabs(d) > ONE_PLACE) {  // one name, two places: one of the two draws a new name that wins
      if (!was_alone && !m.alone && id > m.from && !its_best.better_than(plan)) rename(plan.speed, plan.born - 5 * lap());
    } else if (m.in_place && !slow && std::fabs(ahead()) < LET_GO) {
      plan.angle += direction * d / 2;
    }
  }

  void rename(double speed, double born) {
    plan.speed = speed;
    plan.born = born;
    plan.name = (long long)(rng() >> 1);
    revision++;
  }

  void start_afresh(double speed) {
    alone = true;
    leaving = slow = false;
    searching = -1;
    partner_met = redraw_at = clock;
    rename(speed, clock);
    be_here();
    expect_everybody();
  }

  void be_here() {  // my place is where I am
    plan.angle = angle;
    plan.at = clock;
    plan.direction = direction;
  }

  void expect_everybody() {
    for (auto& s : sides) {
      s.met = s.next_try = clock;
      s.searches = 0;
      s.partner_met = -1e9;
    }
    in_place_since = clock;
  }

  void turn_round() {
    direction = -direction;
    u_turns++;
  }

  void follow(const Plan& p) {
    plan = p;
    leaving = alone = false;
    partner_met = clock;
    if (direction != plan.direction) turn_round();
    revision++;
    take_place();
  }

  void take_place() {  // fall back to my place or catch up with it, whichever takes less time
    const double back = wrap01(ahead()), time_back = back / std::max(1e-9, pace() - lo), time_on = (1 - back) / std::max(1e-9, hi - pace());
    const bool catch_up = back > .99 || time_on < time_back;
    plan.angle = angle - direction * (catch_up ? back - 1 : back);
    plan.at = clock;
    searching = -1;
    expect_everybody();
  }

  void one_lap_back() { plan.angle -= plan.direction; }

  double drive_alone() {  // now slow, now fast, and each time the other way round: opposite and equal turning are both tried
    if (clock >= redraw_at) {
      if (!first_leg && set.told_directions <= 0 && set.turn_alike <= 0) turn_round();
      first_leg = false;
      redraw_at = clock + 1.5 * (1 + uniform()) / hi;
      leg_speed = uniform() < .5 ? lo : hi;
    }
    be_here();
    return leg_speed;
  }

  double drive_in_place() {
    if (ahead() < -LET_GO) one_lap_back();
    if (std::fabs(ahead()) >= IN_PLACE)
      in_place_since = clock;
    else if (!leaving && searching < 0)
      look_for_missing();
    const double x = ahead();
    if (searching >= 0) {
      partner_met = std::max(partner_met, clock - (set.lone_laps - 3) * lap());  // no fresh start while I am away on purpose
      if (x > STEER) return std::fabs(wrap_half(angle - sides[searching].contact)) < arc ? lo : pace();
      if (x < STEER / 2) searching = -1;
    }
    return pace() * (1 - x / STEER);
  }

  void look_for_missing() {
    for (int k = 0; k < (int)sides.size(); k++) {
      Side& s = sides[k];
      if (s.searches >= set.searches || clock < s.next_try || clock - std::max(s.met, in_place_since) <= set.miss_laps * lap()) continue;
      if (follows_my_plan(s.neighbour)) continue;
      if (uniform() < set.search_chance) {
        one_lap_back();
        searching = k;
        s.searches++;
      }
      s.next_try = clock + (1 + uniform()) * lap() * std::pow(2, s.searches);
      return;
    }
  }

  bool follows_my_plan(int j) const {
    return j >= 0 && j < (int)news.size() && news[j].name == plan.name && clock - news[j].heard < FRESH_LAPS * lap();
  }

  // ---- a robot that cannot hold the pace: be in place at the contacts it reaches, instead of nowhere
  void measure_ability(double driven, double dt) {
    if (commanded > 0 && dt > 0) ability += std::min(1., dt * hi / ABILITY_LAPS) * (std::clamp(driven / (commanded * dt), 0., 2.) - ability);
  }

  void notice_slowness() {
    const double reached = ability * hi;
    if (!slow && reached < .84 * pace()) {
      slow = true;
      leg_left = 0;
      searching = -1;
    } else if (slow && reached > .98 * pace()) {
      slow = false;
      take_place();
    }
  }

  double drive_slowly() {
    if (leg_left <= 0) choose_leg();
    return leg_speed / std::max(.05, ability);
  }

  void choose_leg() {  // the contact at which my place and I can be at the same time soonest
    const double lag = wrap01(ahead());
    double soonest = 1e9;
    leg_speed = lo * ability;
    leg_left = .25;
    for (auto& s : sides)
      for (int more = 0; more < 2; more++) {
        const double go = wrap01(direction * (s.contact - angle)) + more;
        for (int laps = 0; laps < 9; laps++) {
          const double place_goes = go + lag + laps, v = go * pace() / std::max(1e-9, place_goes);
          if (v > WHEEL_MARGIN * ability * hi) continue;
          if (v >= .99 * ability * lo && place_goes < soonest) {
            soonest = place_goes;
            leg_speed = v;
            leg_left = go;
          }
          break;
        }
      }
  }
};
}  // namespace mirror
