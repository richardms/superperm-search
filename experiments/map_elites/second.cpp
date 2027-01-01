// MAP-Elites on the second family. Reuse the pinned row and permutation conventions.
#define MAP_ELITES_LIBRARY
#include "escape.cpp"
#include <set>
#include <bitset>
#ifdef NDEBUG
#error "Run this experiment with assertions enabled"
#endif

namespace second {
using Walk = vector<pair<int, int>>; // entry before traversing a ring, next entry (-1 at end)
int exitAt[N], rotate1[N];
struct Piece {
    int cost;
    vector<int> rings;
    vector<Walk> ways;
};
vector<Piece> pieces;
int holeBegin;
Walk walk(const string &z, int e, bool closed) {
    Walk w;
    for (int i = 0; i < (int)z.size(); ++i) {
        for (int h = 1; h <= D(z[i]); ++h) {
            int y = h < D(z[i]) ? next2[e] : jump[e][J(z[i])];
            if (!closed && h == D(z[i]) && i + 1 == (int)z.size())
                y = -1;
            w.emplace_back(e, y);
            e = y;
        }
    }
    if (closed)
        assert(e == w.front().first);
    return w;
}
void special(int cost, const string &z) {
    map<vector<int>, int> pos;
    for (int e = 0; e < N; ++e) {
        Walk w = walk(z, e, true);
        vector<int> rings;
        for (auto a : w)
            rings.push_back(cls[a.first]);
        sort(rings.begin(), rings.end());
        assert(adjacent_find(rings.begin(), rings.end()) == rings.end());
        sort(w.begin(), w.end());
        int i = pos.emplace(rings, int(pieces.size())).first->second;
        if (i == (int)pieces.size())
            pieces.push_back({cost, rings, {}});
        auto &v = pieces[i].ways;
        if (find(v.begin(), v.end(), w) == v.end())
            v.push_back(w);
    }
}
void setup() {
    init();
    for (int e = 0; e < N; ++e) {
        exitAt[e] = idx.at(perm[e].substr(6) + perm[e].substr(0, 6));
        rotate1[exitAt[e]] = e;
    }
    for (int i = 0; i < Q; ++i)
        pieces.push_back({0, vector<int>(arcs[i], arcs[i] + 6), {Walk{}}});
    for (int e = 0; e < N; ++e)
        pieces[edge[e]].ways[0].emplace_back(e, next2[e]);
    special(1, parse("66666"));
    holeBegin = int(pieces.size());
    string hole(1, row(5, int(find(orders.begin(), orders.end(), "231") - orders.begin())));
    special(6, hole);
}

// Every added closed piece must merge distinct components. One representative
// per component suffices, including the component of the open main path.
struct State {
    int p[C + 1], left, t, h;
    int findRoot(int x) {
        while (p[x] != x)
            x = p[x] = p[p[x]];
        return x;
    }
    bool fits(int i) {
        const auto &a = pieces[i];
        if ((a.cost == 1 && !t) || (a.cost == 6 && !h))
            return false;
        int roots[C], n = 0;
        for (int c : a.rings) {
            int x = findRoot(c);
            for (int j = 0; j < n; ++j)
                if (roots[j] == x)
                    return false;
            roots[n++] = x;
        }
        return true;
    }
    void add(int i) {
        auto &a = pieces[i];
        t -= a.cost == 1;
        h -= a.cost == 6;
        int r = -1;
        for (int c : a.rings)
            r = max(r, findRoot(c));
        for (int c : a.rings)
            p[findRoot(c)] = r;
        left -= int(a.rings.size()) - 1;
    }
};
struct Solver {
    vector<int> active, chosen;
    bitset<N> used;
    Walk mainWalk;
    long long nodes = 0, cap;
    int best = 720, peak = 0;
    string word;
    vector<int> answer;
    vector<int> loose;
    int n3 = 0;
    // Optional read-only observer for tracing residual forests in a replay.
    void (*observe)(const State &, const vector<int> &) = nullptr;
    // Keep the most advanced observed stall only to propose edits. This
    // depends on branch order and is not a bound on distance to a record.
    vector<int> wall;
    int wallLeft = 721;
    void remember(State &s, int x) {
        if (s.left >= wallLeft)
            return;
        wallLeft = s.left;
        wall.clear();
        for (int c = 0; c < C; ++c)
            if (s.findRoot(c) == x)
                wall.push_back(c);
    }
    Solver(const string &z, const Board &b, bool holes, long long cap_) : cap(cap_) {
        mainWalk = walk(z, 0, false);
        for (auto a : mainWalk)
            used.set(a.first);
        int deg[C] = {};
        for (int q = 0; q < Q; ++q) {
            if (b.ban[q])
                continue;
            int k = 0;
            for (int c : arcs[q])
                if (b.mark[c] && ++k > 1)
                    break;
            if (k <= 1) {
                active.push_back(q);
                for (int c : arcs[q])
                    ++deg[c];
            }
        }
        for (int c = 0; c < C; ++c)
            if (!b.mark[c] && !deg[c])
                loose.push_back(c);
        for (int i = Q; i < (holes ? int(pieces.size()) : holeBegin); ++i) {
            const auto &a = pieces[i];
            int k = 0;
            for (int c : a.rings)
                if (b.mark[c] && ++k > 1)
                    break;
            if (k <= 1)
                for (auto &w : a.ways) {
                    bool ok = true;
                    for (auto e : w)
                        if (used[e.first]) {
                            ok = false;
                            break;
                        }
                    if (ok) {
                        active.push_back(i);
                        n3 += a.cost == 1;
                        break;
                    }
                }
        }
    }
    // Try every reading of the chosen pieces. Only a reconstructed word counts.
    bool spell(int n, int *next) {
        if (n == (int)chosen.size()) {
            bitset<N> seen;
            string s = perm[0];
            for (int x = 0; x != -1; x = next[x]) {
                if (seen[x])
                    return false;
                seen.set(x);
                int y = next[x];
                if (y < 0)
                    break;
                int l = 6;
                while (l && perm[x].compare(7 - l, l, perm[y], 0, l))
                    --l;
                s += perm[y].substr(l);
            }
            if (!seen.all())
                return false;
            word = s;
            answer = chosen;
            return true;
        }
        for (auto &w : pieces[chosen[n]].ways) {
            bool ok = true;
            for (auto a : w)
                if (used[a.first]) {
                    ok = false;
                    break;
                }
            if (!ok)
                continue;
            for (auto a : w) {
                used.set(a.first);
                next[exitAt[a.first]] = a.second;
            }
            if (spell(n + 1, next))
                return true;
            for (auto a : w) {
                used.reset(a.first);
                next[exitAt[a.first]] = a.first;
            }
        }
        return false;
    }
    int dfs(State s, const vector<int> &pool) {
        auto finish = [&]() -> int {
            int next[N];
            copy_n(rotate1, N, next);
            for (auto a : mainWalk)
                next[exitAt[a.first]] = a.second;
            return spell(0, next);
        };
        return traverse(s, pool, finish);
    }
    // A callback lets the small forest control inspect every selected tree.
    template <typename Finish> int traverse(State s, const vector<int> &pool, Finish &finish) {
        if (nodes >= cap)
            return -1;
        ++nodes;
        if (observe) observe(s, pool);
        best = min(best, s.left);
        peak = max(peak, int(chosen.size()));
        if (!s.left) {
            if (s.t || s.h)
                return 0;
            return finish();
        }
        int deg[C + 1] = {}, nt = 0, nh = 0;
        vector<int> valid;
        for (int i : pool)
            if (s.fits(i)) {
                valid.push_back(i);
                nt += pieces[i].cost == 1;
                nh += pieces[i].cost == 6;
                for (int c : pieces[i].rings)
                    ++deg[s.findRoot(c)];
            }
        if (nt < s.t || nh < s.h)
            return 0;
        int x = -1;
        for (int c = 0; c < C; ++c)
            if (s.p[c] == c) {
                if (!deg[c]) {
                    remember(s, c);
                    return 0;
                }
                if (x < 0 || deg[c] < deg[x])
                    x = c;
            }
        assert(x >= 0);
        vector<int> options, rest;
        for (int i : valid) {
            bool has = false;
            for (int c : pieces[i].rings)
                if (s.findRoot(c) == x) {
                    has = true;
                    break;
                }
            (has ? options : rest).push_back(i);
        }
        // Branch on the last incident piece in the solution. Earlier ones
        // remain available even when several pieces share this component.
        for (int i : options) {
            State u = s;
            u.add(i);
            if (u.left >= 29 * u.t + 4 * u.h) {
                chosen.push_back(i);
                int r = traverse(u, rest, finish);
                chosen.pop_back();
                if (r)
                    return r;
            }
            rest.push_back(i);
        }
        return 0;
    }
    int solve(const Board &b, int t, int h) {
        State s;
        for (int i = 0; i < C; ++i)
            s.p[i] = b.mark[i] ? C : i;
        s.p[C] = C;
        s.left = C - b.count;
        s.t = t;
        s.h = h;
        assert(t >= 0 && h >= 0 && (s.left - 29 * t - 4 * h) % 5 == 0);
        if (t > n3 || s.left < 29 * t + 4 * h)
            return 0;
        int r = dfs(s, active);
        if (r == 1)
            assert(int(word.size()) <= 5908 - (b.score - t - 6 * h) / 5);
        return r;
    }
};

void report(const string &z, int t, int h) {
    Board b;
    assert(b.replay({0, z}));
    Solver s(z, b, h != 0, 2000000);
    int result = s.solve(b, t, h);
    cout << "V " << show(z) << " " << b.score << " " << b.count << " " << t << " " << h << " " << result
         << " " << s.nodes << " " << s.n3 << " " << s.loose.size() << " " << s.best << " "
         << (result == 1 ? s.word : "-") << '\n';
}

struct Entry {
    string z;
    int q;
    vector<int> focus;
};
struct Evolve : Run {
    int arm;
    vector<Entry> table;
    map<array<int, 6>, int> slots;
    array<int, 6> offered{}, passed{}, branched{}, near{}, peakDepth{};
    int nearest = 721;
    long long totalNodes = 0;
    bool halt = false;
    int caps = 0;
    long long targeted = 0;
    // Rows competing with a stalled component for one of its loop exits.
    vector<int> nearby(const vector<int> &wall, const string &z) {
        if (wall.empty())
            return {};
        bitset<C> touched;
        for (int c : wall)
            for (int q : inc[c])
                for (int x : arcs[q])
                    touched.set(x);
        int e = 0;
        vector<int> rows;
        for (int i = 0; i < int(z.size()); ++i) {
            for (int j = 0; j < D(z[i]); ++j)
                if (touched[cls[endWord[e][j]]]) {
                    rows.push_back(i);
                    break;
                }
            e = after(e, z[i]);
        }
        return rows;
    }
    set<string> originals;
    Evolve(int a, int seed) : Run(3, 1, seed), arm(a) {}
    string canonical(const string &z) { return min(z, flip({0, z}).z); }

