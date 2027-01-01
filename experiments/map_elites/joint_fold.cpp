// Joint closing test, limited to the ordinary tree with one whole 3-cycle.
#define COVERAGE_LIBRARY
#include "coverage_first.cpp"
namespace joint {
using Counts = array<long long, 6>;
// At 34 outside components we need one 3-cycle and one loop.
// Count missing pieces separately from failures of joint compatibility.
int reason(State st, const vector<int> &pool) {
    assert(st.left == 34 && st.t == 1 && !st.h);
    vector<int> wholes, loops;
    for (int p : pool)
        if (st.fits(p))
            (p < Q ? loops : wholes).push_back(p);
    if (wholes.empty())
        return loops.empty() ? 0 : 1;
    if (loops.empty())
        return 2;
    for (int w : wholes) {
        State paired = st;
        paired.add(w);
        for (int q : loops)
            if (paired.fits(q))
                return 5;
    }
    // Are all remaining components at least covered individually?
    bool hit[C + 1] = {};
    for (int w : wholes)
        for (int c : pieces[w].rings)
            hit[st.findRoot(c)] = true;
    for (int q : loops)
        for (int c : pieces[q].rings)
            hit[st.findRoot(c)] = true;
    for (int i = 0; i <= C; i++)
        if (st.findRoot(i) == i && !hit[i])
            return 3;
    return 4;
}
Counts actual{}, relaxed{};
const vector<int> *full = nullptr;
// A pair can cover the 35 remaining components as a tree only if
// the two contracted ring sets intersect in exactly one component.
map<array<int, 6>, int> distribution;
map<array<int, 6>, int> bridges;
// Count all geometrical whole/loop pairs for a fixed partition, ignoring
// entries completely. Restrict only by component incidence.
pair<int, int> unrestricted(State st) {
    int cycles = 0, pairs = 0;
    for (int p = Q; p < POOL; ++p) {
        if (!st.fits(p))
            continue;
        ++cycles;
        State u = st;
        u.add(p);
        assert(u.left == 5);
        for (int q = 0; q < Q; ++q)
            pairs += u.fits(q);
    }
    return {cycles, pairs};
}
void explain(State st, const vector<int> &pool) {
    vector<bitset<C + 1>> w, l;
    bitset<C + 1> touched;
    for (int p : pool)
        if (st.fits(p)) {
            bitset<C + 1> entry;
            for (int c : pieces[p].rings)
                entry.set(st.findRoot(c));
            (p < Q ? l : w).push_back(entry);
            touched |= entry;
        }
    int overlap = 7, unhit = 0, size = 0;
    for (const auto &a : w)
        for (const auto &b : l)
            overlap = min(overlap, int((a & b).count()));
    for (int i = 0; i < C; ++i)
        if (!touched[st.findRoot(i)]) {
            unhit += st.p[i] == i;
            size += st.findRoot(i) != C;
        }
    // Drop all entry and ordering constraints. Among *all* ordinary loops,
    // how many of the untouched components can a single loop even reach?
    int best = 0, all = 0, valid = 0, mostSingles = 0;
    int sizes[C + 1] = {};
    for (int c = 0; c < C; ++c)
        ++sizes[st.findRoot(c)];
    for (int q = 0; q < Q; ++q) {
        bitset<C + 1> seen;
        int singles = 0;
        for (int c : pieces[q].rings) {
            int x = st.findRoot(c);
            if (!touched[x]) {
                seen.set(x);
                singles += sizes[x] == 1;
            }
        }
        best = max(best, int(seen.count()));
        mostSingles = max(mostSingles, singles);
        if (int(seen.count()) == unhit + int(!touched[C])) {
            ++all;
            valid += st.fits(q);
        }
    }
    auto counts = unrestricted(st);
    bridges[{best, mostSingles, all, valid, counts.first, counts.second}]++;
    distribution[{int(w.size()), int(l.size()), overlap, unhit, size, int(!touched[C])}]++;
}
void audit(const State &st, const vector<int> &pool) {
    if (st.left != 34 || st.t != 1 || st.h)
        return;
    explain(st, *full);
    ++actual[reason(st, pool)];
    ++relaxed[reason(st, *full)];
}
void control() {
    auto z = starts.at(35);
    Board b;
    assert(b.replay({0, z}));
    Solver s(z, b, true, 2000000);
    assert(s.solve(b, 2, 1) == 1);
    State u{};
    for (int j = 0; j < C; ++j)
        u.p[j] = b.mark[j] ? C : j;
    u.p[C] = C;
    u.left = C - b.count;
    u.t = 2;
    u.h = 1;
    int loop = -1, whole = -1;
    for (int p : s.answer) {
        if (p < Q && loop < 0) {
            loop = p;
            continue;
        }
        if (p >= Q && p < holeBegin && whole < 0) {
            whole = p;
            continue;
        }
        assert(u.fits(p));
        u.add(p);
    }
    assert(loop >= 0 && whole >= 0 && u.left == 34 && u.t == 1 && u.h == 0);
    assert(reason(u, {loop, whole}) == 5 && unrestricted(u).second > 0);
    assert(reason(u, {loop}) == 1 && reason(u, {whole}) == 2 && reason(u, {}) == 0);
    cout << "V " << s.word << endl;
}
bool inspect(const string &z, int index, int direction) {
    Board b;
    assert(b.replay({0, z}) && b.score == 21);
    Solver s(z, b, false, 200000);
    actual = {};
    relaxed = {};
    full = &s.active;
    s.observe = audit;
    int r = s.solve(b, 1, 0);
    full = nullptr;
    if (r) {
        cout << (r == 1 ? "W " : "U ") << show(z) << " " << s.word << endl;
        return false;
    }
    cout << "A " << index << " " << direction << " " << s.best;
    for (auto x : actual)
        cout << " " << x;
    for (auto x : relaxed)
        cout << " " << x;
    cout << '\n';
    return true;
}
// Hypothetical one-whole finish. Score a prefix, never reject a main.
// Contracting a piece creates a new component. Every component needs
// another incident loop unless the contraction already completes the tree.
struct Ratings {
    int bad = 0, supported = 0, size = 0;
};
long long rated = 0, offers = 0;
int loss(State st, const vector<int> &loops, int rounds) {
    int failed = 0;
    for (int r = 0; r <= rounds; ++r) {
        if (!st.left)
            return failed;
        int deg[C + 1] = {}, last[C + 1];
        for (int q : loops)
            if (st.fits(q)) {
                for (int c : pieces[q].rings) {
                    int x = st.findRoot(c);
                    ++deg[x];
                    last[x] = q;
                }
            }
        int missing = 0;
        vector<int> forced;
        for (int c = 0; c <= C; ++c)
            if (st.p[c] == c) {
                if (!deg[c])
                    ++missing;
                else if (r < rounds && deg[c] == 1)
                    forced.push_back(last[c]);
            }
        if (forced.empty() || missing)
            return failed + missing;
        // Each uniquely incident piece is compulsory for this hypothetical
        // finish. Count conflicting forced pieces, rechecking after each merge.
        sort(forced.begin(), forced.end());
        forced.erase(unique(forced.begin(), forced.end()), forced.end());
        for (int q : forced) {
            if (st.fits(q))
                st.add(q);
            else
                ++failed;
        }
        if (failed)
            return failed;
    }
    return failed;
}
Ratings rate(const Cover &c, int rounds) {
    ++rated;
    State root{};
    root.t = 1;
    root.p[C] = C;
    for (int i = 0; i < C; ++i) {
        root.p[i] = c.degree[i] == 255 ? C : i;
        root.left += root.p[i] == i;
    }
    vector<int> loops;
    for (int q = 0; q < Q; ++q)
        if (c.state[q] != 2)
            loops.push_back(q);
    Ratings result{C + 1, 0, 0};
    for (int w = Q; w < POOL; ++w)
        if (c.state[w] != 2) {
            ++offers;
            State picked = root;
            assert(picked.fits(w));
            picked.add(w);
            int bad = loss(picked, loops, rounds);
            result.bad = min(result.bad, bad);
            result.supported += bad == 0;
            ++result.size;
        }
    assert(result.size == c.whole);
    return result;
}
void rerank(vector<Node> &next, int depth, int limit, int policy) {
    if (limit - depth > 15)
        return;
    vector<pair<int, int>> order;
    for (int i = 0; i < int(next.size()); ++i) {
        auto &n = next[i];
        int base = 12 * n.score - 32 * n.cover.missing - 2 * n.cover.single;
        // Strong focus near the one-cycle target. Apply a bounded penalty
        // even if no whole survives: the search can still finish at 20.
        auto r = rate(n.cover, policy == 2 ? 0 : 3);
        int merit = base - 18 * min(6, max(0, r.bad - n.cover.missing)) + 4 * min(r.supported, 4);
        order.emplace_back(-merit, i);
    }
    sort(order.begin(), order.end());
    vector<Node> sorted;
    sorted.reserve(next.size());
    for (auto p : order)
        sorted.push_back(move(next[p.second]));
    next.swap(sorted);
}
} // namespace joint
int main(int argc, char **argv) {
    prepare();
    if (argc == 2 && string(argv[1]) == "--check") {
        joint::control();
        int i = 0;
        string text;
        while (cin >> text) {
            auto z = parse(text);
            if (!joint::inspect(z, i, 0) || !joint::inspect(flip({0, z}).z, i, 1))
                break;
            ++i;
        }
        for (auto e : joint::bridges) {
            cout << "B";
            for (int a : e.first)
                cout << " " << a;
            cout << " " << e.second << endl;
        }
        for (auto e : joint::distribution) {
            cout << "H";
            for (int a : e.first)
                cout << " " << a;
            cout << " " << e.second << endl;
        }
        return 0;
    }
    assert(argc == 6);
    int first = stoi(argv[1]), count = stoi(argv[2]), trim = stoi(argv[3]), width = stoi(argv[4]),
        policy = stoi(argv[5]);
    assert(first >= 0 && count >= 1 && first + count <= 285 && width > 0 && width <= 256);
    assert(policy >= 1 && policy <= 3);
    for (int i = first; i < first + count; ++i)
        for (int t : {0, 1}) {
            Trial trial{i, t, trim, width, policy};
            if (!trial.run(policy == 1 ? nullptr : joint::rerank))
                return 0;
        }
    cout << "R " << joint::rated << " " << joint::offers << endl;
}
