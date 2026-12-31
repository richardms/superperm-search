// A two-cut neighbourhood without the fixed boundary permutation requirement.
// Either bend two rows in place or reverse the stretch between the two cuts.
#ifdef NDEBUG
#error This experiment needs assertions
#endif
#define MAP_ELITES_LIBRARY
#include "escape.cpp"
#include <set>
vector<char> byScore[11], terminal[11];
void scan(int id, const string &z, bool rev) {
    int n = int(z.size());
    long long tried = 0, legal = 0, covered = 0, passed = 0;
    Board head;
    int e = 0;
    set<string> seen;
    cout << "P " << id << "\n";
    for (int i = 0; i < n - 1; ++i) {
        for (int k = i + 1 + int(rev); k < n; ++k) {
            // middle contains the rows strictly between the two new joins.
            string middle;
            if (rev) {
                for (int h = k; h > i + 1; --h)
                    middle += row(D(z[h]), backJ[J(z[h - 1])]);
            } else
                middle = z.substr(i + 1, k - i - 1);
            int both = val(z[i]) + val(z[k]) + (rev ? D(z[i + 1]) - D(z[k]) : 0);
            for (int d = 1; d <= 6; ++d)
                for (int j = 0; j < 30; ++j) {
                    char first = row(d, j);
                    if (!rev && first == z[i])
                        continue;
                    int target = both - val(first);
                    if (target < -9 || target > 1)
                        continue;
                    const auto &right = (k == n - 1 ? terminal : byScore)[target + 9];
                    int count = int(right.size()) - (!rev && target == val(z[k]));
                    if (!count)
                        continue;
                    tried += count;
                    Board base = head;
                    if (!base.add(e, first))
                        continue;
                    int u = after(e, first);
                    bool ok = true;
                    for (char a : middle) {
                        if (!base.add(u, a)) {
                            ok = false;
                            break;
                        }
                        u = after(u, a);
                    }
                    if (!ok)
                        continue;
                    for (char last : right) {
                        if (!rev && last == z[k])
                            continue;
                        Board b = base;
                        if (!b.add(u, last))
                            continue;
                        int y = after(u, last);
                        ok = true;
                        for (int h = k + 1; h < n; ++h) {
                            if (!b.add(y, z[h])) {
                                ok = false;
                                break;
                            }
                            y = after(y, z[h]);
                        }
                        if (!ok)
                            continue;
                        ++legal;
                        assert(b.score == 20);
                        auto s = stats(b, false, false);
                        if (s.gaps)
                            continue;
                        ++covered;
                        if (s.bad)
                            continue;
                        ++passed;
                        string result = z.substr(0, i) + first + middle + last + z.substr(k + 1);
                        if (seen.insert(result).second)
                            cout << "W " << i << " " << k << " " << int((unsigned char)first) << " "
                                 << int((unsigned char)last) << " " << show(result) << "\n";
                    }
                }
        }
        assert(head.add(e, z[i]));
        e = after(e, z[i]);
    }
    cout << "S " << tried << " " << legal << " " << covered << " " << passed << " " << seen.size()
         << endl;
}
int main(int argc, char **argv) {
    assert(argc == 4);
    int lo = stoi(argv[1]), hi = stoi(argv[2]);
    bool rev = string(argv[3]) == "reverse";
    assert((rev || string(argv[3]) == "pivot") && 0 <= lo && lo < hi && hi <= 607);
    init();
    for (int d = 1; d <= 6; ++d)
        for (int j = 0; j < 30; ++j) {
            char a = row(d, j);
            byScore[val(a) + 9].push_back(a);
            if (j == 5)
                terminal[val(a) + 9].push_back(a);
        }
    string line;
    for (int id = 0; id < hi; ++id) {
        assert(getline(cin, line));
        if (id >= lo)
            scan(id, parse(line.substr(0, line.find(' '))), rev);
    }
    return 0;
}
