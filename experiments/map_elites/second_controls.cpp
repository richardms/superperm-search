// Small exact controls for the search, independent of the archived receipts.
#define SECOND_CHAINS_LIBRARY
#include "second_chains.cpp"

// On a four-cycle every spanning tree has three edges. Two trees must
// use both edges at the first minimum-degree anchor (vertex zero).
void forest(const string &z, const Board &main) {
    const int links[4][2] = {{0, 1}, {0, 2}, {1, 3}, {2, 3}};
    int start = int(pieces.size());
    vector<int> pool;
    for (auto &e : links) {
        pool.push_back(int(pieces.size()));
        pieces.push_back({0, {e[0], e[1]}, {}});
    }
    set<int> expected;
    for (int mask = 0; mask < 16; ++mask) {
        bitset<4> edges(mask);
        if (edges.count() != 3)
            continue;
        bool seen[4] = {true};
        for (int pass = 0; pass < 3; ++pass)
            for (int k = 0; k < 4; ++k) {
                int a = links[k][0], b = links[k][1];
                if (edges[k] && (seen[a] || seen[b]))
                    seen[a] = seen[b] = true;
            }
        if (seen[1] && seen[2] && seen[3])
            expected.insert(mask);
    }
    assert(expected.size() == 4 && expected.count(7) && expected.count(11));
    for (int direction = 0; direction < 2; ++direction) {
        State state{};
        fill_n(state.p, C + 1, C);
        for (int i = 0; i < 3; ++i)
            state.p[i] = i;
        state.left = 3;
        Solver s(z, main, false, 100);
        set<int> found;
        auto finish = [&]() {
            int mask = 0;
            for (int i : s.chosen)
                mask |= 1 << (i - start);
            assert(found.insert(mask).second);
            return 0;
        };
        assert(s.traverse(state, pool, finish) == 0);
        assert(found == expected);
        reverse(pool.begin(), pool.end());
    }
    pieces.resize(start);
}

// A closed synthetic ring of rows. All off-cycle arcs lead to a blocked
// sink. The only possible closed walks take a full turn. Generate them
// without prefix tests at every rotation, with two exits at the first row.
void rotation(const vector<int> &lengths, bool long_join) {
    int n = int(lengths.size());
    const int sink = N - 1;
    cls[sink] = C - 1;
    for (int i = 0; i < n; ++i) {
        int e = i * 6;
        for (int k = 0; k < 6; ++k) {
            cls[e + k] = e + k;
            next2[e + k] = e + k + 1;
            endWord[e][k] = e + k;
            fill_n(jump[e + k], 30, sink);
        }
        int tail = e + lengths[i] - 1;
        jump[tail][0] = ((i + 1) % n) * 6;
        if (i == 0)
            jump[tail][1] = jump[tail][0];
    }
    Probe p;
    p.minimum = 3;
    p.rows = n;
    p.limit = 100000;
    p.used[C - 1] = true;
    decltype(p.alternatives) exhaustive;
    for (int start = 0; start < n; ++start) {
        for (int choice = 0; choice < 2; ++choice) {
            string path;
            vector<int> rings;
            for (int k = 0; k < n; ++k) {
                int i = (start + k) % n;
                path += row(lengths[i], i ? 0 : choice);
                for (int j = 0; j < lengths[i]; ++j)
                    rings.push_back(i * 6 + j);
            }
            sort(rings.begin(), rings.end());
            int value = int(rings.size()) - 5 * n;
            if (value >= p.minimum) {
                Walk w = walk(path, start * 6, true);
                sort(w.begin(), w.end());
                exhaustive[{value, rings}].insert(w);
            }
        }
        p.origin = start * 6;
        p.visit(p.origin, 0, 0, 0);
        if (!start && lengths.front() == 4)
            assert(p.alternatives.empty());
    }
    assert(!p.capped && p.alternatives == exhaustive);
    assert(!exhaustive.empty() && (p.longJoinSites > 0) == long_join);
}

int main() {
    setup();
    ifstream file("second_seeds.txt");
    string text;
    file >> text;
    string z = parse(text);
    Board main;
    assert(main.replay({0, z}));
    forest(z, main);
    Solver baseline(z, main, true, 2000000);
    assert(baseline.solve(main, 2, 1) == 1);
    auto picked = find_if(baseline.answer.begin(), baseline.answer.end(),
                          [](int i) { return pieces[i].cost == 1; });
    assert(picked != baseline.answer.end());
    Piece fixed = pieces[*picked];
    Solver forced(z, main, true, 2000000);
    assert(fixed_finish(forced, main, fixed, 1, 1) == 1);
    assert(forced.word.size() == 5905);
    // Synthetic tables replace the real transitions only at the very end.
    rotation({4, 6, 6, 6, 6, 6}, false);
    rotation(vector<int>(18, 6), true);
    cout << forced.word << endl;
}
