// Plays four robots that all drive one lap in the same time, and searches their starts.  See s18_four_loops.py.
#include <algorithm>
#include <random>
#include <vector>

namespace {
constexpr int N = 4;

struct World {
    int ticks;                     // instants per lap
    const unsigned char* near;     // near[(i * N + j) * ticks * ticks + a * ticks + b]: robots i and j in range at places a and b
    const int* turn;               // +1 or -1
};
struct Age { double peak, mean; };

// Oldest news in the team, in laps, looked at every `skip` ticks during one lap after `warm` laps.
Age play(const World& w, const int* start, int skip, int warm = 5) {
    int date[N][N], place[N];
    for (auto& row : date) std::fill(row, row + N, -1000000);
    int peak = 0, count = 0;
    long total = 0;
    for (int t = 0; t < (warm + 1) * w.ticks; t += skip) {
        for (int i = 0; i < N; i++) {
            date[i][i] = t;
            place[i] = ((w.turn[i] * (start[i] + t)) % w.ticks + w.ticks) % w.ticks;
        }
        if (t >= warm * w.ticks) {
            int oldest = 0;
            for (auto& row : date) for (int d : row) oldest = std::max(oldest, t - d);
            peak = std::max(peak, oldest);
            total += oldest;
            count++;
        }
        for (int again = 0; again < 2; again++)          // news may cross two contacts at once
            for (int i = 0; i < N; i++)
                for (int j = i + 1; j < N; j++)
                    if (w.near[((size_t)(i * N + j) * w.ticks + place[i]) * w.ticks + place[j]])
                        for (int s = 0; s < N; s++) date[i][s] = date[j][s] = std::max(date[i][s], date[j][s]);
    }
    return {double(peak) / w.ticks, double(total) / count / w.ticks};
}
double judged(const Age& a, int by_mean) { return by_mean ? a.mean : a.peak; }
}  // namespace

extern "C" void play_one(int ticks, const unsigned char* near, const int* turn, const int* start, double* age) {
    const Age a = play({ticks, near, turn}, start, 1);
    age[0] = a.peak, age[1] = a.mean;
}

// Tries every start on a grid of `step` ticks, then improves the best `keep` of them with small random changes.  Returns the best value.
extern "C" double search(int ticks, const unsigned char* near, const int* turn, int by_mean, int step, int keep, int changes, int seed, int* best_start) {
    struct Found { double value; int start[N]; };
    const World w{ticks, near, turn};
    std::vector<Found> all;
    for (int a = 0; a < ticks; a += step)
        for (int b = 0; b < ticks; b += step)
            for (int c = 0; c < ticks; c += step) {
                Found f{0, {0, a, b, c}};
                f.value = judged(play(w, f.start, step, 3), by_mean);   // three laps show which starts are worth improving
                all.push_back(f);
            }
    keep = std::min<int>(keep, all.size());
    std::partial_sort(all.begin(), all.begin() + keep, all.end(), [](const Found& x, const Found& y) { return x.value < y.value; });
    std::mt19937 random(seed);
    double best = 1e9;
    for (int k = 0; k < keep; k++) {
        Found now = all[k];
        now.value = judged(play(w, now.start, 1), by_mean);
        for (int i = 0; i < changes; i++) {
            Found trial = now;
            const int size = 1 + step * (changes - i) / changes;
            for (int r = 1; r < N; r++) trial.start[r] += int(random() % (2 * size + 1)) - size;
            trial.value = judged(play(w, trial.start, 1), by_mean);
            if (trial.value <= now.value) now = trial;
        }
        if (now.value < best) best = now.value, std::copy(now.start, now.start + N, best_start);
    }
    return best;
}
