// Genetic algorithm with edge assembly crossover (EAX) for superpermutations (issue 178).
//
// Cities: the n! permutations and one dummy city. w(p, q) = letters appended going from p to q,
// w(p, dummy) = 0 and w(dummy, q) = n, so a tour is a string and its cost is the string's length.
//
// A population of tours. Each generation pairs every tour A with the next tour B of a random order and
// makes up to KIDS children of A. The edges where A and B differ split into alternating cycles
// (AB-cycles: an A edge forward, then a B edge backward). For directed tours this split is unique: the
// AB-cycles are the cycles of f(v) = predecessor in B of the successor in A of v, on the cities whose
// successors differ, and applying one gives each of its cities its successor in B. That leaves
// subtours, which are joined one at a time, smallest first, by the cheapest exchange of two edges
// (remove u->u' and v->v', add u->v' and v->u') over cheap candidate edges. The best child replaces A
// when it is no longer than A.
//
// Build:  g++ -O3 -march=native -o eax eax.cpp
// Run:    eax N SEED POP KIDS STALL SECONDS OUT_PREFIX [SEEDS_FILE [ESET [SEGMAX [LS [HARVEST]]]]]
//   STALL    stop after this many generations without a shorter best tour
//   SEEDS    strings over 1..N, one per line, put into the population first ("-" for none)
//   ESET     single (one AB-cycle for each child, the default), rand (each AB-cycle with chance 1/2) or
//            seg (one AB-cycle; when it has more than SEGMAX cities, a stretch of 1 to SEGMAX of them switch
//            to their B successors and one new edge closes the stretch)
//   SEGMAX   default 12
//   LS       1 (default): every greedy start and every child gets the local search below; 0: none
//   HARVEST  write every different child (after the local search, if any) of at most this length to OUT_PREFIX.harvest.txt
// Output:  OUT_PREFIX.log (a line per generation), OUT_PREFIX.final.txt (every different tour of the
//          last population as "length string", shortest first).

#include <algorithm>
#include <chrono>
#include <climits>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include <unordered_set>
#include <vector>

using namespace std;

static int n, N, M, D;                     // letters, permutations, cities (N + dummy), dummy = N
static vector<uint8_t> P;                  // N x n, lexicographic
static vector<uint8_t> W;                  // M x M
static const int KW = 4;                   // candidate edges add at most KW letters
static vector<int> cs, cp;                 // candidate successors / predecessors of each permutation
static int KS, KP;                         // entries per city in cs (with the dummy) and cp

static uint64_t rs[2];
static inline uint64_t rnd() {
    uint64_t x = rs[0], y = rs[1];
    rs[0] = y; x ^= x << 23;
    rs[1] = x ^ y ^ (x >> 17) ^ (y >> 26);
    return rs[1] + y;
}
static inline uint32_t below(uint32_t m) { return (uint32_t)(((rnd() >> 32) * (uint64_t)m) >> 32); }
static inline int wt(int a, int b) { return W[(size_t)a * M + b]; }

static int weight_of(const uint8_t* p, const uint8_t* q) {
    int k = 0;
    while (p[k] != q[0]) k++;
    if (k == 0) return n;
    for (int i = 0; i + k < n; i++) if (q[i] != p[i + k]) return n;
    return k;
}

static long long tour_cost(const vector<int>& nx) {
    long long c = 0;
    for (int v = 0; v < M; v++) c += wt(v, nx[v]);
    return c;
}

static string tour_string(const vector<int>& nx) {
    string s;
    int c = nx[D], prev = -1;
    while (c != D) {
        if (prev < 0) { for (int j = 0; j < n; j++) s.push_back('1' + P[(size_t)c * n + j]); }
        else { int k = wt(prev, c); for (int j = n - k; j < n; j++) s.push_back('1' + P[(size_t)c * n + j]); }
        prev = c; c = nx[c];
    }
    return s;
}

