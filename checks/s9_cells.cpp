// The cheapest "cell" of statement S9: a shortest-path program over contacts.  Used by s9_certificate.py.
//
// Half-lap chain, top speed 1, times on a grid of d = 1/(2h) laps.  In the picture (contact, time) the kept journeys of
// both directions cut the strip of every robot into cells.  Going right from contact to contact, a cell is described by the
// time u between the two journeys that bound it from below (earlier) and above (later):
//   OPEN   earlier one leftward, later one rightward: the cell gets wider
//   CLOSE  earlier one rightward, later one leftward: the cell gets narrower
//   BAND   both rightward (0) or both leftward (1), for H robots in a row, k of them still to come.
// Two journeys of one direction are at most K apart at every contact; this limits u to K, and to K - H inside a band.
// The result is min over all cells of (deviation - prices collected).  If it is not negative, the prices prove a lower bound.
#include <algorithm>
#include <array>
#include <cmath>
#include <vector>
using Table = std::vector<double>;
static const double NEVER = 1e18;
static void lower(double& a, double b) {
  if (b < a) a = b;
}

// Tables hold values at grid times such that linear interpolation never exceeds the true cost (hence the term 2 p f (1-f) d at
// every kink).  All times are rounded with one common random shift, so the expected table value is that interpolation.
static Table waiting(int U, double d, double fraction, double p) {  // least |distance - p t| over whole laps + fraction, distance <= t
  Table T(U + 1, NEVER), kink(U + 1, 0.0);
  double first = fraction == 0 ? 1 : 0;
  for (int k = 1; k <= U; k++)
    for (double m = first; m + fraction <= k * d + 1e-9; m++) lower(T[k], std::fabs(m + fraction - p * k * d));
  if (fraction == 0) T[0] = 0;
  for (double m = first;; m++) {
    double q = (m + fraction) / p / d;
    int k = (int)std::floor(q);
    if (k >= U) break;
    double f = q - k, g = 2 * p * f * (1 - f) * d;
    kink[k] = std::max(kink[k], g), kink[k + 1] = std::max(kink[k + 1], g);
  }
  for (int k = 0; k <= U; k++)
    if (T[k] < NEVER) T[k] -= kink[k];
  return T;
}
static Table carrying(int U, int h, double p, bool hold) {  // half a lap in (h + e) d; with a held message the motion costs nothing
  double d = 0.5 / h, q = (0.5 / p - 0.5) / d, f = q - std::floor(q);
  Table T(U + 1);
  for (int e = 0; e <= U; e++) {
    T[e] = std::fabs(0.5 - p * (h + e) * d) - ((e == (int)q || e == (int)q + 1) ? 2 * p * f * (1 - f) * d : 0);
    if (hold && e >= 2 * h) T[e] = std::min(T[e], 0.0);
  }
  return T;
}

// prices z, n numbers each: time y; credits of a rightward journey as lower / upper bound of a cell, same for leftward;
// and, for strategies that may hold messages: time in clusters, cut, restart, cell passing below, cell passing above, cut in
// the wait between two clusters.  Then the prices of slack, rightward and leftward.
enum { TIME, RIGHT_LOW, RIGHT_UP, LEFT_LOW, LEFT_UP, CLUSTER_TIME, CUT, RESTART, BELOW, ABOVE, CUT_WAIT, KINDS };

