// C++17 replay of the mixed-family companion bound at length 5904.
// The only external input is a stream of integer prices, not a ring list.
#include <algorithm>
#include <array>
#include <bitset>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <map>
#include <numeric>
#include <set>
#include <stdexcept>
#include <string>
#include <vector>

namespace {
using namespace std;
constexpr int N = 5040, K = 720;
using Mask = bitset<K>;

void check(bool ok, const string& what) {
    if (!ok) throw runtime_error(what);
}

struct Mark {
    int cls, next;
    array<int, 28> join;
};
Mark graph[N];
string word[N];
map<string,int> id;
vector<Mask> complete, circles;
vector<array<int,6>> places;

void setup() {
    string p = "1234567";
    int n = 0;
    do { word[n] = p; id[p] = n++; } while (next_permutation(p.begin(), p.end()));
    map<string,Mask> sets[2];
    for (int v = 0; v < N; ++v) {
        p = word[v];
        auto& m = graph[v];
        auto pos = p.find('1');
        m.cls = id.at(p.substr(pos) + p.substr(0, pos));
        m.next = id.at(p[0] + p.substr(2) + p[1]);
        int k = 0;
        for (int w : {3, 4}) {
            string q = p.substr(0, w);
            sort(q.begin(), q.end());
            do {
                // In-order appending stays in the current rotation class.
                if (q != p.substr(0, w))
                    m.join[k++] = id.at(q.back() + p.substr(w) + q.substr(0, w - 1));
            } while (next_permutation(q.begin(), q.end()));
        }
        check(k == 28 && m.cls < K, "mark graph");
        if (v >= K) continue;
        for (int i = 0; i < 7; ++i) for (int j = 0; j <= i; ++j) {
            string s = p;
            s.erase(i, 1);
            if (j != i) s.erase(j, 1);
            rotate(s.begin(), min_element(s.begin(), s.end()), s.end());
            sets[j == i][s].set(v);
        }
    }
    for (const auto& e : sets[0]) {
        check(e.second.count() == 30, "complete support");
        complete.push_back(e.second);
    }
    for (const auto& e : sets[1]) {
        check(e.second.count() == 6, "insertion circle");
        circles.push_back(e.second);
        array<int,6> cell{};
        int i = 0;
        for (int c = 0; c < K; ++c) if (e.second[c]) cell[i++] = c;
        places.push_back(cell);
    }
    check(complete.size() == 504 && circles.size() == 840, "support counts");
}

// Relabel the first mark to 1234567, minimising over cyclic starts and
// reversal. Reversal also reverses the last six letters of every mark.
string canonical(string w) {
    string best;
    for (int flip = 0; flip < 2; ++flip) {
        int n = int(w.size());
        string ww = w + w;
        for (int start = 0; start < n; start += 7) {
            char tr[128]{};
            for (int i = 0; i < 7; ++i) tr[int(ww[start + i])] = char('1' + i);
            int k = 0;
            while (!best.empty() && k < n && tr[int(ww[start+k])] == best[k]) ++k;
            if (k == n || (!best.empty() && tr[int(ww[start+k])] > best[k])) continue;
            best.resize(n);
            for (; k < n; ++k) best[k] = tr[int(ww[start+k])];
        }
        reverse(w.begin(), w.end());
        for (int i = 0; i < n; i += 7)
            rotate(w.begin() + i, w.begin() + i + 6, w.begin() + i + 7);
    }
    return best;
}

struct Ring {
    int rows, excess, marks;
    int g() const { return 3*marks - 16*rows - 15*excess; }
    int j() const { return 8*marks - 43*rows - 33*excess; }
};
map<string,Ring> rings;

// Start after the last minimum of the cyclic row scores. Nonempty
// prefixes are positive for g > 0 and nonnegative for j >= 0.
struct Search {
    int row, hole, charge, floor, cap;
    bool used[K]{};
    int path[K], length = 0;
    int best = 0, closed = 0;
    uint64_t prefixes = 0;

