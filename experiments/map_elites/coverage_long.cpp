// Can an affordable closed supplement include a join of length 5 or more?
// Re-enumerate flagged paths with the large alphabet, without row packing.
#define SECOND_LIBRARY
#include "second.cpp"
using namespace second;
struct Longer {
    Board main;
    int origin, rows, minimum;
    long long visits = 0, sites = 0, extended = 0, closures = 0;
    bool used[C]{}, capped = false;
    void visit(int e, int depth, int total, int overlap, bool longer) {
        if (++visits > 30000000) {
            capped = true;
            return;
        }
        int added[6], n = 0;
        for (int d = 1; d <= 6 && !capped; ++d) {
            int last = endWord[e][d - 1], c = cls[last];
            if (used[c] || (main.mark[c] && ++overlap > 1))
                break;
            used[c] = true;
            added[n++] = c;
            for (int k = 3; k <= 7 && !capped; ++k) {
                int gain = total + d - 5 - 5 * (k - 3);
                if (gain * rows < minimum * (depth + 1) || gain + rows - depth - 1 < minimum)
                    break;
                if (k == 5 && !longer)
                    ++sites;
                auto follow = [&](int y) {
                    bool has = longer || k >= 5;
                    if (y == origin) {
                        if (has && gain >= minimum)
                            ++closures;
                    } else if (depth + 1 < rows && !used[cls[y]] &&
                               (!overlap || !main.mark[cls[y]])) {
                        visit(y, depth + 1, gain, overlap, has);
                    }
                };
                if (k <= 4) {
                    for (int j = (k == 3 ? 0 : 6); j < (k == 3 ? 6 : 30) && !capped; ++j)
                        follow(jump[last][j]);
                } else {
                    // The old final permutation is the previous rotation of
                    // the entry. Keep its suffix and append the omitted letters
                    // in every order. Include even redundant shorter joins.
                    const string &x = perm[exitAt[last]];
                    string a = x.substr(0, k);
                    sort(a.begin(), a.end());
                    do {
                        ++extended;
                        follow(idx.at(x.substr(k) + a));
                    } while (!capped && next_permutation(a.begin(), a.end()));
                }
            }
        }
        while (n)
            used[added[--n]] = false;
    }
    void check(const string &z) {
        assert(main.replay({0, z}) && main.score == 20);
        minimum = 26 - main.score;
        rows = (C + 1 - main.count - minimum) / 5;
        assert(rows > 0 && rows <= (C - 1) / 5);
        for (origin = 0; origin < N && !capped; ++origin)
            visit(origin, 0, 0, 0, false);
        cout << visits << " " << sites << " " << extended << " " << closures << " " << capped
             << endl;
    }
};
int main() {
    setup();
    string z;
    while (cin >> z)
        Longer().check(parse(z));
}
