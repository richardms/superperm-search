// Finish a main path with loops by tearing out part of a near-finish and solving that part exactly, again and again
// (large-neighbourhood search).  Issue 129.  Own code.
//
// Build:  g++ -O3 -march=native -std=c++17 -o tear_out tear_out.cpp
// Run:    tear_out PROBLEM SEED SECONDS RMIN RMAX CAP [START]
//   PROBLEM  "V L", then V flags (1 = 1-cycle on the main path), then L rows of six 1-cycles (the usable loops),
//            as experiments/message_passing/mp_problem.py beam writes it.
//   Start from a greedy partial finish (or the loops of START, one row number per line, then greedy).  Each step
//   tears out RMIN to RMAX chosen loops around uncovered 1-cycles and solves that part exactly (CAP nodes): first for
//   a cover that leaves five fewer 1-cycles out, else (or at the cap) for any other cover that leaves no more out.
// Output: progress lines; "FOUND" and the row numbers when nothing is left uncovered.
#include <algorithm>
#include <array>
#include <chrono>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <vector>
using namespace std;
typedef uint64_t u64;
static u64 rs[2];
static inline u64 rnd() { u64 a = rs[0], b = rs[1]; rs[0] = b; a ^= a << 23; rs[1] = a ^ b ^ (a >> 17) ^ (b >> 26); return rs[1] + b; }
static inline int below(int n) { return (int)((unsigned __int128)rnd() * n >> 64); }
static double now() { return chrono::duration<double>(chrono::steady_clock::now().time_since_epoch()).count(); }

static int V, L;
static vector<array<int, 6>> lp;
static vector<char> on;
static vector<vector<int>> thr;
static vector<char> in;                 // the loops of the present partial finish

static const int MAXM = 800, MAXD = 200;
struct Sub {
  int m;                                // parts 1..m still to be joined to part 0 (the main path with all that hangs on it)
  int K;                                // loops that join six different parts
  vector<int> id;                       // their numbers
  vector<array<uint16_t, 6>> lab;       // the parts they touch
  bool tree0[MAXM];                     // a part of more than one vertex may not be left out
} P;
static uint16_t cur[MAXD][MAXM];
static bool isTree[MAXD][MAXM], gone[MAXD][MAXM];
static int cntA[MAXD][MAXM];
static vector<int> avail[MAXD];
static int chosen[MAXD], nch;
static long nodes, cap;
static vector<int> sol;

// active: parts not joined and not left out; may: how many single vertices may still be left out
static int rec(int d, int active, int may) {
  if (active == 0) { sol.assign(chosen, chosen + nch); return 1; }
  if (active % 5 > may) return 0;
  if (++nodes > cap) return -1;
  int best = -1, bc = 1 << 30, ties = 0;
  const int m = P.m;
  uint16_t* cu = cur[d];
  int* cnt = cntA[d];
  for (int l = 1; l <= m; l++) {
    if (cu[l] != l || gone[d][l]) continue;
    int c = cnt[l];
    if (c < bc) { bc = c; best = l; ties = 1; if (c == 0) break; }
    else if (c == bc && below(++ties) == 0) best = l;
  }
  int opt[900], no = 0;
  if (bc) for (int q : avail[d]) {
    for (int k = 0; k < 6; k++) if (cu[P.lab[q][k]] == best) { opt[no++] = q; break; }
  }
  for (int i = no - 1; i > 0; i--) swap(opt[i], opt[below(i + 1)]);
  static thread_local vector<char> banned;
  if ((int)banned.size() < P.K) banned.assign(P.K, 0);
  int res = 0, tried = 0;
  for (int i = 0; i < no && !res; i++) {
    int q = opt[i];
    bool inM[MAXM]; memset(inM, 0, m + 1);
    int M[6], low = 1 << 30;
    for (int k = 0; k < 6; k++) { M[k] = cu[P.lab[q][k]]; inM[M[k]] = true; low = min(low, M[k]); }
    memcpy(cur[d + 1], cu, 2 * (m + 1)); memcpy(isTree[d + 1], isTree[d], m + 1); memcpy(gone[d + 1], gone[d], m + 1);
    for (int l = 0; l <= m; l++) if (inM[cu[l]]) cur[d + 1][l] = low;
    isTree[d + 1][low] = true;
    memcpy(cntA[d + 1], cnt, 4 * (m + 1));
    int* c2 = cntA[d + 1];
    auto& a2 = avail[d + 1]; a2.clear();
    for (int k = 0; k < 6; k++) c2[M[k]] = 0;
    int joined = 0;
    for (int p : avail[d]) {
      int h = 0; uint16_t* w = P.lab[p].data();
      int x[6];
      for (int k = 0; k < 6; k++) { x[k] = cu[w[k]]; h += inM[x[k]]; }
      if (h > 1 || banned[p]) { for (int k = 0; k < 6; k++) if (!inM[x[k]]) c2[x[k]]--; }
      else { a2.push_back(p); if (h) joined++; }
    }
    c2[low] = joined;
    chosen[nch++] = q;
    int act = active - 5;
    // `low` = 0: the five others are done; otherwise the new part is still to be joined
    res = rec(d + 1, act, may);
    if (!res) nch--;
    banned[q] = 1; tried = i + 1;
  }
  for (int i = 0; i < tried; i++) banned[opt[i]] = 0;
  if (!res && may > 0 && !isTree[d][best]) {          // leave the vertex out
    memcpy(cur[d + 1], cu, 2 * (m + 1)); memcpy(isTree[d + 1], isTree[d], m + 1); memcpy(gone[d + 1], gone[d], m + 1);
    memcpy(cntA[d + 1], cnt, 4 * (m + 1));
    gone[d + 1][best] = true;
    int* c2 = cntA[d + 1];
    auto& a2 = avail[d + 1]; a2.clear();
    for (int p : avail[d]) {
      bool t = false; uint16_t* w = P.lab[p].data();
      for (int k = 0; k < 6; k++) t |= cu[w[k]] == best;
      if (t) { for (int k = 0; k < 6; k++) c2[cu[w[k]]]--; }
      else a2.push_back(p);
    }
    // a vertex left out is not a loop: depth grows without a loop chosen
    res = rec(d + 1, active - 1, may - 1);
  }
  return res;
}

