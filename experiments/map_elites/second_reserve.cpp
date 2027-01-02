// Paired archive experiment. Keep a fixed 3-cycle or triple free when
// selecting parents, then require it in the completion test in both arms.
#define SECOND_LIBRARY
#include "second.cpp"
using namespace second;

State initial_state(const Board &b, int t, int h) {
    State s;
    for (int c = 0; c < C; ++c)
        s.p[c] = b.mark[c] ? C : c;
    s.p[C] = C;
    s.left = C - b.count;
    s.t = t;
    s.h = h;
    return s;
}
struct Reserve : Evolve {
    int number;
    bool guard;
    vector<int> keep;
    long long nodes = 0;
    int eligible = 0, tried = 0, deep = 0, fit = 0, offeredCount = 0;
    int bestLeft = 721;
    string bestText;
    Reserve(int seed, int t, bool g) : Evolve(1, seed), number(t), guard(g) {}
    vector<vector<int>> choices;
    void enumerate_sets(const Solver &s, State state, int start, vector<int> &current) {
        if (!state.t) {
            choices.push_back(current);
            return;
        }
        for (int k = start; k < int(s.active.size()); ++k) {
            int i = s.active[k];
            if (pieces[i].cost != 1 || !state.fits(i))
                continue;
            State next = state;
            next.add(i);
            current.push_back(i);
            enumerate_sets(s, next, k + 1, current);
            current.pop_back();
        }
    }
    // The component test includes the case where the chain floats.
    bool compatible(const Board &b, const string &z, State &st) {
        bitset<N> exits;
        for (auto a : walk(z, 0, false))
            exits.set(a.first);
        for (int i : keep) {
            if (!st.fits(i))
                return false;
            bool ok = false;
            for (auto &w : pieces[i].ways) {
                bool free = true;
                for (auto a : w)
                    if (exits[a.first]) {
                        free = false;
                        break;
                    }
                if (free) {
                    ok = true;
                    break;
                }
            }
            if (!ok)
                return false;
            st.add(i);
        }
        return true;
    }
    void push(const string &z, bool seed = false) {
        Board b;
        if (z.size() < 40 || z.size() > 118 || !b.replay({0, z}) || b.score < 15 || b.score > 26)
            return;
        ++valid;
        // A fixed labelled set can distinguish orientations and relabellings.
        if (!tested.insert(z).second)
            return;
        State st = initial_state(b, number, 0);
        bool ok = compatible(b, z, st);
        if (seed)
            assert(ok);
        if (!seed) {
            fit += ok;
            offeredCount += b.score == 20 + number;
            if (ok && b.score == 20 + number) {
                ++eligible;
                assert(st.t == 0 && st.left >= 0 && st.left % 5 == 0);
                Solver s(z, b, false, 100000);
                s.chosen = keep;
                int result = s.dfs(st, s.active);
                nodes += s.nodes;
                ++tried;
                deep += s.best <= 60;
                if (s.best < bestLeft) {
                    bestLeft = s.best;
                    bestText = show(z);
                }
                if (result) {
                    cout << (result == 1 ? "W " : "U ") << show(z) << " " << s.nodes << " "
                         << (result == 1 ? s.word : "-") << endl;
                    halt = true;
                    return;
                }
            }
        }
        if (guard && !ok)
            return;
        auto x = stats(b, false, false);
        int motif = 0;
        for (unsigned char r : z)
            if (J(r) != 5 || D(r) == 5)
                motif = (motif * 37 + r + 1) % 17;
        array<int, 6> key = {b.count / 15,           b.score, min(6, x.gaps),
                             min(12, x.singles / 5), motif,   min(8, x.doubles / 8)};
        int q = -125 * abs(b.score - 20 - number) - 70 * x.gaps - 9 * x.singles - 2 * x.doubles;
        auto it = slots.emplace(key, int(table.size()));
        if (it.second)
            table.push_back({z, q, {}});
        else {
            auto &v = table[it.first->second];
            if (q > v.q || (q == v.q && !pick(3)))
                v = {z, q, {}};
        }
    }
    void runOne(int index, int draws, int seed) {
        auto &z = seeds[index].z;
        Board b;
        assert(b.replay({0, z}) && b.score == 23);
        Solver s(z, b, false, 100000);
        vector<int> v;
        enumerate_sets(s, initial_state(b, number, 0), 0, v);
        assert(!choices.empty());
        keep = choices[pick(int(choices.size()))];
        push(z, true);
        rng.seed(seed);
        for (int h = 0; h < draws && !halt; ++h) {
            string child = table[choose()].z;
            if (pick(6))
                mutate(child);
            else
                climb(child);
            if (!child.empty())
                push(child);
        }
        assert(tried == eligible);
        cout << "R " << index << " " << number << " " << guard << " " << seed << " " << draws << " "
             << choices.size() << " " << tested.size() - 1 << " " << fit << " " << offeredCount << " "
             << eligible << " " << deep << " " << bestLeft << " " << nodes << " " << table.size();
        for (auto i : keep)
            cout << " " << i;
        cout << " " << (bestText.empty() ? "-" : bestText) << endl;
    }
};
// Sweep the actual short-patch bank from inside(), retaining every
// score-neutral replacement. Count a new route once per
// seed and orientation for the parent comparison, then globally for DFS.
vector<int> whole(const Solver &s) {
    vector<int> ids;
    for (int k : s.active)
        if (pieces[k].cost == 1)
            ids.push_back(k);
    return ids;
}
string normal(const string &z) {
    return min(show(z), show(flip({0, z}).z));
}
void middle() {
    set<string> original, all, changed;
    for (const auto &p : seeds)
        original.insert(normal(p.z));
    long long windows = 0, proposals = 0, legal = 0, unique = 0, nodes = 0;
    int productive = 0;
    for (const auto &p : seeds) {
        for (int rev = 0; rev < 2; ++rev) {
            string z = rev ? flip(p).z : p.z;
            Board b;
            assert(b.replay({0, z}) && b.score == 23);
            auto ref = whole(Solver(z, b, false, 200000));
            set<string> local;
            int e = 0;
            for (int i = 0; i + 1 < int(z.size()); ++i) {
                int y = e, base = 0;
                for (int k = i; k < i + 6 && k + 1 < int(z.size()); ++k) {
                    ++windows;
                    y = after(y, z[k]);
                    base += val(z[k]);
                    for (const auto &f : bank[relative(e, y)]) {
                        if (f.gain != base || z.compare(i, k - i + 1, f.z) == 0)
                            continue;
                        ++proposals;
                        string w = z.substr(0, i) + f.z + z.substr(k + 1);
                        Board fresh;
                        if (!fresh.replay({0, w}))
                            continue;
                        assert(fresh.score == 23);
                        ++legal;
                        string key = normal(w);
                        if (original.count(key) || !local.insert(w).second)
                            continue;
                        Solver s(w, fresh, false, 200000);
                        if (whole(s) != ref)
                            changed.insert(key);
                        if (!all.insert(key).second)
                            continue;
                        int result = s.solve(fresh, 3, 0);
                        nodes += s.nodes;
                        if (result) {
                            cout << (result == 1 ? "W " : "U ") << show(w) << " " << s.word << endl;
                            return;
                        }
                    }
                }
                e = after(e, z[i]);
            }
            productive += !local.empty();
            unique += local.size();
        }
    }
    for (const auto &key : all)
        cout << "Z " << key << '\n';
    cout << "M " << windows << " " << proposals << " " << legal << " " << productive << " "
         << unique << " " << all.size() << " " << changed.size() << " " << nodes << endl;
}
int main(int argc, char **argv) {
    setup();
    string a;
    ifstream f("second_seeds.txt");
    while (f >> a)
        seeds.push_back({0, parse(a)});
    assert(seeds.size() == 250);
    string z;
    bool marks[C] = {};
    enumerate(0, 5, 0, z, marks);
    if (argc == 2 && string(argv[1]) == "--middle") {
        middle();
        return 0;
    }
    assert(argc == 1);
    int i, t, g, n, seed;
    while (cin >> i >> t >> g >> n >> seed) {
        assert(i >= 0 && i < 250 && (t == 1 || t == 3) && (g == 0 || g == 1) && n > 0 && seed > 0);
        Reserve worker(seed, t, g != 0);
        worker.runOne(i, n, seed);
        if (worker.halt)
            break;
    }
}
