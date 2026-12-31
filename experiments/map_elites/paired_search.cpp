// Two separated changes. A replacement can use classes released by the other.
// Input rows stay labelled from the same origin at both ends of each interval.
#ifdef NDEBUG
#error This experiment needs assertions
#endif
#define MAP_ELITES_LIBRARY
#include "escape.cpp"
#include <bitset>
#include <queue>
#include <set>

using Mask = bitset<C>;
using Weight = array<int, 2>;
using U64 = unsigned long long;
int width, loss, limitK, minOld, shiftMax, four;
long long catalogue;
void grow(int e, int budget, int gain, string &s, Mask &seen) {
    if (int(s.size()) == width)
        return;
    Mask used = seen;
    for (int d = 1; d <= 6; ++d) {
        int x = endWord[e][d - 1], c = cls[x];
        if (used[c])
            break;
        used.set(c);
        if (6 - d > budget)
            continue;
        for (int j = 0; j < (four && budget >= 11 - d ? 30 : 6); ++j) {
            int y = jump[x][j];
            if (used[cls[y]])
                continue;
            s += row(d, j);
            int newGain = gain + val(s.back());
            bank[y].push_back({s, newGain});
            ++catalogue;
            grow(y, budget - (6 - d) - (j >= 6 ? 5 : 0), newGain, s, used);
            s.pop_back();
        }
    }
}

struct Change {
    int i, k, diff, low = 100000, high = -1;
    string text;
    Mask add;
    Weight heat{};
    bool accepts(const Change &other) const {
        return high < 0 || (other.i <= low && high < other.k);
    }
};
#ifdef TRACE_RANK
#include "trace_fields.hpp"
#endif
struct Choice {
    int score;
    U64 tie;
    int i, j;
    bool operator<(const Choice &p) const {
        return tie == p.tie && score == p.score ? std::tie(i, j) < std::tie(p.i, p.j)
                                                : std::tie(score, tie) < std::tie(p.score, p.tie);
    }
};
struct Sample {
    // The least desirable observation is at the top.
    struct Rev {
        bool operator()(const Choice &a, const Choice &b) const { return b < a; }
    };
    priority_queue<Choice, vector<Choice>, Rev> q;
    void keep(Choice x) {
        if (int(q.size()) < limitK)
            q.push(x);
        else if (q.top() < x) {
            q.pop();
            q.push(x);
        }
    }
};
int rankPair(const Change &a, const Change &b) {
    auto score = [](int x, int y) { return 100000 * min(x, y) + x + y; };
    return max(score(a.heat[0], b.heat[1]), score(a.heat[1], b.heat[0]));
}

