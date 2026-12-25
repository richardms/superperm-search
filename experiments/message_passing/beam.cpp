// Finish a main path with a population of partial finishes (beam search), each scored by the number of ways to
// complete it that belief propagation estimates (Bethe free energy).  Issue 130.  Own code.
//
// Build:  g++ -O3 -march=native -ffast-math -std=c++17 -o beam beam.cpp
// Run:    beam PROBLEM SEED POP B SWEEPS NOISE KIDS [EXACT_AT CAP]
//   PROBLEM  "V L", then V flags (1 = 1-cycle on the main path), then L rows of six 1-cycles (the usable loops);
//            written by mp_problem.py beam.
//   POP      partial finishes kept at each step;  B  price of a 1-cycle left out (weight e^-B);  SWEEPS  message
//            sweeps for each new partial finish;  NOISE  Gumbel noise added to the score when ranking;  KIDS  most
//            children of a partial finish (the likeliest loops for the part chosen; the later ones do without the
//            earlier ones).  EXACT_AT: with this many loops or fewer left, finish each partial finish by exact search
//            (at most CAP nodes each) instead.
// Output: progress lines; "FOUND" and the numbers of the rows of PROBLEM used (mp_string.py makes the string).
// Options in the environment:
//   BEST=FILE    write the loops of the partial finish that leaves fewest 1-cycles out
//   DEAD=K       drop partial finishes with more than K parts that no usable loop can reach (default: keep all)
//   FAILFIRST=1  branch on the part with the fewest usable loops (default: the part whose likeliest loop is likeliest)
//   BYPART=1     keep one partial finish per partition of the 1-cycles into parts (and no do-without rule)
//   KNOWN=FILE   finishes known beforehand ("N", then N lines of row numbers): report at every step how many kept
//                partial finishes lead to one of them; STOPLOST=1 stops when none does; SHOW=K prints the options of
//                the first K steps while only one partial finish is kept
// The run of 25 Dec 2026 that finished 66666: beam PROBLEM 1 2000 5 10 1 5 (314 s).
#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <unordered_set>
#include <vector>
using namespace std;
typedef uint64_t u64; static u64 rs[2];
static inline u64 rnd() { u64 a = rs[0], b = rs[1]; rs[0] = b; a ^= a << 23; rs[1] = a ^ b ^ (a >> 17) ^ (b >> 26); return rs[1] + b; }
static inline double uni() { return ((rnd() >> 11) + 0.5) * 0x1.0p-53; }
static double now() { return chrono::duration<double>(chrono::steady_clock::now().time_since_epoch()).count(); }
static int V, L; static vector<int> on; static vector<array<int, 6>> lp; static double B; static u64 zob[1024];
struct State { uint16_t comp[720]; uint8_t st[840]; float m[840 * 6]; float F; float key; u64 h; int placed; };   // st: 0 free, 1 used, 2 out
static int rootLab;
// work arrays
static int CC[840][6], AA[840]; static int alive[840], nal; static int cstart[722], cedge[840 * 6], csize[720], clabel[720], nc, cid[720];
static int deadParts;
static double bp(State& s, int sweeps, bool pick, vector<pair<float, int>>* opts) {
  nal = 0; memset(csize, 0, sizeof csize); for (int v = 0; v < V; v++) csize[s.comp[v]]++;
  nc = 0; for (int v = 0; v < V; v++) if (csize[v] && v != rootLab) { cid[v] = nc; clabel[nc++] = v; } cid[rootLab] = -1;
  static int deg[722]; memset(deg, 0, sizeof deg);
  for (int l = 0; l < L; l++) if (!s.st[l]) {
    bool bad = false; AA[l] = -1;
    for (int k = 0; k < 6; k++) { CC[l][k] = cid[s.comp[lp[l][k]]]; if (CC[l][k] < 0) { if (AA[l] >= 0) bad = true; AA[l] = k; } for (int j = 0; j < k; j++) if (CC[l][j] == CC[l][k]) bad = true; }
    if (bad) { s.st[l] = 2; continue; }
    alive[nal++] = l; for (int k = 0; k < 6; k++) if (CC[l][k] >= 0) deg[CC[l][k]]++;
  }
  deadParts = 0; for (int c = 0; c < nc; c++) deadParts += deg[c] == 0;
  cstart[0] = 0; for (int c = 0; c < nc; c++) cstart[c + 1] = cstart[c] + deg[c]; static int fill[722]; memcpy(fill, cstart, sizeof(int) * nc);
  for (int a = 0; a < nal; a++) { int l = alive[a]; for (int k = 0; k < 6; k++) if (CC[l][k] >= 0) cedge[fill[CC[l][k]]++] = 6 * l + k; }
  float* m = s.m; static double eps1[64]; for (int i = 0; i < 64; i++) eps1[i] = exp(-B * min(i, 8));
  auto calc = [&](int e) {
    int l = e / 6, k = e - 6 * l, a = AA[l]; const float* q = m + 6 * l;
    if (a >= 0) { double W = 1; for (int j = 0; j < 6; j++) if (j != k && j != a) W *= q[j]; return W; }
    double W = 1, t = 0; for (int j = 0; j < 6; j++) if (j != k) { W *= q[j]; t += 1.0 / q[j]; }
    return W * t / (1 + W);
  };
  static double r[840 * 6];
  for (int it = 0; it < sweeps; it++) {
    double diff = 0;
    for (int i = 0; i < nc; i++) { int c = (it & 1) ? nc - 1 - i : i; double ep = eps1[min(csize[clabel[c]], 63)], t = ep; for (int a = cstart[c]; a < cstart[c + 1]; a++) t += r[a] = calc(cedge[a]);
      for (int a = cstart[c]; a < cstart[c + 1]; a++) { int e = cedge[a]; double o = 1.0 / m[e], x = max(t - r[a], ep), y = min(max(0.3 * o + 0.7 * x, 1e-7), 1e7); diff = max(diff, fabs(y - o) / (y + o)); m[e] = 1 / y; } }
    if (diff < 3e-3) break;
  }
  double F = 0;
  for (int c = 0; c < nc; c++) { double t = 0, lq = 0; for (int a = cstart[c]; a < cstart[c + 1]; a++) { int e = cedge[a]; double x = calc(e); t += x; lq -= log1p(x); F -= log((x * m[e] + 1) / ((1 + x) * (1 + m[e]))); } F += log(t + eps1[min(csize[clabel[c]], 63)]) + lq; }
  static float used[840];
  for (int a = 0; a < nal; a++) { int l = alive[a]; const float* q = m + 6 * l; double W = 1, ln = 0; for (int k = 0; k < 6; k++) if (k != AA[l]) { W *= q[k]; ln += log1p(q[k]); }
    double z = 1; if (AA[l] >= 0) z += W; else for (int k = 0; k < 6; k++) z += W / q[k]; F += log(z) - ln; used[l] = (z - 1) / z; }
  if (pick) {                                                  // the part whose surest loop is the surest of all
    opts->clear(); double best = -1; int bc = -1;
    static int failFirst = getenv("FAILFIRST") ? 1 : 0;
    for (int c = 0; c < nc; c++) { if (cstart[c] == cstart[c + 1]) continue; double mx = 0, sum = 0; for (int a = cstart[c]; a < cstart[c + 1]; a++) { double x = used[cedge[a] / 6]; mx = max(mx, x); sum += x; } if (cstart[c + 1] - cstart[c] == 1) mx = 2; mx += 1e-3 * uni(); if (failFirst) mx = 1000.0 / (cstart[c + 1] - cstart[c]) + mx * 1e-3; if (mx > best) best = mx, bc = c; }
    if (bc >= 0) for (int a = cstart[bc]; a < cstart[bc + 1]; a++) opts->push_back({used[cedge[a] / 6], cedge[a] / 6});
    sort(opts->rbegin(), opts->rend());
  }
  return F;
}
static long xnodes, xcap; static vector<int> xsol;
// exact: join every part to the root with the free loops; comp labels in lab (changed in place, undone)
static int xrec(uint16_t* lab, uint8_t* st, int parts) {
  if (parts == 0) return 1;
  if (++xnodes > xcap) return -1;
  static int cnt[720]; memset(cnt, 0, sizeof cnt);
  vector<int> fr; fr.reserve(L);
  for (int l = 0; l < L; l++) if (!st[l]) { bool bad = false; int c[6]; for (int k = 0; k < 6 && !bad; k++) { c[k] = lab[lp[l][k]]; for (int j = 0; j < k; j++) if (c[j] == c[k]) { bad = true; break; } } if (!bad) { fr.push_back(l); for (int k = 0; k < 6; k++) cnt[c[k]]++; } }
  int best = -1, bc = 1 << 30; static bool isPart[720]; memset(isPart, 0, sizeof isPart); for (int v = 0; v < V; v++) isPart[lab[v]] = true;
  for (int c = 0; c < V; c++) if (isPart[c] && c != rootLab && cnt[c] < bc) { bc = cnt[c]; best = c; }
  if (bc == 0) return 0;
  vector<int> opt; for (int l : fr) for (int k = 0; k < 6; k++) if (lab[lp[l][k]] == best) { opt.push_back(l); break; }
  for (int i = (int)opt.size() - 1; i > 0; i--) swap(opt[i], opt[rnd() % (i + 1)]);
  int res = 0; vector<int> banned;
  for (int l : opt) {
    uint16_t save[720]; memcpy(save, lab, sizeof save);
    int to = lab[lp[l][0]]; for (int k = 0; k < 6; k++) if (lab[lp[l][k]] == rootLab) to = rootLab;
    bool is[720] = {0}; for (int k = 0; k < 6; k++) is[lab[lp[l][k]]] = true; for (int v = 0; v < V; v++) if (is[lab[v]]) lab[v] = to;
    st[l] = 1; int r = xrec(lab, st, parts - 5); memcpy(lab, save, sizeof save);
    if (r == 1) { xsol.push_back(l); res = 1; break; }
    st[l] = 2; banned.push_back(l);
    if (r < 0) { res = -1; break; }
  }
  for (int l : banned) st[l] = 0;
  if (res != 1) for (int l : opt) if (st[l] == 1) st[l] = 0;
  return res;
}
static u64 zob2[720];
static u64 parthash(const State& s) {                         // the partition of the 1-cycles into parts, whatever loops made it
  static int low[720]; for (int v = 0; v < 720; v++) low[v] = 1 << 30;
  for (int v = 0; v < V; v++) low[s.comp[v]] = min(low[s.comp[v]], v);
  u64 h = 0; for (int v = 0; v < V; v++) h += zob2[v] * (u64)(2 * low[s.comp[v]] + 1); return h;
}
static void join(State& s, int l) {
  int lab = s.comp[lp[l][0]]; bool r = false; for (int k = 0; k < 6; k++) if (s.comp[lp[l][k]] == rootLab) r = true; if (r) lab = rootLab;
  bool is[720] = {0}; for (int k = 0; k < 6; k++) is[s.comp[lp[l][k]]] = true;
  for (int v = 0; v < V; v++) if (is[s.comp[v]]) s.comp[v] = lab;
  s.st[l] = 1; s.h ^= zob[l]; s.placed++;
}
int main(int argc, char** argv) {
  FILE* f = fopen(argv[1], "r"); if (!f || fscanf(f, "%d %d", &V, &L) != 2) return 1;
  on.resize(V); for (auto& x : on) if (fscanf(f, "%d", &x) != 1) return 1;
  lp.resize(L); for (auto& l : lp) for (int& x : l) if (fscanf(f, "%d", &x) != 1) return 1;
  rs[0] = atoi(argv[2]) * 7919 + 13; rs[1] = 0x9E3779B97F4A7C15ull; for (int i = 0; i < 20; i++) rnd(); for (auto& z : zob) z = rnd();
  for (int v = 0; v < 720; v++) { u64 x = 0x9E3779B97F4A7C15ull * (v + 1); x ^= x >> 31; x *= 0xBF58476D1CE4E5B9ull; x ^= x >> 29; zob2[v] = x | 1; }
  int exactAt = argc > 8 ? atoi(argv[8]) : 0; xcap = argc > 9 ? atol(argv[9]) : 100000; long xtries = 0, xopen = 0;
  int byPart = getenv("BYPART") ? 1 : 0;
  int allowDead = getenv("DEAD") ? atoi(getenv("DEAD")) : 1 << 30; long killed = 0;
  int pop = atoi(argv[3]); B = atof(argv[4]); int sweeps = atoi(argv[5]); double noise = atof(argv[6]); int kids = atoi(argv[7]);
  int U = 0; rootLab = -1;
  for (int v = 0; v < V; v++) U += !on[v]; int Uk = U; U = 0;
  vector<vector<char>> known; if (getenv("KNOWN")) { FILE* g = fopen(getenv("KNOWN"), "r"); int nk; if (fscanf(g, "%d", &nk) != 1) return 1; known.assign(nk, vector<char>(L, 0)); for (int a = 0; a < nk; a++) for (int b = 0; b < Uk / 5; b++) { int q; if (fscanf(g, "%d", &q) != 1) return 1; known[a][q] = 1; } fclose(g); }
  auto consistent = [&](const State& s) { int c = 0; for (auto& kf : known) { bool ok = true; for (int l = 0; l < L && ok; l++) if ((s.st[l] == 1 && !kf[l]) || (s.st[l] == 2 && kf[l])) ok = false; c += ok; } return c; }; for (int v = 0; v < V; v++) { U += !on[v]; if (on[v] && rootLab < 0) rootLab = v; }
  State s0; memset(&s0, 0, sizeof s0); for (int v = 0; v < V; v++) s0.comp[v] = on[v] ? rootLab : v; for (auto& x : s0.m) x = 0.2f * (float)exp(0.1 * (uni() - 0.5));
  s0.h = 1; vector<pair<float, int>> op; s0.F = bp(s0, 300, false, nullptr); printf("start: %d loops to place, F %.2f\n", U / 5, s0.F); fflush(stdout);
  vector<State> cur(1, s0), next; int bestLeft = 1 << 30; double t0 = now(); long evals = 0;
  for (int lev = 0; !cur.empty(); lev++) {
    next.clear(); unordered_set<u64> seen; double mean = 0;
    for (State& s : cur) {
      int leftHere = (U - 5 * s.placed) / 5;
      if (exactAt > 0 && leftHere <= exactAt) {
        State t = s; xnodes = 0; xsol.clear(); for (int l = 0; l < L; l++) if (t.st[l] == 2) t.st[l] = 0;
        int r = xrec(t.comp, t.st, U - 5 * s.placed); xtries++; xopen += r < 0;
        if (r == 1) { printf("FOUND (exact from %d loops left, %ld nodes, level %d, %.0f s)", leftHere, xnodes, lev, now() - t0); for (int l = 0; l < L; l++) if (s.st[l] == 1) printf(" %d", l); for (int l : xsol) printf(" %d", l); printf("\n"); return 0; }
        continue;
      }
      s.F = bp(s, 4, true, &op); evals++;
      if (op.empty()) { int left = U - 5 * s.placed; if (left < bestLeft) { bestLeft = left; printf("  level %d: left %d (%.0f s)\n", lev, left, now() - t0); if (getenv("BEST")) { FILE* g = fopen(getenv("BEST"), "w"); for (int l = 0; l < L; l++) if (s.st[l] == 1) fprintf(g, "%d\n", l); fclose(g); } if (!left) { printf("FOUND"); for (int l = 0; l < L; l++) if (s.st[l] == 1) printf(" %d", l); printf("\n"); return 0; } } continue; }
      State b = s; double top = op[0].first; int n = 0;
      if (getenv("SHOW") && lev < atoi(getenv("SHOW")) && cur.size() == 1) { printf("    level %d options:", lev); for (auto& o : op) { int c = 0; for (auto& kf : known) c += kf[o.second]; printf(" [loop %d p %.3f in %d known]", o.second, o.first, c); } printf("\n"); }
      for (auto& o : op) { if (n >= kids || (n && o.first < (getenv("FAILFIRST") ? -1.0 : 0.03) * top)) break;
        State c = b; join(c, o.second); n++;
        if (seen.insert(byPart ? parthash(c) : c.h).second) { c.F = bp(c, sweeps, false, nullptr); evals++; if (deadParts > allowDead) { killed++; } else { c.key = c.F - noise * log(-log(uni())); next.push_back(c); } }
        if (!byPart) b.st[o.second] = 2;                       // the later ones do without it (not needed when the partition is the state)
      }
    }
    if (next.empty()) break;
    if (!known.empty()) {
      int alive = 0, most = 0, kept = 0; for (State& c : next) { int k = consistent(c); alive += k > 0; most = max(most, k); }
      float cut = -1e30f; if ((int)next.size() > pop) { vector<float> k2; for (auto& c : next) k2.push_back(c.key); nth_element(k2.begin(), k2.begin() + pop - 1, k2.end(), greater<float>()); cut = k2[pop - 1]; }
      for (State& c : next) if (c.key >= cut && consistent(c) > 0) kept++;
      printf("    level %d: %zu children, %d consistent with a known finish (most %d), %d of them kept\n", lev + 1, next.size(), alive, most, kept); fflush(stdout);
      if (kept == 0 && getenv("STOPLOST")) return 0; }
    if ((int)next.size() > pop) { nth_element(next.begin(), next.begin() + pop, next.end(), [](const State& a, const State& b) { return a.key > b.key; }); next.resize(pop); }
    swap(cur, next); float lo = 1e9, hi = -1e9; for (State& s : cur) lo = min(lo, s.F), hi = max(hi, s.F), mean += s.F / cur.size();
    if (lev % 10 == 9) { printf("  level %d: %zu, F %.1f .. %.1f, mean %.1f (%.0f s, %ld evals, %ld dead)\n", lev + 1, cur.size(), lo, hi, mean, now() - t0, evals, killed); fflush(stdout); }
  }
  printf("end: best left %d, %.0f s, %ld evals, %ld exact tries (%ld cut)\n", bestLeft, now() - t0, evals, xtries, xopen);
}
