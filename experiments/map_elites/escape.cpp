// MAP-Elites on complete and partial row strings. All book-keeping is local.
// The five watched decisions refer to the original labels of the nine parents.
#include <algorithm>
#include <array>
#include <cassert>
#include <chrono>
#include <cmath>
#include <fstream>
#include <iostream>
#include <numeric>
#include <map>
#include <random>
#include <string>
#include <unordered_set>
#include <vector>
#include <sstream>
#include <tuple>
using namespace std;
using Clock = chrono::steady_clock;
constexpr int N = 5040, C = 720, Q = 840;
int cls[N], edge[N], next2[N], jump[N][30], rv[N], backJ[30], endWord[N][6];
int arcs[Q][6], inc[C][7];
string perm[N];
vector<string> orders;
map<string, int> idx;
int D(unsigned char x) {
    return 1 + x / 30;
}
int J(unsigned char x) {
    return x % 30;
}
char row(int d, int j = 5) {
    return char((d - 1) * 30 + j);
}
int val(unsigned char x) {
    return D(x) - (J(x) < 6 ? 5 : 10);
}
string parse(const string &s) {
    string z;
    for (int i = 0; i < int(s.size());) {
        int d = s[i++] - '0', j = 5;
        if (i < int(s.size()) && s[i] == '[') {
            auto end = s.find(']', i);
            assert(end != string::npos);
            string t = s.substr(i + 1, end - i - 1);
            j = int(find(orders.begin(), orders.end(), t) - orders.begin());
            i = int(end) + 1;
        }
        assert(d >= 1 && d <= 6 && j < 30);
        z += row(d, j);
    }
    assert(!z.empty() && J(z.back()) == 5);
    return z;
}
string show(const string &z) {
    string s;
    for (auto x : z) {
        s += char('0' + D(x));
        if (J(x) != 5)
            s += "[" + orders[J(x)] + "]";
    }
    return s;
}
int after(int e, char a) {
    return jump[endWord[e][D(a) - 1]][J(a)];
}
void init() {
    ifstream f("perm.dat"), g("graph.txt");
    int count[C] = {};
    for (int i = 0; i < N; i++) {
        f >> perm[i] >> cls[i] >> edge[i];
        assert(f);
        idx.emplace(perm[i], i);
    }
    for (int q = 0; q < Q; q++)
        for (int &c : arcs[q]) {
            g >> c;
            assert(g && c >= 0 && c < C && count[c] < 7);
            inc[c][count[c]++] = q;
        }
    for (int n : count)
        assert(n == 7);
    for (string j : {"123", "1234"}) {
        do {
            orders.push_back(j);
        } while (next_permutation(j.begin(), j.end()));
    }
    for (int j = 0; j < 30; j++) {
        auto a = orders[j], b = a;
        int l = int(a.size());
        for (int i = 0; i < l; i++)
            b[l - (a[i] - '0')] = char('0' + l - i);
        backJ[j] = int(find(orders.begin(), orders.end(), b) - orders.begin());
        assert(backJ[j] < 30);
    }
    for (int e = 0; e < N; e++) {
        string x = perm[e].substr(6) + perm[e].substr(0, 6);
        rv[e] = idx.at(string(x.rbegin(), x.rend()));
        next2[e] = idx.at(x.substr(2) + x[1] + x[0]);
        for (int j = 0; j < 30; j++) {
            string y = x.substr(orders[j].size());
            for (char a : orders[j])
                y += x[a - '1'];
            jump[e][j] = idx.at(y);
        }
    }
    int save[N];
    copy_n(edge, N, save);
    for (int e = 0; e < N; e++) {
        edge[e] = save[idx.at(perm[e].substr(6) + perm[e].substr(0, 6))];
        for (int i = 0, t = e; i < 6; i++, t = next2[t])
            endWord[e][i] = t;
    }
    for (int e = 0; e < N; e++) {
        for (int t : endWord[e])
            assert(edge[e] == edge[t]);
        for (int j = 0; j < 30; j++)
            assert(jump[rv[jump[e][j]]][backJ[j]] == rv[e]);
    }
}
struct Path {
    int origin;
    string z;
};
Path flip(const Path &p) {
    string b;
    int e = p.origin;
    for (int i = 0; i < (int)p.z.size(); i++) {
        char x = p.z[i];
        b += row(D(x), i ? backJ[J(p.z[i - 1])] : 5);
        int w = endWord[e][D(x) - 1];
        e = i + 1 == int(p.z.size()) ? rv[w] : jump[w][J(x)];
    }
    reverse(b.begin(), b.end());
    return {e, b};
}
// Archive an elite's actual wall of blocked exits and used classes, never infer
// an exclusion about its descendants. A replaced end can undo any conflict.
struct Board {
    bool mark[C]{}, ban[Q]{};
    int count = 0, score = 0;
    bool add(int e, char x) {
        for (int i = 0; i < D(x); i++) {
            int c = cls[endWord[e][i]];
            if (mark[c])
                return false;
            mark[c] = true;
        }
        ban[edge[e]] = true;
        count += D(x);
        score += val(x);
        return true;
    }
    bool replay(const Path &p) {
        int e = p.origin;
        for (char x : p.z) {
            if (!add(e, x))
                return false;
            e = after(e, x);
        }
        return true;
    }
};
struct Parts {
    int a[C + 1];
    const Board *b;
    Parts(const Board &v) : b(&v) {
        for (int i = 0; i < C; i++)
            a[i] = v.mark[i] ? C : i;
        a[C] = C;
    }
    int get(int c) {
        while (a[c] != c) {
            a[c] = a[a[c]];
            c = a[c];
        }
        return c;
    }
    bool legal(int q) {
        if (b->ban[q])
            return false;
        int r[6];
        for (int j = 0; j < 6; j++) {
            r[j] = get(arcs[q][j]);
            for (int i = 0; i < j; i++)
                if (r[i] == r[j])
                    return false;
        }
        return true;
    }
    void join(int q) {
        int x = C;
        for (int c : arcs[q])
            x = min(x, get(c));
        for (int c : arcs[q])
            if (get(c) == C)
                x = C;
        for (int c : arcs[q])
            a[get(c)] = x;
    }
    int only(int v) {
        if (get(v) != v || b->mark[v])
            return -2;
        int q = -1;
        for (int t : inc[v])
            if (legal(t)) {
                if (q >= 0)
                    return -2;
                q = t;
            }
        return q;
    }
    // Replay both OLD certificates. For a step we require the same singleton,
    // the same unique legal edge, and for the final cut, the same isolated set.
    bool isolated(int v, const vector<int> &expected) {
        int x = get(v);
        if (x == C)
            return false;
        vector<int> found;
        for (int c = 0; c < C; c++)
            if (get(c) == x) {
                found.push_back(c);
                for (int q : inc[c])
                    if (legal(q))
                        return false;
            }
        return found == expected;
    }
    pair<int, int> signature() {
        int m = 0, loss = 0;
        int watch[5] = {21, 61, 67, 112, 171}, req[5] = {605, 368, 499, 622, 637};
        for (int t = 0; t < 5; t++) {
            int v = watch[t], q = req[t];
            if (only(v) != q)
                continue;
            bool alone = true;
            for (int c = 0; c < C; c++)
                if (c != v && get(c) == v) {
                    alone = false;
                    break;
                }
            if (!alone)
                continue;
            m |= 1 << t;
            if (t < 3)
                join(q);
            else if ((m & 7) == 7) {
                Parts u = *this;
                u.join(q);
                if (t == 3 && u.isolated(66, {66}))
                    loss |= 1;
                if (t == 4 && u.isolated(171, {171, 172, 173, 181, 205, 517}))
                    loss |= 2;
            }
        }
        return {m, loss};
    }
    // Contract all forced choices. Continue past isolates for the ranking
    // penalty only. The first isolated component is decisive for this path.
    pair<int, int> closure() {
        int n = 0;
        for (;;) {
            int degree[C + 1] = {}, last[C + 1] = {}, bad = 0, forced = -1;
            for (int q = 0; q < Q; q++)
                if (legal(q)) {
                    for (int c : arcs[q]) {
                        int x = get(c);
                        ++degree[x];
                        last[x] = q;
                    }
                }
            int left = 0;
            for (int i = 0; i <= C; i++)
                if (get(i) == i) {
                    left++;
                    bad += degree[i] == 0;
                    if (degree[i] == 1 && (forced < 0 || i == C))
                        forced = last[i];
                }
            if (left == 1)
                return {0, n};
            if (forced < 0)
                return {bad, n};
            join(forced);
            ++n;
        }
    }
};
struct Stats {
    int gaps = 0, singles = 0, doubles = 0, mask = 0, old = 0, bad = -1, steps = 0;
};
Stats stats(const Board &b, bool signature, bool deep) {
    Stats s;
    int deg[C] = {};
    for (int q = 0; q < Q; q++)
        if (!b.ban[q]) {
            int n = 0;
            for (int c : arcs[q])
                if (b.mark[c] && ++n == 2)
                    break;
            if (n < 2)
                for (int c : arcs[q])
                    deg[c]++;
        }
    for (int c = 0; c < C; c++)
        if (!b.mark[c]) {
            s.gaps += deg[c] == 0;
            s.singles += deg[c] == 1;
            s.doubles += deg[c] == 2;
        }
    if (signature)
        tie(s.mask, s.old) = Parts(b).signature();
    if (deep || (b.score == 20 && !s.gaps))
        tie(s.bad, s.steps) = Parts(b).closure();
    return s;
}
// Short interval replacements grouped by the relative permutation between
// both fixed boundaries. The same substitution works under any relabelling.
struct Fragment {
    string z;
    int gain;
};
vector<Fragment> bank[N];
int relative(int e, int y) {
    char tr[8];
    for (int i = 0; i < 7; i++)
        tr[perm[e][i] - '0'] = char('1' + i);
    string r = perm[y];
    for (char &x : r)
        x = tr[x - '0'];
    return idx.at(r);
}
void enumerate(int e, int budget, int score, string &z, bool *seen) {
    if (z.size() >= 4)
        return;
    for (int d = 6; d >= max(1, 6 - budget); d--) {
        bool ok = true;
        for (int k = 0; k < d; k++)
            if (seen[cls[endWord[e][k]]])
                ok = false;
        if (!ok)
            continue;
        for (int k = 0; k < d; k++)
            seen[cls[endWord[e][k]]] = true;
        for (int j = 0; j < 6; j++) {
            int y = jump[endWord[e][d - 1]][j];
            if (seen[cls[y]])
                continue;
            z += row(d, j);
            bank[y].push_back({z, score + d - 5});
            enumerate(y, budget - 6 + d, score + d - 5, z, seen);
            z.pop_back();
        }
        for (int k = 0; k < d; k++)
            seen[cls[endWord[e][k]]] = false;
    }
}

