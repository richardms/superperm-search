// Trace the six-ring component and the loop through all four singletons.
#define COVERAGE_LIBRARY
#include "coverage_first.cpp"

namespace attachment {
struct Stall {
    State forest{};
    int cycle = -1, six = -1, bridge = -1;
    vector<int> chosen, lone;
};
Solver *tracking;
vector<Stall> stalls;
void capture(const State &state, const vector<int> &) {
    if (state.left != 34 || state.t != 1 || state.h)
        return;
    Stall a;
    a.forest = state;
    a.chosen = tracking->chosen;
    auto &s = a.forest;
    bitset<C + 1> covered;
    for (int w = Q; w < POOL; ++w)
        if (s.fits(w)) {
            assert(a.cycle < 0);
            a.cycle = w;
            for (int c : pieces[w].rings)
                covered.set(s.findRoot(c));
        }
    assert(covered.count() == 30 && covered[C]);
    int count[C + 1] = {};
    for (int c = 0; c < C; ++c)
        ++count[s.findRoot(c)];
    for (int c = 0; c < C; ++c)
        if (!covered[s.findRoot(c)] && count[s.findRoot(c)] == 1)
            a.lone.push_back(c);
    assert(a.lone.size() == 4);
    for (int q : a.chosen) {
        assert(q >= 0 && q < Q);
        int r = s.findRoot(arcs[q][0]);
        if (!covered[r]) {
            assert(count[r] == 6 && a.six < 0);
            a.six = q;
        }
    }
    for (int q : inc[a.lone[0]]) {
        vector<int> ends;
        for (int c : arcs[q])
            if (!binary_search(a.lone.begin(), a.lone.end(), c))
                ends.push_back(c);
        if (ends.size() == 2) {
            assert(a.bridge < 0);
            a.bridge = q;
        }
    }
    assert(a.six == 795 && a.bridge == 472 && a.cycle == 1123);
    assert(a.chosen.size() >= 19 && a.chosen.back() == 468);
    assert(a.chosen[a.chosen.size() - 19] == a.six);
    for (int q : {670,468,712})
        assert(std::count(a.chosen.begin(), a.chosen.end(), q));
    stalls.push_back(a);
}
pair<string, Stall> trace(const string &text) {
    stalls.clear();
    string z = parse(text), out;
    for (int t = 0; t < 2; ++t) {
        Board b;
        assert(b.replay({0, z}) && b.score == 21);
        Solver s(z, b, false, 200000);
        tracking = &s;
        s.observe = capture;
        assert(s.solve(b, 1, 0) == 0);
        tracking = nullptr;
        if (s.best == 34)
            out = z;
        z = flip({0, z}).z;
    }
    assert(stalls.size() == 1 && !out.empty());
    return {out, stalls.front()};
}
// The reference group labels are the largest ring in each component,
// with C denoting the main. Compare all rings, including singletons.
using Partition = array<int, C>;
Partition partitionOf(State u) {
    Partition v;
    for (int c = 0; c < C; ++c)
        v[c] = u.findRoot(c);
    return v;
}
State emptyForest() {
    State u{};
    for (int c = 0; c <= C; ++c)
        u.p[c] = c;
    u.t = 1;
    u.left = C;
    return u;
}
bool has(int q, int c) {
    const auto &rings = pieces[q].rings;
    return find(rings.begin(), rings.end(), c) != rings.end();
}
constexpr int linksToCut[] = {670, 468, 712};
}