// solve for all loops not in `in`; may = number of vertices that may stay out.  1 found (sol), 0 none, -1 cap
static int solve(int may, long c) {
  vector<int> uf(V); for (int i = 0; i < V; i++) uf[i] = i;
  auto find = [&](int x) { while (uf[x] != x) { uf[x] = uf[uf[x]]; x = uf[x]; } return x; };
  int root = -1;
  for (int i = 0; i < V; i++) if (on[i]) { if (root < 0) root = i; else uf[find(i)] = find(root); }
  vector<int> size(V, 0);
  for (int q = 0; q < L; q++) if (in[q]) { int a = find(lp[q][0]); for (int k = 1; k < 6; k++) uf[find(lp[q][k])] = a; }
  vector<int> name(V, -1);
  name[find(root)] = 0; P.m = 0;
  for (int i = 0; i < V; i++) size[find(i)]++;
  for (int i = 0; i < V; i++) { int f = find(i); if (name[f] < 0) { name[f] = ++P.m; if (P.m >= MAXM) { fprintf(stderr, "too large\n"); exit(1); } P.tree0[P.m] = size[f] > 1; } }
  P.id.clear(); P.lab.clear();
  memset(cntA[0], 0, sizeof cntA[0]);
  for (int q = 0; q < L; q++) if (!in[q]) {
    array<uint16_t, 6> a; bool ok = true;
    for (int k = 0; k < 6; k++) { a[k] = name[find(lp[q][k])]; for (int j = 0; j < k; j++) if (a[j] == a[k]) ok = false; }
    if (ok) { P.id.push_back(q); P.lab.push_back(a); for (int k = 0; k < 6; k++) cntA[0][a[k]]++; }
  }
  P.K = P.id.size();
  avail[0].resize(P.K); for (int i = 0; i < P.K; i++) avail[0][i] = i;
  for (int l = 0; l <= P.m; l++) { cur[0][l] = l; isTree[0][l] = P.tree0[l]; gone[0][l] = false; }
  isTree[0][0] = true;
  nch = 0; nodes = 0; cap = c;
  return rec(0, P.m, may);
}