void trial(int id, string z, vector<Weight> weights) {
    int n = int(z.size()), owner[C];
    fill_n(owner, C, -1);
    vector<int> word(n + 1), value(n + 1);
    vector<Mask> marked(n);
    for (int i = 0; i < n; ++i) {
        int e = word[i];
        for (int u = 0; u < D(z[i]); ++u) {
            int c = cls[endWord[e][u]];
            assert(owner[c] == -1);
            owner[c] = i;
            marked[i].set(c);
        }
        word[i + 1] = after(e, z[i]);
        value[i + 1] = value[i] + val(z[i]);
    }
    assert(value[n] == 20);
#ifdef TRACE_RANK
    TraceFields trace(id, z);
#endif
    vector<Change> edits;
    for (int i = 0; i < n - 1; ++i) {
        for (int k = i + minOld; k <= min(i + width, n - 1); ++k) {
            int r = relative(word[i], word[k]);
            for (const auto &frag : bank[r]) {
                const auto &s = frag.z;
                int delta = frag.gain - value[k] + value[i];
                if (abs(delta) > shiftMax || s.front() == z[i] || s.back() == z[k - 1])
                    continue;
                Change t{i, k, delta};
                int e = word[i];
                bool ok = true;
                for (char a : s) {
                    for (int u = 0; u < D(a); ++u) {
                        int c = cls[endWord[e][u]], p = owner[c];
                        assert(!t.add[c]);
                        t.add.set(c);
                        if (p >= 0 && (p < i || p >= k)) {
                            t.low = min(t.low, p);
                            t.high = max(t.high, p);
                            // The second edit must be strictly separated by a row.
                            if (t.high - t.low >= width || t.high == n - 1 ||
                                (t.low <= k && t.high >= i - 1)) {
                                ok = false;
                                break;
                            }
                        }
                    }
                    if (!ok)
                        break;
                    e = after(e, a);
                }
                if (!ok)
                    continue;
                assert(e == word[k]);
                t.text = s;
                for (int h = i; h < k; ++h) {
                    if ((marked[h] & ~t.add).any())
                        for (int m = 0; m < 2; ++m)
                            t.heat[m] += weights[h][m];
                }
                edits.push_back(t);
            }
        }
    }
    mt19937_64 random(871000000ULL + id);
    Sample sample[4];
    long long singles = 0, pairs = 0, compensate = 0, interlock = 0, hot = 0;
    // Only compare disjoint edits with opposite score changes.
    vector<vector<int>> byDelta(shiftMax * 2 + 1);
    for (int i = 0; i < int(edits.size()); ++i)
        byDelta[shiftMax + edits[i].diff].push_back(i);
    for (int i = 0; i < int(edits.size()); ++i) {
        const auto &a = edits[i];
        if (!a.diff && a.high < 0) {
            ++singles;
            sample[0].keep({0, random(), i, -1});
        }
        for (int j : byDelta[shiftMax - a.diff]) {
            const auto &b = edits[j];
            if (b.i <= a.k || !a.accepts(b) || !b.accepts(a) || (a.add & b.add).any())
                continue;
            ++pairs;
            compensate += a.diff != 0;
            interlock += a.high >= 0 || b.high >= 0;
            int score = rankPair(a, b);
            hot += score >= 100000;
            U64 tie = random();
            sample[1].keep({0, tie, i, j});
            sample[2].keep({score, tie, i, j});
        }
    }
    cout << "P " << id << " " << edits.size() << " " << singles << " " << pairs << " " << compensate
         << " " << interlock << " " << hot << "\n";
    // Compare equal first quarters. The fourth arm also evaluates the rest
    // when the complete list fits. It is a coverage check, not a competitor.
    sample[3] = sample[1];
    long long quarter = (pairs + 3) / 4;
    for (int arm : {1, 2})
        while (static_cast<long long>(sample[arm].q.size()) > quarter)
            sample[arm].q.pop();
    set<pair<int, int>> baseline;
    for (int arm = 0; arm < 4; ++arm) {
        set<string> seen;
        int tried = 0, common = 0, heat = 0, unique = 0, covered = 0, passed = 0;
        auto &q = sample[arm].q;
        while (!q.empty()) {
            Choice x = q.top();
            q.pop();
            const Change &a = edits[x.i];
            string out = z;
            ++tried;
            if (x.j >= 0) {
                const auto &b = edits[x.j];
                if (arm == 1)
                    baseline.insert({x.i, x.j});
                if (arm == 2)
                    common += baseline.count({x.i, x.j}) != 0;
                heat += rankPair(a, b) >= 100000;
                out.replace(b.i, b.k - b.i, b.text);
            }
            out.replace(a.i, a.k - a.i, a.text);
            if (!seen.insert(out).second)
                continue;
            ++unique;
            Board board;
            assert(board.replay({0, out}) && board.score == 20);
            auto st = stats(board, false, false);
#ifdef TRACE_RANK
            if (arm == 3)
                trace.emit(a, edits[x.j], marked, board, !st.gaps && !st.bad);
#endif
            if (st.gaps)
                continue;
            ++covered;
            if (st.bad)
                continue;
            ++passed;
            cout << "W " << arm << " " << a.i << " " << a.k << " " << show(a.text);
            if (x.j >= 0) {
                const auto &b = edits[x.j];
                cout << " " << b.i << " " << b.k << " " << show(b.text);
            }
            cout << " " << show(out) << "\n";
        }
        cout << "S " << arm << " " << tried << " " << heat << " " << common << " " << unique << " "
             << covered << " " << passed << "\n";
    }
    cout.flush();
}

int main(int argc, char **argv) {
    assert(argc == 9);
    int lo = stoi(argv[1]), hi = stoi(argv[2]);
    width = stoi(argv[3]);
    loss = stoi(argv[4]);
    limitK = stoi(argv[5]);
    minOld = stoi(argv[6]);
    shiftMax = stoi(argv[7]);
    four = stoi(argv[8]);
    assert(lo >= 0 && lo < hi && hi <= 607 && width >= 2 && width <= 14 && loss >= 0 && loss <= 12);
    assert(limitK >= 1 && limitK <= 200000 && minOld > 0 && minOld <= width && shiftMax <= 6 &&
           shiftMax >= 0);
    init();
    string prefix;
    Mask seen;
    grow(0, loss, 0, prefix, seen);
    cout << "B " << catalogue << endl;
    for (int id = 0; id < hi; ++id) {
        string text;
        assert(cin >> text);
        auto z = parse(text);
        vector<Weight> weights(z.size());
        for (auto &w : weights)
            assert(cin >> w[0] >> w[1]);
        if (id >= lo)
            trial(id, z, weights);
    }
    return 0;
}
