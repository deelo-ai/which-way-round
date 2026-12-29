// Express waves, C++17 core.  Five routines behind a plain C interface (called from Python through ctypes):
//   ew_stale   exact staleness of a periodic list of meetings (peak and time mean), with the relay events behind it
//   ew_phases  best frozen phases for a team at one common speed
//   ew_tree_dp best timetable with one inward and one outward wave per period on a tree, on a time grid
//   ew_anneal  local search over arbitrary periodic meeting timetables
//   ew_clockwork  which meetings of one common speed to keep over several laps, so that slower robots can leave out whole laps
// Units: any time unit; phases in laps; speeds in laps per time unit.
#include <algorithm>
#include <chrono>
#include <ctime>
#include <cmath>
#include <cstdint>
#include <random>
#include <vector>
using std::vector;
static const double INF = 1e15;

static inline double frac(double x) {
  x -= std::floor(x);
  return x > 1 - 1e-9 ? 0 : x;
}

// Drive for a time T and end up `b` laps further on (b in [0,1), whole laps are free).  Returns the least possible
// |distance - p T|; *bad is the distance by which even the best lap count breaks the speed limits [lo,hi].
static inline double wait_cost(double T, double b, double p, double lo, double hi, double* bad) {
  if (T <= 1e-10) {
    *bad = b;
    return b;
  }
  double least = b < 1e-9 ? 1 : 0, a = std::max(least, std::ceil(lo * T - b - 1e-9)), z = std::floor(hi * T - b + 1e-9);
  if (z >= a) {
    *bad = 0;
    double m = std::min(std::max(std::nearbyint(p * T - b), a), z);
    return std::fabs(m + b - p * T);
  }
  double up = a + b - hi * T, down = z >= least ? lo * T - z - b : INF;  // one lap too many, or one too few
  double m = up <= down ? a : z;
  *bad = std::max(std::min(up, down), 0.0);
  return std::fabs(m + b - p * T);
}

// ---------------------------------------------------------------------------------------------------- staleness
// Knowledge is played forward from nothing until everybody has heard of everybody; from then on it repeats, and one
// period is measured.  Columns = sources, rows = robots; only rows with dst=1 are measured.
struct Stale {
  int n, ns;
  const int* col;
  const unsigned char* dst;
  vector<double> I, rowmin;
  vector<int64_t> O;
  Stale(int n, int ns, const int* col, const unsigned char* dst)
      : n(n), ns(ns), col(col), dst(dst), I((size_t)n * ns), rowmin(n), O((size_t)n * ns) {}
  // Meetings k = ord[0], ord[1], ... in time order at t[k] between robots a[k], b[k].  An event code is period * M + k.
  // rows: pairs (arrival, origin of the news it replaces); mins: (arrival, origin) at every change of the oldest news.
  // Returns false if some news never arrives, or as soon as the peak is seen to exceed `give_up`.
  bool run(int M, const int* ord, const double* t, const int* a, const int* b, double H, double* peak, double* mean,
           vector<int64_t>* rows = nullptr, vector<int64_t>* mins = nullptr, double give_up = INF) {
    *peak = INF;
    if (mean) *mean = INF;
    std::fill(I.begin(), I.end(), -INF);
    if (rows) std::fill(O.begin(), O.end(), -1);
    long unknown = 0;
    for (int r = 0; r < n; r++)
      if (dst[r]) unknown += ns - (col[r] >= 0);
    double pk = 0, area = 0, last = 0, oldest = 0;
    bool measuring = false, first_heard = true;  // first_heard: somebody heard of somebody for the first time in this period
    long left = M;
    const double tol = 1e-9 * H;
    auto row_min = [&](int r) {
      double m = INF;
      for (int s = 0; s < ns; s++)
        if (s != col[r]) m = std::min(m, I[(size_t)r * ns + s]);
      rowmin[r] = m;
    };
    auto all_min = [&] {
      double m = INF;
      for (int r = 0; r < n; r++)
        if (dst[r]) m = std::min(m, rowmin[r]);
      return m;
    };
    auto min_code = [&](double v) {
      for (int r = 0; r < n; r++)
        if (dst[r])
          for (int s = 0; s < ns; s++)
            if (s != col[r] && I[(size_t)r * ns + s] == v) return O[(size_t)r * ns + s];
      return (int64_t)-1;
    };
    for (long per = 0; measuring || first_heard; per++) {  // a period without anything new: the rest will never arrive
      first_heard = false;
      for (int k = 0; k < M;) {
        int e = k + 1;
        double T = t[ord[k]] + per * H;
        while (e < M && t[ord[e]] - t[ord[k]] <= tol) e++;
        for (int q = k; q < e; q++)
          for (int r : {a[ord[q]], b[ord[q]]})
            if (col[r] >= 0) {
              double& v = I[(size_t)r * ns + col[r]];
              if (v < T) {
                v = T;
                if (rows) O[(size_t)r * ns + col[r]] = per * M + ord[q];
              }
            }
        bool changed = false;
        for (int pass = 0; pass < e - k; pass++) {  // several simultaneous meetings: relay until nothing changes
          bool again = false;
          for (int q = k; q < e; q++) {
            int ra = a[ord[q]], rb = b[ord[q]];
            double *x = &I[(size_t)ra * ns], *y = &I[(size_t)rb * ns];
            if (!measuring && !rows) {
              for (int s = 0; s < ns; s++) {
                double u = x[s], v = y[s];
                if (u == v) continue;
                again = true;
                if (std::min(u, v) < -INF / 2) {
                  int r = u < v ? ra : rb;
                  first_heard = true;
                  if (dst[r] && s != col[r]) unknown--;
                }
                x[s] = y[s] = std::max(u, v);
              }
            } else
              for (int s = 0; s < ns; s++) {
                double u = x[s], v = y[s];
                if (u == v) continue;
                again = true;
                int r = u < v ? ra : rb;
                double old = std::min(u, v);
                size_t to = (size_t)r * ns + s, from = (size_t)(u < v ? rb : ra) * ns + s;
                first_heard |= old < -INF / 2;
                if (dst[r] && s != col[r]) {
                  if (old < -INF / 2)
                    unknown--;
                  else if (measuring) {
                    pk = std::max(pk, T - old);
                    if (rows) {
                      rows->push_back(per * M + ord[q]);
                      rows->push_back(O[to]);
                    }
                  }
                }
                I[to] = I[from];
                if (rows) O[to] = O[from];
              }
          }
          changed |= again;
          if (!again) break;
        }
        if (measuring && mean && changed) {
          double was = oldest;
          bool touch = false;
          for (int q = k; q < e; q++)
            for (int r : {a[ord[q]], b[ord[q]]})
              if (dst[r]) {
                double o = rowmin[r];
                row_min(r);
                touch |= o <= was && rowmin[r] > o;
              }
          if (touch) {
            oldest = all_min();
            if (oldest > was) {
              area += (T - last) * (0.5 * (T + last) - was);
              last = T;
              if (mins) {
                mins->push_back(per * M + ord[k]);
                mins->push_back(min_code(oldest));
              }
            }
          }
        }
        if (measuring) {
          if (pk > give_up) return false;
          left -= e - k;
          if (left <= 0) {
            if (mean) {
              area += (T - last) * (0.5 * (T + last) - oldest);
              *mean = area / H;
            }
            *peak = pk;
            return true;
          }
        } else if (unknown == 0) {
          measuring = true;
          left = M;
          if (mean) {
            for (int r = 0; r < n; r++)
              if (dst[r]) row_min(r);
            oldest = all_min();
            last = T;
            if (mins) {
              mins->push_back(per * M + ord[k]);
              mins->push_back(min_code(oldest));
            }
          }
        }
        k = e;
      }
    }
    return false;
  }
};

extern "C" int ew_stale(int n, int M, const double* t, const int* a, const int* b, double H, int ns, const int* col,
                        const unsigned char* dst, int want_mean, double* out, int maxrows, int64_t* rows, int* nrows,
                        int64_t* mins, int* nmins) {
  vector<int> ord(M);
  for (int k = 0; k < M; k++) ord[k] = k;
  std::stable_sort(ord.begin(), ord.end(), [&](int x, int y) { return t[x] < t[y]; });
  Stale S(n, ns, col, dst);
  vector<int64_t> R, Q;
  double mean = 0;
  bool ok =
      S.run(M, ord.data(), t, a, b, H, out, want_mean ? &mean : nullptr, rows ? &R : nullptr, rows && want_mean ? &Q : nullptr);
  out[1] = mean;
  if (rows) {  // equal pairs once
    vector<std::pair<int64_t, int64_t>> U;
    for (size_t k = 0; k < R.size(); k += 2) U.push_back({R[k], R[k + 1]});
    std::sort(U.begin(), U.end());
    U.erase(std::unique(U.begin(), U.end()), U.end());
    *nrows = std::min<int>(U.size(), maxrows);
    for (int k = 0; k < *nrows; k++) {
      rows[2 * k] = U[k].first;
      rows[2 * k + 1] = U[k].second;
    }
    *nmins = std::min<int>(Q.size() / 2, maxrows);
    if (mins) std::copy(Q.begin(), Q.begin() + 2 * *nmins, mins);
  }
  return ok;
}

// ---------------------------------------------------------------------------------------------------- one common speed
// All robots drive at speed 1 (laps, period 1); robot i has phase phi[i] at time 0.  A pair is in contact while its phase pair runs along
// a chord x - y = const of a patch.  Contact e owns patches qstart[e] .. qstart[e+1]-1, patch q corners cstart[q] .. cstart[q+1]-1.
// News is shared by every group of robots joined by open windows, at every instant at which a window opens or closes: in between
// nothing new reaches a group from outside.  (Ages inside a group do change; `inner` instants per window show them, for the time mean
// in very small teams.)  Dates are floats relative to the running lap, for LANES sources at a time; laps are repeated until one changes
// nothing.  A trial starts from the dates of the current phases and stops as soon as it is too old.
static const int LANES = 16;
struct alignas(64) Lanes {
  float v[LANES];
};
struct Exchange {
  float t;
  int a, b;
};
// The inner loops use the vector types of g++ and clang++, in the width that the processor turns out to have.
typedef float V4 __attribute__((vector_size(16)));
typedef float V8 __attribute__((vector_size(32)));
typedef float V16 __attribute__((vector_size(64)));
#define INLINE static inline __attribute__((always_inline))
#define LARGER(a, b) ((a) > (b) ? (a) : (b))
#define SMALLER(a, b) ((a) < (b) ? (a) : (b))