static int rank_of(const char* s) {        // index of the permutation s[0..n-1] (symbols '1'..), or -1
    int mask = 0, rank = 0, f = 1;
    for (int i = 2; i < n; i++) f *= i;     // (n-1)!
    for (int j = 0; j < n; j++) {
        int v = s[j] - '1';
        if (v < 0 || v >= n || (mask >> v & 1)) return -1;
        rank += (v - __builtin_popcount(mask & ((1 << v) - 1))) * f;
        mask |= 1 << v;
        if (j < n - 1) f /= (n - 1 - j);
    }
    return rank;
}

static bool verify(const string& s) {
    vector<char> seen(N, 0);
    int found = 0;
    for (size_t i = 0; i + n <= s.size(); i++) {
        int r = rank_of(s.c_str() + i);
        if (r >= 0 && !seen[r]) { seen[r] = 1; found++; }
    }
    return found == N;
}

static long long accumulate_cost(const vector<long long>& c) {
    long long s = 0;
    for (long long x : c) s += x;
    return s;
}

static uint64_t tour_hash(const vector<int>& nx) {
    uint64_t h = 1469598103934665603ULL;
    for (int v = 0; v < M; v++) { h ^= (uint64_t)nx[v] + 0x9E3779B97F4A7C15ULL * (v + 1); h *= 1099511628211ULL; }
    return h;
}

// randomized greedy: from a random permutation, always to a cheapest unvisited one (ties at random)
static vector<int> greedy() {
    vector<int> nx(M, -1);
    vector<char> seen(N, 0);
    int cur = below(N), first = cur, left = N - 1;
    seen[cur] = 1;
    vector<int> pick;
    while (left > 0) {
        pick.clear();
        int bw = 99;
        for (int i = 1; i < KS; i++) {      // cs[.][0] is the dummy
            int x = cs[(size_t)cur * KS + i];
            if (seen[x]) continue;
            int w = wt(cur, x);
            if (w < bw) { bw = w; pick.clear(); }
            if (w == bw) pick.push_back(x);
        }
        if (pick.empty()) {
            for (int x = 0; x < N; x++) if (!seen[x]) {
                int w = wt(cur, x);
                if (w < bw) { bw = w; pick.clear(); }
                if (w == bw) pick.push_back(x);
            }
        }
        int x = pick[below(pick.size())];
        nx[cur] = x; seen[x] = 1; cur = x; left--;
    }
    nx[cur] = D; nx[D] = first;
    return nx;
}

static bool from_string(const string& s, vector<int>& nx) {
    vector<char> seen(N, 0);
    vector<int> order;
    for (size_t i = 0; i + n <= s.size(); i++) {
        int r = rank_of(s.c_str() + i);
        if (r >= 0 && !seen[r]) { seen[r] = 1; order.push_back(r); }
    }
    if ((int)order.size() != N) return false;
    nx.assign(M, -1);
    for (int i = 0; i + 1 < N; i++) nx[order[i]] = order[i + 1];
    nx[order[N - 1]] = D; nx[D] = order[0];
    return true;
}

// ---- local search: 3-opt moves without reversal (swap two neighbouring blocks of the tour) -----------
// Remove a->a', j->x, c->c' (a, j, c in tour order) and add a->x, c->a', j->c'. Searched from a city a:
// x a cheaper successor than a' (candidate list), c a candidate predecessor of a' after x.
static vector<int> tt, ps, stk, sbuf;
static vector<char> dl;
static int LS = 1;
static long long HARVEST = -1;               // write every different child of at most this cost
static FILE* HF = nullptr;
static unordered_set<uint64_t> harvested;
static string tour_string(const vector<int>& nx);
static uint64_t tour_hash(const vector<int>& nx);