    array<int, 4> high{}, withHole{}, noHole{};
    int bestHigh = 721;
    // At 26 the six-point cost of a hole can be paid. Test both allowed
    // counts in this model, also retaining the no-hole target.
    void highScore(const string &z, const Board &b) {
        int j = b.score - 26;
        ++high[j];
        for (int h = 1; h >= 0; --h) {
            int t = j + 6 - 6 * h;
            if (C - b.count < 29 * t + 4 * h)
                continue;
            Solver s(z, b, h != 0, 100000);
            if (s.n3 < t)
                continue;
            int result = s.solve(b, t, h);
            totalNodes += s.nodes;
            if (h)
                ++withHole[j];
            else
                ++noHole[j];
            if (result) {
                cout << (result == 1 ? "W " : "U ") << show(z) << " " << t << " " << s.nodes << " " << h
                     << " " << (result == 1 ? s.word : "-") << endl;
                halt = result == 1;
                caps += result < 0;
                if (halt)
                    return;
            }
            if (s.best < bestHigh) {
                bestHigh = s.best;
                cout << "G " << show(z) << " " << j + 26 << " " << h << " " << s.best << " " << s.nodes
                     << "\n";
            }
        }
    }
    // Keep the initial rows, rebuilding a long, high-value suffix by
    // sampling a mixture of three- and four-letter joins. The first
    // row at a new entry always uses fresh rings.
    void climb(string &z) {
        if (pick(2))
            z = flip({0, z}).z;
        int n = int(z.size());
        int cut = pick(4) ? pick(min(14, n - 1)) : pick(n - 1);
        n -= cut;
        Board b;
        int e = 0;
        for (int j = 0; j < n - 1; ++j) {
            assert(b.add(e, z[j]));
            e = after(e, z[j]);
        }
        int d = D(z[n - 1]);
        z.resize(n - 1);
        string chosen;
        int top = -100000;
        int allowance = 8 + pick(25);
        for (int i = 0; i < allowance; ++i) {
            int m = 0;
            while (m < 6 && !b.mark[cls[endWord[e][m]]])
                ++m;
            if (!m)
                break;
            int r = m;
            if (!i && pick(2))
                r = min(m, d);
            else if (r > 2 && !pick(6))
                r -= 1 + pick(2);
            assert(b.add(e, row(r)));
            z += row(r);
            int q = 10 * b.score + pick(15);
            if (q >= top) {
                chosen = z;
                top = q;
            }
            int best = -1, j = -1;
            int w = endWord[e][r - 1];
            for (int h = 0; h < 30; ++h) {
                int y = jump[w][h], fresh = 0;
                while (fresh < 6 && !b.mark[cls[endWord[y][fresh]]])
                    ++fresh;
                if (!fresh)
                    continue;
                int merit = 10 * fresh + pick(26) - (h >= 6 ? 44 : 0) + (h == 5 ? 6 : 0);
                if (merit > best) {
                    best = merit;
                    j = h;
                }
            }
            if (j < 0)
                break;
            z.back() = row(r, j);
            if (j >= 6)
                b.score -= 5;
            e = jump[w][j];
        }
        z = chosen;
    }
    void assess(const string &z, bool initial = false) {
        if (z.size() < 40 || z.size() > 118)
            return;
        Board b;
        if (!b.replay({0, z}) || b.score < 14 || b.score > (arm >= 4 ? 29 : 25))
            return;
        ++valid;
        string k = canonical(z);
        if (!initial && (originals.count(k) || !tested.insert(k).second))
            return;
        int count = b.count, score = b.score, t = score - 20, gaps = 0, singles = 0, doubles = 0,
            unsupported = 0;
        int motif = 0;
        for (unsigned char x : z)
            if (J(x) != 5 || D(x) == 5)
                motif = (motif * 37 + x + 1) % 17;
        int place = 0, progress = 0, dist = 721;
        vector<int> wall;
        if (t >= 6) {
            highScore(z, b);
            auto s = stats(b, false, false);
            gaps = unsupported = s.gaps;
            singles = s.singles;
            doubles = s.doubles;
        } else if (t >= 0) {
            if (!initial)
                ++offered[t];
            Solver s(z, b, false, 30000);
            gaps = int(s.loose.size());
            place = s.n3;
            int deg[C] = {};
            for (int i : s.active) {
                if (i >= Q && t == 0)
                    continue;
                for (int c : pieces[i].rings)
                    ++deg[c];
            }
            for (int i = 0; i < C; ++i)
                if (!b.mark[i]) {
                    unsupported += deg[i] == 0;
                    singles += deg[i] == 1;
                    doubles += deg[i] == 2;
                }
            if (arm >= 2 && unsupported) {
                for (int c = 0; c < C; ++c)
                    if (!b.mark[c] && !deg[c])
                        wall.push_back(c);
            }
            if (!initial && !unsupported && s.n3 >= t && C - b.count >= 29 * t) {
                ++passed[t];
                int result = s.solve(b, t, 0);
                totalNodes += s.nodes;
                peakDepth[t] = max(peakDepth[t], s.peak);
                branched[t] += s.peak > 0;
                near[t] += s.best <= 60;
                progress = (C - count) - s.best;
                dist = s.best;
                if (arm >= 2)
                    wall = s.wall;
                if (result) {
                    cout << (result == 1 ? "W " : "U ") << show(z) << " " << t << " " << s.nodes << " "
                         << (result == 1 ? s.word : "-") << endl;
                    halt = result == 1;
                    caps += result < 0;
                }
                if (s.best < nearest) {
                    nearest = s.best;
                    cout << "B " << show(z) << " " << t << " " << s.best << " " << s.nodes << " "
                         << attempts << "\n";
                }
                if (s.best <= 60 || passed[t] <= 2)
                    cout << "H " << show(z) << " " << t << " " << s.best << " " << s.nodes << "\n";
            }
        } else {
            auto s = stats(b, false, false);
            gaps = unsupported = s.gaps;
            singles = s.singles;
            doubles = s.doubles;
        }
        int q = 100 * min(score, 20) - 68 * gaps - 11 * singles - 2 * doubles;
        if (arm > 0)
            q = 125 * min(score, 20) - 170 * unsupported - 8 * gaps - 10 * singles - 2 * doubles -
                60 * max(0, t - place) + progress * 3;
        array<int, 6> key = {count / 15,           score, min(5, arm ? unsupported : gaps),
                             min(10, singles / 5), motif, arm ? min(4, place / 5) : 0};
        if (arm >= 2 && dist < 721) {
            q += 3 * (260 - min(260, dist));
            key[5] = 5 + min(12, dist / 15);
        }
        if (arm >= 4) {
            q = 300 * score - 2 * singles - doubles - (arm == 5 ? 95 : 4) * gaps;
            key[5] = min(6, gaps / 2);
        }
        auto it = slots.emplace(key, int(table.size()));
        if (it.second)
            table.push_back({z, q, nearby(wall, z)});
        else {
            auto &old = table[it.first->second];
            if (q > old.q || (q == old.q && !pick(3)))
                old = {z, q, nearby(wall, z)};
        }
    }
    int choose() {
        int best = pick(int(table.size()));
        int n = pick(6) ? 24 : 1;
        while (--n) {
            int j = pick(int(table.size()));
            if (table[j].q > table[best].q)
                best = j;
        }
        return best;
    }
    // A free end need not return to the previous permutation. Rebuild it
    // in the local labels, sometimes replacing both ends of the same path.
    void end(string &z) {
        int n = int(z.size());
        int cut = pick(6) ? pick(min(10, n - 1)) : pick(min(32, n - 1));
        z.resize(n - cut);
        int e = 0;
        Board b;
        for (int i = 0; i < int(z.size()) - 1; ++i) {
            if (!b.add(e, z[i])) {
                z.clear();
                return;
            }
            e = after(e, z[i]);
        }
        int d = D(z.back());
        z.pop_back();
        int count = 1 + pick(cut + 6);
        for (int i = 0; i < count; ++i) {
            int m = 0;
            while (m < 6 && !b.mark[cls[endWord[e][m]]])
                ++m;
            if (!m)
                break;
            int r = (!i && pick(2)) ? min(m, d) : m;
            if (!pick(4))
                r = 1 + pick(r);
            if (!b.add(e, row(r))) {
                z.clear();
                return;
            }
            int j = 5;
            if (pick(3) == 0)
                j = pick(6);
            else if (!pick(10))
                j = 29;
            z += row(r, j);
            e = after(e, z.back());
        }
        if (!z.empty())
            z.back() = row(D(z.back()));
    }
    void mutate(string &z) {
        bool reverse = pick(2);
        if (reverse)
            z = flip({0, z}).z;
        int r = pick(100), n = int(z.size());
        if (r < 30)
            end(z);
        else if (r < 50) {
            Path p = {0, z};
            if (!inside(p)) {
                z.clear();
                return;
            }
            z = p.z;
        } else if (r < 65) {
            Path p = {0, z};
            if (!pivot(p)) {
                z.clear();
                return;
            }
            z = p.z;
        } else if (r < 85) {
            const auto &other = table[choose()].z;
            int k = 1 + pick(min(30, n - 1)), m = 1 + pick(min(30, int(other.size())));
            if (pick(2))
                m = min(k, int(other.size()));
            z.resize(n - k);
            z += other.substr(other.size() - m);
        } else {
            int j = pick(n - 1);
            int d = pick(2) ? D(z[j]) : 3 + pick(4);
            z[j] = row(d, pick(6));
            if (pick(2))
                z[j + 1] = row(1 + pick(6), J(z[j + 1]));
        }
        if (z.empty())
            return;
        if (reverse)
            z = flip({0, z}).z;
    }
    // The same paired-interval edit in both arms. Only the choice of the
    // first centre differs. Crossovers use the receiving path's local labels.
    void patch(string &z, const Entry &parent) {
        int n = int(z.size());
        int i = pick(n);
        if (!parent.focus.empty()) {
            int ix = parent.focus[pick(int(parent.focus.size()))];
            if (arm == 3)
                i = ix;
            ++targeted;
        }
        int kind = pick(5);
        if (kind == 0) {
            if (i < n / 2)
                z = flip({0, z}).z;
            end(z);
            if (z.empty())
                return;
            z = flip({0, z}).z;
            end(z);
            return;
        }
        if (kind == 1) {
            int j = min(n - 2, max(0, i + pick(5) - 2));
            int l = n - 2 - j;
            int d = 3 + pick(4), join = pick(6);
            z[j] = row(d, join);
            z[l] = row(D(z[l]), backJ[join]);
            return;
        }
        if (kind == 2) {
            int a = max(0, i - pick(6)), b = min(n - 1, a + 1 + pick(10));
            if (a >= b)
                return;
            int e = 0;
            for (int j = 0; j < a; ++j)
                e = after(e, z[j]);
            int y = e;
            for (int j = a; j < b; ++j)
                y = after(y, z[j]);
            auto &v = bank[relative(e, y)];
            if (!v.empty())
                z.replace(a, b - a, v[pick(int(v.size()))].z);
            return;
        }
        const string &donor = table[choose()].z;
        int l = 1 + pick(14);
        int a = max(0, min(n - l, i - pick(l)));
        int b = min(int(donor.size()) - l, max(0, int(donor.size()) / 2 + a - n / 2));
        z.replace(a, l, donor, b, l);
        if (kind == 4) {
            int j = pick(n - 1);
            z[j] = row(D(z[j]), pick(6));
        }
        z.back() = row(D(z.back()));
    }
    void search(int first, int size, int draws, int seed) {
        for (auto &p : seeds)
            originals.insert(canonical(p.z));
        for (int i = 0; i < size; ++i)
            assess(seeds[(first + i * 73) % int(seeds.size())].z, true);
        assert(!table.empty() && !halt && !caps);
        rng.seed(seed);
        for (attempts = 0; attempts < draws && !halt; ++attempts) {
            const Entry &parent = table[choose()];
            string z = parent.z;
            if (arm >= 4 && pick(100) < 45)
                climb(z);
            else if (arm >= 2 && arm < 4 && pick(100) < 65)
                patch(z, parent);
            else
                mutate(z);
            if (!z.empty())
                assess(z);
        }
        if (arm >= 4) {
            cout << "A " << bestHigh;
            for (auto a : {high, withHole, noHole})
                for (int x : a)
                    cout << " " << x;
            cout << "\n";
        }
        if (arm >= 2)
            cout << "T " << targeted << "\n";
        cout << "S " << arm << " " << first << " " << seed << " " << attempts << " " << valid << " "
             << tested.size() << " " << table.size() << " " << totalNodes << " " << nearest << " "
             << caps;
        for (auto a : {offered, passed, branched, near, peakDepth})
            for (int x : a)
                cout << " " << x;
        cout << endl;
    }
};

} // namespace second
#ifndef SECOND_LIBRARY
int main(int argc, char **argv) {
    using namespace second;
    setup();
    assert(argc > 1);
    if (string(argv[1]) == "check") {
        string a;
        int t, h;
        while (cin >> a >> t >> h)
            report(parse(a), t, h);
        return 0;
    }
    ifstream f("second_seeds.txt");
    string a;
    while (f >> a) {
        Path p = {0, parse(a)};
        Board b;
        assert(b.replay(p) && b.score == 23 && show(p.z) == a);
        seeds.push_back(p);
    }
    assert(seeds.size() == 250);
    if (string(argv[1]) == "control") {
        for (auto &p : seeds) {
            report(p.z, 2, 1);
            report(p.z, 3, 0);
        }
        return 0;
    }
    if (string(argv[1]) == "run") {
        string z;
        bool marks[C] = {};
        enumerate(0, 5, 0, z, marks);
        int arm, first, size, draws, seed;
        while (cin >> arm >> first >> size >> draws >> seed) {
            assert(first >= 0 && first < 250 && size > 0 && size <= 250 && seed > 0 && draws > 0);
            Evolve e(arm, seed);
            e.search(first, size, draws, seed);
            if (e.halt)
                break;
        }
        return 0;
    }
    return 2;
}
#endif
