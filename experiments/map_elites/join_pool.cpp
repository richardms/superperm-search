// For each unordered pair of tail indices, including the diagonal,
// reverse the first tail to get a prefix. The opposite order is a mirror.
// Group 0 repeats the long resistant cuts, 1 broadens them, 2 uses a short end.
#define MAP_ELITES_LIBRARY
#include "escape.cpp"
#include <set>

int main(int argc, char **argv) {
    assert(argc == 3);
    init();
    const int lo = stoi(argv[1]), hi = stoi(argv[2]);
    vector<string> tails;
    vector<int> groups, scores;
    map<int, vector<int>> bins;
    string text;
    int g;
    while (cin >> g >> text) {
        string s = parse(text);
        assert(g >= 0 && g <= 2 && (s.size() < 8) == (g == 2));
        int score = 0;
        for (char x : s)
            score += val(x);
        bins[score].push_back(int(tails.size()));
        tails.push_back(s);
        groups.push_back(g);
        scores.push_back(score);
    }
    assert(0 <= lo && lo < hi && hi <= int(tails.size()));
    // Keep observations by family. A cached decision refers to the exact
    // row string in this orientation, never to its possible descendants.
    map<string, int> cache;
    set<string> kept[3];
    long long tried[3]{}, legal[3]{}, covered[3]{}, passed[3]{};
    for (int i = lo; i < hi; ++i) {
        string a = flip({0, tails[i]}).z;
        Board prefix;
        int e = 0, w = 0;
        for (char x : a) {
            assert(prefix.add(e, x));
            w = endWord[e][D(x) - 1];
            e = after(e, x);
        }
        assert(prefix.score == scores[i] && J(a.back()) == 5);
        auto &choices = bins[20 - prefix.score];
        for (auto it = lower_bound(choices.begin(), choices.end(), i); it != choices.end(); ++it) {
            int j = *it;
            int group = max(groups[i], groups[j]) == 2 ? 2 : min(groups[i], groups[j]);
            tried[group] += 6;
            for (int q = 0; q < 6; ++q) {
                int x = jump[w][q];
                if (prefix.mark[cls[x]])
                    continue;
                Board b = prefix;
                bool ok = true;
                for (char y : tails[j]) {
                    if (!b.add(x, y)) {
                        ok = false;
                        break;
                    }
                    x = after(x, y);
                }
                if (!ok)
                    continue;
                ++legal[group];
                assert(b.score == 20);
                a.back() = row(D(a.back()), q);
                const string route = a + tails[j];
                auto [pos, inserted] = cache.emplace(route, 0);
                if (inserted) {
                    Stats s = stats(b, false, false);
                    pos->second = s.gaps ? 0 : (s.bad ? 1 : 2);
                }
                if (pos->second == 0)
                    continue;
                ++covered[group];
                if (pos->second == 1)
                    continue;
                ++passed[group];
                string written = show(route);
                if (kept[group].insert(min(written, show(flip({0, route}).z))).second)
                    cout << "W " << group << " " << i << " " << j << " " << orders[q]
                         << " " << written << "\n";
            }
        }
    }
    for (int k = 0; k < 3; ++k)
        cout << "S " << k << " " << tried[k] << " " << legal[k] << " " << covered[k]
             << " " << passed[k] << " " << kept[k].size() << "\n";
    return 0;
}
