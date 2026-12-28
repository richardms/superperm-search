// CPU reference from the verified Stage8Cloud.cpp, source SHA-256
// 304ec6fa56410e58874a6902abde9bd0ab0a3dc66279f0ce8fcef5aeed333e48.
// Only the Quick traversal adds optional sample-stop / checkpoint hooks.
#pragma once
#ifdef _WIN32
#include <intrin.h>
#else
static inline void _BitScanForward64(unsigned long *b, unsigned long long v) { *b = __builtin_ctzll(v); }
#define __popcnt64 __builtin_popcountll
#endif
#include <algorithm>
#include <array>
#include <cstdint>
#include <iostream>
#include <map>
#include <stdexcept>
#include <string>
using namespace std;
constexpr int N = 5040;
struct Position {
    int colour, next, joins[150];
} graph[N];
void require(bool b) {
    if (!b)
        throw logic_error("failed check");
}
string words[N];
void init() {
    map<string, int> index;
    string p = "1234567";
    int n = 0;
    do {
        words[n] = p;
        index[p] = n++;
    } while (next_permutation(p.begin(), p.end()));
    require(n == N);
    for (const auto &kv : index) {
        p = kv.first;
        auto &g = graph[kv.second];
        size_t k = p.find('1');
        g.colour = index.at(p.substr(k) + p.substr(0, k));
        require(g.colour < 720);
        g.next = index.at(p.substr(0, 1) + p.substr(2) + p[1]);
        int j = 0;
        for (int w : {3, 4, 5}) {
            string a = p.substr(0, w);
            sort(a.begin(), a.end());
            do {
                string z = p.substr(w) + a;
                bool ok = (p.substr(0, w) != a);
                for (int k = 1; k < w; k++)
                    if (p.substr(k) == z.substr(0, 7 - k))
                        ok = false;
                g.joins[j++] = ok ? index.at(z.substr(6) + z.substr(0, 6)) : -1;
            } while (next_permutation(a.begin(), a.end()));
        }
        require(j == 150);
    }
}
int fibre[504][30];
void setup() {
    map<string, int> look;
    int counts[504]{};
    for (int i = 0; i < 720; i++) {
        for (int a = 0; a < 7; a++)
            for (int b = a + 1; b < 7; b++) {
                string t;
                for (char c : words[i])
                    if (c != '1' + a && c != '1' + b)
                        t += c;
                auto k = min_element(t.begin(), t.end()) - t.begin();
                t = t.substr(k) + t.substr(0, k);
                int j = look.emplace(t, int(look.size())).first->second;
                require(j < 504 && counts[j] < 30);
                fibre[j][counts[j]++] = i;
            }
    }
    for (int c : counts)
        require(c == 30);
}

// U(k) for zero repeats from five.cpp.
int U(int k) {
    if (k < 0)
        return -1000;
    return k < 6 ? 5 * k : k < 9 ? 25 : k < 13 ? 29 : k < 20 ? 33 : k < 24 ? 36 : k < 31 ? 40 : 43;
}

