// Coverage-aware, asymmetric end growth. The heuristic only ranks branches.
// Every retained path in the target score band goes back to the exact solver.
#define SECOND_LIBRARY
#include "second.cpp"
using namespace second;

namespace {
constexpr int POOL = Q + 504;
struct Contact {
    int id, sole;
};
vector<Contact> incident[C];
set<string> original;
vector<string> starts;

string normal(const string &z) { return min(show(z), show(flip({0, z}).z)); }
void prepare() {
    setup();
    assert(holeBegin == POOL);
    for (int i = 0; i < POOL; ++i)
        for (int c : pieces[i].rings) {
            // At first contact the piece is lost only if all readings need
            // that very entry. At a second contact it forms a cycle.
            int only = -2;
            for (const auto &w : pieces[i].ways) {
                int entry = -1;
                for (auto a : w)
                    if (cls[a.first] == c) {
                        assert(entry < 0);
                        entry = a.first;
                    }
                assert(entry >= 0);
                if (only == -2)
                    only = entry;
                else if (only != entry)
                    only = -1;
            }
            incident[c].push_back({i, only});
        }
    for (string file : {"coverage_seeds.txt", "second_seeds.txt"}) {
        ifstream f(file);
        string text;
        while (f >> text) {
            string z = parse(text);
            assert(text == show(z) && original.insert(normal(z)).second);
            starts.push_back(z);
        }
        assert(starts.size() == (file == "coverage_seeds.txt" ? 35 : 285));
    }
}

struct Cover {
    unsigned char state[POOL]{}, degree[C];
    int missing = 0, single = 0, whole = 504;
    Cover() {
        for (int i = 0; i < C; ++i)
            degree[i] = int(incident[i].size());
    }
    bool take(int e) {
        int c = cls[e];
        if (degree[c] == 255)
            return false;
        missing -= degree[c] == 0;
        single -= degree[c] == 1;
        degree[c] = 255;
        for (auto a : incident[c]) {
            auto &v = state[a.id];
            if (v == 2)
                continue;
            if (!v && a.sole != e) {
                v = 1;
                continue;
            }
            v = 2;
            whole -= a.id >= Q;
            for (int other : pieces[a.id].rings) {
                auto &d = degree[other];
                if (d == 255)
                    continue;
                assert(d > 0);
                --d;
                missing += d == 0;
                single += (d == 1) - (d == 0);
            }
        }
        return true;
    }
    void verify(const Solver &s, const Board &b) const {
        int deg[C] = {}, m = 0, u = 0;
        bool allowed[POOL] = {};
        for (int i : s.active) {
            assert(i < POOL);
            allowed[i] = true;
            for (int c : pieces[i].rings)
                ++deg[c];
        }
        for (int i = 0; i < POOL; ++i)
            assert(allowed[i] == (state[i] != 2));
        for (int c = 0; c < C; ++c) {
            assert(degree[c] == (b.mark[c] ? 255 : deg[c]));
            m += !b.mark[c] && !deg[c];
            u += !b.mark[c] && deg[c] == 1;
        }
        assert(m == missing && u == single && s.n3 == whole);
    }
};
struct Node {
    Cover cover;
    string z;
    int score = 0, last = -1;
    unsigned long long tie = 1;
    void begin(const string &text) {
        z = text;
        for (auto a : walk(z, 0, false)) {
            assert(cover.take(a.first));
            last = a.first;
        }
        Board b;
        assert(b.replay({0, z}));
        score = b.score;
        cover.verify(Solver(z, b, false, 1), b);
    }
};
unsigned long long mix(unsigned long long n) {
    n += 0x9e3779b97f4a7c15ULL;
    n = (n ^ (n >> 30)) * 0xbf58476d1ce4e5b9ULL;
    n = (n ^ (n >> 27)) * 0x94d049bb133111ebULL;
    return n ^ (n >> 31);
}

struct Trial {
    int seed, turn, trim, width, policy;
    long long generated = 0, checks = 0, viable = 0, nodes = 0, near = 0;
    int best = C;
    set<string> seen;
    bool examine(const Node &n) {
        if (n.score < 20 || n.score > 25)
            return true;
        auto key = normal(n.z);
        if (original.count(key) || !seen.insert(key).second)
            return true;
        ++checks;
        Board b;
        assert(b.replay({0, n.z}) && b.score == n.score);
        int cost = n.score - 20;
        Solver s(n.z, b, false, 200000);
        n.cover.verify(s, b);
        bool pass = cost <= s.n3 && C - b.count >= 29 * cost &&
                    (cost ? n.cover.missing == 0 : s.loose.empty());
        int result = s.solve(b, cost, 0);
        nodes += s.nodes;
        best = min(best, s.best);
        near += s.best <= 60;
        if (pass) {
            ++viable;
            cout << "P " << seed << " " << turn << " " << policy << " " << n.score << " " << s.best
                 << " " << key << '\n';
        }
        if (result) {
            cout << (result > 0 ? "W " : "U ") << show(n.z) << " " << s.word << endl;
            return false;
        }
        return true;
    }
    using Refine = void (*)(vector<Node> &, int, int, int);
    bool run(Refine refine = nullptr) {
        string z = turn ? flip({0, starts[seed]}).z : starts[seed];
        assert(trim > 0 && int(z.size()) > trim);
        z.resize(z.size() - trim);
        z.back() = row(D(z.back()));
        vector<Node> beam(1);
        beam.front().begin(z);
        beam.front().tie = mix(2 * seed + turn);
        int limit = trim + 5;
        auto rank = [&](const Node &n) {
            const auto &a = n.cover;
            int value = 12 * n.score;
            if (policy)
                value -= 32 * a.missing + 2 * a.single;
            return make_pair(value, n.tie);
        };
        for (int depth = 1; depth <= limit && !beam.empty(); ++depth) {
            vector<Node> next;
            next.reserve(beam.size() * 24);
            for (auto &old : beam)
                for (int j = 0; j < 30; ++j) {
                    int base = old.score - (j >= 6 ? 5 : 0);
                    if (base + 1 + limit - depth < 20)
                        break;
                    int e = jump[old.last][j];
                    Cover c = old.cover;
                    for (int d = 1; d <= 6; ++d) {
                        int tail = endWord[e][d - 1];
                        if (!c.take(tail))
                            break;
                        int score = base + d - 5;
                        if (score + limit - depth < 20)
                            continue;
                        ++generated;
                        Node n;
                        n.cover = c;
                        n.z = old.z;
                        n.z.back() = row(D(n.z.back()), j);
                        n.z += row(d);
                        n.last = tail;
                        n.score = score;
                        n.tie = mix(old.tie * 181 + (j * 6 + d));
                        next.push_back(move(n));
                    }
                }
            int shortlist = min(refine ? 2 * width : width, int(next.size()));
            partial_sort(next.begin(), next.begin() + shortlist, next.end(),
                         [&](const Node &a, const Node &b) { return rank(a) > rank(b); });
            next.resize(shortlist);
            if (refine && shortlist > width)
                refine(next, depth, limit, policy);
            if (shortlist > width)
                next.resize(width);
            beam.swap(next);
            for (auto &n : beam)
                if (!examine(n))
                    return false;
        }
        cout << "D " << seed << " " << turn << " " << policy << " " << trim << " " << width << " "
             << generated << " " << checks << " " << viable << " " << near << " " << best << " "
             << nodes << endl;
        return true;
    }
};
} // namespace
#ifndef COVERAGE_LIBRARY
int main(int argc, char **argv) {
    assert(argc == 5);
    int first = stoi(argv[1]), count = stoi(argv[2]), trim = stoi(argv[3]), width = stoi(argv[4]);
    assert(first >= 0 && count >= 1 && first + count <= 285 && width >= 1 && width <= 256);
    prepare();
    for (int i = first; i < first + count; ++i)
        for (int t : {0, 1})
            for (int p : {0, 1}) {
                Trial trial{i, t, trim, width, p};
                if (!trial.run())
                    return 0;
            }
}
#endif
