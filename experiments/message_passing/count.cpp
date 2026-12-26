// Count every finish of a main path exactly (each set of loops once), for the check of estimate.cpp at n = 6.
// Issue 130.  Own code.
//
// Build:  g++ -O3 -march=native -std=c++17 -o count count.cpp
// Run:    count CAP < PROBLEMS        (PROBLEMS as for estimate.cpp)
// Output, one line each: NAME, loops to place, finishes, nodes, 1 if the count stopped at CAP nodes (then a lower bound).
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <vector>
using namespace std;
static int V, L, R; static vector<int> lab, st; static vector<vector<int>> lp, ve; static long nodes, cap; static double found; static int parts;
static vector<int> uf, sz; static int fnd(int x) { while (uf[x] != x) x = uf[x]; return x; }
static bool ok(int l) { if (st[l]) return false; int c[8]; for (int k = 0; k < R; k++) { c[k] = fnd(lp[l][k]); for (int j = 0; j < k; j++) if (c[j] == c[k]) return false; } return true; }
static int root;
static void rec() {
  if (nodes > cap) return;
  if (parts == 0) { found++; return; }
  nodes++;
  // the single vertex with the fewest loops left (a vertex that is a part of its own); if none, any other part
  int bc = 1 << 30; vector<int> bo; vector<vector<int>> of(V);
  for (int l = 0; l < L; l++) if (ok(l)) for (int x : lp[l]) of[fnd(x)].push_back(l);
  for (int v = 0; v < V; v++) if (fnd(v) == v && v != fnd(root) && (int)of[v].size() < bc) { bc = of[v].size(); bo = of[v]; }
  if (!bc) return;
  vector<int> banned;
  for (int l : bo) {
    if (!ok(l)) { continue; }
    st[l] = 1; vector<int> undo;                                   // joined
    int a = fnd(lp[l][0]);
    for (int k = 1; k < R; k++) { int b = fnd(lp[l][k]); if (sz[a] < sz[b]) swap(a, b); uf[b] = a; sz[a] += sz[b]; undo.push_back(b); }
    parts -= R - 1; rec(); parts += R - 1;
    for (int k = (int)undo.size() - 1; k >= 0; k--) { int b = undo[k]; sz[uf[b]] -= sz[b]; uf[b] = b; }
    st[l] = 2; banned.push_back(l);
  }
  for (int l : banned) st[l] = 0;
}
int main(int argc, char** argv) {
  cap = atol(argv[1]); static char name[4096];
  while (scanf("%4095s %d %d %d", name, &V, &L, &R) == 4) {
    vector<int> on(V); for (int& x : on) if (scanf("%d", &x) != 1) return 1;
    lp.assign(L, vector<int>(R)); for (auto& l : lp) for (int& x : l) if (scanf("%d", &x) != 1) return 1;
    uf.resize(V); sz.assign(V, 1); root = -1; parts = 0;
    for (int v = 0; v < V; v++) { uf[v] = v; if (on[v]) { if (root < 0) root = v; else { uf[v] = root; sz[root]++; } } else parts++; }
    st.assign(L, 0); nodes = 0; found = 0; rec();
    printf("%s %d %.0f %ld %d\n", name, parts / (R - 1), found, nodes, nodes > cap); fflush(stdout);
  }
}