#include <atomic>
#include <thread>
#include <vector>
#include <mutex>
#include <fstream>
#include <sstream>
#include <chrono>
#include <cstring>
#include <set>
#include <iomanip>
using LL = uint64_t;
constexpr int MX = 8, MR = 120, INF = 3000;
struct Profile {
    int d, u, mixed, Xmin, Xmax, lo, hi;
    int minS = INF, maxR = 0, altCount = 0;
    int floor1[MR][MX], floor4[MR][MX], floor5[MR][MX];
    int dynF[MX], dynS[MX], later[MR], need[MR][MX][80]{};
    int V[MR][MX]{}, extend[MR][MX]{};
    explicit Profile(int D, int Uc, int mix, int a, int b, int l = 0, int h = 30)
        : d(D), u(Uc), mixed(mix), Xmin(a), Xmax(b), lo(l), hi(h) {
        require(d >= 0 && d <= 3 && u >= 5 && u <= 10 && mixed >= 0 && mixed <= 2 && a >= 0 && a <= b &&
                b < MX && l >= 0 && l <= h && h <= 30);
        // V is standalone. extend includes the possible charge immediately before the suffix.
        for (int k = 0; k < MR; k++)
            for (int j = 0; j < MX; j++) {
                int w = j ? -INF : U(k);
                if (j)
                    for (int n = 1; n < k; n++)
                        for (int m = 1; m <= min(2, j); m++)
                            w = max(w, U(n) + V[k - n][j - m] - 33 * m);
                V[k][j] = min(U(k), w);
                if (k)
                    for (int m = 1; m <= min(2, j); m++)
                        w = max(w, V[k][j - m] - 33 * m);
                extend[k][j] = min(U(k), w);
                floor1[k][j] = floor4[k][j] = floor5[k][j] = INF;
                dynF[j] = dynS[j] = later[k] = INF;
            }
        // For eight closures, mix is the number of companions. a..b bound main x.
        // Distinct options with a common (r,x,s) are relaxed to the weakest threshold.
        if (!mixed) {
            // Regression on a previously enumerated all-five case.
            require(u == 10 && a == 0 && b == 0);
            for (int B = l; B <= h; B++)
                need[80 - B][0][3 * B + 29] = 290;
        } else {
            const int p = 8 - mixed, R = 132 - 5 * p, J = 148 - 25 * p, G = 72 - 10 * p;
            const int xmax = (43 - J + 2 * mixed) / 10;
            require(u == 8 && d == 0 && xmax < MX);
            struct C {
                int t, y, v, g, q;
            };
            vector<C> pool{{10, 0, 2, 2, 1}};
            for (int t = 1; t < R; t++)
                for (int y = 0; y <= xmax; y++)
                    for (int h0 = 0; h0 <= 5 * t; h0++) {
                        int v = 5 * t - 8 * h0 - 33 * y, g = 2 * t - 3 * h0 - 15 * y;
                        if (v >= 0 || g > 0 || J + 10 * y - v - 2 * (mixed - 1) > 43 ||
                            G + y - g - 2 * (mixed - 1) > 24)
                            continue;
                        pool.push_back({t, y, v, g, 0});
                    }
            auto offer = [&](C i, C j) {
                for (int x = a; x <= b; x++) {
                    int X = x + i.y + j.y;
                    if (X > xmax)
                        break;
                    int last = min((43 - J - 10 * X + i.v + j.v) / 3, 24 - G - X + i.g + j.g);
                    for (int B = 0; B <= last; B++) {
                        int r = R - X - B - i.t - j.t, s = J + 10 * X + 3 * B - i.v - j.v;
                        int holes = 5 * r - 33 * x - s;
                        if (r < 1 || s > 43 || holes < 0 || holes > 40 * r || holes % 8 || s > V[r][x])
                            continue;
                        require(s >= -29 && r < MR - 1 &&
                                8 * (G + X + B - i.g - j.g) == 3 * s + r - 21 * x);
                        const int span[] = {85, 85, 85, 82, 79, 73, 70, 69, 69, 69, 66, 66, 63};
                        if (s >= 31 && r > span[s - 31])
                            continue;
                        int &limit = need[r][x][s + 29], n = 29 * p + 53 * (i.q + j.q);
                        if (!limit || n < limit)
                            limit = n;
                    }
                }
            };
            for (size_t i = 0; i < pool.size(); i++) {
                if (mixed == 1)
                    offer(pool[i], {0, 0, 0, 0, 0});
                else
                    for (size_t j = 0; j <= i; j++)
                        offer(pool[i], pool[j]);
            }
        }
        for (int r = 1; r < MR; r++)
            for (int z = 0; z < MX; z++)
                for (int s = -29; s <= 43; s++)
                    if (need[r][z][s + 29]) {
                        altCount++;
                        minS = min(minS, s);
                        maxR = max(maxR, r);
                        int F = (s - 43) / 2;
                        for (int i = 0; i <= r; i++) {
                            if (i >= r - r / 2)
                                later[i] = min(later[i], s - F + 1);
                            int k = r - i;
                            for (int x = 0; x <= z; x++) {
                                dynF[x] = min(dynF[x], F);
                                dynS[x] = min(dynS[x], s);
                                int f = s - extend[k][z - x];
                                if (i <= r / 2)
                                    f = max(f, F);
                                floor1[i][x] = min(floor1[i][x], f);
                                if (x + 1 <= z && k)
                                    floor4[i][x] = min(floor4[i][x], s + 33 - V[k][z - x - 1]);
                                if (x + 2 <= z && k)
                                    floor5[i][x] = min(floor5[i][x], s + 66 - V[k][z - x - 2]);
                            }
                        }
                    }
        require(altCount > 0);
    }
};
struct Counts {
    LL nodes = 0, hits = 0, pass = 0;
    int peak = 0;
    void add(const Counts &q) {
        nodes += q.nodes;
        hits += q.hits;
        pass += q.pass;
        peak = max(peak, q.peak);
    }
};