// One lap of exchanges for one block of sources.  own[r]: 0 in the lane of robot r itself, very negative elsewhere.
// top: largest age of replaced news, lane by lane; over: sums of (age - ref)^3 where positive.
template <class V>
INLINE void play_lap(const Exchange* m, const Exchange* end, const Lanes* const* own, Lanes* R, float ref, Lanes& top, Lanes& over) {
  const int parts = sizeof(Lanes) / sizeof(V);
  const V zero = {};
  V high[parts], sum[parts];
  for (int s = 0; s < parts; s++) high[s] = zero - 1e9f, sum[s] = zero;
  for (; m < end; m++) {
    V *x = (V*)&R[m->a], *y = (V*)&R[m->b];
    const V *oa = (const V*)own[m->a], *ob = (const V*)own[m->b], t = zero + m->t;
    for (int s = 0; s < parts; s++) {
      V a = oa[s] + t, b = ob[s] + t, p = LARGER(x[s], a), q = LARGER(y[s], b);
      x[s] = y[s] = LARGER(p, q);
      V age = t - SMALLER(p, q), o = age - ref;
      o = LARGER(o, zero);
      high[s] = LARGER(high[s], age);
      sum[s] += o * o * o;
    }
  }
  for (int s = 0; s < parts; s++) ((V*)&top)[s] = high[s], ((V*)&over)[s] = sum[s];
}
template <class V>
INLINE float least(const V* x, int count) {
  V m = *x;
  for (int k = 1; k < count; k++) m = SMALLER(m, x[k]);
  float g = m[0];
  for (int s = 1; s < (int)(sizeof(V) / sizeof(float)); s++) g = SMALLER(g, m[s]);
  return g;
}
// The same lap for the time mean: out[k] = oldest date held anywhere in this block after k exchanges; own news left out.
template <class V>
INLINE void play_lap_mean(const Exchange* m, int count, int n, const Lanes* const* own, Lanes* R, Lanes* low, float* out) {
  const int parts = sizeof(Lanes) / sizeof(V), rows = (n + LANES - 1) / LANES * parts;
  const V zero = {};
  float* each = low->v;  // oldest date of every robot
  auto oldest = [&](int r) __attribute__((always_inline)) {
    const V *x = (const V*)&R[r], *o = (const V*)own[r];
    V z[parts];
    for (int s = 0; s < parts; s++) z[s] = o[s] < zero ? x[s] : zero + 1e9f;
    return least<V>(z, parts);
  };
  for (int r = 0; r < rows / parts * LANES; r++) each[r] = r < n ? oldest(r) : 1e9f;
  float g = out[0] = least<V>((const V*)low, rows);
  for (int k = 0; k < count; k++) {
    int a = m[k].a, b = m[k].b;
    V *x = (V*)&R[a], *y = (V*)&R[b], t = zero + m[k].t;
    const V *oa = (const V*)own[a], *ob = (const V*)own[b];
    for (int s = 0; s < parts; s++) {
      V i = oa[s] + t, j = ob[s] + t, p = LARGER(x[s], i), q = LARGER(y[s], j);
      x[s] = y[s] = LARGER(p, q);
    }
    float was = SMALLER(each[a], each[b]);
    each[a] = oldest(a);
    each[b] = oldest(b);
    if (was <= g && each[a] > g && each[b] > g) g = least<V>((const V*)low, rows);
    out[k + 1] = g;
  }
}
// After a lap: on to the next one (dates one lap older); tells whether the lap changed anything in the lanes in use (0 in `idle`).
template <class V>
INLINE bool next_lap(int n, const Lanes& idle, Lanes* R, const Lanes* before) {
  const int parts = sizeof(Lanes) / sizeof(V);
  const V zero = {}, *unused = (const V*)&idle;
  V most[parts];
  for (int s = 0; s < parts; s++) most[s] = zero;
  for (int r = 0; r < n; r++)
    for (int s = 0; s < parts; s++) {
      V &x = ((V*)&R[r])[s], b = ((const V*)&before[r])[s], v = x - 1.f, d = v - b, e = b - v;
      d = LARGER(d, e);
      d = unused[s] > zero ? zero : d;
      most[s] = LARGER(most[s], d);
      x = unused[s] > zero ? unused[s] : v;  // empty lanes never look old
    }
  float change = 0;
  for (int s = 0; s < parts; s++)
    for (int k = 0; k < (int)(sizeof(V) / sizeof(float)); k++) change = LARGER(change, most[s][k]);
  return change > 2e-5f;
}
struct Loops {
  void (*lap)(const Exchange*, const Exchange*, const Lanes* const*, Lanes*, float, Lanes&, Lanes&);
  void (*lap_mean)(const Exchange*, int, int, const Lanes* const*, Lanes*, Lanes*, float*);
  bool (*next)(int, const Lanes&, Lanes*, const Lanes*);
};
#define LOOPS(NAME, TARGET, V)                                                                                                              \
  TARGET static void lap_##NAME(const Exchange* m, const Exchange* e, const Lanes* const* o, Lanes* R, float f, Lanes& t, Lanes& s) {      \
    play_lap<V>(m, e, o, R, f, t, s);                                                                                                       \
  }                                                                                                                                         \
  TARGET static void mean_##NAME(const Exchange* m, int c, int n, const Lanes* const* o, Lanes* R, Lanes* l, float* x) {                   \
    play_lap_mean<V>(m, c, n, o, R, l, x);                                                                                                  \
  }                                                                                                                                         \
  TARGET static bool next_##NAME(int n, const Lanes& i, Lanes* R, const Lanes* b) { return next_lap<V>(n, i, R, b); }                      \
  static const Loops NAME = {lap_##NAME, mean_##NAME, next_##NAME};
LOOPS(plain, , V4)
#if defined(__x86_64__)
LOOPS(avx2, __attribute__((target("avx2,fma"))), V8)
LOOPS(avx512, __attribute__((target("avx512f"))), V16)
static const Loops& loops() {
  static const bool wide = __builtin_cpu_supports("avx512f"), middle = __builtin_cpu_supports("avx2") && __builtin_cpu_supports("fma");
  return wide ? avx512 : middle ? avx2 : plain;
}
#else
static const Loops& loops() { return plain; }
#endif

struct Chords {  // one patch: a pair whose phases differ by d is in range from phase lo to phase hi of the first robot
  vector<double> d, lo, hi;
  Chords(const double* x, const double* y, int m) {
    for (int c = 0; c < m; c++) d.push_back(x[c] - y[c]);
    std::sort(d.begin(), d.end());
    size_t k = 0;
    for (double v : d)
      if (k == 0 || v > d[k - 1] + 1e-13) d[k++] = v;
    d.resize(k);
    for (double v : d) {
      double from = INF, to = -INF;
      for (int c = 0; c < m; c++) {
        int g = (c + 1) % m;
        double p = x[c] - y[c] - v, r = x[g] - y[g] - v;
        if (std::fabs(p) < 1e-12) from = std::min(from, x[c]), to = std::max(to, x[c]);
        if (p * r < 0) {
          double z = x[c] + (x[g] - x[c]) * p / (p - r);
          from = std::min(from, z), to = std::max(to, z);
        }
      }
      lo.push_back(from), hi.push_back(to);
    }
  }
  void at(double q, double* from, double* to) const {  // d.front() <= q <= d.back()
    size_t k = std::upper_bound(d.begin(), d.end(), q) - d.begin();
    if (k == 0 || k == d.size()) {
      k = k ? k - 1 : 0;
      *from = lo[k], *to = hi[k];
      return;
    }
    double u = (q - d[k - 1]) / (d[k] - d[k - 1]);
    *from = lo[k - 1] + u * (lo[k] - lo[k - 1]);
    *to = hi[k - 1] + u * (hi[k] - hi[k - 1]);
  }
};

// Time budgets: wall time, or the processor time of this thread (clock.py).
static bool processor_clock = false;
extern "C" void ew_processor_clock(int on) { processor_clock = on; }

static double seconds_now() {
#ifdef CLOCK_THREAD_CPUTIME_ID
  if (processor_clock) {
    timespec t;
    clock_gettime(CLOCK_THREAD_CPUTIME_ID, &t);
    return t.tv_sec + 1e-9 * t.tv_nsec;
  }
#endif
  return std::chrono::duration<double>(std::chrono::steady_clock::now().time_since_epoch()).count();
}

// The contacts of a team as the search sees them.
struct PhaseWorld {
  struct Window {
    double from, to;
  };
  struct Instant {  // a window of contact e opens (kind 0) or closes (2), or an instant inside it (1); alone: the window never closes
    double t;
    int e, kind;
    bool always;
    bool operator<(const Instant& o) const { return t < o.t || (t == o.t && kind < o.kind); }
  };
  int n, E, inner;
  const int *ea, *eb;
  vector<vector<Chords>> chords;           // [4 * contact + sense]; sense: 2 if its first robot drives its loop backwards, plus 1 if the second does
  vector<vector<std::pair<int, int>>> nb;  // (neighbour, contact)
  vector<Window> w;
  PhaseWorld(int n, int E, int inner, const int* ea, const int* eb, const int* qstart, const int* cstart, const double* cx, const double* cy, bool turns)
      : n(n), E(E), inner(inner), ea(ea), eb(eb), chords(4 * (size_t)E), nb(n) {
    vector<double> x, y;
    for (int e = 0; e < E; e++) {
      if (qstart[e + 1] == qstart[e]) continue;
      nb[ea[e]].push_back({eb[e], e});
      nb[eb[e]].push_back({ea[e], e});
      for (int sense = 0; sense < (turns ? 4 : 1); sense++)  // backwards, phase s of the loop becomes phase -s of the drive
        for (int q = qstart[e]; q < qstart[e + 1]; q++) {
          x.assign(cx + cstart[q], cx + cstart[q + 1]), y.assign(cy + cstart[q], cy + cstart[q + 1]);
          if (sense & 2)
            for (double& v : x) v = -v;
          if (sense & 1)
            for (double& v : y) v = -v;
          chords[4 * (size_t)e + sense].emplace_back(x.data(), y.data(), (int)x.size());
        }
    }
  }
  // Instants of contact e per lap, windows that overlap joined.
  void instants(int e, int sense, double pa, double pb, vector<Instant>& out) {
    out.clear();
    w.clear();
    double off = pa - pb;
    for (const Chords& c : chords[4 * (size_t)e + sense])
      for (double q = off + std::ceil(c.d.front() - off - 1e-9); q <= c.d.back() + 1e-9; q += 1) {
        double from, to;
        c.at(std::min(std::max(q, c.d.front()), c.d.back()), &from, &to);
        double s = from - pa;
        s -= std::floor(s);
        if (s >= 1) s = 0;
        w.push_back({s, s + std::min(to - from, 1.0)});
      }
    if (w.size() > 1) {
      std::sort(w.begin(), w.end(), [](const Window& x, const Window& y) { return x.from < y.from; });
      size_t k = 0;
      for (size_t i = 1; i < w.size(); i++)
        if (w[i].from <= w[k].to + 1e-9)
          w[k].to = std::max(w[k].to, w[i].to);
        else
          w[++k] = w[i];
      w.resize(k + 1);
      while (w.size() > 1 && w.back().to >= w[0].from + 1 - 1e-9) {  // around the end of the lap
        w.back().to = std::max(w.back().to, w[0].to + 1);
        w.erase(w.begin());
      }
    }
    for (const Window& v : w) {
      bool always = v.to - v.from >= 1 - 1e-9;
      out.push_back({v.from, e, 0, always});
      for (int i = 1; i <= inner; i++) {
        double t = v.from + (v.to - v.from) * i / (inner + 1);
        out.push_back({t - std::floor(t), e, 1, always});
      }
      if (!always) out.push_back({v.to - (v.to >= 1), e, 2, false});
    }
  }
};

struct Player {
  typedef PhaseWorld::Instant Instant;
  PhaseWorld& world;
  int n, blocks;
  bool mean;
  vector<int> src, place;               // order of the sources, LANES to a block; robot -> place in src
  vector<vector<Instant>> own;          // instants of every contact, at the current phases
  vector<Instant> now, changed, next;   // all of them in time order; those of moved robots; the merged list of a trial
  vector<Exchange> ev;
  vector<Lanes> D, X, R;                // dates at the start of a lap: of the current phases, of the trial [block][robot]; the running lap [robot]
  vector<const Lanes*> lane;            // [block][robot]: see play_lap
  Lanes key[LANES + 1];
  vector<int> root, stamp, group, parent, count;
  vector<char> open;
  vector<Lanes> low;
  vector<float> out, oldest;
  const Loops& run = loops();
  int mark = 0;
  double peak = 0;
  Player(PhaseWorld& world, bool mean, const vector<int>& sources)
      : world(world), n(world.n), blocks((sources.size() + LANES - 1) / LANES), mean(mean), src(sources), place(n), own(world.E),
        D((size_t)blocks * n), X(D.size()), R(n), lane(D.size()), root(n), stamp(n), low((n + LANES - 1) / LANES) {
    for (int c = 0; c <= LANES; c++)
      for (int s = 0; s < LANES; s++) key[c].v[s] = s == c ? 0 : -1e9f;
    placed();
  }
  void placed() {
    std::fill(place.begin(), place.end(), -1);
    for (size_t i = 0; i < src.size(); i++) place[src[i]] = i;
    for (int B = 0; B < blocks; B++)
      for (int r = 0; r < n; r++) lane[(size_t)B * n + r] = &key[place[r] / LANES == B && place[r] >= 0 ? place[r] % LANES : LANES];
  }
  int find(int r) {
    while (root[r] != r) r = root[r] = root[root[r]];
    return r;
  }
  bool joined(const vector<Instant>& p) {
    int parts = n;
    for (int r = 0; r < n; r++) root[r] = r;
    for (const Instant& x : p)
      if (x.kind == 0) {
        int a = find(world.ea[x.e]), b = find(world.eb[x.e]);
        if (a != b) root[a] = b, parts--;
      }
    return parts == 1;
  }
  void exchanges(const vector<Instant>& p) {
    count.assign(n, 0);
    open.assign(world.E, 0);
    ev.clear();
    for (const Instant& x : p) open[x.e] = x.kind < 2;  // the last instant of a contact tells whether it is open at the start
    for (int e = 0; e < world.E; e++)
      if (open[e]) count[world.ea[e]]++, count[world.eb[e]]++;
    for (const Instant& x : p) {
      int a = world.ea[x.e], b = world.eb[x.e];
      float t = x.t;
      if (x.kind == 0 && !open[x.e]) open[x.e] = 1, count[a]++, count[b]++;
      if (count[a] <= 1 && count[b] <= 1)
        ev.push_back({t, a, b});
      else {  // a group: everything to one robot and back
        mark++;
        group.assign(1, a), parent.assign(1, -1);
        stamp[a] = mark;
        for (size_t i = 0; i < group.size(); i++)
          if (count[group[i]] > (i > 0))
            for (auto& v : world.nb[group[i]])
              if (open[v.second] && stamp[v.first] != mark) stamp[v.first] = mark, group.push_back(v.first), parent.push_back((int)i);
        for (size_t i = group.size() - 1; i > 0; i--) ev.push_back({t, group[i], group[parent[i]]});
        if (group.size() > 2)
          for (size_t i = 1; i < group.size(); i++) ev.push_back({t, group[i], group[parent[i]]});
      }
      if (x.kind == 2) open[x.e] = 0, count[a]--, count[b]--;
    }
  }
  // Staleness of the exchanges in ev, plus a small price on all ages above `ref`.  warm: start from the dates of the current phases.
  // Stops with a value above `limit` as soon as that is likely.  The dates of the trial are left in X.
  double value(bool warm, double ref, double soft, double limit) {
    double best = 0, over = 0, scale = soft / ((double)n * src.size());
    if (mean) oldest.assign(ev.size() + 1, 1e9f), out.resize(ev.size() + 1);
    for (int B = 0; B < blocks; B++) {
      const int used = std::min((int)src.size() - B * LANES, LANES);
      Lanes idle;
      for (int s = 0; s < LANES; s++) idle.v[s] = s < used ? 0 : 1e6f;
      if (warm)
        std::copy(&D[(size_t)B * n], &D[(size_t)B * n] + n, R.begin());
      else
        for (Lanes& r : R)
          for (int s = 0; s < LANES; s++) r.v[s] = s < used ? -1e6f : 1e6f;
      bool done = false;
      Lanes* start = &X[(size_t)B * n];
      const Lanes* const* mine = &lane[(size_t)B * n];
      for (int turn = 0; turn < 4 * n + 400 && !done; turn++) {
        std::copy(R.begin(), R.end(), start);
        float o = 0, t = -1e9f;
        if (mean)
          run.lap_mean(ev.data(), ev.size(), n, mine, R.data(), low.data(), out.data());
        else {
          Lanes top, sum;
          run.lap(ev.data(), ev.data() + ev.size(), mine, R.data(), ref, top, sum);
          for (int s = 0; s < LANES; s++) t = LARGER(t, top.v[s]), o += sum.v[s];
        }
        done = !run.next(n, idle, R.data(), start);
        if (mean) {
          if (done) {
            for (size_t k = 0; k < oldest.size(); k++) oldest[k] = SMALLER(oldest[k], out[k]);
            if ((best = integral()) > limit) return best;
          }
        } else if (warm || done) {
          double v = std::max(best, (double)t) + scale * (over + o);
          if (v > limit + (done || turn > 0 ? 0 : 0.5)) return v;  // the first lap still shows some of the old dates
          if (done) best = std::max(best, (double)t), over += o;
        }
      }
      if (!done) return INF;
    }
    peak = best;
    return best + (mean ? 0 : scale * over);
  }
  double integral() {
    double s = 0, t = 0;
    for (size_t k = 0; k <= ev.size(); k++) {
      double u = k < ev.size() ? ev[k].t : 1.0;
      s += (u - t) * (0.5 * (u + t) - oldest[k]);
      t = u;
    }
    return s;
  }
};

// Annealing of frozen phases for `seconds` of wall time, temperature from `heat` to `heat` x `cool` laps.
// source: robots whose news counts.
// phi[r] = phi[rep[r]] + off[r]: phases that repeat under a symmetry of the team (rep[r] = r without one); news of one robot of every
// class is then enough, which is exact only as far as the symmetry is.  phi goes in and out.  Returns the staleness found, in laps
// (INF if some news never arrives); with seconds = 0 it is that of the given phases.
// turns: share of moves that let robots with may_turn = 1 turn round, 0 to keep all directions; not together with a symmetry.  back[r] = 1 on return: robot r
// drives its loop backwards in the phases returned, which count along its drive.  At the start nobody does.
// Moves: a lane laid anew along a mostly straight path, every contact at the rim of its region, where news in one direction is
// quickest; single robots; one contact set to a chosen offset; groups, moved or tilted; drifts along a path.  With turns: one robot turns
// round; a group turns round and plays its motion backwards; a patch of the team is laid anew, neighbour by neighbour.
extern "C" double ew_phases(int n, int E, const int* ea, const int* eb, const int* qstart, const int* cstart, const double* cx, const double* cy,
                            const unsigned char* source, int judge_mean, int inner, double seconds, unsigned seed, double heat, double cool,
                            const int* rep, const double* off, double* phi, double turns, const unsigned char* may_turn,
                            int* back) {
  const double PRICE = 3, RIM = 1e-4;  // on news nearly as old as the oldest; distance kept from the rim, as a share of the width
  const double start = seconds_now();
  PhaseWorld W(n, E, inner, ea, eb, qstart, cstart, cx, cy, turns > 0);
  vector<vector<int>> member(n);
  vector<int> sources;
  for (int r = 0; r < n; r++) member[rep[r]].push_back(r);
  for (int r = 0; r < n; r++)
    if (source[r] && member[rep[r]][0] == r) sources.push_back(r);
  for (int r = 0; r < n; r++)
    if (rep[r] != r) phi[r] = phi[rep[r]] + off[r];
  Player P(W, judge_mean != 0, sources);
  std::mt19937 rng(seed);
  std::normal_distribution<double> normal;
  auto U = [&] { return (rng() + 0.5) / 4294967296.0; };
  auto below = [&](int m) { return (int)(U() * m); };
  vector<double> cur(phi, phi + n), best(cur), z(n), shift(n);
  vector<int> moved(n, 0), touched(E, 0), group, edges, steps(n), part, inpart(n, 0), path, via;
  vector<vector<PhaseWorld::Instant>> mine(E);
  vector<char> backwards(n, 0), best_backwards(n, 0);
  vector<int> turned(n, -1);  // turned[r] == mark: the trial turns robot r round
  int mark = 0, pmark = 0;
  long since = 0;
  double now = INF, peak = INF, ref = 0;
  vector<vector<double>> at(n);  // own phase at the middle of every contact: straight on is half a lap further
  for (int r = 0; r < n; r++)
    for (auto& v : W.nb[r]) {
      const Chords& c = W.chords[4 * (size_t)v.second][0];
      size_t m = c.d.size() / 2;
      double x = 0.5 * (c.lo[m] + c.hi[m]);
      at[r].push_back(ea[v.second] == r ? x : x - c.d[m]);
    }
  auto straight_on = [&](int r, int arrived) {
    int pick = -1;
    double least = 0.2;
    for (size_t i = 0; i < at[r].size(); i++) {
      double d = at[r][i] - at[r][arrived] - 0.5;
      d = std::fabs(d - std::nearbyint(d));
      if (d < least) least = d, pick = i;
    }
    return pick;
  };
  auto runs_back = [&](int r) { return (backwards[r] != 0) != (turned[r] == mark); };
  auto sense = [&](int e) { return 2 * runs_back(ea[e]) + runs_back(eb[e]); };
  auto restart = [&] {  // the current phases from scratch, the sources with the oldest news first
    P.now.clear();
    for (int e = 0; e < E; e++) {
      W.instants(e, 2 * backwards[ea[e]] + backwards[eb[e]], cur[ea[e]], cur[eb[e]], P.own[e]);
      P.now.insert(P.now.end(), P.own[e].begin(), P.own[e].end());
    }
    std::sort(P.now.begin(), P.now.end());
    now = peak = INF;
    if (!P.joined(P.now)) return;
    P.exchanges(P.now);
    if (P.value(false, INF, 0, INF) >= INF) return;
    if (P.blocks > 1 && !P.mean) {
      vector<float> worst(n, -1e9f);
      for (int B = 0; B < P.blocks; B++) {
        std::copy(&P.X[(size_t)B * n], &P.X[(size_t)B * n] + n, P.R.begin());
        for (const Exchange& m : P.ev)
          for (int s = 0; s < LANES && B * LANES + s < (int)P.src.size(); s++) {
            float &x = P.R[m.a].v[s], &y = P.R[m.b].v[s];
            int r = P.src[B * LANES + s];
            float p = r == m.a ? m.t : x, q = r == m.b ? m.t : y;
            worst[r] = LARGER(worst[r], m.t - SMALLER(p, q));
            x = y = LARGER(p, q);
          }
      }
      std::stable_sort(P.src.begin(), P.src.end(), [&](int x, int y) { return worst[x] > worst[y]; });
      P.placed();
      P.value(false, INF, 0, INF);
    }
    peak = P.peak;
    ref = peak - 1;
    now = P.value(false, ref, PRICE, INF);
    P.D.swap(P.X);
  };
  restart();
  double top = peak, T = heat;
  auto add = [&](int r, double by) {  // move a robot, and its images
    if (moved[r] == mark) return;
    for (int q : member[rep[r]]) moved[q] = mark, group.push_back(q), shift[q] = by;
  };
  auto rim = [&](int e, bool ab, double u) {  // offset phase a - phase b; u = 1: news from a to b (ab) or b to a is quickest, 0: slowest
    const vector<Chords>& c = W.chords[4 * (size_t)e + sense(e)];
    const Chords& B = c[c.size() > 1 ? below(c.size()) : 0];
    double lo = B.d.front(), hi = B.d.back(), x = RIM * (hi - lo);
    lo += x, hi -= x;
    return ab ? hi - u * (hi - lo) : lo + u * (hi - lo);
  };
  auto beside = [&](int r, int v, int e, double u) {  // phase of robot r that sets its contact e with v to a chosen offset
    double d = rim(e, true, u), p = cur[v] + (moved[v] == mark ? shift[v] : 0);
    return ea[e] == r ? p + d : p - d;
  };
  auto spot = [&] {  // where in the contact: often its middle or its rim
    double x = U();
    return x < 0.4 ? 0.5 : x < 0.7 ? (U() < 0.5 ? 0.0 : 1.0) : U();
  };
  auto turn_round = [&](int r) {
    int i = below(W.nb[r].size()), v = W.nb[r][i].first, e = W.nb[r][i].second;
    double kind = U();
    if (kind < 0.35) {  // one robot
      if (!may_turn[r]) return;
      turned[r] = mark;
      add(r, beside(r, v, e, spot()) - cur[r]);
      return;
    }
    size_t size = 1 + (size_t)(U() * U() * n * 0.6);
    pmark++;
    part.assign(1, r);
    inpart[r] = inpart[v] = pmark;
    if (kind < 0.6) {  // a group, its motion played backwards
      if (!may_turn[r]) return;
      for (size_t i = 0; i < part.size() && part.size() < size; i++)
        for (auto& x : W.nb[part[i]])
          if (inpart[x.first] != pmark && may_turn[x.first] && part.size() < size && U() < 0.8) inpart[x.first] = pmark, part.push_back(x.first);
      for (int x : part) turned[x] = mark;
      double k = beside(r, v, e, spot()) + cur[r];
      for (int x : part) add(x, k - 2 * cur[x]);
      return;
    }
    double way = U(), u = spot();  // a patch laid anew: against the neighbour it is reached from, the same way, or as before
    bool vary = U() < 0.3;
    vector<int>& from = steps;
    from[r] = e;
    for (size_t i = 0; i < part.size(); i++) {
      int x = part[i], c = from[x], y = ea[c] == x ? eb[c] : ea[c];
      bool want = way < 0.6 ? !runs_back(y) : way < 0.8 ? runs_back(y) : backwards[x] != 0;
      if (want != (backwards[x] != 0) && may_turn[x]) turned[x] = mark;
      add(x, beside(x, y, c, vary ? spot() : u) - cur[x]);
      for (auto& q : W.nb[x])
        if (inpart[q.first] != pmark && part.size() < size && U() < 0.9) inpart[q.first] = pmark, from[q.first] = q.second, part.push_back(q.first);
    }
  };
  const int every = n > 200 ? 1 : 16;
  for (long it = 0;; it++) {
    if (it % every == 0) {
      double gone = seconds > 0 ? (seconds_now() - start) / seconds : 1;
      if (gone >= 1) break;
      T = heat * std::pow(cool, gone);
    }
    if (since > 300) since = 0, restart();
    mark++;
    group.clear();
    double kind = U(), step = normal(rng) * std::pow(10, -0.5 - 2.7 * U());
    int r = below(n);
    auto grow = [&](size_t size, double chance, int without, bool tilt) {
      pmark++;
      part.assign(1, r);
      inpart[r] = pmark;
      steps[r] = !tilt;
      for (size_t i = 0; i < part.size() && part.size() < size; i++)
        for (auto& v : W.nb[part[i]])
          if (inpart[v.first] != pmark && v.first != without && part.size() < size && U() < chance)
            steps[v.first] = steps[part[i]] + tilt, inpart[v.first] = pmark, part.push_back(v.first);
      for (int v : part) add(v, step * steps[v]);
    };
    bool turning = turns > 0 && U() < turns;
    if (turning) {
      turn_round(r);
    } else if (kind < 0.27) {  // a lane
      pmark++;
      path.assign(1, r), via.clear();
      inpart[r] = pmark;
      size_t most = U() < 0.3 ? n : 1 + (size_t)(U() * std::sqrt((double)n) * 1.5);
      double straight = U() < 0.6 ? 1 : 0.7;
      int arrived = -1;
      while (path.size() <= most) {
        int v = path.back(), pick = -1;
        if (arrived >= 0 && U() < straight) {
          pick = straight_on(v, arrived);
          if (pick < 0 && straight == 1) break;
        }
        if (pick < 0) pick = below(W.nb[v].size());
        int u = W.nb[v][pick].first, e = W.nb[v][pick].second;
        if (inpart[u] == pmark) break;
        inpart[u] = pmark;
        path.push_back(u), via.push_back(e);
        for (size_t i = 0; i < W.nb[u].size(); i++)
          if (W.nb[u][i].second == e) arrived = i;
      }
      if (via.empty()) continue;
      double u = U() < 0.75 ? (U() < 0.67 ? 1 : 0) : U(), was = cur[path[0]];
      if (U() < 0.5) was += U() < 0.5 ? 0 : 0.1 * normal(rng), add(path[0], was - cur[path[0]]);
      for (size_t i = 0; i < via.size(); i++) {
        bool ab = ea[via[i]] == path[i];
        double d = rim(via[i], ab, u);
        was = ab ? was - d : was + d;
        add(path[i + 1], was - cur[path[i + 1]]);
      }
    } else if (kind < 0.42) {
      add(r, step);
    } else if (kind < 0.60) {  // a robot, alone or with a group behind it, set to a new offset with one neighbour
      auto v = W.nb[r][below(W.nb[r].size())];
      double d = rim(v.second, true, U() < 0.5 ? (U() < 0.5 ? 0 : 1) : U());
      step = ea[v.second] == r ? cur[v.first] + d - cur[r] : cur[v.first] - d - cur[r];
      step -= std::nearbyint(step);
      if (U() < 0.5)
        add(r, step);
      else
        grow(1 + (size_t)(U() * U() * n * 0.5), 0.8, v.first, false);
    } else if (kind < 0.82) {
      grow(2 + (size_t)(U() * U() * n * 0.6), 0.75, -1, false);
    } else if (kind < 0.90) {
      step *= 0.3;
      grow(2 + (size_t)(U() * n), 0.9, -1, true);
    } else {  // drift
      int v = r, len = 2 + below((int)(std::sqrt((double)n) * 1.5)), arrived = -1;
      for (int i = 0; i < len; i++) {
        add(v, 0.3 * step * (i + 1));
        int pick = arrived >= 0 ? straight_on(v, arrived) : -1;
        if (pick < 0) pick = below(W.nb[v].size());
        int u = W.nb[v][pick].first, e = W.nb[v][pick].second;
        if (moved[u] == mark) break;
        for (size_t j = 0; j < W.nb[u].size(); j++)
          if (W.nb[u][j].second == e) arrived = j;
        v = u;
      }
    }
    if (group.empty() || ((int)group.size() == n && !turning)) continue;
    // Only the contacts of moved robots change.
    edges.clear();
    P.changed.clear();
    for (int v : group) z[v] = cur[v] + shift[v];
    for (int v : group)
      for (auto& u : W.nb[v]) {
        int e = u.second;
        if (touched[e] == mark) continue;
        touched[e] = mark;
        edges.push_back(e);
        W.instants(e, sense(e), moved[ea[e]] == mark ? z[ea[e]] : cur[ea[e]], moved[eb[e]] == mark ? z[eb[e]] : cur[eb[e]], mine[e]);
        P.changed.insert(P.changed.end(), mine[e].begin(), mine[e].end());
      }
    std::sort(P.changed.begin(), P.changed.end());
    P.next.clear();
    size_t c = 0;
    for (const auto& x : P.now) {
      if (touched[x.e] == mark) continue;
      while (c < P.changed.size() && P.changed[c] < x) P.next.push_back(P.changed[c++]);
      P.next.push_back(x);
    }
    P.next.insert(P.next.end(), P.changed.begin() + c, P.changed.end());
    if (!P.joined(P.next)) continue;
    P.exchanges(P.next);
    bool warm = now < INF;
    double limit = warm ? now - T * std::log(U()) : INF, v = P.value(warm, ref, PRICE, limit);
    if (v > limit || v >= INF) continue;
    since++;
    for (int q : group) {
      cur[q] = z[q];
      if (turned[q] == mark) backwards[q] ^= 1, turned[q] = -1;
    }
    for (int e : edges) P.own[e].swap(mine[e]);
    P.now.swap(P.next);
    P.D.swap(P.X);
    now = v, peak = P.peak;
    if (!warm) ref = peak - 1;
    if (peak < top - 1e-6) top = peak, best = cur, best_backwards = backwards;
  }
  std::copy(best.begin(), best.end(), phi);
  std::copy(best_backwards.begin(), best_backwards.end(), back);
  return top;
}

// ---------------------------------------------------------------------------------------------------- one-wave program on a tree
// D = time from the inward to the outward crossing of a contact (0 <= D < G, grid step G/g).  At a robot whose parent contact has
// gap D the outward sprint reaches child q after u_q laps, the inward sprint left it v_q laps before the parent contact, so the
// child's gap is D + (u_q + v_q) Q with Q the time per lap of the sprint.  Everything below a child depends only on its gap:
// F[c][option][D] = least deviation (distance per period, plus lam x travel time) of the subtree of c.
// opt[c][s] = {x_out, x_in, y_out, y_in}: phases of parent (x) and child (y) at the outward and inward meeting.
// Root: robot order[0]; both waves meet at child `hub` at time 0 (hub >= 0), or the root is a leaf with a free gap (hub < 0).
struct Tree {
  int n, g, kmax, steps;
  double G, d;
  const int *par, *nopt;
  const double *opt, *P, *p, *lo, *hi, *lam;
  vector<vector<int>> ch;
  struct Pick {
    int e = -1, comb = -1;
    double Q = 0;
  };
  vector<vector<double>> F;
  vector<vector<Pick>> C;
  const double* o(int c, int s) const { return opt + ((size_t)c * kmax + s) * 4; }
  static double cost(double T, double b, double p, double lo, double hi) {
    double bad, c = wait_cost(T, b, p, lo, hi, &bad);
    return bad > 1e-9 ? INF : c;
  }
  // Number of place choices tried at a robot with these children: all combinations up to 64, otherwise one common index.
  long choices(const vector<int>& kids, bool* joint) const {
    long all = 1, most = 1;
    for (int c : kids) {
      all = std::min(all * nopt[c], 65L);
      most = std::max<long>(most, nopt[c]);
    }
    *joint = all <= 64;
    return *joint ? all : most;
  }
  // cheapest way through robot j for every parent gap D in [0,Dmax]; parent met at phases yo (outward), yi (inward)
  void node(int j, const vector<int>& kids, double yo, double yi, int Dmax, vector<double>& best, vector<Pick>& pick) {
    best.assign(Dmax + 1, INF);
    pick.assign(Dmax + 1, Pick());
    vector<double> at(Dmax + 1);
    double back = frac(yo - yi);
    for (int D = 0; D <= Dmax; D++) at[D] = D == 0 ? (back < 1e-9 ? 0 : INF) : cost(D * d, back, p[j], lo[j], hi[j]);
    int r = kids.size();
    if (r == 0) {
      double f = frac(yi - yo);
      for (int D = 0; D <= Dmax; D++)
        if (at[D] < INF) {
          best[D] = at[D] + cost((g - D) * d, f, p[j], lo[j], hi[j]);
          if (best[D] < INF) pick[D].e = 0;
        }
      return;
    }
    bool joint;
    long combs = choices(kids, &joint);
    vector<double> u(r), v(r);
    vector<int> s(r), inc(r);
    for (long m = 0; m < combs; m++) {
      long z = m;
      double um = -1, vm = -1, xl = 0, xf = 0;
      bool flat = true;
      int lead = 0;
      for (int q = 0; q < r; q++) {
        int c = kids[q];
        s[q] = joint ? z % nopt[c] : std::min<long>(m, nopt[c] - 1);
        if (joint) z /= nopt[c];
        const double* w = o(c, s[q]);
        u[q] = frac(w[0] - yo);
        v[q] = frac(yi - w[1]);
        if (u[q] > um) {
          um = u[q];
          xl = w[0];
        }
        if (v[q] > vm) {
          vm = v[q];
          xf = w[1];
        }
        if (u[q] + v[q] > u[lead] + v[lead]) lead = q;
        flat &= u[q] + v[q] < 1e-9;
      }
      double sum = u[lead] + v[lead], gap = frac(xf - xl);
      int first = flat ? 0 : (int)std::ceil(sum * P[j] / d - 1e-7);
      for (int e = 0; e < (flat ? 1 : steps); e++) {
        int I = first + (e < 24 ? e : 24 + (e - 24) * 4);
        double Q = flat ? P[j] : I * d / sum;
        if (I > g) break;
        if (Q * lo[j] > 1 + 1e-9) break;
        double run = (um + vm) * std::fabs(1 - p[j] * Q), pay = 0;
        for (int q = 0; q < r; q++) {
          inc[q] = q == lead ? I : (int)std::ceil((u[q] + v[q]) * Q / d - 1e-7);
          pay += lam[kids[q]] * inc[q] * d;
        }
        int least = *std::min_element(inc.begin(), inc.end()), most = *std::max_element(inc.begin(), inc.end());
        for (int D = 0; D <= std::min(Dmax, g - most); D++) {
          if (at[D] >= INF) continue;
          double c = at[D] + pay;
          bool land = D + most == g;
          if (land && least != most && r > 1) continue;
          if (land)
            c += sum * std::fabs(1 - p[j] * Q);  // both waves meet at the children: one single sweep
          else {
            double T = (g - D) * d - (um + vm) * Q;
            if (T < -1e-9) continue;
            c += run + cost(T, gap, p[j], lo[j], hi[j]);
          }
          for (int q = 0; q < r && c < best[D]; q++) c += F[kids[q]][(size_t)s[q] * g + (D + inc[q]) % g];
          if (c < best[D]) {
            best[D] = c;
            pick[D].e = I;
            pick[D].comb = m;
            pick[D].Q = Q;
          }
        }
      }
    }
  }
};
extern "C" double ew_tree_dp(int n, const int* order, const int* par, int hub, int kmax, const int* nopt, const double* opt,
                             const double* P, const double* p, const double* lo, const double* hi, const double* lam, double G,
                             int g, int steps, double* tout, double* tin, int* chosen) {
  Tree A;
  A.n = n;
  A.g = g;
  A.kmax = kmax;
  A.steps = steps;
  A.G = G;
  A.d = G / g;
  A.par = par;
  A.nopt = nopt;
  A.opt = opt;
  A.P = P;
  A.p = p;
  A.lo = lo;
  A.hi = hi;
  A.lam = lam;
  A.ch.resize(n);
  A.F.resize(n);
  A.C.resize(n);
  int root = order[0];
  for (int k = 1; k < n; k++) A.ch[par[order[k]]].push_back(order[k]);
  vector<double> best;
  vector<Tree::Pick> pick;
  for (int k = n - 1; k > 0; k--) {
    int c = order[k];
    A.F[c].assign((size_t)nopt[c] * g, INF);
    A.C[c].resize((size_t)nopt[c] * g);
    for (int s = 0; s < nopt[c]; s++) {
      const double* w = A.o(c, s);
      A.node(c, A.ch[c], w[2], w[3], g - 1, best, pick);
      if (frac(w[0] - w[1]) > 1e-9 || frac(w[2] - w[3]) > 1e-9) best[0] = INF;  // two places at once
      std::copy(best.begin(), best.end(), A.F[c].begin() + (size_t)s * g);
      std::copy(pick.begin(), pick.end(), A.C[c].begin() + (size_t)s * g);
    }
  }
  struct Todo {
    int c, s, D;
    double b, a;
  };
  vector<Todo> todo;
  double total;
  auto expand = [&](const vector<int>& kids, const Tree::Pick& k, double yo, double yi, int D, double b, double a) {
    if (kids.empty()) return;
    bool joint;
    A.choices(kids, &joint);
    long z = k.comb;
    vector<int> s;
    vector<double> u, v;
    int lead = 0;
    for (size_t q = 0; q < kids.size(); q++) {
      int c = kids[q];
      s.push_back(joint ? z % nopt[c] : std::min<long>(z, nopt[c] - 1));
      if (joint) z /= nopt[c];
      const double* w = A.o(c, s[q]);
      u.push_back(frac(w[0] - yo));
      v.push_back(frac(yi - w[1]));
      if (u[q] + v[q] > u[lead] + v[lead]) lead = q;
    }
    for (size_t q = 0; q < kids.size(); q++) {
      int I = (int)q == lead ? k.e : (int)std::ceil((u[q] + v[q]) * k.Q / A.d - 1e-7);
      double rho = I * A.d - (u[q] + v[q]) * k.Q;
      todo.push_back({kids[q], s[q], (D + I) % g, b + u[q] * k.Q + rho / 2, a - v[q] * k.Q - rho / 2});
    }
  };
  if (hub < 0) {
    int c = A.ch[root][0];
    total = INF;
    int bs = -1, bD = 0;
    for (int s = 0; s < nopt[c]; s++)
      for (int D = 0; D < g; D++) {
        const double* w = A.o(c, s);
        double f = A.F[c][(size_t)s * g + D];
        if (f >= total) continue;
        double x =
            D == 0 ? (frac(w[0] - w[1]) < 1e-9 ? 0 : INF) : Tree::cost(D * A.d, frac(w[0] - w[1]), p[root], lo[root], hi[root]);
        x += Tree::cost((g - D) * A.d, frac(w[1] - w[0]), p[root], lo[root], hi[root]);
        if (f + x < total) {
          total = f + x;
          bs = s;
          bD = D;
        }
      }
    if (bs < 0) return INF;
    todo.push_back({c, bs, bD, 0.0, -bD * A.d});
  } else {
    vector<int> kids;
    for (int c : A.ch[root])
      if (c != hub) kids.push_back(c);
    double x0 = A.o(hub, 0)[0];
    A.node(root, kids, x0, x0, 0, best, pick);
    total = best[0] + A.F[hub][0];
    if (total >= INF) return INF;
    todo.push_back({hub, 0, 0, 0.0, 0.0});
    expand(kids, pick[0], x0, x0, 0, 0.0, 0.0);
  }
  while (!todo.empty()) {
    Todo k = todo.back();
    todo.pop_back();
    tout[k.c] = k.b;
    tin[k.c] = k.a;
    chosen[k.c] = k.s;
    const double* w = A.o(k.c, k.s);
    expand(A.ch[k.c], A.C[k.c][(size_t)k.s * g + k.D], w[2], w[3], k.D, k.b, k.a);
  }
  return total;
}

// ---------------------------------------------------------------------------------------------------- local search
// State: a period H and any list of meetings (time, contact, place).  Robots drive between consecutive meetings with the lap
// count nearest to their preference; broken speed limits are allowed during the search at a price and repaired later by the
// linear program.
struct Meet {
  double t;
  int e, k;
};
// w_dev, w_stale: weights of deviation and staleness; cap_*: targets, broken at `price` per unit; T0, T1: first and last
// temperature; unit: shortest lap time.  Meetings go in and out through Mio, tio, eio, kio and the period through Hio.
// How often each kind of change is tried, how often a shift is by about a lap, and prices of broken limits: they start low,
// so that the search can pass through illegal plans, and end high.
static const double MOVE = .35, SHIFT = .35, DROP = .10, ADD = .12, PERIOD = .03, BY_A_LAP = .1;
// turns: share of further changes (against 1.05 of all the others) in which robots with may_turn = 1 turn round; 0 keeps all directions.  back[r] in
// and out: 1 if robot r drives the other way than the places px, py are given for; its places are then at minus these phases.
static const double PRICE_GROWTH = 6, SPEED_PRICE_FIRST = 2, SPEED_PRICE_LAST = 500;
extern "C" double ew_anneal(int n, const double* p, const double* lo, const double* hi, int E, const int* ea, const int* eb,
                            const int* pstart, const double* px, const double* py, int ns, const int* col,
                            const unsigned char* dst, int judge_mean, double w_dev, double w_stale, double cap_dev,
                            double cap_stale, double price1, long iters, unsigned seed, double T0, double T1, double unit,
                            const unsigned char* may_turn, double turns, int* back, int maxM, int* Mio, double* tio, int* eio, int* kio, double* Hio, double* out) {
  std::mt19937 rng(seed);
  auto U = [&] { return (rng() + 0.5) / 4294967296.0; };
  auto R = [&](int m) { return (int)(U() * m); };
  struct State {
    vector<Meet> m;
    double H, obj;
    vector<double> c, v;
    vector<signed char> d;  // direction of every robot, 1 or -1
  } S, B, Z;
  for (int r = 0; r < n; r++) S.d.push_back(back[r] ? -1 : 1);
  for (int k = 0; k < *Mio; k++) S.m.push_back({tio[k], eio[k], kio[k]});
  S.H = *Hio;
  Stale ev(n, ns, col, dst);
  vector<int> ord, a, b;
  vector<double> t;
  vector<char> hit(n);
  auto tidy = [&](State& s) {  // times into one period, sorted (insertion sort: nearly sorted already)
    for (auto& m : s.m) m.t -= s.H * std::floor(m.t / s.H);
    for (size_t k = 1; k < s.m.size(); k++) {
      Meet x = s.m[k];
      size_t q = k;
      for (; q > 0 && s.m[q - 1].t > x.t; q--) s.m[q] = s.m[q - 1];
      s.m[q] = x;
    }
  };
  vector<vector<int>> near(n);  // contacts of every robot that have at least one place to meet
  for (int e = 0; e < E; e++)
    if (pstart[e + 1] > pstart[e]) {
      near[ea[e]].push_back(e);
      near[eb[e]].push_back(e);
    }
  vector<double> t0(n), x0(n), tl(n), xl(n);
  vector<char> any(n);
  auto drive = [&](State& s) {  // cost and broken limits of every robot marked in `hit`
    double bad;
    for (int r = 0; r < n; r++)
      if (hit[r]) {
        s.c[r] = s.v[r] = 0;
        any[r] = 0;
      }
    auto leg = [&](int r, double T, double x) {
      s.c[r] += wait_cost(T, frac(x - xl[r]), p[r], lo[r], hi[r], &bad);
      s.v[r] += bad;
    };
    for (const Meet& m : s.m)
      for (int side = 0; side < 2; side++) {
        int r = side ? eb[m.e] : ea[m.e];
        if (!hit[r]) continue;
        double x = s.d[r] * (side ? py : px)[pstart[m.e] + m.k];
        if (!any[r]) {
          any[r] = 1;
          t0[r] = m.t;
          x0[r] = x;
        } else
          leg(r, m.t - tl[r], x);
        tl[r] = m.t;
        xl[r] = x;
      }
    for (int r = 0; r < n; r++)
      if (hit[r] && any[r]) leg(r, t0[r] + s.H - tl[r], x0[r]);
  };
  const double last_price = price1 * PRICE_GROWTH;
  double price = last_price;
  auto total = [&](State& s, double limit, double pv, double* dev, double* stale) {
    double c = 0, v = 0;
    for (int r = 0; r < n; r++) {
      c += s.c[r];
      v += s.v[r];
    }
    c /= s.H;
    *dev = c;
    double o = w_dev * c + price * std::max(0.0, c - cap_dev) + pv * v / s.H;
    *stale = -1;
    if (o >= limit) return INF;
    int M = s.m.size();
    ord.resize(M);
    a.resize(M);
    b.resize(M);
    t.resize(M);
    for (int k = 0; k < M; k++) {
      ord[k] = k;
      a[k] = ea[s.m[k].e];
      b[k] = eb[s.m[k].e];
      t[k] = s.m[k].t;
    }
    double pk, mn;
    double worst = judge_mean || limit >= INF ? INF : std::max(cap_stale, 0.0) + (limit - o) / price;  // staler than this: rejected anyway
    if (!ev.run(M, ord.data(), t.data(), a.data(), b.data(), s.H, &pk, judge_mean ? &mn : nullptr, nullptr, nullptr, worst)) return INF;
    *stale = judge_mean ? mn : pk;
    return o + w_stale * *stale + price * std::max(0.0, *stale - cap_stale);
  };
  tidy(S);
  S.c.assign(n, 0);
  S.v.assign(n, 0);
  std::fill(hit.begin(), hit.end(), 1);
  drive(S);
  double dv, st;
  const double pv0 = SPEED_PRICE_FIRST, pv1 = SPEED_PRICE_LAST;
  double pv = pv0;
  S.obj = total(S, INF, pv, &dv, &st);
  B = S;
  double bobj = total(S, INF, pv1, &dv, &st), bd = dv, bs = st;
  vector<char> used;
  vector<int> path;
  auto place = [&](const Meet& m, int r) { return S.d[r] * (ea[m.e] == r ? px : py)[pstart[m.e] + m.k]; };
  auto across = [&](const Meet& m, int r) { return ea[m.e] == r ? eb[m.e] : ea[m.e]; };
  auto touch = [&](const Meet& m) { hit[ea[m.e]] = hit[eb[m.e]] = 1; };
  // Follow a wave from meeting k with robot r for at most `len` meetings, forwards or backwards in time: a robot carries the
  // news to its next meeting with somebody else.  Appends the meetings to `path`; stops at one that is already in it.
  auto follow = [&](int k, int r, int dir, int len) {
    const vector<Meet>& m = S.m;
    int M = m.size();
    for (int q = 0; q < len; q++) {
      if (q || !used[k]) {
        if (used[k]) break;
        used[k] = 1;
        path.push_back(k);
      }
      int f = -1;
      for (int j = 1; j < M && f < 0; j++) {
        int i = ((k + dir * j) % M + M) % M;
        if ((ea[m[i].e] == r || eb[m[i].e] == r) && m[i].e != m[k].e) f = i;
      }
      if (f < 0) break;
      double dt = dir * (m[f].t - m[k].t);
      if (dt < 0) dt += S.H;
      if (dt * hi[r] > 2.5 && U() < .5) break;
      k = f;
      r = across(m[k], r);
    }
  };
  // A meeting that robot r can reach from (or that lets it reach) meeting m at contact e, at a sprint or at its own speed.
  auto next = [&](const Meet& m, int r, int e, int dir, int laps, double speed) {
    Meet q;
    q.e = e;
    q.k = U() < .5 ? 0 : R(pstart[e + 1] - pstart[e]);
    q.t = m.t + dir * (frac(dir * (place(q, r) - place(m, r))) + laps) / speed;
    return q;
  };
  // Turning round.  One robot alone keeps its places and drives the loop between them the other way.  Of a group in which everybody turns, the
  // pairs look the same as before if each meeting moves to the place at minus the old phases, or the nearest to it: `mirror`.
  // Then only the contacts at the edge of the group change, where one of two robots turned.
  vector<int> mirror(turns > 0 ? pstart[E] : 0), members;
  vector<char> inside(n);
  if (turns > 0)
    for (int e = 0; e < E; e++)
      for (int k = pstart[e]; k < pstart[e + 1]; k++) {
        double least = INF;
        for (int q = pstart[e]; q < pstart[e + 1]; q++) {
          double x = px[k] + px[q], y = py[k] + py[q];
          x -= std::nearbyint(x);
          y -= std::nearbyint(y);
          if (x * x + y * y < least) least = x * x + y * y, mirror[k] = q - pstart[e];
        }
      }
  bool tree = true;
  if (turns > 0) {  // does taking one contact away always cut the team in two?
    int live = 0;
    for (int e = 0; e < E; e++) live += pstart[e + 1] > pstart[e];
    tree = live < n;
  }
  auto turn_round = [&](State& s) {
    int first = R(n), e = near[first][R(near[first].size())], size = U() < .5 ? 1 : tree ? n : 1 + R(n);
    members.assign(1, first);
    std::fill(inside.begin(), inside.end(), 0);
    inside[first] = 1;
    for (size_t q = 0; q < members.size() && (int)members.size() < size; q++)  // in a tree: everybody on this side of contact e
      for (int f : near[members[q]]) {
        int r = ea[f] == members[q] ? eb[f] : ea[f];
        if ((tree && f == e) || inside[r] || (int)members.size() >= size) continue;
        inside[r] = 1;
        members.push_back(r);
      }
    for (int r : members)
      if (!may_turn[r]) return false;
    for (int r : members) {
      s.d[r] = -s.d[r];
      hit[r] = 1;
    }
    for (Meet& m : s.m)
      if (inside[ea[m.e]] && inside[eb[m.e]]) m.k = mirror[pstart[m.e] + m.k];
    return true;
  };
  double T = T0;
  for (long it = 0; it < iters; it++) {
    if (it % 64 == 0) T = T0 * std::pow(T1 / T0, (double)it / iters);
    if (it % 256 == 0) {
      pv = pv0 * std::pow(pv1 / pv0, std::min(1.0, 1.25 * it / iters));
      price = price1 * std::pow(PRICE_GROWTH, std::min(1.0, 1.25 * it / iters));
      S.obj = total(S, INF, pv, &dv, &st);
    }
    Z.m = S.m;
    Z.H = S.H;
    Z.c = S.c;
    Z.v = S.v;
    Z.d = S.d;
    std::fill(hit.begin(), hit.end(), 0);
    int M = Z.m.size();
    double u = U() * (MOVE + SHIFT + DROP + ADD + PERIOD + turns), step = unit * std::pow(10, -2.0 * U()) * (U() < .5 ? 1 : -1);
    path.clear();
    used.assign(M, 0);
    if ((u -= turns) < 0) {
      if (!turn_round(Z)) continue;
    } else if ((u -= MOVE) < 0) {  // move one meeting in time, perhaps to another place of its region
      Meet& m = Z.m[R(M)];
      int c = pstart[m.e + 1] - pstart[m.e];
      if (c > 1 && U() < .35) {
        m.k = R(c);
        step *= U() < .5 ? .3 : 0;
      }
      m.t += step;
      touch(m);
    } else if ((u -= SHIFT) < 0) {  // shift or stretch a piece of a wave, now and then by about a lap
      int k0 = R(M), len = 1 + R(2 * n), dir = U() < .5 ? 1 : -1, r = U() < .5 ? ea[S.m[k0].e] : eb[S.m[k0].e];
      bool ramp = U() < .4;
      follow(k0, r, dir, len);
      if (!ramp && U() < .5) follow(k0, across(S.m[k0], r), -dir, len);
      if (U() < BY_A_LAP) step = (step > 0 ? 1 : -1) / (U() < .5 ? hi[r] : p[r]);
      for (size_t q = 0; q < path.size(); q++) {
        Z.m[path[q]].t += ramp ? step * (q + 1) / path.size() : step;
        touch(Z.m[path[q]]);
      }
    } else if ((u -= DROP) < 0) {  // drop one meeting, or a piece of a wave
      int k0 = R(M);
      follow(k0, U() < .5 ? ea[S.m[k0].e] : eb[S.m[k0].e], U() < .5 ? 1 : -1, U() < .4 ? 1 : 1 + R(n));
      if (M - (int)path.size() < n - 1) continue;
      for (int k : path) {
        touch(Z.m[k]);
        Z.m[k].e = -1;
      }
      Z.m.erase(std::remove_if(Z.m.begin(), Z.m.end(), [](const Meet& m) { return m.e < 0; }), Z.m.end());
    } else if ((u -= ADD) < 0) {  // add one meeting, or a piece of a wave
      Meet m = S.m[R(M)];
      int r = U() < .5 ? ea[m.e] : eb[m.e], dir = U() < .5 ? 1 : -1, len = U() < .5 ? 1 : 1 + R(n);
      bool sprint = U() < .6;
      if (M + len > maxM) continue;
      for (int q = 0; q < len; q++) {
        int e = near[r][R(near[r].size())];
        if (q && e == m.e) {
          if (near[r].size() == 1) break;
          while (e == m.e) e = near[r][R(near[r].size())];
        }
        m = next(m, r, e, dir, q ? 0 : R(2), sprint ? hi[r] : p[r]);
        if (!q && U() < .3) m.t += step;
        touch(m);
        Z.m.push_back(m);
        r = across(m, r);
      }
    } else {  // change the period
      double f = 1 + step * .05 / unit;
      Z.H *= f;
      for (auto& m : Z.m) m.t *= f;
      std::fill(hit.begin(), hit.end(), 1);
    }
    tidy(Z);
    drive(Z);
    double limit = S.obj - T * std::log(U()), o = total(Z, limit, pv, &dv, &st);
    if (o > limit || o >= INF) continue;
    Z.obj = o;
    std::swap(S, Z);
    double v = 0;
    for (int r = 0; r < n; r++) v += S.v[r];
    double over = std::max(0.0, dv - cap_dev) + std::max(0.0, st - cap_stale);
    double full = o + (pv1 - pv) * v / S.H + (last_price - price) * over;
    if (full < bobj - 1e-12) {
      bobj = full;
      B = S;
      bd = dv;
      bs = st;
    }
  }
  *Mio = B.m.size();
  for (int k = 0; k < *Mio; k++) {
    tio[k] = B.m[k].t;
    eio[k] = B.m[k].e;
    kio[k] = B.m[k].k;
  }
  *Hio = B.H;
  for (int r = 0; r < n; r++) back[r] = B.d[r] < 0;
  double v = 0;
  for (int r = 0; r < n; r++) v += B.v[r];
  out[0] = bd;
  out[1] = bs;
  out[2] = v;
  return bobj;
}

// ---------------------------------------------------------------------------------------------------- which meetings to keep
// At one common speed every pair meets once per lap (or more often).  Take that timetable as a clock with `q` ticks per lap, repeat it for
// `K` laps, and drop meetings: between two meetings that are kept, a robot may leave out whole laps and so drive nearer to its preferred
// speed.  News still has to reach everybody within `S` ticks.  The search is over sets of kept meetings; news is played with one bit per
// source.  A slot is a meeting of one lap: contact partners a, b and its tick.
typedef std::uint64_t Word;
template <int W>
INLINE void share_news(const std::pair<int, int>* m, const std::pair<int, int>* end, Word* have) {
  typedef Word Row __attribute__((vector_size(W * 8), aligned(8), may_alias));
  Row* rows = (Row*)have;
  for (; m < end; m++) {
    const Row both = rows[m->first] | rows[m->second];
    rows[m->first] = both, rows[m->second] = both;
  }
}
typedef void (*Share)(const std::pair<int, int>*, const std::pair<int, int>*, Word*);
template <int W>
static void share_plain(const std::pair<int, int>* m, const std::pair<int, int>* end, Word* have) {
  share_news<W>(m, end, have);
}
#if defined(__x86_64__)
template <int W>
__attribute__((target("avx2"))) static void share_avx2(const std::pair<int, int>* m, const std::pair<int, int>* end, Word* have) {
  share_news<W>(m, end, have);
}
template <int W>
static Share share_with() {
  return W >= 4 && __builtin_cpu_supports("avx2") ? share_avx2<W> : share_plain<W>;
}
#else
template <int W>
static Share share_with() {
  return share_plain<W>;
}
#endif

struct Clockwork {
  struct Flip {  // slot s in lap k: kept or not
    int s, k;
    bool operator<(const Flip& o) const { return s < o.s || (s == o.s && k < o.k); }
    bool operator==(const Flip& o) const { return s == o.s && k == o.k; }
  };
  const int n, q, K, T, S;
  const int *a, *b, *tick;
  int words, first = 0;                   // first: the start time at which news was late last time
  Share share;
  vector<vector<int>> slots, own;         // slots of every tick of a lap; [robot * q + tick]
  vector<vector<char>> on;                // [slot][lap]
  vector<vector<std::pair<int, int>>> meets;  // kept meetings of every tick of the period
  vector<vector<float>> leg;              // [robot][ticks between two meetings]: least deviation
  vector<double> pref;
  vector<Word> have;
  Clockwork(int n, int m, const int* a, const int* b, const int* tick, int q, int K, int S)
      : n(n), q(q), K(K), T(q * K), S(S), a(a), b(b), tick(tick), slots(q), own((size_t)n * q), on(m, vector<char>(K, 0)), meets(T) {
    for (int s = 0; s < m; s++) {
      slots[tick[s]].push_back(s);
      own[(size_t)a[s] * q + tick[s]].push_back(s);
      own[(size_t)b[s] * q + tick[s]].push_back(s);
    }
    const int need = (n + 63) / 64;
    words = need <= 1 ? 1 : need <= 2 ? 2 : need <= 4 ? 4 : need <= 8 ? 8 : 16;
    share = words == 1 ? share_with<1>() : words == 2 ? share_with<2>() : words == 4 ? share_with<4>() : words == 8 ? share_with<8>() : share_with<16>();
    have.resize((size_t)n * words);
  }
  const vector<int>& of(int r, int t) const { return own[(size_t)r * q + t % q]; }
  int other(int s, int r) const { return a[s] == r ? b[s] : a[s]; }
  // Deviation of robot r; ticks at which it meets nobody that counts are passed over.
  double cost(int r) const {
    int start = -1, last = -1;
    double c = 0;
    for (int t = 0; t < T; t++)
      for (int s : of(r, t))
        if (on[s][t / q]) {
          if (start < 0)
            start = t;
          else
            c += leg[r][t - last];
          last = t;
          break;
        }
    return start < 0 ? 2 : c + leg[r][start + T - last];
  }
  void list() {
    for (int t = 0; t < T; t++) {
      meets[t].clear();
      for (int s : slots[t % q])
        if (on[s][t / q]) meets[t].push_back({a[s], b[s]});
    }
  }
  int missing_from(int t0) {  // pairs (listener, source) without news dated t0 or later just before t0 + S
    std::fill(have.begin(), have.end(), 0);
    for (int r = 0; r < n; r++) have[(size_t)r * words + (r >> 6)] |= Word(1) << (r & 63);
    for (int k = 0, t = t0; k < S; k++, t = t + 1 == T ? 0 : t + 1) share(meets[t].data(), meets[t].data() + meets[t].size(), have.data());
    int found = 0;
    for (Word x : have) found += __builtin_popcountll(x);
    return n * n - found;
  }
  long missing(long most) {  // over all start times; stops above `most`
    list();
    long sum = 0;
    for (int k = 0; k < T; k++) {
      int t0 = (first + k) % T;
      sum += missing_from(t0);
      if (sum > most) {
        first = t0;
        break;
      }
    }
    return sum;
  }
};

// clock: speed of the timetable in laps per time unit, pref, lo, hi: preferred, lowest and highest speeds of the robots.
// EASE, EASE_TO: a linear program later shifts meetings inside their contact regions, which saves about this much of every leg.
// Kept meetings go in and out through `keep` [slot * K + lap].  tries: how often a timetable is first built from the given one by adding the
// cheapest journeys for missing news.  T0, T1: temperatures (deviation per lap); late0, late1: price of a missing pair.
// Returns the deviation of the best timetable without missing news, or INF.
extern "C" double ew_clockwork(int n, int m, const int* a, const int* b, const int* tick, int q, int K, int S, double clock, const double* pref,
                               const double* lo, const double* hi, double seconds, unsigned seed, int tries, double mending, double T0, double T1,
                               double late0, double late1, int* keep) {
  const double EASE = .5, EASE_TO = .15, AWAKE = .2;  // AWAKE: a robot that already meets often is this much cheaper as a relay
  if (n > 1024 || K < 1) return INF;
  const double start = seconds_now();
  Clockwork C(n, m, a, b, tick, q, K, S);
  const int T = C.T;
  std::mt19937 rng(seed);
  auto U = [&] { return (rng() + 0.5) / 4294967296.0; };
  auto below = [&](int k) { return (int)(U() * k); };
  C.leg.assign(n, vector<float>(T + 1, 0));
  for (int r = 0; r < n; r++)
    for (int t = 1; t <= T; t++) {
      double least = 1e9;
      for (int out = -6; q * out < t; out++) {  // laps left out (or driven in addition)
        double v = clock * (t - q * out) / t;
        if (v > hi[r] * (1 + 1e-9)) continue;
        if (v < lo[r] * (1 - 1e-9)) break;
        double x = std::fabs(v - pref[r]) * t / q;
        if (t >= q) x -= EASE * std::min(x, EASE_TO);
        least = std::min(least, x / K);
      }
      C.leg[r][t] = least;
    }
  auto& on = C.on;
  for (int s = 0; s < m; s++)
    for (int k = 0; k < K; k++) on[s][k] = keep[s * K + k] != 0;
  const double top = *std::max_element(pref, pref + n);
  typedef Clockwork::Flip Flip;
  vector<Flip> flips, once;
  vector<float> way(n), price(n);
  vector<int> last(n), busy(n);
  struct Step {
    int s, k, before;
  };
  vector<Step> steps;
  // One piece of news that is late: dated t0 at robot u, not at robot v in time.
  auto late_news = [&](int* t0, int* u, int* v) {
    C.list();
    for (int k = 0; k < T; k++) {
      *t0 = (C.first + k) % T;
      if (C.missing_from(*t0) == 0) continue;
      C.first = *t0;
      for (int i = 0, x = below(n); i < n; i++, x = x + 1 == n ? 0 : x + 1)
        for (int j = 0, y = below(n); j < n; j++, y = y + 1 == n ? 0 : y + 1)
          if (!(C.have[(size_t)x * C.words + (y >> 6)] >> (y & 63) & 1)) {
            *u = y, *v = x;
            return true;
          }
    }
    return false;
  };
  // The cheapest journey for it: existing meetings are nearly free, new ones cost more for slow robots.
  auto mend = [&](int t0, int u, int v, double noise) {
    std::fill(busy.begin(), busy.end(), 0);
    for (auto& x : C.meets)
      for (auto& y : x) busy[y.first]++, busy[y.second]++;
    for (int r = 0; r < n; r++) way[r] = 1e9f, last[r] = -1, price[r] = (1.1 - pref[r] / top) * (busy[r] >= 2.5 * K ? AWAKE : 1);
    way[u] = 0;
    steps.clear();
    for (int t = t0; t < t0 + C.S; t++)
      for (int s : C.slots[t % q]) {
        int k = t % T / q, x = a[s], y = b[s];
        if (way[x] > 1e8f && way[y] > 1e8f) continue;
        float c = on[s][k] ? 0.01 : (price[x] + price[y]) * (1 + noise * U());
        if (way[y] + c < way[x]) std::swap(x, y);
        if (way[x] + c < way[y]) way[y] = way[x] + c, steps.push_back({s, k, last[x]}), last[y] = (int)steps.size() - 1;
      }
    if (way[v] > 1e8f) return false;
    for (int i = last[v]; i >= 0; i = steps[i].before)
      if (!on[steps[i].s][steps[i].k]) on[steps[i].s][steps[i].k] = 1, flips.push_back({steps[i].s, steps[i].k});
    return true;
  };
  auto total = [&] {
    double c = 0;
    for (int r = 0; r < n; r++) c += C.cost(r);
    return c;
  };
  double found = INF;
  auto best = on;
  if (tries > 0) {
    const auto given = on;
    for (int i = 0; i < tries && (i == 0 || seconds_now() - start < 0.3 * seconds); i++) {
      on = given;
      int t0, u, v;
      bool ok = true;
      while (ok && late_news(&t0, &u, &v)) ok = mend(t0, u, v, i ? 1 : 0.3);
      double c = ok ? total() : INF;
      if (c < found) found = c, best = on;
    }
    on = best;
  }
  vector<double> cost(n), saved;
  double now = 0;
  for (int r = 0; r < n; r++) now += cost[r] = C.cost(r);
  long late = C.missing(1l << 60);
  found = late == 0 ? now : INF;
  best = on;
  vector<int> robots;
  auto drop_run = [&](int r, int from, int length, bool at_once) {  // meetings of robot r in a stretch of time
    for (int i = 0; i < length; i++) {
      int t = (from + i) % T;
      for (int s : C.of(r, t))
        if (on[s][t / q]) {
          flips.push_back({s, t / q});
          if (at_once) on[s][t / q] = 0;
        }
    }
  };
  auto one_of = [&](const vector<int>& v) { return v[v.size() > 1 ? below(v.size()) : 0]; };
  double heat = T0, dear = late0;
  for (long it = 0;; it++) {
    if (it % 64 == 0) {
      double gone = seconds > 0 ? (seconds_now() - start) / seconds : 1;
      if (gone >= 1) break;
      heat = T0 * std::pow(T1 / T0, gone);
      dear = late0 * std::pow(late1 / late0, std::min(1.0, gone / 0.8));
    }
    flips.clear();
    int r = below(n);
    double kind = U();
    if (kind < mending) {  // clear a stretch of one or two robots, or start from late news, then mend
      if (late == 0 || U() < 0.5) {
        drop_run(r, below(T), q - 1 + below(T), true);
        const vector<int>& near = C.of(r, below(q));
        if (U() < 0.3 && !near.empty()) drop_run(C.other(one_of(near), r), below(T), 1 + below(T), true);
      }
      int t0, u, v;
      for (int i = 0; i < 8 && late_news(&t0, &u, &v) && mend(t0, u, v, 0.3); i++) {
      }
      for (const Flip& f : flips) on[f.s][f.k] ^= 1;  // back; what was changed twice drops out
      std::sort(flips.begin(), flips.end());
      once.clear();
      for (size_t i = 0; i < flips.size();) {
        size_t j = i;
        while (j < flips.size() && flips[j] == flips[i]) j++;
        if ((j - i) & 1) once.push_back(flips[i]);
        i = j;
      }
      flips.swap(once);
    } else if ((kind = U()) < 0.5) {
      drop_run(r, below(T), 1 + below(T), false);
    } else if (kind < 0.78) {  // a new journey of a few hops; now and then its first or last robot is relieved of other meetings
      int t = below(T), hops = 1 + below(6), x = r;
      for (int i = 0; i < hops; i++) {
        int s = -1;
        for (int wait = 0; wait < q && s < 0; wait++, t = (t + 1) % T)
          if (!C.of(x, t).empty() && U() < 0.7) {
            s = one_of(C.of(x, t));
            break;
          }
        if (s < 0) break;
        if (!on[s][t / q]) flips.push_back({s, t / q});
        x = C.other(s, x);
        t = (t + 1) % T;
      }
      if (U() < 0.3) drop_run(U() < 0.5 ? r : x, below(T), 1 + below(6), false);
    } else if (kind < 0.89) {  // take a robot out of the way: its two neighbours of the moment meet somebody else a tick earlier or later
      int from = below(T);
      for (int side = 0; side < 2; side++) {
        int t = (from + side) % T;
        if (C.of(r, t).empty()) break;
        int s = one_of(C.of(r, t)), y = C.other(s, r), t2 = (t + (side ? -1 : 1) + T) % T;
        flips.push_back({s, t / q});
        if (C.of(y, t2).empty()) continue;
        int s2 = one_of(C.of(y, t2));
        if (!on[s2][t2 / q]) flips.push_back({s2, t2 / q});
      }
    } else {  // one meeting, perhaps moved to another lap, or exchanged for a neighbouring one
      int s = below(m), k = below(K);
      flips.push_back({s, k});
      if (U() < 0.5) {
        int k2 = below(K);
        if (k2 != k && on[s][k2] != on[s][k]) flips.push_back({s, k2});
      } else if (U() < 0.5) {
        int x = U() < 0.5 ? a[s] : b[s], t = (tick[s] + q * k + 1 + below(q > 2 ? q - 1 : 1)) % T;
        if (!C.of(x, t).empty()) flips.push_back({one_of(C.of(x, t)), t / q});
      }
    }
    if (flips.empty()) continue;
    std::sort(flips.begin(), flips.end());
    flips.erase(std::unique(flips.begin(), flips.end()), flips.end());
    robots.clear();
    for (const Flip& f : flips) on[f.s][f.k] ^= 1, robots.push_back(a[f.s]), robots.push_back(b[f.s]);
    std::sort(robots.begin(), robots.end());
    robots.erase(std::unique(robots.begin(), robots.end()), robots.end());
    saved.clear();
    double next = now;
    for (int x : robots) saved.push_back(cost[x]), next -= cost[x], next += cost[x] = C.cost(x);
    double room = -heat * std::log(U()) - (next - now) * K + dear * late;
    if (room > 0) {
      long l = C.missing((long)std::min(room / dear, 1e15) + 1);
      if (dear * l < room) {
        now = next, late = l;
        if (late == 0 && now < found - 1e-9) found = now, best = on;
        continue;
      }
    }
    for (const Flip& f : flips) on[f.s][f.k] ^= 1;
    for (size_t i = 0; i < robots.size(); i++) cost[robots[i]] = saved[i];
  }
  for (int s = 0; s < m; s++)
    for (int k = 0; k < K; k++) keep[s * K + k] = best[s][k];
  return found;
}