static void swap_adjacent(int s, int l1, int l2) {   // cyclic positions s.. : block of l1 then l2 -> l2 then l1
    int tot = l1 + l2, idx = s;
    sbuf.resize(tot);
    for (int i = 0; i < tot; i++) { sbuf[i] = tt[idx]; if (++idx == M) idx = 0; }
    idx = s;
    for (int i = 0; i < l2; i++) { int c = sbuf[l1 + i]; tt[idx] = c; ps[c] = idx; if (++idx == M) idx = 0; }
    for (int i = 0; i < l1; i++) { int c = sbuf[i]; tt[idx] = c; ps[c] = idx; if (++idx == M) idx = 0; }
}

static inline void wake(int v) { if (dl[v]) { dl[v] = 0; stk.push_back(v); } }

static bool improve_from(int a, long long& gain_total) {
    int i = ps[a], a1 = tt[i + 1 == M ? 0 : i + 1];
    int w0 = wt(a, a1);
    if (a == D) return false;
    for (int q = 0; q < KS; q++) {
        int x = cs[(size_t)a * KS + q];
        int g1 = w0 - wt(a, x);
        if (g1 < 0) break;
        if (x == a1) continue;
        int px = ps[x] - 1; if (px < 0) px += M;
        int J = px - i; if (J < 0) J += M;               // offset of j (the predecessor of x) from a
        if (J < 1) continue;
        int tj = tt[px];
        int base = g1 + wt(tj, x);
        if (a1 == D) continue;
        for (int r = 0; r < KP; r++) {
            int c = cp[(size_t)a1 * KP + r];
            int K = ps[c] - i; if (K < 0) K += M;
            if (K <= J) continue;
            int cn = tt[ps[c] + 1 == M ? 0 : ps[c] + 1];
            int g = base + wt(c, cn) - wt(c, a1) - wt(tj, cn);
            if (g > 0) {
                int l1 = J, l2 = K - J, l3 = M - K;      // blocks a'..j, x..c, c'..a
                int s1 = i + 1, s2 = i + J + 1, s3 = i + K + 1;
                if (s1 >= M) s1 -= M; if (s2 >= M) s2 -= M; if (s3 >= M) s3 -= M;
                if (l1 + l2 <= l2 + l3 && l1 + l2 <= l3 + l1) swap_adjacent(s1, l1, l2);
                else if (l2 + l3 <= l3 + l1) swap_adjacent(s2, l2, l3);
                else swap_adjacent(s3, l3, l1);
                gain_total += g;
                wake(a); wake(a1); wake(tj); wake(x); wake(c); wake(cn);
                return true;
            }
        }
    }
    return false;
}

// improve nx in place from the given active cities (all when `all`); returns the gain
static long long local_search(vector<int>& nx, const vector<int>& active, bool all) {
    tt.resize(M); ps.resize(M);
    int c = D;
    for (int i = 0; i < M; i++) { tt[i] = c; ps[c] = i; c = nx[c]; }
    dl.assign(M, 1);
    stk.clear();
    if (all) { for (int v = M - 1; v >= 0; v--) wake(v); }
    else for (int v : active) wake(v);
    long long gain = 0;
    while (!stk.empty()) {
        int a = stk.back(); stk.pop_back(); dl[a] = 1;
        if (improve_from(a, gain)) wake(a);
    }
    for (int i = 0; i < M; i++) nx[tt[i]] = tt[i + 1 == M ? 0 : i + 1];
    return gain;
}

// ---- crossover -------------------------------------------------------------------------------------
static vector<int> pvB, cyc, cnodes, cstart, cur, pv, lab, sz, rep, best_child, cyc_order;
static vector<long long> cdelta;
static vector<pair<int, int>> undo_log;     // (city, old successor)
static vector<int> child, act;
static long long st_children = 0, st_subtours = 0, st_join = 0, st_eset = 0, st_ls = 0;   // statistics for the log

static inline void set_nx(int u, int x) { undo_log.push_back({u, cur[u]}); cur[u] = x; }

