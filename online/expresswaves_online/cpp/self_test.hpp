// self_test.hpp -- a robot compares the way it drove with the way it asked its wheels to drive, and finds out that it has become slow.
//
// One value per lap asked for: driven / asked.  The robot knows how much these values scatter, from the differences of successive laps, and
// believes in a change only when the last laps agree with each other and their mean is too far off for that scatter.  A large change therefore shows
// after three laps, a small one under noise after more, and noise alone does not count as a change.
#pragma once
#include <algorithm>
#include <cmath>
#include <deque>
#include <vector>

namespace protocol {
class SelfTest {
 public:
  double health = 1;  // the speed I get, as a share of the speed I ask for; at most 1

  void start(double now, double phase) {  // also after a pause: what I know about my health and scatter stays
    laps.clear();
    asked = 0;
    last_time = now;
    lap_phase = phase;
  }

  // `speed`: what I have asked for since the last call.  Returns true when my idea of my health has changed.
  bool step(double now, double phase, double speed) {
    asked += speed * (now - last_time);
    last_time = now;
    if (asked < 1) return false;
    laps.push_front((phase - lap_phase) / asked);
    if (laps.size() > MEMORY) laps.pop_back();
    lap_phase = phase;
    asked = 0;
    return changed();
  }

 private:
  static constexpr size_t LEAST = 3, WINDOW = 20, MEMORY = 40;
  static constexpr double ALIKE = .06;  // laps that differ by less agree with each other, also if I know of no scatter
  // Smaller changes are kept quiet: with many lost meetings the new timetable that follows costs hours of old news, and in our runs a robot at .9 of
  // its speed did no harm at all.
  static constexpr double SMALLEST = .15;
  static constexpr double SURE = 8;  // standard errors as if laps were independent; successive laps err alike, so that it is really about 5
  static constexpr double USUAL_SCATTER = .08;  // of one lap, until I know my own
  static constexpr size_t KNOWN_AFTER = 20;

  std::deque<double> laps;  // the latest first
  double asked = 0, last_time = 0, lap_phase = 0, scatter = USUAL_SCATTER;

  void learn_scatter() {  // robust: one jump of the level does not matter
    if (laps.size() <= KNOWN_AFTER) return;
    std::vector<double> d;
    for (size_t k = 1; k < laps.size(); k++) d.push_back(std::fabs(laps[k] - laps[k - 1]));
    std::nth_element(d.begin(), d.begin() + d.size() / 2, d.end());
    scatter = std::max(.01, 1.05 * d[d.size() / 2]);  // median |difference| = .954 standard deviations of one lap
  }

  bool changed() {
    if (laps.size() < LEAST) return false;
    learn_scatter();
    const auto [low, high] = std::minmax_element(laps.begin(), laps.begin() + LEAST);
    if (*high - *low > std::max(ALIKE, 4 * scatter)) return false;  // the change happened within these laps: wait for a clear picture
    double sum = 0;
    for (size_t m = 1; m <= std::min(laps.size(), WINDOW); m++) {
      sum += laps[m - 1];
      const double level = std::min(1., sum / m);
      if (m < LEAST || std::fabs(level - health) < std::max(SMALLEST, SURE * scatter / std::sqrt((double)m))) continue;
      health = level;
      laps.resize(m);
      return true;
    }
    return false;
  }
};
}  // namespace protocol
