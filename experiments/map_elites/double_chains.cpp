// A fixed main, with room for up to two exceptional paid chains.
// Reuse the closed-walk enumerator, tree test and final spelling check.
#define SECOND_CHAINS_LIBRARY
#include "second_chains.cpp"

struct Extra : Probe {
    vector<int> costs;
    int base;
    long long branches = 0;
    int close(Solver &s, State st, int from, int budget) {
        if (++branches > 200000)
            return -1;
        if (budget <= s.n3 && st.left >= 29 * budget) {
            st.t = budget;
            assert((st.left - 29 * budget - 4 * st.h) % 5 == 0);
            int r = s.dfs(st, s.active);
            if (r)
                return r;
        }
        for (int j = from; j < int(costs.size()); ++j) {
            int id = base + j;
            if (costs[j] > budget || !st.fits(id))
                continue;
            State next = st;
            next.add(id);
            s.chosen.push_back(id);
            int r = close(s, next, j + 1, budget - costs[j]);
            s.chosen.pop_back();
            if (r)
                return r;
        }
        return 0;
    }

    void check(const string &z, long long cap) {
        assert(main.replay({0, z}));
        assert(main.score >= 22 && main.score <= 25);
        minimum = 26 - main.score;
        rows = (C + 1 - main.count - minimum) / 5;
        assert(rows >= 5 && rows <= 60);
        limit = cap;
        for (origin = 0; origin < N && !capped; ++origin)
            visit(origin, 0, 0, 0);
        Solver s(z, main, false, 200000);
        base = int(pieces.size());
        int wholes = 0, peakValue = 0, other = 0;
        bool hit[C] = {};
        for (int i : s.active)
            for (int c : pieces[i].rings)
                hit[c] = true;
        for (const auto &item : alternatives) {
            int v = item.first.first;
            const auto &rings = item.first.second;
            vector<Walk> ways;
            for (const auto &w : item.second) {
                bool ok = true;
                for (auto e : w)
                    if (s.used[e.first])
                        ok = false;
                if (ok)
                    ways.push_back(w);
            }
            if (ways.empty())
                continue;
            peakValue = max(peakValue, v);
            if (v == 5 && rings.size() == 30) {
                ++wholes;
                for (const auto &w : ways) {
                    bool present = false;
                    for (int i : s.active)
                        if (pieces[i].cost == 1 && rings == pieces[i].rings)
                            present |= find(pieces[i].ways.begin(), pieces[i].ways.end(), w) !=
                                       pieces[i].ways.end();
                    assert(present);
                }
                continue;
            }
            ++other;
            if (v >= 5) {
                capped = true;
                continue;
            }
            for (int c : rings)
                hit[c] = true;
            pieces.push_back({0, rings, ways});
            costs.push_back(6 - v);
        }
        if (!capped)
            assert(wholes == s.n3);
        int missing = 0;
        for (int i = 0; i < C; ++i)
            missing += !main.mark[i] && !hit[i];
        if (!missing && !capped) {
            State st{};
            for (int i = 0; i < C; ++i)
                st.p[i] = main.mark[i] ? C : i;
            st.p[C] = C;
            st.left = C - main.count;
            int r = close(s, st, 0, main.score - 20);
            if (r > 0)
                cout << "W " << show(z) << " " << s.word << endl;
            if (r < 0)
                capped = true;
        }
        pieces.resize(base);
        cout << main.score << " " << visits << " " << capped << " " << longJoinSites << " "
             << peakValue << " " << wholes << " " << other << " " << missing << " " << branches
             << " " << s.nodes << endl;
    }
};
// Route both whole 3-cycles of a known 5,905 finish through the new
// recursion. Retain the one-hole budget only in this positive control.
void control() {
    ifstream file("second_seeds.txt");
    string text;
    file >> text;
    auto z = parse(text);
    Board board;
    assert(board.replay({0, z}));
    Solver baseline(z, board, true, 2000000);
    assert(baseline.solve(board, 2, 1) == 1);
    Solver s(z, board, true, 2000000);
    s.active.erase(
        remove_if(s.active.begin(), s.active.end(), [](int i) { return pieces[i].cost == 1; }),
        s.active.end());
    s.n3 = 0;
    Extra probe;
    probe.base = int(pieces.size());
    for (int i : baseline.answer) {
        if (pieces[i].cost != 1)
            continue;
        Piece saved = pieces[i];
        saved.cost = 0;
        pieces.push_back(saved);
        probe.costs.push_back(1);
    }
    assert(probe.costs.size() == 2);
    State st{};
    for (int i = 0; i < C; ++i)
        st.p[i] = board.mark[i] ? C : i;
    st.p[C] = C;
    st.left = C - board.count;
    st.h = 1;
    assert(probe.close(s, st, 0, 2) == 1);
    assert(s.word.size() == 5905);
    cout << s.word << endl;
}

int main(int argc, char **argv) {
    setup();
    if (argc == 2 && string(argv[1]) == "--control") {
        control();
        return 0;
    }
    assert(argc == 1);
    string z;
    long long cap;
    while (cin >> z >> cap)
        Extra().check(parse(z), cap);
}