    void visit(int v, int depth, int excess, int score) {
        int filled = 0;
        score += row - 6*hole;
        while (filled < 6 && !used[graph[v].cls]) {
            used[graph[v].cls] = true;
            path[length++] = v;
            ++filled;
            score += hole;
            if (score + (6-filled)*hole < floor) break;
            if (score >= floor) {
                ++prefixes;
                best = max(best, score);
                if (score > cap) throw runtime_error("open score bound exceeded");
                for (int i = 0; i < 28; ++i) {
                    int u = graph[v].join[i];
                    int add = (i >= 5), remaining = score - add*charge;
                    if (remaining + row < floor) break;
                    if (u == 0 && remaining >= floor) {
                        closed = max(closed, remaining);
                        Ring a{depth, excess + add, length};
                        string w;
                        for (int k = 0; k < length; ++k) w += word[path[k]];
                        auto entry = rings.emplace(canonical(w), a);
                        const auto& b = entry.first->second;
                        check(a.rows == b.rows && a.excess == b.excess, "inconsistent cycle");
                    }
                    if (!used[graph[u].cls]) visit(u, depth+1, excess+add, remaining);
                }
            }
            v = graph[v].next;
        }
        while (filled--) used[graph[path[--length]].cls] = false;
    }

    void run(int expected) {
        // A first jump of five or more would fail at or before the next row.
        check(cap + row - 2*charge < floor, "large jump cutoff");
        visit(0, 1, 0, 0);
        check(best == cap && closed == expected, "score maxima");
        cout << "prefixes " << prefixes << " open " << best << " closed " << closed << endl;
    }
};

string witness(const string& rows, int expected) {
    int v = 0;
    string s;
    Mask used;
    for (char k : rows) {
        for (int i = 0; i < k - '0'; ++i) {
            if (i) v = graph[v].next;
            check(!used[graph[v].cls], "witness repeats class");
            used.set(graph[v].cls);
            s += word[v];
        }
        string p = word[v];
        v = id.at(p[0] + p.substr(3) + p[2] + p[1]);  // 321
    }
    check(v == 0, "witness closure");
    auto key = canonical(s);
    Ring a{int(rows.size()), 0, int(used.count())};
    check(a.g() == expected, "witness score");
    return key;
}

struct Fixed {
    Mask ring;
    vector<Mask> allowed;
    int budget;
    int union_size = 0;
    Fixed(const string& w, Ring a) : budget(97 - a.rows - a.excess) {
        for (size_t i = 0; i < w.size(); i += 7) ring.set(graph[id.at(w.substr(i,7))].cls);
        check(int(ring.count()) == a.marks, "repeated class");
        Mask covered;
        for (const auto& s : complete) if ((s & ring).count() <= 1) {
            allowed.push_back(s);
            covered |= s;
        }
        union_size = int((covered & ~ring).count());
    }
};


// Look for a price certificate on the classes outside the ring. The
// relaxation is just a heuristic. Every rejection uses the checked y.
bool weighted(const Fixed& f) {
    constexpr int unit = 6144;
    int l[840]{}, w[K], y[K];
    for (int i = 0; i < K; ++i) w[i] = f.ring[i] ? -10000000 : 1024;
    // An insertion circle supplies at most one unit. Cyclic adjustments
    // raise the trial weights near slack circles. Integer division
    // truncates towards zero. All subsequent repairs decrease weights.
    for (int phase = 0; phase < 5; ++phase) {
        for (int& a : l) a += 500 << phase;
        for (int loop = 0; loop < (10 << phase); ++loop) {
            int j = 0;
            for (auto& cell : places) {
                int excess = -unit;
                for (int c : cell) excess += max(0, w[c]);
                int d = max(-l[j], excess/4);
                l[j++] += d;
                for (int c : cell) w[c] -= d;
            }
        }
        for (int c = 0; c < K; ++c) y[c] = f.ring[c] ? 0 : max(w[c], 0);
        for (auto& cell : places) {
            int excess = -unit;
            for (int c : cell) excess += y[c];
            for (int c : cell) if (excess > 0) {
                int d = min(y[c], excess);
                y[c] -= d;
                excess -= d;
            }
        }
        for (int c = 0; c < K; ++c)
            check(y[c] >= 0 && y[c] <= unit && (!f.ring[c] || !y[c]), "invalid weight");
        for (const auto& cell : places) {
            int sum = 0;
            for (int c : cell) sum += y[c];
            check(sum <= unit, "overweight insertion circle");
        }
        // Root at the fixed ring. A complete support can add only 29
        // child classes. Allow the seven largest such contributions.
        vector<int> costs;
        for (auto& s : f.allowed) {
            int total = 0, least = unit;
            for (int c = 0; c < K; ++c) if (s[c]) {
                total += y[c];
                least = min(least, y[c]);
            }
            costs.push_back(total - least);
        }
        check(costs.size() >= 7, "coverage arithmetic");
        sort(costs.rbegin(), costs.rend());
        if (accumulate(y, y + K, 0) > f.budget*unit + accumulate(costs.begin(), costs.begin()+7, 0)) return true;
    }
    return false;
}

struct Weighted {
    int g[N], p[K+1], fee = 50000, base, target, peak = 0;
    bool seen[K+1]{}, blocked[N]{};
    struct Support { int loss; vector<int> cells; };
    vector<Support> options;
    uint64_t count = 0;
    string key;