// The optional "variety" experiment freezes counts from the previous study.
// These keys are used only for ranking complete, surviving score-20 parents.
// Neither the archive nor the legal edits use the keys to reject a route.
struct History {
    using Order = vector<int>;
    using Graph = array<unsigned char, C + Q>;
    map<Order, int> byOrder;
    map<Graph, int> byGraph;
    static pair<Order, Graph> layout(const string &z) {
        Board b;
        Order order;
        int e = 0;
        for (char x : z) {
            bool ok = b.add(e, x);
            assert(ok);
            for (int i = 0; i < D(x); ++i)
                order.push_back(cls[endWord[e][i]]);
            e = after(e, x);
        }
        assert(b.score == 20);
        Graph graph{};
        copy_n(b.mark, C, graph.begin());
        for (int q = 0; q < Q; ++q) {
            int hits = 0;
            for (int c : arcs[q])
                hits += b.mark[c];
            graph[C + q] = !b.ban[q] && hits <= 1;
        }
        return {order, graph};
    }
    static pair<Order, Graph> keys(const string &z) {
        auto a = layout(z), b = layout(flip({0, z}).z);
        return {min(a.first, b.first), min(a.second, b.second)};
    }
    void load() {
        int size, count, total = 0;
        string text;
        cin >> size;
        assert(cin && size == 613);
        for (int i = 0; i < size; ++i) {
            cin >> count >> text;
            assert(cin && count > 0);
            auto k = keys(parse(text));
            byOrder[k.first] += count;
            byGraph[k.second] += count;
            total += count;
        }
        assert(total == 241632 && byOrder.size() == 393 && byGraph.size() == 372);
    }
    pair<int, int> counts(const string &z) const {
        auto k = keys(z);
        auto o = byOrder.find(k.first);
        auto g = byGraph.find(k.second);
        return {o == byOrder.end() ? 0 : o->second, g == byGraph.end() ? 0 : g->second};
    }
};