struct Root {
    int r, s, x, peak;
    array<short, 34> start;
    array<unsigned char, 34> len;
};
mutex io;
struct PauseBlock {};
LL memberships[720][8]{}, supports[504][12]{};
void initMasks() {
    for (int a = 0; a < 504; a++)
        for (int v : fibre[a]) {
            memberships[v][a / 64] |= 1ULL << (a % 64);
            supports[a][v / 64] |= 1ULL << (v % 64);
        }
}
struct Available {
    LL seen[8]{}, twice[8]{};
    void add(int v) {
        for (int i = 0; i < 8; i++) {
            LL z = memberships[v][i];
            twice[i] |= seen[i] & z;
            seen[i] |= z;
        }
    }
};
struct Engine {
    const Profile &c;
    Available levels[MR];
    LL present[12]{};
    void mark(int v) {
        used[v] = 1;
        present[v / 64] |= 1ULL << (v % 64);
    }
    void unmark(int v) {
        used[v] = 0;
        present[v / 64] &= ~(1ULL << (v % 64));
    }
    int unionSize(int r) {
        LL outside[12]{};
        auto &a = levels[r];
        for (int w = 0; w < 8; w++) {
            LL z = ~a.twice[w];
            if (w == 7)
                z &= (1ULL << 56) - 1;
            while (z) {
                unsigned long bit;
                _BitScanForward64(&bit, z);
                z &= z - 1;
                auto &add = supports[64 * w + bit];
                for (int k = 0; k < 12; k++)
                    outside[k] |= add[k];
            }
        }
        int n = 0;
        for (int k = 0; k < 12; k++)
            n += int(__popcnt64(outside[k] & ~present[k]));
        return n;
    }
    unsigned char used[720]{};
    short start[120]{};
    unsigned char len[120]{};
    Counts count;
    std::atomic<LL> *heartbeat = nullptr;
    std::atomic<bool> *stop = nullptr;
    vector<Root> *jobs = nullptr;
    explicit Engine(const Profile &profile) : c(profile) {}
    std::ostringstream leads;
    string samples;
    void sample(int r, int x, int s) {
        if (count.pass > (jobs ? 65536 : 1024))
            return;
        char data[93]{};
        for (int k = 0; k < 720; k++)
            if (used[k])
                data[k / 8] |= char(1u << (k % 8));
        data[90] = char(r);
        data[91] = char(x);
        data[92] = char(s + 29);
        samples.append(data, 93);
    }
    void test(int n0, int r, int x, int s, int fast) {
        ++count.hits;
        unsigned char may[720]{};
        int covered = fast;
        if (!c.mixed)
            for (auto &f : fibre) {
                int n = 0;
                for (int y : f)
                    if (used[y] && ++n == 2)
                        break;
                if (n < 2)
                    for (int y : f)
                        if (!used[y] && !may[y]) {
                            may[y] = 1;
                            covered++;
                        }
            }
        count.peak = max(count.peak, covered);
        if (covered >= n0) {
            // With only five-row pieces and pure loops, every class off the main
            // belongs to an eligible support of one of those two kinds.
            if (!c.mixed) {
                int b = 140 - c.d - 6 * c.u - r - x;
                if (b > 0) {
                    for (int a = 0; a < 5040; a++) {
                        int q = a, n = 0, v[6];
                        do {
                            v[n++] = graph[q].colour;
                            q = graph[q].next;
                            if (q < a)
                                break;
                        } while (q != a);
                        if (q != a)
                            continue;
                        int hits = 0;
                        for (int j : v)
                            hits += used[j];
                        if (hits <= 1)
                            for (int j : v)
                                may[j] = 1;
                    }
                }
                for (int i = 0; i < 720; i++)
                    if (!used[i] && !may[i])
                        return;
            }
            ++count.pass;
            sample(r, x, s);
            if (count.pass > 16)
                return;

            leads << "LEAD r=" << r << " x=" << x << " s=" << s << " eligible=" << covered
                  << " need=" << n0;
            for (int i = 1; i <= r; i++)
                leads << " " << words[start[i]] << "/" << int(len[i]);
            leads << endl;
        }
    }
    void explore(int m, int r, int s, int x, int peak) {
        auto &a = graph[m];
        int stop = s >= c.floor5[r][x] ? 150 : (s >= c.floor4[r][x] ? 30 : 6);
        if (stop == 6 && s + 5 < c.floor1[r + 1][x])
            return;
        for (int j = 0; j < stop; j++) {
            int v = a.joins[j];
            if (v < 0 || used[graph[v].colour])
                continue;
            int w = (j >= 6) + (j >= 30);
            dfs(v, r + 1, s - 33 * w, x + w, peak);
        }
    }
    void dfs(int m, int r, int s, int x, int peak) {
        int cut = max(c.floor1[r][x], min(c.dynF[x], c.dynS[x] - peak));
        if (s + 5 < cut)
            return;
        int y = m, l = 0;
        start[r] = (short)m;
        s -= 43;
        levels[r] = levels[r - 1];
        while (l < 6) {
            auto &a = graph[y];
            if (used[a.colour])
                break;
            ++l;
            mark(a.colour);
            levels[r].add(a.colour);
            s += 8;
            if (s >= cut) {
                if ((++count.nodes % 1000000) == 0 && heartbeat) {
                    ++(*heartbeat);
                    if (stop->load())
                        throw PauseBlock{};
                }
                len[r] = (unsigned char)l;
                int h = (s >= c.later[r]) ? 1000 : max(peak, s);
                int need = (s >= -29 && s <= 43) ? c.need[r][x][s + 29] : 0;
                if (c.mixed && (need || r >= 40 && r % 6 == 0)) {
                    int covered = unionSize(r);
                    if (need)
                        test(need, r, x, s, covered);
                    // Descendants and longer choices of this row only add used classes.
                    if (covered < 29 * (8 - c.mixed))
                        break;
                } else if (need)
                    test(need, r, x, s, 0);
                if (jobs && (r >= 27 || (r >= 14 && s <= -8))) {
                    Root job{r, s, x, h};
                    copy_n(start, r + 1, job.start.begin());
                    copy_n(len, r + 1, job.len.begin());
                    jobs->push_back(job);
                } else {
                    explore(y, r, s, x, h);
                }
            }
            y = a.next;
        }
        while (l--) {
            unmark(graph[m].colour);
            m = graph[m].next;
        }
    }
    void process(const Root &t) {
        int y = -1;
        for (int i = 1; i <= t.r; i++) {
            levels[i] = levels[i - 1];
            y = start[i] = t.start[i];
            len[i] = t.len[i];
            for (int j = 0; j < len[i]; j++) {
                if (j)
                    y = graph[y].next;
                mark(graph[y].colour);
                levels[i].add(graph[y].colour);
            }
        }
        explore(y, t.r, t.s, t.x, t.peak);
        fill_n(used, 720, 0);
        fill_n(present, 12, 0);
    }
};

