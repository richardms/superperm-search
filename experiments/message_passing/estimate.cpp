// Belief propagation for "every 1-cycle off the main path is brought by exactly one loop": the logarithm of the number
// of near-finishes that leave u 1-cycles out, by the Bethe free energy.  Issue 130.  Own code.
//
// Build:  g++ -O3 -march=native -std=c++17 -o estimate estimate.cpp
// Run:    estimate ITER DAMP STEP LAST [all] < PROBLEMS
//   PROBLEMS  for each main path "NAME V L R", V flags (1 = on the path), L rows of R 1-cycles (mp_problem.py many).
//   A left-out 1-cycle weighs e^-b, b = STEP, 2 STEP, ... LAST.  For each b: F = log of the weighted sum, u = mean
//   number left out, S(u) = F + u b = log of the number of near-finishes that leave out u.  ITER sweeps at most,
//   DAMP: weight of the old message.  The scan stops at the first b where the messages no longer settle (bad 1).
// Output, one line each: NAME, loops to place, usable loops, loops that meet the path, cross (the u where S falls
//   below 0, -1 if it does not in the settled part), end b, u, S (the last settled point), sweeps, bad.
//   With `all` every point of the scan is printed too.
// Settings of issue 130: estimate 3000 0.6 0.5 9.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <string>
#include <vector>
using namespace std;
int main(int argc, char** argv) {
  int iters = atoi(argv[1]); double damp = atof(argv[2]), step = atof(argv[3]), last = atof(argv[4]); bool all = argc > 5;
  char name[4096]; int V, L, R;
  while (scanf("%4095s %d %d %d", name, &V, &L, &R) == 4) {
    vector<int> on(V); for (auto& x : on) if (scanf("%d", &x) != 1) return 1;
    vector<vector<int>> lp(L, vector<int>(R)); for (auto& l : lp) for (int& x : l) if (scanf("%d", &x) != 1) return 1;
    vector<vector<int>> ve(V); vector<int> A(L, -1);
    for (int l = 0; l < L; l++) for (int k = 0; k < R; k++) { int x = lp[l][k]; if (on[x]) A[l] = k; else ve[x].push_back(l * R + k); }
    int U = 0; vector<int> order; for (int v = 0; v < V; v++) if (!on[v]) { U++; order.push_back(v); }
    vector<double> m(R * L, 1.0), r(R * L, 0); srand48(1); for (int v : order) for (int e : ve[v]) m[e] = exp(0.02 * (drand48() - 0.5)) / 5;
    auto calc = [&](int e) {
      int l = e / R, k = e - R * l; double* M = &m[R * l];
      if (A[l] >= 0) { double W = 1; for (int j = 0; j < R; j++) if (j != k && j != A[l]) W *= M[j]; return W; }
      double W = 1, s = 0; for (int j = 0; j < R; j++) if (j != k) { W *= M[j]; s += 1 / M[j]; }
      return W * s / (1 + W);
    };
    double pu = -1, pS = 0, cross = -1, Send = 0, uend = 0, lend = 0; int tot = 0, bad = 0;
    for (double b = step; b <= last + 1e-9; b += step) {
      double eps = exp(-b), diff = 1; int it = 0;
      for (; it < iters && diff > 1e-5; it++) {
        diff = 0; for (int i = U - 1; i > 0; i--) swap(order[i], order[lrand48() % (i + 1)]);
        for (int v : order) { double s = eps; for (int e : ve[v]) s += r[e] = calc(e);
          for (int e : ve[v]) { double o = 1 / m[e], x = max(s - r[e], eps), y = damp * o + (1 - damp) * x; diff = max(diff, fabs(y - o) / (y + o)); m[e] = 1 / y; } }
      }
      tot += it; for (int e = 0; e < R * L; e++) if (!on[lp[e / R][e % R]]) r[e] = calc(e);
      double F = 0, u = 0;
      for (int v = 0; v < V; v++) if (!on[v]) { double s = 0, lq = 0; for (int e : ve[v]) { s += r[e]; lq -= log1p(r[e]); } F += log(s + eps) + lq; u += eps / (eps + s); }
      for (int l = 0; l < L; l++) { double* M = &m[R * l]; double W = 1, ln = 0; for (int k = 0; k < R; k++) if (k != A[l]) { W *= M[k]; ln += log1p(M[k]); }
        double z = 1; if (A[l] >= 0) z += W; else for (int k = 0; k < R; k++) z += W / M[k]; F += log(z) - ln; }
      for (int l = 0; l < L; l++) for (int k = 0; k < R; k++) if (k != A[l]) { int e = R * l + k; F -= log((r[e] * m[e] + 1) / ((1 + r[e]) * (1 + m[e]))); }
      double S = F + u * b;
      if (all) printf("   b %.2f u %.2f S %.2f F %.2f it %d diff %.0e\n", b, u, S, F, it, diff);
      if (diff > 1e-3) { bad++; break; }                      // no longer settles: the last settled point is what we know
      if (cross < 0 && S < 0 && pu >= 0) cross = u + (pu - u) * (0 - S) / (pS - S);
      pu = u; pS = S; Send = S; uend = u; lend = b;
      if (cross >= 0) break;
    }
    printf("%s %d %d %d cross %.2f end b %.2f u %.3f S %.2f it %d bad %d\n", name, U / (R - 1), L, (int)count_if(A.begin(), A.end(), [](int a) { return a >= 0; }), cross, lend, uend, Send, tot, bad); fflush(stdout);
  }
}