// join the subtours of `cur` (labels already in lab, sizes in sz); returns the added cost
static long long join_subtours(int nsub) {
    long long added = 0;
    vector<int> members;
    while (nsub > 1) {
        int U = -1;
        for (int s = 0; s < (int)sz.size(); s++) if (sz[s] > 0 && (U < 0 || sz[s] < sz[U])) U = s;
        // members of U: walk from any member (find one via a scan of the log-free way: keep a representative)
        members.clear();
        { int start = rep[U], v = start; do { members.push_back(v); v = cur[v]; } while (v != start); }
        int bd = 1 << 30, bu = -1, bx = -1, btype = 0, ties = 0;
        for (int u : members) {
            int up = cur[u];
            if (u != D) {
                for (int i = 0; i < KS; i++) {          // type 1: u -> x, pv[x] -> up
                    int x = cs[(size_t)u * KS + i];
                    if (lab[x] == U) continue;
                    int v = pv[x];
                    int d = wt(u, x) + wt(v, up) - wt(u, up) - wt(v, x);
                    if (d < bd) { bd = d; bu = u; bx = x; btype = 1; ties = 1; }
                    else if (d == bd && below(++ties) == 0) { bu = u; bx = x; btype = 1; }
                }
            }
            if (up != D) {
                for (int i = 0; i < KP; i++) {          // type 2: y -> up, u -> cur[y]
                    int y = cp[(size_t)up * KP + i];
                    if (lab[y] == U) continue;
                    int yp = cur[y];
                    int d = wt(y, up) + wt(u, yp) - wt(u, up) - wt(y, yp);
                    if (d < bd) { bd = d; bu = u; bx = y; btype = 2; ties = 1; }
                    else if (d == bd && below(++ties) == 0) { bu = u; bx = y; btype = 2; }
                }
            }
        }
        if (bu < 0) {                                   // no candidate edge leaves U: try every city outside
            for (int u : members) {
                int up = cur[u];
                for (int x = 0; x < M; x++) {
                    if (lab[x] == U) continue;
                    int v = pv[x];
                    int d = wt(u, x) + wt(v, up) - wt(u, up) - wt(v, x);
                    if (d < bd) { bd = d; bu = u; bx = x; btype = 1; }
                }
            }
        }
        int u = bu, up = cur[u], other;
        if (btype == 1) {
            int x = bx, v = pv[x];
            set_nx(u, x); set_nx(v, up); pv[x] = u; pv[up] = v; other = lab[x];
        } else {
            int y = bx, yp = cur[y];
            set_nx(y, up); set_nx(u, yp); pv[up] = y; pv[yp] = u; other = lab[y];
        }
        for (int v : members) lab[v] = other;
        sz[other] += sz[U]; sz[U] = 0;
        added += bd;
        nsub--;
    }
    return added;
}

// children of A by B; returns the cost of the best child (child in best_child) or LLONG_MAX if none
static int SEGMAX = 12;                     // seg mode: at most this many cities of one AB-cycle switch to B

