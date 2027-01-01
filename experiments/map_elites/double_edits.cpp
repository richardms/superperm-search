// Coordinated row replacements on the second family. All indices are zero-based.
#define SECOND_LIBRARY
#include "second.cpp"
using namespace second;

struct Edit {
    int a, b, delta;
    string z;
    int needLo, needHi;
    bool needs() const { return needHi >= 0; }
    bool released(int i, int j) const { return !needs() || (i <= needLo && needHi < j); }
};
vector<int> wholeIds(const Solver &s) {
    vector<int> v;
    for (int i : s.active)
        if (pieces[i].cost == 1)
            v.push_back(i);
    return v;
}
string normal(const string &z) { return min(show(z), show(flip({0, z}).z)); }
bool exportPaths = false;
set<string> original;
struct Study {
    int index, mode, gap;
    string z;
    long long windows = 0, proposals = 0, legal = 0, coupled = 0, different = 0, changedCount = 0;
    long long checks = 0, deep = 0, nodes = 0, plus = 0, minus = 0;
    int best = 721, lo = 999, hi = -1;
    vector<int> baseline;
    set<string> seen;
    map<int, vector<Edit>> edits;
    map<int, string> example;
    Study(int i, int m, int g) : index(i), mode(m), gap(g), z(seeds[i].z) {
        Board b;
        assert(b.replay({0, z}) && b.score == 23);
        baseline = wholeIds(Solver(z, b, false, 200000));
        assert(baseline.size() == 14);
    }
    int target() const { return mode < 6 ? 23 : mode < 9 ? 28 - mode : 24 + (mode - 9) % 2; }
    bool assess(const string &w, bool linked) {
        Board b;
        if (!b.replay({0, w}))
            return true;
        assert(b.score == target());
        ++legal;
        coupled += linked;
        auto key = normal(w);
        if (original.count(key) || !seen.insert(key).second)
            return true;
        if (exportPaths)
            cout << "X " << key << '\n';
        Solver s(w, b, false, 200000);
        auto ids = wholeIds(s);
        different += ids != baseline;
        changedCount += s.n3 != 14;
        lo = min(lo, s.n3);
        hi = max(hi, s.n3);
        if (s.n3 != 14 || ids != baseline)
            example.emplace(s.n3, show(w));
        ++checks;
        int r = s.solve(b, target() - 20, 0);
        nodes += s.nodes;
        best = min(best, s.best);
        deep += s.best <= 60;
        if (mode >= 4) {
            bool covered[C] = {};
            for (int i : s.active)
                if (target() > 20 || pieces[i].cost == 0)
                    for (int c : pieces[i].rings)
                        covered[c] = true;
            int missing = 0;
            for (int c = 0; c < C; ++c)
                missing += !b.mark[c] && !covered[c];
            if (mode < 6 || (missing == 0 && s.n3 >= target() - 20))
                cout << "H " << index << " " << s.n3 << " " << s.loose.size() << " " << missing
                     << " " << s.best << " " << s.nodes << " " << key << '\n';
        }
        if (r) {
            cout << (r == 1 ? "W " : "U ") << index << " " << show(w) << " " << s.word << endl;
            return false;
        }
        return true;
    }
    // Both outer boundaries are fixed. A fragment may collide with a ring in
    // the other interval. Retain all such edits until the two are combined.
    void collect() {
        int n = int(z.size());
        vector<int> start(n + 1, 0), owner(C, -1);
        for (int i = 0; i < n; ++i) {
            for (int r = 0; r < D(z[i]); ++r)
                owner[cls[endWord[start[i]][r]]] = i;
            start[i + 1] = after(start[i], z[i]);
        }
        for (int i = 0; i + 1 < n; ++i) {
            int base = 0;
            for (int j = i + 1; j <= min(i + 6, n - 1); ++j) {
                base += val(z[j - 1]);
                ++windows;
                for (const auto &f : bank[relative(start[i], start[j])]) {
                    int d = f.gain - base;
                    if ((mode == 1) != (d == 0) || z.compare(i, j - i, f.z) == 0)
                        continue;
                    int l = n, h = -1, e = start[i];
                    for (char x : f.z) {
                        for (int r = 0; r < D(x); ++r) {
                            int o = owner[cls[endWord[e][r]]];
                            if (o >= 0 && (o < i || o >= j)) {
                                l = min(l, o);
                                h = max(h, o);
                            }
                        }
                        e = after(e, x);
                    }
                    assert(e == start[j]);
                    if (h >= 0 && (h - l >= 6 || !(h + gap < i || l >= j + gap)))
                        continue;
                    edits[d].push_back({i, j, d, f.z, l, h});
                    plus += d >= 0;
                    minus += d < 0;
                }
            }
        }
    }
    // Two pivots, with the intervening symbols and the suffix free to
    // relabel. Replay the actual shifted rows, preserving the total score.
    bool pivots() {
        int n = int(z.size()), e = 0;
        Board prefix;
        for (int i = 0; i + gap + 1 < n; ++i) {
            for (int x = 0; x < 180; ++x) {
                char a = char(x);
                int delta = val(a) - val(z[i]);
                if (a == z[i] || ((mode == 3) != (delta == 0)))
                    continue;
                Board mid = prefix;
                if (!mid.add(e, a))
                    continue;
                if (delta >= 0)
                    ++plus;
                else
                    ++minus;
                int y = after(e, a);
                for (int j = i + 1; j < n; ++j) {
                    if (j >= i + gap + 1) {
                        ++windows;
                        for (int t = 0; t < 2; ++t) {
                            int d = val(z[j]) - delta + 5 + 5 * t;
                            if (d < 1 || d > 6 || (j == n - 1 && t))
                                continue;
                            for (int k = t ? 6 : (j == n - 1 ? 5 : 0); k < (t ? 30 : 6); ++k) {
                                char b = row(d, k);
                                if (b == z[j])
                                    continue;
                                ++proposals;
                                Board tail = mid;
                                if (!tail.add(y, b))
                                    continue;
                                int v = after(y, b), r = j + 1;
                                while (r < n && tail.add(v, z[r])) {
                                    v = after(v, z[r]);
                                    ++r;
                                }
                                if (r != n)
                                    continue;
                                string w = z;
                                w[i] = a;
                                w[j] = b;
                                if (!assess(w, false))
                                    return false;
                            }
                        }
                    }
                    if (!mid.add(y, z[j]))
                        break;
                    y = after(y, z[j]);
                }
            }
            assert(prefix.add(e, z[i]));
            e = after(e, z[i]);
        }
        return true;
    }

