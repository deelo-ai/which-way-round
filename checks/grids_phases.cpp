// Phases for one common speed on a k x k grid of equal circles, all robots turning the same way: annealing for the smallest peak staleness, in laps.
// Everybody drives at speed 1, period 1; robot r has phase phi[r] at time 0.  Neighbours are in range once per lap if their phases differ
// by half a lap give or take w; the table lo, hi says from which to which phase of the first robot.  News is exchanged at the beginning and
// at the end of every contact.  Under a symmetry (quarter or half turns of the grid, with a shift in time) only one part of the grid varies
// and only its news is followed; the caller finishes without symmetry and evaluates every result anew with the package's own routine.
#include <algorithm>
#include <chrono>
#include <cmath>
#include <random>
#include <vector>
using std::vector;

struct Grid {
  int k, n, points, sources, width;     // width: sources rounded up to whole vector registers
  const double *lo, *hi;
  double w;
  vector<int> root, a, b, column;             // contacts a-b; column[r]: place of the news from robot r, -1: not followed
  vector<double> ca, cb;                // phases of the two robots at the middle of their contact
  vector<float> date, age;
  struct Meeting {
    double t;
    int a, b;
    bool operator<(const Meeting& o) const { return t < o.t; }
  };
  vector<Meeting> meet;
  double peak;                          // of the last call

  Grid(int k, int points, const double* lo, const double* hi, double w) : k(k), n(k * k), points(points), lo(lo), hi(hi), w(w), root(n) {
    auto add = [&](int p, int q, double x, double y) { a.push_back(p), b.push_back(q), ca.push_back(x), cb.push_back(y); };
    for (int r = 0; r < n; r++) {
      if (r % k + 1 < k) add(r, r + 1, 0, 0.5);
      if (r / k + 1 < k) add(r, r + k, 0.25, 0.75);
    }
  }
  int find(int r) {
    while (root[r] != r) r = root[r] = root[root[r]];
    return r;
  }
  // Peak staleness plus a small share for all pairs whose news gets almost as old, so that the search sees a slope where the peak is flat.
  double value(const double* phi, double soft) {
    meet.clear();
    for (size_t e = 0; e < a.size(); e++) {
      double d = phi[a[e]] - ca[e] - phi[b[e]] + cb[e];
      d -= std::nearbyint(d);
      if (std::fabs(d) > w) continue;
      double u = (d + w) / (2 * w) * (points - 1), x[2];
      int q = std::min((int)u, points - 2);
      u -= q;
      x[0] = lo[q] + (lo[q + 1] - lo[q]) * u;
      x[1] = hi[q] + (hi[q + 1] - hi[q]) * u;
      for (double s : x) {
        s += ca[e] - phi[a[e]];
        meet.push_back({s - std::floor(s), a[e], b[e]});
      }
    }
    int parts = n;                                                // a team in several parts never works; fewer parts are better
    for (int r = 0; r < n; r++) root[r] = r;
    for (const Meeting& m : meet) {
      int p = find(m.a), q = find(m.b);
      if (p != q) root[p] = q, parts--;
    }
    if (parts > 1) return peak = 1000 + parts;
    std::sort(meet.begin(), meet.end());
    const float never = -1e6;
    std::fill(date.begin(), date.end(), never);
    bool all = false;
    int lap = 0;
    for (; !all; lap++) {                                         // from nothing until everybody has heard of everybody; then it repeats
      for (const Meeting& m : meet) {
        float *__restrict p = &date[(size_t)m.a * width], *__restrict q = &date[(size_t)m.b * width], now = m.t + lap;
        if (column[m.a] >= 0) p[column[m.a]] = now;
        if (column[m.b] >= 0) q[column[m.b]] = now;
        for (int s = 0; s < width; s++) p[s] = q[s] = std::max(p[s], q[s]);
      }
      all = true;
      for (int r = 0; r < n && all; r++) all = *std::min_element(&date[(size_t)r * width], &date[(size_t)r * width] + sources) > never / 2;
    }
    std::fill(age.begin(), age.end(), 0.f);
    for (const Meeting& m : meet) {
      float *__restrict p = &date[(size_t)m.a * width], *__restrict q = &date[(size_t)m.b * width], now = m.t + lap;
      float *__restrict g = &age[(size_t)m.a * width], *__restrict h = &age[(size_t)m.b * width];
      if (column[m.a] >= 0) p[column[m.a]] = now;
      if (column[m.b] >= 0) q[column[m.b]] = now;
      for (int s = 0; s < width; s++) {
        float v = std::max(p[s], q[s]), x = v > p[s] ? now - p[s] : 0, y = v > q[s] ? now - q[s] : 0;
        g[s] = std::max(g[s], x), h[s] = std::max(h[s], y);
        p[s] = q[s] = v;
      }
    }
    float top = 0, sum = 0;
    for (int r = 0; r < n; r++) {
      if (column[r] >= 0) age[(size_t)r * width + column[r]] = 0;
      for (int s = 0; s < sources; s++) top = std::max(top, age[(size_t)r * width + s]);
    }
    for (int r = 0; r < n; r++)
      for (int s = 0; s < sources; s++) {
        float x = std::max(age[(size_t)r * width + s] - top + 1, 0.f);
        sum += x * x * x;
      }
    peak = top;
    return top + soft * sum / (sources * n);
  }
};