static long long crossover(const vector<int>& A, long long costA, const vector<int>& B, int kids, int mode,
                           int& ndiff) {
    const bool rand_eset = mode == 1;
    pvB.assign(M, -1);
    for (int v = 0; v < M; v++) pvB[B[v]] = v;
    cyc.assign(M, -1); cnodes.clear(); cstart.clear(); cdelta.clear();
    ndiff = 0;
    for (int v = 0; v < M; v++) {
        if (A[v] == B[v] || cyc[v] >= 0) continue;
        int id = cstart.size();
        cstart.push_back(cnodes.size());
        long long d = 0;
        int u = v;
        do { cyc[u] = id; cnodes.push_back(u); d += wt(u, B[u]) - wt(u, A[u]); ndiff++; u = pvB[A[u]]; } while (u != v);
        cdelta.push_back(d);
    }
    int nc = cstart.size();
    cstart.push_back(cnodes.size());
    if (nc == 0) return LLONG_MAX;
    cur = A;
    pv.assign(M, -1);
    for (int v = 0; v < M; v++) pv[cur[v]] = v;
    vector<int> pv0 = pv;
    long long best = LLONG_MAX;
    int best_ties = 0;
    cyc_order.resize(nc);
    for (int i = 0; i < nc; i++) cyc_order[i] = i;
    for (int i = nc - 1; i > 0; i--) swap(cyc_order[i], cyc_order[below(i + 1)]);
    int nk = mode == 0 ? min(kids, nc) : kids;
    vector<char> chosen(nc, 0);
    lab.assign(M, -1);
    for (int k = 0; k < nk; k++) {
        undo_log.clear();
        long long cost = costA;
        fill(chosen.begin(), chosen.end(), 0);
        if (mode == 1) {
            int any = 0;
            for (int c = 0; c < nc; c++) { chosen[c] = below(2); any |= chosen[c]; }
            if (!any) chosen[below(nc)] = 1;
        } else if (mode == 0) {
            chosen[cyc_order[k]] = 1;
        } else {                                        // seg: one AB-cycle, whole if short, else a stretch
            int c = below(nc), len = cstart[c + 1] - cstart[c];
            if (len <= SEGMAX) chosen[c] = 1;
            else {
                int L = 1 + below(SEGMAX), st = below(len);
                // cities u_{st+1} .. u_{st+L} take their B successors; u_st takes the A successor of u_{st+L}
                auto node = [&](int j) { return cnodes[cstart[c] + (j % len)]; };
                int u0 = node(st), uL = node(st + L);
                int close = A[uL];
                for (int j = 1; j <= L; j++) { int u = node(st + j); cost += wt(u, B[u]) - wt(u, A[u]); set_nx(u, B[u]); }
                cost += wt(u0, close) - wt(u0, A[u0]);
                set_nx(u0, close);
            }
        }
        for (int c = 0; c < nc; c++) {
            if (!chosen[c]) continue;
            cost += cdelta[c];
            for (int i = cstart[c]; i < cstart[c + 1]; i++) { int u = cnodes[i]; set_nx(u, B[u]); }
        }
        for (auto& e : undo_log) pv[cur[e.first]] = e.first;
        // label the subtours
        fill(lab.begin(), lab.end(), -1);
        sz.clear(); rep.clear();
        int nsub = 0;
        for (int v = 0; v < M; v++) {
            if (lab[v] >= 0) continue;
            int s = sz.size(), cnt = 0, u = v;
            do { lab[u] = s; cnt++; u = cur[u]; } while (u != v);
            sz.push_back(cnt); rep.push_back(v); nsub++;
        }
        long long jc = join_subtours(nsub);
        st_children++; st_subtours += nsub; st_join += jc; st_eset += cost - costA;
        cost += jc;
        if (LS) {
            child = cur;
            act.clear();
            for (auto& e : undo_log) { act.push_back(e.first); act.push_back(cur[e.first]); act.push_back(e.second); }
            long long g = local_search(child, act, false);
            st_ls += g;
            cost -= g;
            if (cost <= HARVEST && harvested.insert(tour_hash(child)).second)
                fprintf(HF, "%lld %s\n", cost, tour_string(child).c_str());
            if (cost < best) { best = cost; best_child = child; best_ties = 1; }
            else if (cost == best && below(++best_ties) == 0) best_child = child;
        } else {
            if (cost <= HARVEST && harvested.insert(tour_hash(cur)).second)
                fprintf(HF, "%lld %s\n", cost, tour_string(cur).c_str());
            if (cost < best) { best = cost; best_child = cur; best_ties = 1; }
            else if (cost == best && below(++best_ties) == 0) best_child = cur;
        }
        // undo
        for (int i = (int)undo_log.size() - 1; i >= 0; i--) cur[undo_log[i].first] = undo_log[i].second;
        pv = pv0;
    }
    return best;
}

