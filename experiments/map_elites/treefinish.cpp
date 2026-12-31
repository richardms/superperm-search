// Every option hangs one loop from one class and brings five new classes.
// Prefer the seed's loops, allowing all others. No learned or heuristic pruning.
#include <algorithm>
#include <array>
#include <cassert>
#include <fstream>
#include <iostream>
#include <numeric>
#include <vector>
#include <sstream>
#include <string>
using namespace std;
constexpr int N = 720, L = 840;
int members[L][6], parent0[N], available[N], kill[L * 6], optCount;
bool onset[N], ban[L], preferred[L];
int hint[L];
vector<int> cover[N], chosen;
long long nodes, cap;
struct Option {
    int q, anchor, add[5];
};
Option options[L * 6];

vector<int> path, goalPath;
bool replay = false;
int dfs(int left) {
    if (left == 0)
        return 1;
    int goal = -1, m = 10000;
    for (int i = 0; i < N; i++)
        if (!onset[i] && parent0[i] == -1 && available[i] < m) {
            goal = i;
            m = available[i];
            if (!m)
                return 0;
        }
    assert(goal != -1);
    for (int h : cover[goal]) {
        if (kill[h])
            continue;
        if (replay) {
            if (h != goalPath.at(path.size()))
                continue;
            if (path.size() + 1 == goalPath.size())
                replay = false;
        }
        if (!replay && nodes >= cap) {
            path.push_back(h);
            return -1;
        }
        if (!replay)
            ++nodes;
        const auto &o = options[h];
        int x = o.anchor;
        while (parent0[x] != -1)
            x = parent0[x];
        if (find(o.add, o.add + 5, x) != o.add + 5)
            continue;
        path.push_back(h);
        chosen.push_back(o.q);
        for (int a : o.add) {
            assert(parent0[a] == -1 && !onset[a]);
            parent0[a] = o.anchor;
            for (int t : cover[a])
                if (kill[t]++ == 0)
                    for (int b : options[t].add)
                        --available[b];
        }
        int result = dfs(left - 5);
        if (result != 0)
            return result;
        for (int a : o.add) {
            parent0[a] = -1;
            for (int t : cover[a])
                if (--kill[t] == 0)
                    for (int b : options[t].add)
                        ++available[b];
        }
        chosen.pop_back();
        path.pop_back();
    }
    return 0;
}

int solve(int n) {
    nodes = 0;
    chosen.clear();
    optCount = 0;
    for (int i = 0; i < N; i++) {
        cover[i].clear();
        parent0[i] = -1;
    }
    if ((N - n) % 5)
        return 0;
    for (int want : {2, 1, 0})
        for (int q = 0; q < L; q++)
            if (!ban[q]) {
                int hits = 0;
                for (int x : members[q])
                    hits += onset[x];
                if (hits > 1)
                    continue;
                for (int x : members[q])
                    if (!hits || onset[x]) {
                        int rank = (hint[q] == x) ? 2 : int(preferred[q]);
                        if (rank != want)
                            continue;
                        auto &o = options[optCount];
                        o.anchor = x;
                        o.q = q;
                        int k = 0;
                        for (int a : members[q])
                            if (x != a) {
                                o.add[k++] = a;
                                cover[a].push_back(optCount);
                            }
                        assert(k == 5);
                        kill[optCount++] = 0;
                    }
            }
    for (int i = 0; i < N; i++)
        available[i] = int(cover[i].size());
    return dfs(N - n);
}

int main() {
    ifstream inc("graph.txt");
    for (auto &row : members)
        for (auto &c : row)
            if (!(inc >> c) || c < 0 || c >= N)
                return 2;
    int n, m, b;
    string cursor;
    while (cin >> cap >> cursor >> n >> m >> b) {
        assert(cap > 0);
        fill_n(onset, N, false);
        fill_n(ban, L, false);
        fill_n(preferred, L, false);
        fill_n(hint, L, -1);
        for (int j = 0, x; j < n; j++) {
            cin >> x;
            assert(x >= 0 && x < N && !onset[x]);
            onset[x] = true;
        }
        for (int j = 0, x; j < m; j++) {
            cin >> x;
            assert(x >= 0 && x < L);
            ban[x] = true;
        }
        for (int j = 0, x; j < b; j++) {
            cin >> x;
            assert(x >= 0 && x < L);
            preferred[x] = true;
        }
        // Propagate attachment hints through the preferred forest. These
        // change traversal order only. solve() still includes every option.
        bool reached[N];
        copy_n(onset, N, reached);
        for (bool progress = true; progress;) {
            progress = false;
            for (int j = 0; j < L; j++)
                if (preferred[j] && !ban[j] && hint[j] < 0) {
                    int cnt = 0, at = -1;
                    for (int x : members[j])
                        if (reached[x]) {
                            ++cnt;
                            at = x;
                        }
                    if (cnt == 1) {
                        hint[j] = at;
                        progress = true;
                        for (int x : members[j])
                            reached[x] = true;
                    }
                }
        }
        assert(cin);
        path.clear();
        goalPath.clear();
        replace(cursor.begin(), cursor.end(), ',', ' ');
        istringstream s(cursor);
        int q;
        while (s >> q)
            goalPath.push_back(q);
        replay = !goalPath.empty();
        int status = solve(n);
        assert(!replay);
        cout << status << " " << nodes;
        if (status == -1) {
            assert(!path.empty());
            for (size_t z = 0; z < path.size(); z++)
                cout << (z ? "," : " ") << path[z];
        } else if (status == 1)
            for (int x : chosen)
                cout << " " << x;
        cout << endl;
    }
}