    // Any shortest segment reaching target has strictly positive
    // prefixes, including their outgoing surcharge. Otherwise dropping
    // that prefix leaves a shorter segment that reaches target as well.
    void visit(int v, int score) {
        score += p[g[v]] - fee;
        if (score <= 0) return;
        peak = max(peak, score);
        if (score > 3*fee) throw runtime_error("large jump cutoff exceeded");
        ++count;
        seen[g[v]] = true;
        if (score >= target) throw runtime_error("main gain reaches threshold");
        const auto& m = graph[v];
        if (!seen[g[m.next]] && !blocked[m.next]) visit(m.next, score);
        int stop = score > fee*2 ? 28 : score > fee ? 5 : 0;
        for (int i = 0; i < stop; ++i) {
            int u = m.join[i];
            if (!seen[g[u]] && !blocked[u]) visit(u, score - (i < 5 ? fee : 2*fee));
        }
        seen[g[v]] = false;
    }

    void run(const Fixed& f, Ring a, const string& w, const array<int,K+1>& prices) {
        key = w;
        copy(prices.begin(), prices.end(), p);
        for (int c = 0; c < K; ++c) check(!f.ring[c] || p[c] == 0, "absorbed class has price");
        for (int v = 0; v < N; ++v) {
            int c = graph[v].cls;
            g[v] = f.ring[c] ? K : c;
        }
        for (size_t i = 0; i < w.size(); i += 7) blocked[id.at(w.substr(i,7))] = true;
        // Contract the ring to group K. The remaining cost in the
        // tree is 859 minus the fixed cycle's cost. Root at the main:
        // each closure pays for its marks but earns only child prices.
        base = accumulate(p, p+K+1, 0) - fee*(859-a.marks-a.rows-a.excess);
        // Subtracting the least price in the support gives the most
        // optimistic choice of parent, hence a lower bound on loss.
        auto option = [&](const Mask& s, int cost) {
            Support e{fee*cost,{}};
            int least = 1000000;
            for (int i = 0; i < K; ++i) if (s[i]) {
                int c = f.ring[i] ? K : i;
                e.cells.push_back(c);
                e.loss -= p[c];
                least = min(least,p[c]);
            }
            e.loss += least;
            return e;
        };
        for (auto& loop : circles) if ((loop & f.ring).count() <= 1)
            check(option(loop, 6).loss >= 0, "bad pure loss");
        for (auto& s : f.allowed) options.push_back(option(s, 35));
        sort(options.begin(), options.end(), [](const auto& u, const auto& v){return u.loss < v.loss;});
        target = base;
        for (int i = 0; i < 7; ++i) target += options[i].loss;
        check(target > 0, "bad threshold");
        if (a.rows == 16) return; // the full main test follows in sixteen()
        for (int v = 0; v < N; ++v) if (!blocked[v]) visit(v, 0);
    }
};

#include "case16.hpp"

struct Certificate {
    int t, g;
    array<int,K+1> values;
};
vector<Certificate> load(const string& path) {
    ifstream in(path);
    check(bool(in), "cannot open " + path);
    vector<Certificate> prices(54);
    for (auto& row : prices) {
        check(bool(in >> row.t >> row.g), "price header");
        for (int& p : row.values) check(bool(in >> p) && p >= 0 && p <= 120000, "price entry");
    }
    string extra;
    check(!(in >> extra), "unexpected price data");
    return prices;
}

void replay(const vector<Certificate>& prices, bool only16) {
    setup();
    auto w16 = witness("4666466646664666", 8);
    if (only16) {
        Ring a{16,0,88};
        check(prices.back().t == 16 && prices.back().g == 8, "16-row prices");
        Weighted w;
        w.run(Fixed(w16, a), a, w16, prices.back().values);
        sixteen(w);
        return;
    }
    cout << "g > 0: ";
    Search{2, 3, 15, 1, 24}.run(12);
    check(rings.size() == 1466, "positive catalogue");
    cout << "J >= 0: ";
    Search{5, 8, 33, 0, 43}.run(25);
    check(rings.size() == 1467, "combined catalogue");
    auto w27 = witness("266646664666466466646664666", 6);
    auto w33 = witness("466466646664664666466646646664666", 12);
    int count5 = 0, count10 = 0, coverage = 0, weights = 0, next = 0;
    int matched = 0, gap = 1000000000;
    uint64_t visits = 0;
    for (const auto& [key, a] : rings) {
        check(a.g() > 0 || a.j() >= 0, "score outside catalogue");
        Fixed f(key, a);
        if (a.rows == 5) {
            check(a.g() == 10 && find(complete.begin(), complete.end(), f.ring) != complete.end(),
                  "five-row cycle must be complete");
            ++count5;
        } else if (a.rows == 10) {
            check(a.marks == 54 && a.excess == 0 && a.g() == 2, "ten-row parameters");
            ++count10;
        } else if (f.union_size < 203) {
            ++coverage;
        } else if (weighted(f)) {
            ++weights;
        } else {
            const auto& row = prices.at(next++);
            check(row.t == a.rows && row.g == a.g(), "cycle and price header disagree");
            Weighted w;
            w.run(f, a, key, row.values);
            if (key == w16) {
                check(a.rows == 16 && a.excess == 0 && a.marks == 88 && a.g() == 8, "16-row witness");
                sixteen(w);
                ++matched;
                continue;
            }
            check(a.rows != 16 && w.peak < w.target, "main gain not excluded");
            gap = min(gap, w.target - w.peak);
            visits += w.count;
            if (key == w27 || key == w33) {
                cout << "witness rows " << a.rows << " g " << a.g()
                     << " peak " << w.peak << " required " << w.target << endl;
                ++matched;
            }
        }
    }
    check(count5 == 1 && count10 == 2 && matched == 3, "exceptions or witnesses");
    check(coverage == 960 && weights == 450 && size_t(next) == prices.size(), "case accounting");
    cout << "1466 positive types + 1 additional J >= 0 type; "
         << coverage << " union, " << weights << " weights, " << next-1
         << " strict main gain (" << visits << " prefixes, minimum gap " << gap << "), 1 fixed 16" << endl;
    cout << "PASS: excluding complete pieces, g > 0 or J >= 0 leaves two (t,h,y,g)=(10,6,0,2) types" << endl;
}
} // namespace

int main(int argc, char** argv) {
    try {
        bool only16 = argc == 3 && string(argv[2]) == "--sixteen";
        check(argc == 2 || only16, "usage: rings ring_prices.txt [--sixteen]");
        replay(load(argv[1]), only16);
    } catch (const exception& e) {
        cerr << "FAIL: " << e.what() << endl;
        return 1;
    }
}