struct Elite {
    Path p;
    double quality;
    int score;
    double priority;
};
vector<Path> seeds;
struct Run {
    mt19937_64 rng;
    int policy, source;
    const History *history;
    bool discount;
    bool supplied = false;
    int changedParents = 0;
    vector<Elite> elites;
    map<array<int, 5>, int> pos;
    unordered_set<string> tested;
    long long attempts = 0, valid = 0, scored = 0, zero = 0, escape = 0, pass = 0;
    int best = 9999;
    Path bestRoute{};
    int pick(int n) {
        assert(n > 0);
        return int(rng() % n);
    }
    Run(int a, int b, int seed, const History *h = nullptr)
        : rng(seed), policy(a == 4 ? 3 : a), source(b), history(h), discount(a == 4) {}
    // The old parents share labels, so keep the other end aligned on each
    // edit. If reading in reverse, transform all letters back before scoring.
    bool tail(Path &p) {
        bool rev = pick(2);
        if (rev)
            p = flip(p);
        int n = int(p.z.size()), drop = pick(100) < 70 ? pick(min(8, n)) : pick(n);
        n -= drop;
        p.z.resize(n);
        Board b;
        int e = p.origin;
        for (int i = 0; i < n - 1; i++) {
            bool ok = b.add(e, p.z[i]);
            assert(ok);
            e = after(e, p.z[i]);
        }
        // Vary last row length as well as join, then grow an entirely new end.
        int remain = 1 + pick(12);
        bool first = true;
        int bias = pick(5);
        while (remain--) {
            int avail = 0;
            while (avail < 6 && !b.mark[cls[endWord[e][avail]]])
                avail++;
            if (!avail)
                return false;
            int d = avail;
            if (first && pick(4))
                d = min(avail, D(p.z.back()));
            else
                while (d > 1 && pick(8) == 0)
                    d--;
            d = min(d, 25 - b.score);
            if (d <= 0)
                return false;
            if (first) {
                p.z.pop_back();
                first = false;
            }
            bool ok = b.add(e, row(d));
            assert(ok);
            p.z += row(d);
            if (b.score == 20 || !remain || b.score < 3)
                break;
            int w = endWord[e][d - 1], which = -1;
            double bestMerit = -1e6;
            for (int j = 0; j < 30; j++) {
                int y = jump[w][j], a = 0;
                while (a < 6 && !b.mark[cls[endWord[y][a]]])
                    a++;
                if (!a)
                    continue;
                double merit =
                    a - (j >= 6 ? 5. : 0.) + (bias == 0 ? 5. : 1.75) * pick(10000) * .0001;
                if (merit > bestMerit) {
                    bestMerit = merit;
                    which = j;
                }
            }
            if (which < 0)
                break;
            p.z.back() = row(d, which);
            if (which >= 6)
                b.score -= 5;
            e = jump[w][which];
        }
        if (b.score < 6 || p.z.size() > 110)
            return false;
        if (rev)
            p = flip(p);
        return true;
    }
    bool inside(Path &p) {
        int n = int(p.z.size());
        if (n < 3)
            return false;
        int i = pick(n - 1), k = i + 1 + pick(min(n - i - 1, 6)), e = p.origin;
        for (int t = 0; t < i; t++)
            e = after(e, p.z[t]);
        int y = e, base = 0;
        for (int t = i; t < k; t++) {
            y = after(y, p.z[t]);
            base += val(p.z[t]);
        }
        const auto &a = bank[relative(e, y)];
        if (a.empty())
            return false;
        int choice = -1, bestGain = -20, allow = pick(5);
        for (int trial = 0; trial < min(60, int(a.size()) + 5); trial++) {
            int j = pick(int(a.size()));
            if (a[j].gain < base - allow || a[j].gain <= bestGain ||
                p.z.compare(i, k - i, a[j].z) == 0)
                continue;
            choice = j;
            bestGain = a[j].gain;
        }
        if (choice < 0)
            return false;
        p.z.replace(i, k - i, a[choice].z);
        return true;
    }
    bool pivot(Path &p) {
        int n = int(p.z.size()), i = pick(n - 1);
        int j = pick(pick(6) ? 6 : 30), d = pick(3) ? D(p.z[i]) : 3 + pick(4);
        if (p.z[i] == row(d, j))
            return false;
        p.z[i] = row(d, j);
        return true;
    }
    void consider(const Path &p, bool initial = false) {
        Board b;
        if (!b.replay(p) || b.score < 6 || b.score > 20)
            return;
        ++valid;
        // Collapse reverse spellings even when the starting letters differ.
        const auto alternate = flip(p).z;
        auto key = min(alternate, p.z);
        bool fresh = tested.insert(key).second;
        if (!fresh && !initial)
            return;
        const bool full = b.score == 20, watch = source == 0;
        auto s = stats(b, watch, false);
        if (initial && watch)
            assert(!s.gaps && s.old && s.bad > 0);
        if (!initial && full) {
            ++scored;
            if (!s.gaps) {
                ++zero;
                if (!s.old)
                    ++escape;
                if (!s.bad)
                    ++pass;
                // Keep examples of failed certificates, and every survivor.
                if (!s.bad || zero <= 4 || (!s.old && escape <= 6) || s.bad < best) {
                    cout << "H " << p.origin << " " << show(p.z) << " " << s.mask << " " << s.old
                         << " " << s.bad << " " << s.steps << " " << s.singles << " " << s.doubles
                         << "\n";
                }
                if (s.bad < best) {
                    best = s.bad;
                    bestRoute = p;
                }
            }
        }
        // Archive by path length, score band, immediate gaps and two
        // structural coordinates. The baseline sees only the first three.
        int singleBin = policy ? min(18, s.singles / 3) : 0;
        int profile = policy ? (watch ? s.mask : min(15, s.doubles / 6)) : 0;
        if (policy == 3) {
            // Distinguish alternate local structures with the same number
            // of gaps. Coarse bins leave room for neutral replacements.
            int motif = 0;
            for (char x : p.z)
                if (J(x) != 5 || D(x) == 5)
                    motif = (motif * 37 + (unsigned char)x + 1) % 13;
            profile = motif + 13 * (watch ? int(s.old != 0) : 0);
            singleBin = min(9, s.singles / 5);
        }
        array<int, 5> cell = {b.count / 20, b.score / 2, min(4, s.gaps), singleBin, profile};
        double quality = b.score - 0.65 * s.gaps;
        if (policy) {
            quality -= .060 * s.singles + .011 * s.doubles + .003 * b.count;
            if (watch)
                quality -= .75 * bool(s.old) + .22 * bool((s.mask & 7) == 7);
            if (policy == 2 && b.score >= 16 && s.gaps <= 2) {
                if (s.bad < 0)
                    tie(s.bad, s.steps) = Parts(b).closure();
                quality -= min(4., .20 * s.bad);
            }
            if (policy == 3) {
                quality -= .060 * s.singles + .012 * s.doubles;
                if (full && !s.gaps)
                    quality += s.bad ? 0.25 : 2.0;
            }
        }
        double priority = quality;
        if (history && !initial && full && !s.gaps && !s.bad) {
            auto n = history->counts(p.z);
            if (supplied)
                cout << "F " << attempts << "\n";
            cout << "D " << p.origin << " " << show(p.z) << " " << n.first << " " << n.second
                 << "\n";
            // Both arms still emit every survivor and keep the usual quality
            // comparison for archive admission. Only parent selection differs.
            if (discount)
                priority -= 0.20 * (min(10., log2(1. + n.first)) + min(10., log2(1. + n.second)));
        }
        auto at = pos.find(cell);
        if (at == pos.end()) {
            pos.emplace(cell, int(elites.size()));
            elites.push_back({p, quality, b.score, priority});
        } else {
            auto &v = elites[at->second];
            if (quality > v.quality || (quality == v.quality && pick(3) == 0))
                v = {p, quality, b.score, priority};
        }
    }
    void run(int ms, int fixed, int startSeed = 0) {
        auto tick = Clock::now();
        if (startSeed) {
            supplied = true;
            for (int h = 0; h < 12; h++) {
                string text;
                cin >> text;
                assert(cin);
                Path p = {0, parse(text)};
                Board b;
                bool ok = b.replay(p);
                assert(ok && b.score == 20);
                consider(p, true);
            }
            cout << "I " << elites.size() << "\n";
            // Tie breaking during insertion can consume different numbers of
            // draws. Reset before the first edit of each matched trial.
            rng.seed(startSeed);
        } else if (source == 0) {
            for (int i = 0; i < 9; i++)
                consider(seeds[i], true);
        } else {
            for (int h = 0; h < 12; h++)
                consider(seeds[9 + pick(int(seeds.size()) - 9)], true);
        }
        // Old routes are never a discovery, whichever seed a search used.
        for (auto &p : seeds)
            tested.insert(min(p.z, flip(p).z));
        for (;;) {
            if (fixed && attempts >= fixed)
                break;
            if (!fixed && !(attempts % 256) &&
                chrono::duration<double, milli>(Clock::now() - tick).count() >= ms)
                break;
            ++attempts;
            int a = pick(int(elites.size())), rounds = pick(8) ? (policy == 3 ? 32 : 6) : 1;
            int original = a;
            for (int t = 1; t < rounds; t++) {
                int b = pick(int(elites.size()));
                if (history && elites[b].quality > elites[original].quality)
                    original = b;
                if (elites[b].priority > elites[a].priority)
                    a = b;
            }
            if (history && a != original)
                ++changedParents;
            Path p = elites[a].p;
            int r = pick(100);
            bool ok;
            if (policy == 3 && r >= 85) {
                // Splice a suffix of an independently selected elite.
                // Replay relabels the suffix at the replacement boundary.
                const string &other = elites[pick(int(elites.size()))].p.z;
                int l = pick(min(18, int(p.z.size()) - 1)) + 1;
                int m = pick(min(18, int(other.size()))) + 1;
                if (pick(2))
                    m = min(l, int(other.size()));
                p.z.resize(p.z.size() - l);
                p.z += other.substr(other.size() - m);
                ok = true;
            } else
                ok = r < 51 ? tail(p) : r < 90 ? inside(p) : pivot(p);
            if (ok && p.z.size() >= 2 && p.z.size() <= 110)
                consider(p);
            if ((!history && pass >= 4) || tested.size() > 250000)
                break;
        }
        double elapsed = chrono::duration<double>(Clock::now() - tick).count();
        if (history)
            cout << "P " << changedParents << "\n";
        cout << "S " << attempts << " " << valid << " " << tested.size() << " " << elites.size()
             << " " << scored << " " << zero << " " << escape << " " << pass << " " << best << " "
             << elapsed << endl;
    }
};
#ifndef MAP_ELITES_LIBRARY
int main(int argc, char **argv) {
    init();
    ifstream f("seeds.txt");
    int origin;
    string route;
    while (f >> origin >> route) {
        Path p = {origin, parse(route)};
        auto undo = flip(flip(p));
        assert(undo.origin == origin && undo.z == p.z);
        Board b;
        bool ok = b.replay(p);
        assert(ok && b.score == 20);
        seeds.push_back(p);
    }
    assert(seeds.size() > 10);
    if (argc == 2 && string(argv[1]) == "check") {
        while (cin >> origin >> route) {
            Path p = {origin, parse(route)};
            Board b;
            bool ok = b.replay(p);
            assert(ok);
            Stats s = stats(b, true, true);
            cout << b.score << " " << b.count << " " << s.gaps << " " << s.singles << " "
                 << s.doubles << " " << s.mask << " " << s.old << " " << s.bad << " " << s.steps
                 << " " << flip(p).origin << " " << show(flip(p).z) << endl;
        }
        return 0;
    }
    History previous;
    bool supplied = argc == 2 && string(argv[1]) == "starts";
    bool variety = supplied || (argc == 2 && string(argv[1]) == "variety");
    assert(argc == 1 || variety);
    if (variety)
        previous.load();
    string z;
    bool seen[C] = {};
    enumerate(0, 5, 0, z, seen);
    int a, b, seed, ms, fixed;
    while (cin >> a >> b >> seed >> ms >> fixed) {
        assert((b == 0 || b == 1) && seed > 0 && ms > 0 && ms <= 60000 && fixed >= 0);
        assert(variety ? ((a == 3 || a == 4) && fixed > 0 && fixed <= 240000)
                       : (a >= 0 && a <= 3));
        assert(!supplied || (a == 3 && b == 1));
        Run(a, b, seed, variety ? &previous : nullptr).run(ms, fixed, supplied ? seed : 0);
    }
    return 0;
}
#endif