int main(int argc, char** argv) {
    if (argc < 8) {
        fprintf(stderr, "usage: eax N SEED POP KIDS STALL SECONDS OUT_PREFIX [SEEDS_FILE [single|rand]]\n");
        return 2;
    }
    n = atoi(argv[1]);
    uint64_t seed = strtoull(argv[2], 0, 10);
    int pop_n = atoi(argv[3]), kids = atoi(argv[4]), stall = atoi(argv[5]);
    double seconds = atof(argv[6]);
    string out = argv[7];
    string seeds = argc > 8 ? argv[8] : "-";
    string es = argc > 9 ? argv[9] : "single";
    int mode = es == "rand" ? 1 : es == "seg" ? 2 : 0;
    if (argc > 10) SEGMAX = atoi(argv[10]);
    if (argc > 11) LS = atoi(argv[11]);
    if (argc > 12) { HARVEST = atoll(argv[12]); HF = fopen((out + ".harvest.txt").c_str(), "w"); }
    if (n < 3 || n > 7) { fprintf(stderr, "N must be 3 to 7\n"); return 2; }
    N = 1; for (int i = 2; i <= n; i++) N *= i;
    M = N + 1; D = N;
    rs[0] = seed * 0x9E3779B97F4A7C15ULL + 1; rs[1] = seed ^ 0xD1B54A32D192ED03ULL;
    for (int i = 0; i < 20; i++) rnd();
    auto t0 = chrono::steady_clock::now();
    auto el = [&]() { return chrono::duration<double>(chrono::steady_clock::now() - t0).count(); };

    P.resize((size_t)N * n);
    { vector<uint8_t> p(n); for (int i = 0; i < n; i++) p[i] = i;
      for (int r = 0; r < N; r++) { memcpy(&P[(size_t)r * n], p.data(), n); next_permutation(p.begin(), p.end()); } }
    W.assign((size_t)M * M, 0);
    for (int a = 0; a < N; a++) {
        for (int b = 0; b < N; b++) W[(size_t)a * M + b] = (a == b) ? n : weight_of(&P[(size_t)a * n], &P[(size_t)b * n]);
        W[(size_t)a * M + D] = 0; W[(size_t)D * M + a] = n;
    }
    W[(size_t)D * M + D] = n;
    KP = 0; { int f = 1; for (int k = 1; k <= KW && k < n; k++) { f *= k; KP += f; } }
    KS = KP + 1;
    cs.assign((size_t)M * KS, -1); cp.assign((size_t)M * KP, -1);
    { vector<int> fs(N, 1), fp(N, 0);
      for (int a = 0; a < N; a++) cs[(size_t)a * KS] = D;
      for (int k = 1; k <= KW && k < n; k++) for (int a = 0; a < N; a++) for (int b = 0; b < N; b++)
          if (a != b && W[(size_t)a * M + b] == k) { cs[(size_t)a * KS + fs[a]++] = b; cp[(size_t)b * KP + fp[b]++] = a; }
      for (int a = 0; a < N; a++) if (fs[a] != KS || fp[a] != KP) { fprintf(stderr, "candidate count\n"); return 1; } }

    vector<vector<int>> pop;
    int nseed = 0;
    if (seeds != "-") {
        FILE* f = fopen(seeds.c_str(), "r");
        if (!f) { fprintf(stderr, "cannot open %s\n", seeds.c_str()); return 1; }
        static char line[1 << 20];
        while (fgets(line, sizeof line, f) && (int)pop.size() < pop_n) {
            string s(line);
            while (!s.empty() && (s.back() == '\n' || s.back() == '\r' || s.back() == ' ')) s.pop_back();
            size_t sp = s.rfind(' ');
            if (sp != string::npos) s = s.substr(sp + 1);    // "length string" lines too
            vector<int> nx;
            if (from_string(s, nx)) { pop.push_back(nx); nseed++; }
            else fprintf(stderr, "seed line skipped (not a superpermutation of %d)\n", n);
        }
        fclose(f);
    }
    while ((int)pop.size() < pop_n) pop.push_back(greedy());
    if (LS) { vector<int> none; for (int i = nseed; i < pop_n; i++) local_search(pop[i], none, true); }
    vector<long long> cost(pop_n);
    for (int i = 0; i < pop_n; i++) cost[i] = tour_cost(pop[i]);

    FILE* lg = fopen((out + ".log").c_str(), "w");
    long long best = *min_element(cost.begin(), cost.end());
    fprintf(lg, "# eax n=%d seed=%llu pop=%d kids=%d stall=%d seconds=%.0f seeds=%d eset=%s segmax=%d ls=%d\n", n,
            (unsigned long long)seed, pop_n, kids, stall, seconds, nseed, es.c_str(), SEGMAX, LS);
    fprintf(lg, "gen 0 best %lld mean %.2f t %.1f\n", best,
            (double)accumulate_cost(cost) / pop_n, el());
    fflush(lg);
    const long long initial_population_cost = accumulate_cost(cost);
    long long strict_improvements = 0;
    int gen = 0, since = 0;
    vector<int> order(pop_n);
    while (since < stall && el() < seconds) {
        gen++;
        for (int i = 0; i < pop_n; i++) order[i] = i;
        for (int i = pop_n - 1; i > 0; i--) swap(order[i], order[below(i + 1)]);
        long long diff_sum = 0;
        int replaced = 0;
        for (int i = 0; i < pop_n; i++) {
            int a = order[i], b = order[(i + 1) % pop_n];
            int nd;
            long long c = crossover(pop[a], cost[a], pop[b], kids, mode, nd);
            diff_sum += nd;
            if (c <= cost[a] && c != LLONG_MAX) {
                // Exact counter: a one-letter improvement can be hidden by a rounded mean.
                if (c < cost[a]) strict_improvements++;
                pop[a] = best_child; cost[a] = c; replaced++;
            }
        }
        long long nb = *min_element(cost.begin(), cost.end());
        if (nb < best) { best = nb; since = 0; } else since++;
        unordered_set<uint64_t> hs;
        for (auto& t : pop) hs.insert(tour_hash(t));
        double nch = st_children ? (double)st_children : 1.0;
        fprintf(lg, "gen %d best %lld mean %.2f distinct %zu diff %.1f replaced %d t %.1f | per child: subtours %.2f "
                "eset %+.2f join %+.2f ls %.2f\n", gen, best, (double)accumulate_cost(cost) / pop_n, hs.size(),
                (double)diff_sum / pop_n, replaced, el(), st_subtours / nch, st_eset / nch, st_join / nch, st_ls / nch);
        st_children = st_subtours = st_join = st_eset = st_ls = 0;
        fflush(lg);
        if (hs.size() == 1) break;
    }
    // final population: every different tour, shortest first, checked
    vector<pair<long long, string>> fin;
    unordered_set<string> seen_s;
    for (int i = 0; i < pop_n; i++) {
        string s = tour_string(pop[i]);
        if ((long long)s.size() != cost[i] || !verify(s)) { fprintf(stderr, "bad tour %d\n", i); return 1; }
        if (seen_s.insert(s).second) fin.push_back({cost[i], s});
    }
    sort(fin.begin(), fin.end());
    FILE* fo = fopen((out + ".final.txt").c_str(), "w");
    for (auto& p : fin) fprintf(fo, "%lld %s\n", p.first, p.second.c_str());
    fclose(fo);
    if (HF) fclose(HF);
    fprintf(lg, "done gen %d best %lld distinct %zu harvested %zu t %.1f "
                "initial_cost %lld final_cost %lld strict_improvements %lld\n",
            gen, best, fin.size(), harvested.size(), el(), initial_population_cost,
            accumulate_cost(cost), strict_improvements);
    fclose(lg);
    return 0;
}
