// geometry.hpp -- closed loops in the plane.
#pragma once
#include <algorithm>
#include <cmath>
#include <limits>

namespace loops {
constexpr double TAU = 6.283185307179586476925286766559, INF = std::numeric_limits<double>::infinity();

inline void sin_cos(double x, double& s, double& c) {
#ifdef __GLIBC__
  ::sincos(x, &s, &c);
#else
  s = std::sin(x);
  c = std::cos(x);
#endif
}

// (cx, cy) + rotation(rot) * (A sin(2 pi a phase + da), B sin(2 pi b phase + db)),  phase in laps, a and b integers.
// Circle: A = B, a = b = +-1, da = pi/2, db = 0.  Both a and b negative: driven backwards.
struct Path {
  double cx = 0, cy = 0, A = 1, B = 1, a = 1, b = 1, da = TAU / 4, db = 0, rot = 0;
  double max_speed = 0, max_accel = 0;  // bounds on |d position / d phase| and on the second derivative

  Path() { init(); }
  explicit Path(const double* q) : cx(q[0]), cy(q[1]), A(q[2]), B(q[3]), a(q[4]), b(q[5]), da(q[6]), db(q[7]), rot(q[8]) { init(); }

  void at(double phase, double& x, double& y) const {
    phase -= std::floor(phase);
    double s, c;
    sin_cos(TAU * a * phase, s, c);
    double u = A * (s * cos_da + c * sin_da);
    if (b != a) sin_cos(TAU * b * phase, s, c);
    double v = B * (s * cos_db + c * sin_db);
    x = cx + cos_rot * u - sin_rot * v;
    y = cy + sin_rot * u + cos_rot * v;
  }
  // position and derivative with respect to phase
  void at(double phase, double& x, double& y, double& dx, double& dy) const {
    phase -= std::floor(phase);
    double s, c;
    sin_cos(TAU * a * phase, s, c);
    double u = A * (s * cos_da + c * sin_da), du = TAU * a * A * (c * cos_da - s * sin_da);
    if (b != a) sin_cos(TAU * b * phase, s, c);
    double v = B * (s * cos_db + c * sin_db), dv = TAU * b * B * (c * cos_db - s * sin_db);
    x = cx + cos_rot * u - sin_rot * v;
    y = cy + sin_rot * u + cos_rot * v;
    dx = cos_rot * du - sin_rot * dv;
    dy = sin_rot * du + cos_rot * dv;
  }
  double length(int samples = 2048) const {
    double sum = 0, x0, y0, x, y;
    at(0, x0, y0);
    for (int k = 1; k <= samples; k++) {
      at((double)k / samples, x, y);
      sum += std::hypot(x - x0, y - y0);
      x0 = x;
      y0 = y;
    }
    return sum;
  }
  double fastest_point(int samples = 2048) const {  // distance per lap at the fastest point of the loop
    double m = 0, x, y, dx, dy;
    for (int k = 0; k < samples; k++) {
      at((double)k / samples, x, y, dx, dy);
      m = std::max(m, std::hypot(dx, dy));
    }
    return m;
  }

 private:
  double cos_rot, sin_rot, sin_da, cos_da, sin_db, cos_db;
  void init() {
    cos_rot = std::cos(rot);
    sin_rot = std::sin(rot);
    sin_da = std::sin(da);
    cos_da = std::cos(da);
    sin_db = std::sin(db);
    cos_db = std::cos(db);
    max_speed = TAU * std::hypot(a * A, b * B);
    max_accel = TAU * TAU * std::hypot(a * a * A, b * b * B);
    if (std::abs(a) == std::abs(b) && std::abs(A - B) < 1e-12 * (std::abs(A) + std::abs(B))) {  // a circle: the bounds are exact
      double q = std::fmod(std::abs(da * (a < 0 ? -1 : 1) - db * (b < 0 ? -1 : 1)), TAU / 2);
      if (std::abs(q - TAU / 4) < 1e-9) {
        max_speed = TAU * std::abs(a) * A;
        max_accel = max_speed * TAU * std::abs(a);
      }
    }
  }
};
}  // namespace loops