    // Rebuild both ends against the same untouched middle. A word in
    // out records the last row of the core (with its new join) and the
    // extension in growth order. Check the two arms together by replay.
    using Arms = map<int, vector<string>>;
    // A first pass finds the maximum on each side. The original arm is
    // feasible. A second pass keeps only arms that can reach the target.
    bool maximising = false;
    int highest = -999;
    void grow(const Board &b, int last, int left, int score, int floor, string &part, Arms &out) {
        if (maximising)
            floor = max(floor, highest + 1);
        if (!left || score + left < floor)
            return;
        for (int j = 0; j < 30; ++j) {
            int initial = score - (j >= 6 ? 5 : 0);
            if (initial + left < floor)
                break;
            int e = jump[last][j];
            part.back() = row(D(part.back()), j);
            for (int d = 6; d >= 1; --d) {
                int val = initial + d - 5;
                if (val + left - 1 < floor)
                    break;
                Board next = b;
                if (!next.add(e, row(d)))
                    continue;
                part += row(d);
                ++windows;
                if (maximising)
                    highest = max(highest, val);
                else if (val >= floor)
                    out[val].push_back(part);
                grow(next, endWord[e][d - 1], left - 1, val, floor, part, out);
                part.pop_back();
            }
        }
        part.back() = row(D(part.back()));
    }
    void ends(const string &core, int depth, int floor, Arms &out) {
        Board b;
        assert(b.replay({0, core}));
        int e = 0;
        for (int i = 0; i + 1 < int(core.size()); ++i)
            e = after(e, core[i]);
        string part(1, core.back());
        grow(b, endWord[e][D(core.back()) - 1], depth, 0, floor, part, out);
    }
    bool arms() {
        // gap is the number removed from each end in these modes.
        int k = gap, n = int(z.size()), depth = k + (mode == 4 || mode == 9 || mode == 10 ? 2 : 3);
        assert(n >= 2 * k + 3);
        string core = z.substr(k, n - 2 * k);
        int a0 = 0, b0 = J(core.back()) >= 6 ? -5 : 0;
        core.back() = row(D(core.back()));
        for (int j = 0; j < k; ++j) {
            a0 += val(z[j]);
            b0 += val(z[n - 1 - j]);
        }
        Board b;
        assert(b.replay({0, core}) && b.score + a0 + b0 == 23);
        auto rev = flip({0, core}).z;
        Arms a, c;
        if (mode >= 6 && mode <= 8) {
            // Grow the improving arm first. Its rings are marked before
            // exploring the other arm, so no incompatible pair is emitted.
            for (int turn = 0; turn < 2; ++turn) {
                const auto &lead = turn ? core : rev;
                Arms first;
                ends(lead, k + 2, (turn ? b0 : a0) + 1, first);
                for (const auto &bucket : first)
                    for (const auto &l : bucket.second) {
                        auto fixed = flip({0, lead.substr(0, lead.size() - 1) + l}).z;
                        int need = a0 + b0 + target() - 23 - bucket.first;
                        Arms other;
                        ends(fixed, k, need, other);
                        for (const auto &r : other[need]) {
                            ++proposals;
                            if (turn)
                                ++minus;
                            else
                                ++plus;
                            string w = fixed.substr(0, fixed.size() - 1) + r;
                            if (turn)
                                w = flip({0, w}).z;
                            if (!assess(w, false))
                                return false;
                        }
                    }
            }
            assert(proposals == legal);
            return true;
        }
        maximising = true;
        highest = a0;
        ends(rev, depth, a0, a);
        int leftMax = highest;
        highest = b0;
        ends(core, depth, b0, c);
        int rightMax = highest;
        maximising = false;
        if (leftMax == a0 && rightMax == b0)
            return true;
        int required = a0 + b0 + target() - 23;
        if (leftMax + rightMax < required)
            return true;
        ends(rev, depth, required - rightMax, a);
        ends(core, depth, required - leftMax, c);
        for (auto &u : a) {
            int delta = u.first - a0;
            if (!delta && mode < 9)
                continue;
            auto jt = c.find(required - u.first);
            if (jt == c.end())
                continue;
            for (const auto &l : u.second) {
                string w = flip({0, rev.substr(0, rev.size() - 1) + l}).z;
                w.pop_back();
                if (mode >= 9 && w == z.substr(0, n - k - 1))
                    continue;
                for (const auto &r : jt->second) {
                    if (mode >= 9 && r == z.substr(n - k - 1))
                        continue;
                    ++proposals;
                    if (delta > 0)
                        ++plus;
                    else
                        ++minus;
                    if (!assess(w + r, false))
                        return false;
                }
            }
        }
        return true;
    }
    bool join() {
        if (mode >= 4)
            return arms();
        if (mode >= 2)
            return pivots();
        collect();
        for (const auto &bucket : edits) {
            auto jt = edits.find(-bucket.first);
            if (jt == edits.end())
                continue;
            for (const auto &a : bucket.second)
                for (const auto &b : jt->second) {
                    if (a.b + gap > b.a || !a.released(b.a, b.b) || !b.released(a.a, a.b))
                        continue;
                    ++proposals;
                    string w =
                        z.substr(0, a.a) + a.z + z.substr(a.b, b.a - a.b) + b.z + z.substr(b.b);
                    if (!assess(w, a.needs() || b.needs()))
                        return false;
                }
        }
        return true;
    }
    void report() const {
        for (const auto &row : example)
            cout << "E " << index << " " << row.first << " " << row.second << '\n';
        cout << "D " << index << " " << mode << " " << gap << " " << windows << " " << plus << " "
             << minus << " " << proposals << " " << legal << " " << coupled << " " << checks << " "
             << different << " " << changedCount << " " << deep << " " << best << " " << lo << " "
             << hi << " " << nodes << endl;
    }
};

int main(int argc, char **argv) {
    assert(argc == 5 || (argc == 6 && string(argv[5]) == "--export"));
    exportPaths = argc == 6;
    int first = stoi(argv[1]), count = stoi(argv[2]), mode = stoi(argv[3]), gap = stoi(argv[4]);
    assert(first >= 0 && count > 0 && first + count <= 250 && mode >= 0 && mode <= 12 && gap >= 1);
    setup();
    ifstream f("second_seeds.txt");
    string s;
    while (f >> s) {
        auto z = parse(s);
        seeds.push_back({0, z});
        original.insert(normal(z));
    }
    assert(seeds.size() == 250 && original.size() == 250);
    bool marks[C] = {};
    string z;
    enumerate(0, 5, 0, z, marks);
    for (int i = first; i < first + count; ++i) {
        Study study(i, mode, gap);
        if (!study.join())
            return 0;
        study.report();
    }
}