extern "C" double cheapest_cell(int n, const double* p, int h, int U, const double* z, int hold) {
  const double d = 0.5 / h;
  const int lap = 2 * h, W = U + 1, longest = std::max(0, U / lap - 1), OPEN = 0, CLOSE = 1;
  auto price = [&](int kind, int i) { return z[kind * n + i]; };
  const double slack[2] = {z[KINDS * n], z[KINDS * n + 1]};
  struct Mode {
    int band, H, k;
  };
  std::vector<Mode> mode = {{-1, 0, 0}, {-1, 0, 0}};
  std::vector<std::vector<std::vector<int>>> id(2, std::vector<std::vector<int>>(longest + 1));
  for (int b = 0; b < 2; b++)
    for (int H = 1; H <= longest; H++)
      for (int k = 0; k <= H; k++) id[b][H].push_back((int)mode.size()), mode.push_back({b, H, k});
  const int modes = (int)mode.size();
  std::vector<Table> A(modes, Table(W, NEVER)), B = A;  // cheapest way to reach (mode, u) at the present contact
  double best = NEVER;

  auto switches = [&](std::vector<Table>& V) {  // the bounding journey may change its direction at a contact
    for (int b = 0; b < 2; b++)
      for (int H = 1; H <= longest; H++)
        for (int u = 0; u <= U - H * lap; u++) lower(V[id[b][H][H]][u], V[OPEN][u]), lower(V[CLOSE][u], V[id[b][H][0]][u]);
    for (int u = 0; u < W; u++) lower(V[CLOSE][u], V[OPEN][u]);
  };
  {  // the first robot has only waits
    Table T = waiting(U, d, 0, p[0]);
    for (int u = 0; u < W; u++)
      if (T[u] < NEVER) {
        double c = T[u] - price(TIME, 0) * u * d;
        A[OPEN][u] = c;
        if (u > 0) {
          A[CLOSE][u] = c;
          for (int b = 0; b < 2; b++)
            for (int H = 1; H <= longest && u <= U - H * lap; H++) A[id[b][H][H]][u] = c;
        }
      }
    switches(A);
  }
  for (int i = 1; i <= n - 2; i++) {
    const Table whole = waiting(U, d, 0, p[i]), half = waiting(U, d, 0.5, p[i]), carry = carrying(U, h, p[i], hold);
    const double y = price(TIME, i);
    std::array<Table, 5> hop;  // half of the cost of a journey over robot i; the other half belongs to the cell on its other side
    for (int t = RIGHT_LOW; t <= LEFT_UP; t++) {
      hop[t].resize(W);
      for (int e = 0; e < W; e++) hop[t][e] = 0.5 * (carry[e] - y * (h + e) * d + slack[t >= LEFT_LOW] * e * d) - price(t, i);
    }
    for (auto& t : B) std::fill(t.begin(), t.end(), NEVER);
    if (i > 1) lower(best, A[CLOSE][0]);  // the cell ends in a corner
    Table mid(W);
    auto clear = [&] { std::fill(mid.begin(), mid.end(), NEVER); };
    // OPEN: wait u at the left contact; leftward journey before it, rightward one after it
    clear();
    for (int u = 0; u < W; u++)
      if (A[OPEN][u] < NEVER && whole[u] < NEVER)
        for (int e = 0; u + h + e < W; e++) lower(mid[u + h + e], A[OPEN][u] + whole[u] - y * u * d + hop[LEFT_LOW][e]);
    for (int q = 0; q < W; q++)
      if (mid[q] < NEVER)
        for (int e = 0; q + h + e < W; e++) lower(B[OPEN][q + h + e], mid[q] + hop[RIGHT_UP][e]);
    // CLOSE: rightward journey, wait at the right contact, leftward journey
    clear();
    for (int u = 0; u < W; u++)
      if (A[CLOSE][u] < NEVER)
        for (int e = 0; u - h - e >= 0; e++) lower(mid[u - h - e], A[CLOSE][u] + hop[LEFT_UP][e]);
    for (int q = 0; q < W; q++)
      if (mid[q] < NEVER)
        for (int e = 0; q - h - e >= 0; e++) {
          int w = q - h - e;
          if (whole[w] < NEVER) lower(B[CLOSE][w], mid[q] + hop[RIGHT_LOW][e] + whole[w] - y * w * d);
        }
    // BAND: journey, wait of whole laps plus a half, next journey of the same direction
    for (int b = 0; b < 2; b++)
      for (int H = 1; H <= longest; H++)
        for (int k = 1; k <= H; k++) {
          const Table &from = A[id[b][H][k]], &one = hop[b ? LEFT_UP : RIGHT_LOW], &two = hop[b ? LEFT_LOW : RIGHT_UP];
          Table& to = B[id[b][H][k - 1]];
          clear();
          for (int u = 0; u < W; u++)
            if (from[u] < NEVER)
              for (int e = 0; u - h - e >= 0; e++) {
                int w = u - h - e;
                if (half[w] < NEVER) lower(mid[w], from[u] + one[e] + half[w] - y * w * d);
              }
          for (int w = 0; w < W; w++)
            if (mid[w] < NEVER)
              for (int e = 0; w + h + e <= U - H * lap; e++) lower(to[w + h + e], mid[w] + two[e]);
        }
    if (hold) {  // a held message makes this strip irregular: cells are cut and restarted, or pass below or above the cluster
      const double yc = price(CLUSTER_TIME, i) * d;
      double low[2] = {NEVER, NEVER}, up[2] = {NEVER, NEVER}, cheapest[5];  // by direction of the bounding journey, 0 = rightward
      for (int t = RIGHT_LOW; t <= LEFT_UP; t++) cheapest[t] = *std::min_element(hop[t].begin(), hop[t].end());
      auto low_left = [&](int m) { return m == OPEN || mode[m].band == 1; };
      auto up_left = [&](int m) { return m == CLOSE || mode[m].band == 1; };
      for (int m = 0; m < modes; m++)
        if (mode[m].k == 0)
          for (int u = 0; u < W; u++)
            if (A[m][u] < NEVER) {
              double v = A[m][u], with_wait = v - yc * u;
              lower(best, v + price(CUT, i));
              lower(best, with_wait + price(CUT_WAIT, i));
              lower(low[low_left(m)], low_left(m) ? with_wait : v);
              lower(up[up_left(m)], up_left(m) ? v : with_wait);
            }
      for (int m = 0; m < modes; m++)
        if (mode[m].k == mode[m].H)
          for (int u = 0; u <= U - mode[m].H * lap; u++) {
            bool a = low_left(m), b = up_left(m);
            lower(B[m][u], price(RESTART, i));
            lower(B[m][u], low[a] + cheapest[a ? LEFT_LOW : RIGHT_LOW] + price(BELOW, i) - (a ? 0 : yc * u));
            lower(B[m][u], up[b] + cheapest[b ? LEFT_UP : RIGHT_UP] + price(ABOVE, i) - (b ? yc * u : 0));
          }
    }
    lower(B[OPEN][0], 0.0);  // a new cell may start in a corner
    switches(B);
    A.swap(B);
  }
  Table T = waiting(U, d, 0, p[n - 1]);
  for (int m = 0; m < modes; m++)
    if (mode[m].k == 0)
      for (int u = 0; u < W; u++)
        if (A[m][u] < NEVER && T[u] < NEVER) lower(best, A[m][u] + T[u] - price(TIME, n - 1) * u * d);
  return best;
}
