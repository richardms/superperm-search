// Closed supplements to a main path of value 20, 21 or 23. Search walks up to R rows,
// with 3- or 4-letter joins. Their value V must be at least 26-score to pay
// 6-V from the available points without a second, profitable supplement.
#define SECOND_LIBRARY
#include "second.cpp"
using namespace second;
// Contract an already paid-for piece and keep its exit choices in the
// spelling check. The remaining budget counts only the other pieces.
int fixed_finish(Solver &s, const Board &main, const Piece &fixed, int t, int h) {
    State state;
    for (int i = 0; i < C; ++i)
        state.p[i] = main.mark[i] ? C : i;
    state.p[C] = C;
    state.left = C - main.count;
    state.t = t;
    state.h = h;
    int extra = int(pieces.size());
    pieces.push_back({0, fixed.rings, fixed.ways});
    assert(state.fits(extra));
    state.add(extra);
    s.chosen.push_back(extra);
    assert((state.left - 29 * t - 4 * h) % 5 == 0);
    int result = s.dfs(state, s.active);
    s.chosen.pop_back();
    pieces.pop_back();
    return result;
}

struct Probe {
    Board main;
    bool used[C]{};
    int minimum, rows, origin, peak = 0, longJoinSites = 0;
    long long visits = 0, limit;
    bool capped = false;
    map<pair<int, vector<int>>, set<Walk>> alternatives;
    vector<int> taken;
    string part;
    void visit(int e, int depth, int total, int overlap) {
        if (++visits > limit) {
            capped = true;
            return;
        }
        int base = int(taken.size());
        for (int d = 1; d <= 6 && !capped; ++d) {
            int last = endWord[e][d - 1], c = cls[last];
            if (used[c] || (main.mark[c] && ++overlap > 1))
                break;
            used[c] = true;
            taken.push_back(c);
            // Subtract minimum/R per row. A closed word with non-negative sum
            // can start just after a minimum partial sum, so some rotation
            // passes this prefix test. Each remaining row gains at most 1.
            if ((total + d - 5) * rows < minimum * (depth + 1))
                continue;
            peak = max(peak, total + d - 5);
            // A join of at least five letters spends at least ten points.
            // Count every prefix where even this first longer join could fit.
            if ((total + d - 5 - 10) * rows >= minimum * (depth + 1) &&
                total + d - 5 - 10 + rows - depth - 1 >= minimum)
                ++longJoinSites;
            for (int j = 0; j < 30 && !capped; ++j) {
                int score = total + d - 5 - (j >= 6 ? 5 : 0);
                if (score + rows - depth - 1 < minimum || score * rows < minimum * (depth + 1))
                    break;
                int y = jump[last][j];
                part += row(d, j);
                if (y == origin && score >= minimum) {
                    auto rings = taken;
                    sort(rings.begin(), rings.end());
                    auto w = walk(part, origin, true);
                    sort(w.begin(), w.end());
                    alternatives[{score, rings}].insert(w);
                } else if (depth + 1 < rows && !used[cls[y]] && (!overlap || !main.mark[cls[y]]))
                    visit(y, depth + 1, score, overlap);
                part.pop_back();
            }
        }
        while (int(taken.size()) > base) {
            used[taken.back()] = false;
            taken.pop_back();
        }
    }
    void run(const string &z, int n, long long cap, bool emit) {
        limit = cap;
        assert(main.replay({0, z}));
        assert(main.score == 23 || main.score == 20 || main.score == 21);
        minimum = 26 - main.score;
        rows = n ? n : (C + 1 - main.count - minimum) / 5;
        // A closed walk with positive value uses at least 5*rows+1
        // distinct rings. Some shorter main paths allow over 60 rows.
        assert(rows >= 5 && rows <= (C - 1) / 5);
        for (origin = 0; origin < N && !capped; ++origin)
            visit(origin, 0, 0, 0);
        // Cross-check the usual 3-cycle pool and handle any other walk as
        // one fixed supplement, plus V-minimum whole 3-cycles. Witnesses must spell.
        int nc = 0, nw = 0;
        map<pair<int, int>, int> hist;
        long long nodes = 0;
        Solver standard(z, main, false, 200000);
        for (auto &x : alternatives) {
            int v = x.first.first;
            auto &rings = x.first.second;
            vector<Walk> ways;
            for (auto &w : x.second) {
                bool ok = true;
                for (auto a : w)
                    if (standard.used[a.first]) {
                        ok = false;
                        break;
                    }
                if (ok)
                    ways.push_back(w);
            }
            if (ways.empty())
                continue;
            if (emit) {
                cout << "P " << v;
                for (int ring : rings)
                    cout << "," << ring;
                cout << '\n';
            }
            ++hist[{v, int(rings.size())}];
            if (v == 5 && rings.size() == 30) {
                ++nw;
                for (auto &w : ways) {
                    bool found = false;
                    for (int i = Q; i < holeBegin; ++i)
                        if (rings == pieces[i].rings)
                            found |= find(pieces[i].ways.begin(), pieces[i].ways.end(), w) !=
                                     pieces[i].ways.end();
                    assert(found);
                }
                continue;
            }
            Solver s(z, main, false, 200000);
            int r = fixed_finish(s, main, {0, rings, ways}, v - minimum, 0);
            ++nc;
            nodes += s.nodes;
            if (r == 1) {
                cout << "W " << show(z) << " " << s.word << endl;
                return;
            }
            if (r < 0)
                capped = true;
        }
        if (!capped && minimum <= 5)
            assert(nw == standard.n3);
        if (!n) {
            int r = standard.solve(main, main.score - 20, 0);
            if (r > 0) {
                cout << "W " << show(z) << " " << standard.word << endl;
                return;
            }
            if (r < 0)
                capped = true;
            nodes += standard.nodes;
        }
        cout << visits << " " << int(capped) << " " << nw << " " << nc << " " << nodes << " " << peak
             << " " << longJoinSites;
        for (auto a : hist)
            cout << " " << a.first.first << "," << a.first.second << "," << a.second;
        cout << endl;
    }
};
#ifndef SECOND_CHAINS_LIBRARY
int main(int argc, char **argv) {
    bool emit = argc == 2 && string(argv[1]) == "--placements";
    assert(argc == 1 || emit);
    setup();
    int n;
    long long cap;
    string z;
    while (cin >> z >> n >> cap)
        Probe().run(parse(z), n, cap, emit);
}
#endif
