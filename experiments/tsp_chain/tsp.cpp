// Whole-string solver for superpermutations (issue #49).
//
// The n! permutations are the cities of an asymmetric travelling-salesman
// problem: w(p, q) = letters appended going from p to q. A dummy city with
// zero-cost edges closes the path into a cycle, so the two ends of the string
// are free to move like anything else. String length = n + sum of weights.
//
// One chain, simulated annealing, one move type: remove three edges and
// reconnect without reversing anything (swap two neighbouring blocks of the
// cycle). A move is proposed from candidate lists: pick a city a, pick a cheap
// new successor b for it, then pick the third edge so that a second new edge
// is cheap too. Nothing here knows about kernels, 1-cycles or 2-cycles.
//
// Build:  g++ -O3 -march=native -w -o tsp tsp.cpp
// Run:    tsp N SEED SECONDS T_START T_END OUT_PREFIX [start_string_file [harvest_margin]]
//
// Output: OUT_PREFIX.log (progress lines), OUT_PREFIX.best.txt (best string so
// far, rewritten about once a minute and at the end; symbols 1..N).
// With a start string and a margin, every different tour met at a cost of at
// most start + margin is also written to OUT_PREFIX.harvest.txt ("length string").

#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include <vector>
#include <unordered_set>

using namespace std;

static int n, N, M;                 // letters, permutations, cities (N + dummy)
static vector<uint8_t> P;           // N x n, lexicographic
static vector<uint8_t> W;           // M x M
static const int KW = 4;            // candidate edges: weight <= KW
static vector<int> cs, cp;          // candidate successors / predecessors, K per city
static int K;                       // candidates per city
static int cls_start[8], cls_cnt[8];// where each weight class sits in a candidate list

static uint64_t rng_s[2];
static inline uint64_t rnd() {      // xorshift128+
    uint64_t x = rng_s[0], y = rng_s[1];
    rng_s[0] = y; x ^= x << 23;
    rng_s[1] = x ^ y ^ (x >> 17) ^ (y >> 26);
    return rng_s[1] + y;
}
static inline uint32_t rnd_below(uint32_t m) { return (uint32_t)(((rnd() >> 32) * (uint64_t)m) >> 32); }
static inline double rnd01() { return (rnd() >> 11) * (1.0 / 9007199254740992.0); }

static inline int wt(int a, int b) { return W[(size_t)a * M + b]; }

static int weight_of(const uint8_t* p, const uint8_t* q) {
    int k = 0;
    while (p[k] != q[0]) k++;       // overlap can only be n - k
    if (k == 0) return n;
    for (int i = 0; i + k < n; i++) if (q[i] != p[i + k]) return n;
    return k;
}

static vector<int> tour, pos, buf;

static void swap_blocks(int start, int l1, int l2) {
    // cities at cyclic positions start .. start+l1+l2-1: block1 then block2 -> block2 then block1
    int tot = l1 + l2, idx = start;
    for (int i = 0; i < tot; i++) { buf[i] = tour[idx]; if (++idx == M) idx = 0; }
    idx = start;
    for (int i = 0; i < l2; i++) { int c = buf[l1 + i]; tour[idx] = c; pos[c] = idx; if (++idx == M) idx = 0; }
    for (int i = 0; i < l1; i++) { int c = buf[i]; tour[idx] = c; pos[c] = idx; if (++idx == M) idx = 0; }
}

static long long tour_cost(const vector<int>& t) {
    long long c = 0;
    for (int i = 0; i < M; i++) c += wt(t[i], t[(i + 1) % M]);
    return c;
}

static string tour_string(const vector<int>& t) {
    int d = 0; while (t[d] != N) d++;
    string s;
    int prev = -1;
    for (int i = 1; i < M; i++) {
        int c = t[(d + i) % M];
        if (prev < 0) { for (int j = 0; j < n; j++) s.push_back('1' + P[(size_t)c * n + j]); }
        else { int k = wt(prev, c); for (int j = n - k; j < n; j++) s.push_back('1' + P[(size_t)c * n + j]); }
        prev = c;
    }
    return s;
}

static bool verify(const string& s) {
    // every permutation of 1..n must occur as a window
    vector<char> seen(N, 0);
    int found = 0;
    vector<int> fact(n + 1, 1);
    for (int i = 1; i <= n; i++) fact[i] = fact[i - 1] * i;
    for (size_t i = 0; i + n <= s.size(); i++) {
        int mask = 0, ok = 1, rank = 0;
        for (int j = 0; j < n; j++) {
            int v = s[i + j] - '1';
            if (v < 0 || v >= n || (mask >> v & 1)) { ok = 0; break; }
            int smaller = __builtin_popcount(mask & ((1 << v) - 1));
            rank += (v - smaller) * fact[n - 1 - j];
            mask |= 1 << v;
        }
        if (ok && !seen[rank]) { seen[rank] = 1; found++; }
    }
    return found == N;
}

