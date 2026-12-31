// Enumerate score-preserving row splices. A cut keeps at least eight rows per side.
// Both orientations of both words include the other parent order by reversal.
#define MAP_ELITES_LIBRARY
#include "escape.cpp"
#include <set>

struct Suffix {
    int parent, side, start;
};

int main(int argc, char **argv) {
    assert(argc == 3);
    init();
    const int left = stoi(argv[1]), width = stoi(argv[2]);
    assert(0 <= left && left < 19 && (width == 3 || width == 4));
    vector<array<string, 2>> words;
    map<int, vector<Suffix>> by_value;
    string s;
    while (cin >> s) {
        const int id = int(words.size());
        Path p = {0, parse(s)};
        words.push_back({p.z, flip(p).z});
        for (int side = 0; side < 2; ++side) {
            const string &z = words.back()[side];
            int sum = 0;
            for (int j = int(z.size()) - 1; j >= 0; --j) {
                sum += val(z[j]);
                if (int(z.size()) - j >= 8)
                    by_value[sum].push_back({id, side, j});
            }
            Board b;
            assert(sum == 20 && b.replay({0, z}) && b.score == sum);
        }
    }
    assert(words.size() == 592);
    long long tried = 0, legal = 0, covered = 0, passed = 0;
    set<string> recorded;
    for (int side = 0; side < 2; ++side) {
        const auto &z = words[left][side];
        Board prefix;
        int e = 0;
        for (int i = 0; i < int(z.size()); ++i) {
            const int d = D(z[i]);
            assert(prefix.add(e, z[i]));
            const int w = endWord[e][d - 1];
            e = after(e, z[i]);
            if (i + 1 < 8)
                continue;
            const int score = prefix.score - val(z[i]) + d - 5 * (width - 2);
            for (auto [id, other, j] : by_value[20 - score]) {
                const auto &right = words[id][other];
                for (int q = width == 3 ? 0 : 6; q < (width == 3 ? 6 : 30); ++q) {
                    ++tried;
                    int x = jump[w][q];
                    // Reject a collision at the boundary before copying the board.
                    if (prefix.mark[cls[x]])
                        continue;
                    Board b = prefix;
                    b.score = score;
                    bool ok = true;
                    for (int t = j; t < int(right.size()); ++t) {
                        if (!b.add(x, right[t])) {
                            ok = false;
                            break;
                        }
                        x = after(x, right[t]);
                    }
                    if (!ok)
                        continue;
                    ++legal;
                    assert(b.score == 20);
                    Stats result = stats(b, false, false);
                    if (result.gaps)
                        continue;
                    ++covered;
                    if (result.bad)
                        continue;
                    ++passed;
                    const string joined = z.substr(0, i) + row(d, q) + right.substr(j);
                    const string written = show(joined);
                    if (recorded.insert(min(written, show(flip({0, joined}).z))).second)
                        cout << "W " << side << " " << i + 1 << " " << id << " " << other
                             << " " << j << " " << orders[q] << " " << written << "\n";
                }
            }
        }
    }
    cout << "S " << tried << " " << legal << " " << covered << " " << passed
         << " " << recorded.size() << endl;
    return 0;
}