// This variant is only for processing seven-zero roots after generation.
// Five- and four-shifts are unavailable. The first six joins suffice.
struct ShortRow {
    unsigned short colour[6], end[6], mask;
    unsigned short to[6], n;
} row8[N]{};
alignas(64) Available fullrow[N / 6];
void prepare8(const Profile &p) {
    for (int r = 0; r < MR; r++)
        require(p.floor4[r][0] == INF && p.floor5[r][0] == INF);
    int masks = 0;
    for (int m = 0; m < N; m++) {
        int y = m, index0 = m;
        auto &a = row8[m];
        for (int k = 0; k < 6; k++) {
            a.colour[k] = (unsigned short)graph[y].colour;
            for (int i = 0; i < k; i++)
                require(a.colour[k] != a.colour[i]);
            a.end[k] = (unsigned short)y;
            index0 = min(index0, y);
            y = graph[y].next;
        }
        require(m == y);
        if (index0 == m) {
            require(masks < N / 6);
            a.mask = (unsigned short)masks++;
            for (auto v : a.colour)
                fullrow[a.mask].add(v);
        } else
            a.mask = row8[index0].mask;
        for (int j = 0; j < 6; j++)
            if (graph[m].joins[j] >= 0)
                a.to[a.n++] = (unsigned short)graph[m].joins[j];
    }
    require(masks == N / 6);
}
struct EndSamples {};
struct Quick : Engine {
    LL maxSamples = 0; // optional bounded CPU replay after GPU counting
    bool (*interrupt)() = nullptr;
    explicit Quick(const Profile &profile) : Engine(profile) { require(c.mixed == 1 && c.Xmax == 0); }
    void branch(int m, int r, int s, int peak) {
        const int cut = max(c.floor1[r][0], min(c.dynF[0], c.dynS[0] - peak));
        if (s + 5 < cut)
            return;
        const auto &a = row8[m];
        // Before the first eligible length the old loop never counts or recurses.
        // A collision anywhere in the mandatory prefix therefore rejects the row.
        const int minLen = max(1, (cut - s + 50) / 8);
        for (int k = 0; k < minLen; k++)
            if (used[a.colour[k]])
                return;
        start[r] = (short)m;
        auto &cur = levels[r];
        const auto &prev = levels[r - 1];
        if (minLen == 6) {
            const auto &mask = fullrow[a.mask];
            for (int i = 0; i < 8; i++) {
                cur.twice[i] = prev.twice[i] | mask.twice[i] | (prev.seen[i] & mask.seen[i]);
                cur.seen[i] = prev.seen[i] | mask.seen[i];
            }
            for (auto v : a.colour)
                mark(v);
        } else {
            cur = prev;
            for (int k = 0; k < minLen; k++) {
                mark(a.colour[k]);
                cur.add(a.colour[k]);
            }
        }
        int l = minLen;
        s += 8 * l - 43;
        for (;;) {
            if ((++count.nodes % 1000000) == 0 && heartbeat) {
                ++(*heartbeat);
                if (stop->load() || (interrupt && interrupt()))
                    throw PauseBlock{};
            }
            len[r] = (unsigned char)l;
            int h = s >= c.later[r] ? 1000 : max(peak, s);
            int need = (s >= -29 && s <= 43) ? c.need[r][0][s + 29] : 0;
            if (need || (r >= 40 && r % 6 == 0)) {
                int covered = unionSize(r);
                if (need) {
                    test(need, r, 0, s, covered);
                    if (maxSamples && count.pass >= maxSamples)
                        throw EndSamples{};
                }
                if (covered < 203)
                    break;
            }
            nextRow(a.end[l - 1], r, s, h);
            if (l == 6 || used[a.colour[l]])
                break;
            int v = a.colour[l++];
            mark(v);
            cur.add(v);
            s += 8;
        }
        while (l)
            unmark(a.colour[--l]);
    }
    void nextRow(int m, int r, int s, int peak) {
        if (s + 5 < c.floor1[r + 1][0])
            return;
        const auto &a = row8[m];
        for (int j = 0; j < a.n; j++)
            branch(a.to[j], r + 1, s, peak);
    }
    void process(const Root &t) {
        int y = -1;
        for (int i = 1; i <= t.r; i++) {
            levels[i] = levels[i - 1];
            y = start[i] = t.start[i];
            len[i] = t.len[i];
            for (int j = 0; j < len[i]; j++) {
                if (j)
                    y = graph[y].next;
                mark(graph[y].colour);
                levels[i].add(graph[y].colour);
            }
        }
        require(!t.x);
        nextRow(y, t.r, t.s, t.peak);
        fill_n(used, 720, 0);
        fill_n(present, 12, 0);
    }
};
