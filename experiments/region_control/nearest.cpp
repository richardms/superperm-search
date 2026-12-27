// Steps shared between a string and every string of a list, under every relabelling (issue 191).
//
// A step is a pair of permutations next to each other in order of first occurrence. For each query string this
// prints the most steps it shares with any list string under any relabelling of the symbols, and (with a threshold
// T) every (list line, relabelling) pair that shares at least T steps, for `region_cover.py pairs`. The list should hold
// every string in both reading directions. Relabelling r maps symbol x (0-based) to the r-th permutation of
// 0..n-1 in lexicographic order, applied to the query.
//
// Build:  g++ -O3 -march=native -o nearest nearest.cpp
// Run:    nearest N LIST.txt QUERIES.txt [T]
// Output: "pair QUERY LINE RELABELLING SHARED" for every pair at T or more, then per query
//         "best QUERY LENGTH SHARED STEPS LINE RELABELLING".
#include <algorithm>
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <map>
#include <string>
#include <vector>
using namespace std;

static int n, N;
static vector<vector<int>> perms;
static map<vector<int>, int> idx;

static vector<int> order_of(const string& s) {
    vector<int> seen(N, 0), ord;
    for (size_t i = 0; i + n <= s.size(); i++) {
        vector<int> w(n);
        bool ok = true;
        int mask = 0;
        for (int j = 0; j < n; j++) {
            w[j] = s[i + j] - '1';
            if (w[j] < 0 || w[j] >= n || (mask >> w[j] & 1)) { ok = false; break; }
            mask |= 1 << w[j];
        }
        if (!ok) continue;
        int k = idx[w];
        if (!seen[k]) { seen[k] = 1; ord.push_back(k); }
    }
    return ord;
}

int main(int argc, char** argv) {
    if (argc < 4) { fprintf(stderr, "nearest N LIST QUERIES [T]\n"); return 2; }
    n = atoi(argv[1]);
    int T = argc > 4 ? atoi(argv[4]) : 1 << 30;
    vector<int> p(n);
    for (int i = 0; i < n; i++) p[i] = i;
    do { idx[p] = perms.size(); perms.push_back(p); } while (next_permutation(p.begin(), p.end()));
    N = perms.size();
    vector<vector<int>> rel(N, vector<int>(N));
    for (int r = 0; r < N; r++)
        for (int q = 0; q < N; q++) {
            vector<int> w(n);
            for (int j = 0; j < n; j++) w[j] = perms[r][perms[q][j]];
            rel[r][q] = idx[w];
        }
    vector<vector<int>> succ;
    {
        ifstream f(argv[2]);
        if (!f) { fprintf(stderr, "cannot read %s\n", argv[2]); return 1; }
        string line;
        while (getline(f, line)) {
            if (line.size() < (size_t)n) continue;
            vector<int> o = order_of(line);
            if ((int)o.size() != N) { fprintf(stderr, "a list line is no superpermutation\n"); return 1; }
            vector<int> sc(N, -1);
            for (int i = 0; i + 1 < N; i++) sc[o[i]] = o[i + 1];
            succ.push_back(sc);
        }
        if (f.bad()) { fprintf(stderr, "error reading %s\n", argv[2]); return 1; }
        if (succ.empty()) { fprintf(stderr, "no string in %s\n", argv[2]); return 1; }
    }
    ifstream q(argv[3]);
    if (!q) { fprintf(stderr, "cannot read %s\n", argv[3]); return 1; }
    string line;
    int qi = 0;
    while (getline(q, line)) {
        if (line.size() < (size_t)n) continue;
        vector<int> o = order_of(line);
        if ((int)o.size() != N) { fprintf(stderr, "a query is no superpermutation\n"); return 1; }
        int best = -1, bl = -1, br = -1;
        for (size_t t = 0; t < succ.size(); t++) {
            const vector<int>& sc = succ[t];
            for (int r = 0; r < N; r++) {
                const vector<int>& R = rel[r];
                int c = 0;
                for (int i = 0; i + 1 < N; i++) c += sc[R[o[i]]] == R[o[i + 1]];
                if (c > best) { best = c; bl = (int)t; br = r; }
                if (c >= T) printf("pair %d %zu %d %d\n", qi, t, r, c);
            }
        }
        printf("best %d %zu %d %d %d %d\n", qi, line.size(), best, N - 1, bl, br);
        fflush(stdout);
        qi++;
    }
    if (q.bad()) { fprintf(stderr, "error reading %s\n", argv[3]); return 1; }
    return 0;
}