int main(int argc, char** argv) {
    if (argc < 7) { fprintf(stderr, "usage: tsp N SEED SECONDS T_START T_END OUT_PREFIX [start_file [harvest_margin]]\n"); return 2; }
    n = atoi(argv[1]);
    uint64_t seed = strtoull(argv[2], 0, 10);
    double seconds = atof(argv[3]), T0 = atof(argv[4]), T1 = atof(argv[5]);
    string out = argv[6];
    N = 1; for (int i = 2; i <= n; i++) N *= i;
    M = N + 1;
    rng_s[0] = seed * 0x9E3779B97F4A7C15ULL + 1; rng_s[1] = seed ^ 0xD1B54A32D192ED03ULL;
    for (int i = 0; i < 20; i++) rnd();

    // permutations in lexicographic order
    P.resize((size_t)N * n);
    { vector<uint8_t> p(n); for (int i = 0; i < n; i++) p[i] = i;
      for (int r = 0; r < N; r++) { memcpy(&P[(size_t)r * n], p.data(), n); next_permutation(p.begin(), p.end()); } }
    W.assign((size_t)M * M, 0);
    for (int a = 0; a < N; a++) for (int b = 0; b < N; b++)
        W[(size_t)a * M + b] = (a == b) ? n : weight_of(&P[(size_t)a * n], &P[(size_t)b * n]);

    // candidate lists, sorted by weight
    K = 0; { int f = 1; for (int k = 1; k <= KW; k++) { f *= k; cls_start[k] = K; cls_cnt[k] = f; K += f; } }
    cs.assign((size_t)M * K, -1); cp.assign((size_t)M * K, -1);
    { vector<int> fs(N, 0), fp(N, 0);
      for (int k = 1; k <= KW; k++) for (int a = 0; a < N; a++) for (int b = 0; b < N; b++)
          if (a != b && W[(size_t)a * M + b] == k) { cs[(size_t)a * K + fs[a]++] = b; cp[(size_t)b * K + fp[b]++] = a; }
      for (int a = 0; a < N; a++) if (fs[a] != K || fp[a] != K) { fprintf(stderr, "candidate count\n"); return 1; } }

    tour.resize(M); pos.resize(M); buf.resize(M);
    bool given = false;
    if (argc >= 8) {
        // start from a string: first occurrence of each permutation, in order
        FILE* f = fopen(argv[7], "r"); if (!f) { perror("start file"); return 1; }
        string s; int ch; while ((ch = fgetc(f)) != EOF) if (ch >= '1' && ch < '1' + n) s.push_back((char)ch);
        fclose(f);
        vector<char> seen(N, 0); vector<int> fact(n + 1, 1); for (int i = 1; i <= n; i++) fact[i] = fact[i - 1] * i;
        int cnt = 0; tour[cnt++] = N;
        for (size_t i = 0; i + n <= s.size(); i++) {
            int mask = 0, ok = 1, rank = 0;
            for (int j = 0; j < n; j++) { int v = s[i + j] - '1'; if (mask >> v & 1) { ok = 0; break; }
                rank += (v - __builtin_popcount(mask & ((1 << v) - 1))) * fact[n - 1 - j]; mask |= 1 << v; }
            if (ok && !seen[rank]) { seen[rank] = 1; tour[cnt++] = rank; }
        }
        if (cnt != M) { fprintf(stderr, "start string lacks permutations (%d of %d)\n", cnt - 1, N); return 1; }
        given = true;
    }
    if (!given) { for (int i = 0; i < M; i++) tour[i] = i; for (int i = M - 1; i > 0; i--) swap(tour[i], tour[rnd_below(i + 1)]); }
    for (int i = 0; i < M; i++) pos[tour[i]] = i;

    long long cost = tour_cost(tour), best = cost;
    vector<int> best_tour = tour;
    FILE* lg = fopen((out + ".log").c_str(), "w");
    auto t_begin = chrono::steady_clock::now();
    auto elapsed = [&]() { return chrono::duration<double>(chrono::steady_clock::now() - t_begin).count(); };
    double T = T0, next_log = 0, next_save = 60;
    double acc_p[16]; for (int d = 0; d < 16; d++) acc_p[d] = exp(-d / T);
    unsigned long long props = 0, accepted = 0, win_props = 0, win_acc = 0;
    fprintf(lg, "n %d seed %llu seconds %g T %g -> %g start %lld\n", n, (unsigned long long)seed, seconds, T0, T1, cost + n);
    fflush(lg);

    // harvest mode: with a start string and a margin, every different tour met at cost <= start + margin
    // is written to OUT_PREFIX.harvest.txt as "length string" (looked at about once per million proposals)
    int margin = argc >= 9 ? atoi(argv[8]) : -1;
    long long start_cost = cost; long harvested = 0; unsigned tick = 0;
    unordered_set<uint64_t> seen_tours;
    FILE* hv = margin >= 0 ? fopen((out + ".harvest.txt").c_str(), "w") : nullptr;
    auto tour_hash = [&]() {
        uint64_t h = 0;
        for (int i = 0; i < M; i++) {
            uint64_t x = (uint64_t)tour[i] * 5051 + tour[i + 1 == M ? 0 : i + 1];
            x *= 0x9E3779B97F4A7C15ULL; x ^= x >> 29; h += x * 0xBF58476D1CE4E5B9ULL;
        }
        return h;
    };

    auto save_best = [&]() {
        string s = tour_string(best_tour);
        bool ok = verify(s) && (long long)s.size() == best + n;
        FILE* f = fopen((out + ".best.tmp").c_str(), "w");
        fprintf(f, "%s\n", s.c_str()); fclose(f);
        rename((out + ".best.tmp").c_str(), (out + ".best.txt").c_str());
        return ok;
    };

    for (;;) {
        if ((props & 0xFFFF) == 0) {
            double el = elapsed();
            if (cost < best) { best = cost; best_tour = tour; }
            if (el >= seconds) break;
            double frac = el / seconds;
            T = T0 * pow(T1 / T0, frac);
            for (int d = 0; d < 16; d++) acc_p[d] = exp(-d / T);
            if (el >= next_log) {
                fprintf(lg, "t %.0f T %.4f cur %lld best %lld props %.3e acc %.5f\n", el, T, cost + n, best + n,
                        (double)props, win_props ? (double)win_acc / win_props : 0.0);
                fflush(lg); win_props = win_acc = 0;
                next_log = el + max(5.0, seconds / 200);
            }
            if (el >= next_save) { save_best(); next_save = el + 60; }
            if (hv && (++tick & 15) == 0 && cost <= start_cost + margin && harvested < 100000 && seen_tours.insert(tour_hash()).second) {
                string s = tour_string(tour);
                fprintf(hv, "%lld %s\n", cost + n, s.c_str()); fflush(hv); harvested++;
            }
        }
        props++; win_props++;
        int a = rnd_below(M), b;
        if (a == N) b = rnd_below(N);
        else {
            uint32_t r = rnd_below(100);
            if (r < 3) b = N;
            else { int k = 1 + (int)((r - 3) * KW / 97); b = cs[(size_t)a * K + cls_start[k] + rnd_below(cls_cnt[k])]; }
        }
        int pa = pos[a];
        int a1 = tour[pa + 1 == M ? 0 : pa + 1];
        if (b == a1 || b == a) continue;
        int pb = pos[b];
        int bp = tour[pb == 0 ? M - 1 : pb - 1];
        int da = pa - pb; if (da < 0) da += M;          // offset of a from b; c must have offset in [0, da)
        int c;
        uint32_t r = rnd_below(100);
        if (r < 40) {                                   // cheap c -> a1
            if (a1 == N) { int off = rnd_below(da); int pc = pb + off; if (pc >= M) pc -= M; c = tour[pc]; }
            else { int k = 1 + (int)rnd_below(KW); c = cp[(size_t)a1 * K + cls_start[k] + rnd_below(cls_cnt[k])]; }
        } else if (r < 80) {                            // cheap bp -> c'
            int c1;
            if (bp == N) { int off = 1 + rnd_below(da); int pc = pb + off; if (pc >= M) pc -= M; c1 = tour[pc]; }
            else { int k = 1 + (int)rnd_below(KW); c1 = cs[(size_t)bp * K + cls_start[k] + rnd_below(cls_cnt[k])]; }
            int p1 = pos[c1]; c = tour[p1 == 0 ? M - 1 : p1 - 1];
        } else if (r < 88) c = b;                       // move the single city b behind a
        else if (r < 96) c = tour[pa == 0 ? M - 1 : pa - 1];   // move the single city a in front of b
        else { int off = rnd_below(da); int pc = pb + off; if (pc >= M) pc -= M; c = tour[pc]; }
        int pc = pos[c];
        int dc = pc - pb; if (dc < 0) dc += M;
        if (dc >= da) continue;
        int c1 = tour[pc + 1 == M ? 0 : pc + 1];
        int delta = wt(a, b) + wt(bp, c1) + wt(c, a1) - wt(a, a1) - wt(bp, b) - wt(c, c1);
        if (delta > 0) { if (delta > 15 || rnd01() >= acc_p[delta]) continue; }
        // blocks in cyclic order: X = [a1 .. bp], Y = [b .. c], Z = [c1 .. a]; new order a, Y, X, c1
        int sX = pa + 1 == M ? 0 : pa + 1, sY = pb, sZ = pc + 1 == M ? 0 : pc + 1;
        int lX = sY - sX; if (lX < 0) lX += M;
        int lY = sZ - sY; if (lY < 0) lY += M;
        int lZ = M - lX - lY;
        if (lX + lY <= lY + lZ && lX + lY <= lZ + lX) swap_blocks(sX, lX, lY);
        else if (lY + lZ <= lZ + lX) swap_blocks(sY, lY, lZ);
        else swap_blocks(sZ, lZ, lX);
        cost += delta; accepted++; win_acc++;
    }
    if (cost != tour_cost(tour)) { fprintf(stderr, "cost drift\n"); return 1; }
    bool ok = save_best();
    fprintf(lg, "done props %.3e accepted %.3e best %lld verified %d\n", (double)props, (double)accepted, best + n, (int)ok);
    fclose(lg);
    printf("n %d seed %llu best %lld verified %d props %.3e\n", n, (unsigned long long)seed, best + n, (int)ok, (double)props);
    return ok ? 0 : 1;
}