// turns = 1, 2, 4: no symmetry, half turns, quarter turns; a robot's image is shift / turns of a lap ahead.  phi goes in and out.
extern "C" double grid_phases(int k, int points, const double* lo, const double* hi, double w, int turns, int shift, double seconds, double heat,
                              double soft, unsigned seed, double* phi) {
  Grid g(k, points, lo, hi, w);
  const int n = g.n;
  auto image = [&](int r) {                                       // counter-clockwise by 360 / turns degrees
    for (int s = 0; s < 4 / turns; s++) r = (r % k) * k + (k - 1 - r / k);
    return r;
  };
  vector<int> rep(n, -1), turn(n, 0);
  g.column.assign(n, -1);
  g.sources = 0;
  for (int r = 0; r < n; r++)
    if (rep[r] < 0) {
      g.column[r] = g.sources++;
      rep[r] = r;
      for (int s = 1, q = image(r); s < turns && q != r; s++, q = image(q)) rep[q] = r, turn[q] = s;
    }
  g.width = (g.sources + 15) / 16 * 16;
  g.date.resize((size_t)n * g.width);
  g.age.resize((size_t)n * g.width);

  std::mt19937 rng(seed);
  std::normal_distribution<double> normal;
  auto U = [&] { return (rng() + 0.5) / 4294967296.0; };
  auto copies = [&](vector<double>& p) {
    for (int r = 0; r < n; r++) p[r] = p[rep[r]] + turn[r] * (double)shift / turns;
  };
  vector<double> cur(phi, phi + n), z, best;
  copies(cur);
  best = cur;
  double now = g.value(cur.data(), soft), top = g.peak, T = heat;
  auto begin = std::chrono::steady_clock::now();
  vector<int> part;
  vector<char> in(n);
  auto move = [&](int r, double step) {
    if (!in[r = rep[r]]) in[r] = 1, z[r] += step;
  };
  for (long it = 0;; it++) {
    if (it % 16 == 0) {
      double gone = std::chrono::duration<double>(std::chrono::steady_clock::now() - begin).count() / seconds;
      if (gone >= 1) break;
      T = heat * std::pow(1e-3, gone);
    }
    z = cur;
    std::fill(in.begin(), in.end(), 0);
    double step = normal(rng) * std::pow(10, -0.5 - 2.5 * U()), kind = U();
    int r = U() * n;
    if (kind < 0.12) {                                            // a lane laid anew: equal differences along a stretch, often a one-way lane
      bool column = U() < 0.5;
      int lane = U() * k, p = U() < 0.4 ? 0 : (int)(U() * k), q = p == 0 ? k - 1 : (int)(U() * k);
      if (p > q) std::swap(p, q);
      auto at = [&](int s) { return column ? s * k + lane : lane * k + s; };
      double off = 0.5 + (U() < 0.75 ? (U() < 0.67 ? w : -w) * 0.999 : (2 * U() - 1) * w);
      double start = p > 0 && U() < 0.5 ? cur[at(p - 1)] + off : cur[at(p)] + (U() < 0.5 ? 0 : 0.1 * normal(rng));
      for (int s = p; s <= q; s++) move(at(s), start + off * (s - p) - cur[at(s)]);
    } else if (kind < 0.28) {
      move(r, step);
    } else if (kind < 0.4) {                                      // a new difference to one neighbour, often the largest one possible
      static const int dx[4] = {1, 0, -1, 0}, dy[4] = {0, 1, 0, -1};
      int d = U() * 4, x = r % k + dx[d], y = r / k + dy[d];
      if (x < 0 || y < 0 || x >= k || y >= k) continue;
      double off = U() < 0.4 ? (U() < 0.5 ? -w : w) * 0.999 : (2 * U() - 1) * w;
      move(r, cur[y * k + x] + 0.5 + off - cur[r]);
    } else if (kind < 0.6) {                                      // a rectangle
      int x0 = U() * k, x1 = U() * k, y0 = U() * k, y1 = U() * k;
      for (int y = std::min(y0, y1); y <= std::max(y0, y1); y++)
        for (int x = std::min(x0, x1); x <= std::max(x0, x1); x++) move(y * k + x, step);
    } else if (kind < 0.65) {                                     // a corner of the grid tilted
      double gx = 0.03 * normal(rng), gy = 0.03 * normal(rng);
      int x0 = U() * k, y0 = U() * k;
      for (int y = y0; y < k; y++)
        for (int x = x0; x < k; x++) move(y * k + x, gx * (x - x0) + gy * (y - y0));
    } else if (kind < 0.8) {                                      // a lane: phases drift along a stretch of one to three rows or columns
      bool column = U() < 0.5;
      int lane = U() * k, p = U() * k, q = U() * k, lanes = U() < 0.7 ? 1 : 1 + (int)(U() * 3);
      if (p > q) std::swap(p, q);
      for (int l = lane; l < std::min(k, lane + lanes); l++)
        for (int s = p; s <= q; s++) move(column ? s * k + l : l * k + s, 0.3 * step * (s - p));
    } else {                                                      // a connected group
      size_t size = 2 + (size_t)(U() * U() * n * 0.5);
      part.assign(1, rep[r]);
      in[rep[r]] = 1;
      for (size_t q = 0; q < part.size() && part.size() < size; q++) {
        int v = part[q], x = v % k, y = v / k;
        for (int u : {x + 1 < k ? v + 1 : -1, y + 1 < k ? v + k : -1, x ? v - 1 : -1, y ? v - k : -1})
          if (u >= 0 && !in[rep[u]] && part.size() < size && U() < 0.7) in[rep[u]] = 1, part.push_back(rep[u]);
      }
      for (int v : part) z[v] += step;
    }
    copies(z);
    double v = g.value(z.data(), soft);
    if (g.peak < top - 1e-7) top = g.peak, best = z;
    if (v > now - T * std::log(U())) continue;
    cur = z;
    now = v;
  }
  std::copy(best.begin(), best.end(), phi);
  return top;
}
