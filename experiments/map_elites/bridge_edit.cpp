#include "bridge_trace.hpp"

namespace attachment {
void printGroups(const Partition &v) {
    for (int i = 0; i < C; ++i)
        if (v[i] != C)
            cout << " " << i << "," << v[i];
    cout << '\n';
}
void describe(const string &z, const Stall &a) {
    assert(has(472,352) && has(670,352) && has(670,348) && has(468,348));
    assert(has(468,660) && has(712,660) && has(712,664) && has(472,664));
    Board b;
    assert(b.replay({0,z}));
    for (int q : {795,472,670,468,712})
        for (int c : arcs[q])
            assert(!b.mark[c]);
    // Remove one of the three closing links and insert the bridge.
    // With the old cycle included, try every loop for the remaining slot,
    // even those colliding with the current main. A forest has one component
    // per main ring. Each must receive exactly one contact.
    cout << "T " << show(z) << " " << a.chosen.size();
    for (int drop : linksToCut) {
        State u = emptyForest();
        for (int q : a.chosen)
            if (q != drop) {
                assert(q < Q && u.fits(q));
                u.add(q);
            }
        assert(u.fits(a.bridge));
        u.add(a.bridge);
        assert(u.fits(a.cycle));
        u.add(a.cycle);
        assert(u.left == b.count + 5);
        int count = 0, connects = 0, least = C;
        vector<int> minimizers;
        int degree[C + 1] = {}, missing = 0;
        for (int c = 0; c < C; ++c)
            if (b.mark[c])
                ++degree[u.findRoot(c)];
        for (int c = 0; c < C; ++c)
            missing += u.findRoot(c) == c && !degree[c];
        for (int q = 0; q < Q; ++q)
            if (u.fits(q)) {
                ++count;
                int miss = missing, hits = 0;
                bool join = false;
                for (int c : arcs[q]) {
                    int v = degree[u.findRoot(c)];
                    miss -= !v;
                    hits += v;
                    join |= has(a.six,c);
                }
                miss += !hits;
                if (join)
                    ++connects;
                if (miss < least)
                    minimizers.clear();
                least = min(least, miss);
                if (miss == least)
                    minimizers.push_back(q);
            }
        if (drop == 468)
            assert(least == 2 && minimizers == vector<int>{348});
        cout << " " << count << " " << connects << " " << least;
    }
    printGroups(partitionOf(a.forest));
}

int visits, feasible, geometry;
set<Partition> arrangements;
void observe(const State &st, const vector<int> &) {
    if (st.left != 34 || !st.t)
        return;
    ++visits;
    arrangements.insert(partitionOf(st));
    bitset<POOL> allowed;
    for (int p : tracking->active)
        allowed.set(p);
    State s = st;
    for (int w = Q; w < POOL; ++w)
        if (s.fits(w)) {
            State u = s;
            u.add(w);
            for (int q = 0; q < Q; ++q)
                if (u.fits(q)) {
                    ++geometry;
                    feasible += allowed[w] && allowed[q];
                }
        }
}
struct Study {
    string z;
    Board before;
    set<string> seen;
    bitset<C> core, nearby;
    int n;
    long long variants = 0, valid = 0, changed = 0, directly = 0;
    long long closeEdits = 0, passed = 0, deep = 0, nodes = 0;
    int best = C;
    explicit Study(const string &text) : z(text), n(int(text.size())) {
        assert(before.replay({0,z}));
        for (int q : {795,472,670,468,712})
            for (int c : arcs[q])
                core.set(c);
        for (int c = 0; c < C; ++c)
            if (core[c])
                for (int q : inc[c])
                    for (int x : arcs[q])
                        nearby.set(x);
    }
    bool assess(const string &w, const Board &b) {
        ++valid;
        assert(b.score == 21);
        if (w == z || !seen.insert(w).second)
            return true;
        bool change = false, direct = false, close = false;
        for (int c = 0; c < C; ++c)
            if (b.mark[c] != before.mark[c]) {
                change = true;
                direct |= core[c];
                close |= nearby[c];
            }
        if (!change)
            return true;
        ++changed;
        directly += direct;
        closeEdits += close;
        Solver s(w,b,false,200000);
        if (!s.n3 || C - b.count < 29)
            return true;
        bitset<C> all;
        for (int p : s.active)
            for (int c : pieces[p].rings)
                all.set(c);
        for (int c = 0; c < C; ++c)
            if (!b.mark[c] && !all[c])
                return true;
        ++passed;
        visits = feasible = geometry = 0;
        arrangements.clear();
        tracking = &s;
        s.observe = observe;
        int r = s.solve(b,1,0);
        tracking = nullptr;
        if (r) {
            cout << (r > 0 ? "W " : "U ") << show(w) << " " << s.word << endl;
            return false;
        }
        nodes += s.nodes;
        best = min(best,s.best);
        deep += s.best <= 34;
        cout << "P " << show(w) << " " << direct << " " << s.best << " " << visits
             << " " << geometry << " " << feasible << " " << arrangements.size() << '\n';
        for (auto &v : arrangements) {
            cout << "G";
            printGroups(v);
        }
        return true;
    }

    // Permit the intervening and following rows to relabel after each edit.
    // At the free end use the standard final join, which has no successor.
    bool pivots() {
        Board prefix;
        int start = 0;
        for (int i = 0; i < n; ++i) {
            for (int x = 0; x < 180; ++x) {
                char a = char(x);
                if (a == z[i] || (i == n-1 && J(a) != 5))
                    continue;
                Board middle = prefix;
                if (!middle.add(start,a))
                    continue;
                int e = after(start,a);
                int delta = val(a) - val(z[i]);
                string w = z;
                w[i] = a;
                for (int j = i+1; j <= n; ++j) {
                    if (j == n) {
                        if (!delta) {
                            ++variants;
                            if (!assess(w,middle))
                                return false;
                        }
                        break;
                    }
                    int want = val(z[j]) - delta;
                    for (int k = 0; k < 30; ++k) {
                        int d = want + (k < 6 ? 5 : 10);
                        if (d < 1 || d > 6 || (j == n-1 && k != 5))
                            continue;
                        char y = row(d,k);
                        if (y == z[j])
                            continue;
                        ++variants;
                        Board completed = middle;
                        if (!completed.add(e,y))
                            continue;
                        int u = after(e,y);
                        bool ok = true;
                        for (int h = j+1; h < n; ++h) {
                            if (!completed.add(u,z[h])) {
                                ok = false;
                                break;
                            }
                            u = after(u,z[h]);
                        }
                        if (ok) {
                            w[j] = y;
                            if (!assess(w,completed))
                                return false;
                            w[j] = z[j];
                        }
                    }
                    if (!middle.add(e,z[j]))
                        break;
                    e = after(e,z[j]);
                }
            }
            assert(prefix.add(start,z[i]));
            start = after(start,z[i]);
        }
        return true;
    }
    void report() {
        cout << "D " << variants << " " << valid << " " << changed << " " << directly << " "
             << closeEdits << " " << passed << " " << deep << " " << best << " " << nodes << endl;
    }
};
} // namespace attachment
int main(int argc, char **argv) {
    assert(argc == 2 && (string(argv[1]) == "pivots" || string(argv[1]) == "trace"));
    prepare();
    string text;
    while (cin >> text) {
        auto p = attachment::trace(text);
        attachment::describe(p.first,p.second);
        attachment::Study study(p.first);
        if (string(argv[1]) == "pivots" && !study.pivots())
            return 0;
        study.report();
    }
}