int main(int argc, char** argv) {
  FILE* f = fopen(argv[1], "r");
  if (!f || fscanf(f, "%d %d", &V, &L) != 2) return 1;
  on.resize(V); for (int i = 0; i < V; i++) { int x; if (fscanf(f, "%d", &x) != 1) return 1; on[i] = x; }
  lp.resize(L); thr.resize(V);
  for (int q = 0; q < L; q++) for (int k = 0; k < 6; k++) { if (fscanf(f, "%d", &lp[q][k]) != 1) return 1; thr[lp[q][k]].push_back(q); }
  fclose(f);
  u64 seed = atoll(argv[2]); rs[0] = seed * 0x9E3779B97F4A7C15ull + 1; rs[1] = seed ^ 0xD1B54A32D192ED03ull; for (int i = 0; i < 20; i++) rnd();
  double secs = atof(argv[3]); int rmin = atoi(argv[4]), rmax = atoi(argv[5]); long capn = atol(argv[6]);
  in.assign(L, 0);
  int off = 0; for (int i = 0; i < V; i++) off += !on[i];
  if (argc > 7) { FILE* g = fopen(argv[7], "r"); int q; while (fscanf(g, "%d", &q) == 1) in[q] = 1; fclose(g); }
  // first partial finish: greedy, leaving out what has no loop
  {
    vector<char> cov(on.begin(), on.end()); vector<int> ord(L);
    for (int q = 0; q < L; q++) if (in[q]) for (int v : lp[q]) cov[v] = 1;
    for (int i = 0; i < L; i++) ord[i] = i;
    for (int i = L - 1; i > 0; i--) swap(ord[i], ord[below(i + 1)]);
    bool go = true;
    while (go) { go = false; for (int q : ord) if (!in[q]) { int h = 0; for (int v : lp[q]) h += cov[v]; if (h == 1) { in[q] = 1; for (int v : lp[q]) cov[v] = 1; go = true; } } }
  }
  auto covered = [&](vector<char>& cov) { cov.assign(on.begin(), on.end()); for (int q = 0; q < L; q++) if (in[q]) for (int v : lp[q]) cov[v] = 1; int u = 0; for (int i = 0; i < V; i++) u += !cov[i]; return u; };
  vector<char> cov; int u = covered(cov), bestu = u;
  double t0 = now(), tp = t0; long it = 0, moved = 0, capped = 0, strict = 0, tot = 0;
  printf("start: %d vertices, %d loops, %d off the path, %d uncovered\n", V, L, off, u);
  vector<int> hist(V + 1, 0);
  while (u > 0 && now() - t0 < secs) {
    it++;
    // region: around uncovered vertices, by loops that would cover them and the chosen loops these clash with
    vector<int> front, out; vector<char> take(L, 0);
    for (int i = 0; i < V; i++) if (!cov[i]) front.push_back(i);
    if ((int)front.size() > 10) { for (int i = front.size() - 1; i > 0; i--) swap(front[i], front[below(i + 1)]); front.resize(1 + below(10)); }
    int r = rmin + below(rmax - rmin + 1), guard = 0;
    while ((int)out.size() < r && guard++ < 20 * r) {
      int v = front[below(front.size())];
      int q = thr[v].empty() ? -1 : thr[v][below(thr[v].size())];
      if (q < 0) continue;
      for (int w : lp[q]) if (!on[w]) for (int p : thr[w]) if (in[p] && !take[p] && (int)out.size() < r) { take[p] = 1; out.push_back(p); for (int x : lp[p]) if (!on[x]) front.push_back(x); }
    }
    for (int p : out) in[p] = 0;
    bool want = u <= 5 || below(2);
    int res = 0;
    if (want) { res = solve(u - 5, capn); tot += nodes; if (res < 0) capped++; }
    if (res == 1) strict++;
    else { res = solve(u, capn / 4 + 50); tot += nodes; if (res < 0) capped++; }
    if (res == 1) { for (int i : sol) in[P.id[i]] = 1; moved++; }
    else for (int p : out) in[p] = 1;
    u = covered(cov); hist[u]++;
    if (u < bestu) { bestu = u; printf("%.1f s: %d uncovered (step %ld)\n", now() - t0, u, it); fflush(stdout); }
    if (now() - tp > 10) { tp = now(); printf("  %.0f s: %ld steps, %ld moves, %ld better, %ld capped, %.1fM nodes, now %d best %d, at 5: %d, at 10: %d\n", now() - t0, it, moved, strict, capped, tot / 1e6, u, bestu, hist[5], V > 10 ? hist[10] : 0); fflush(stdout); }
  }
  if (u == 0) { printf("FOUND"); for (int q = 0; q < L; q++) if (in[q]) printf(" %d", q); printf("\n"); }
  printf("end: %.1f s, %ld steps, best %d\n", now() - t0, it, bestu);
}
