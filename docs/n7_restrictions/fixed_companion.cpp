// Ordinary companions and the ordinary main paths that fit beside one of them
// (mixed family at 5,904, x = y = 0). See published_tables.md. C++17.
//
//   fixed_companion TABLE rings T H
//     prints every closed companion of T rows and H holes, up to relabelling
//     and up to the shift of a class across a join.
//   fixed_companion TABLE mains T H "r1 r2 ..." PART PARTS [--sets HOLES] < rings
//     for each companion on stdin, looks for a main path of r rows for every
//     listed r at once. PART selects the starting marks with index = PART
//     modulo PARTS. --sets is a control mode: it takes HOLES main holes, drops
//     the count tests and prints the class set of every main found.
//
// TABLE is published_capacity.csv. The published row limits are an input.
#include <algorithm>
#include <array>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <map>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>
using namespace std;

using Classes = array<uint64_t,12>;
const array<string,5> CODES = {"132","213","231","312","321"};
struct Mark { int cls, next, join[5]; } mark[5040];
int sameClass = -1;           // the join into the class of mark.next
vector<Classes> complete, pure;
int fewest[200];              // fewest holes of an ordinary run of k rows

void check(bool ok, const char* what) { if (!ok) throw runtime_error(what); }
bool has(const Classes& s, int c) { return s[c >> 6] >> (c & 63) & 1; }
void put(Classes& s, int c) { s[c >> 6] |= uint64_t(1) << (c & 63); }
int common(const Classes& a, const Classes& b) {
    int n = 0;
    for (int i = 0; i < 12; ++i) n += __builtin_popcountll(a[i] & b[i]);
    return n;
}
void join(Classes& a, const Classes& b) { for (int i = 0; i < 12; ++i) a[i] |= b[i]; }
int outside(const Classes& a, const Classes& b, const Classes& c) {  // a minus b minus c
    int n = 0;
    for (int i = 0; i < 12; ++i) n += __builtin_popcountll(a[i] & ~b[i] & ~c[i]);
    return n;
}
string canon(string s) {
    rotate(s.begin(), min_element(s.begin(), s.end()), s.end());
    return s;
}

void initialise(const string& table) {
    map<string,int> rank;
    string p = "1234567";
    int n = 0;
    do { rank[p] = n++; } while (next_permutation(p.begin(), p.end()));
    map<string,Classes> supports;
    for (const auto& [w, i] : rank) {
        Mark& m = mark[i];
        m.cls = rank.at(canon(w));
        m.next = rank.at(w.substr(0,1) + w.substr(2) + w[1]);
        for (int j = 0; j < 5; ++j) {
            string q = w.substr(3);
            for (char d : CODES[j]) q += w[d-'1'];
            m.join[j] = rank.at(q.substr(6) + q.substr(0,6));
        }
        if (i >= 720) continue;  // one word per class
        for (int a = 0; a < 7; ++a) {
            string s = w;
            s.erase(a,1);
            put(supports[canon(s)], i);
            for (int b = a; b < 6; ++b) {
                string t = s;
                t.erase(b,1);
                put(supports[canon(t)], i);
            }
        }
    }
    for (const auto& [key, s] : supports) (key.size() == 5 ? complete : pure).push_back(s);
    check(complete.size() == 504 && pure.size() == 840, "bad supports");
    for (int j = 0; j < 5; ++j)
        if (all_of(mark, mark+5040, [&](const Mark& m) { return mark[m.join[j]].cls == mark[m.next].cls; }))
            sameClass = j;
    check(sameClass >= 0, "no join into the next class");

    ifstream file(table);
    string line;
    check(bool(getline(file, line)), "cannot read the capacity table");
    vector<int> rows;
    while (getline(file, line)) rows.push_back(stoi(line.substr(line.find(',')+1)));
    check(rows.size() == 97, "bad capacity table");
    for (int k = 1; k < 200; ++k)
        for (fewest[k] = 0; fewest[k] < 97 && rows[fewest[k]] < k; ) ++fewest[k];
}

// ---- closed companions -------------------------------------------------
namespace rings {
int T, H, lengths[200], joins[200];
bool used[720];
uint64_t prefixes, found;

// Cut the cycle after a maximum of T*holes - H*rows. Every prefix then has
// T*holes <= H*rows, and what follows is an ordinary run.
void extend(int p, int r, int holes, int longest) {
    int taken[6], k = 0;
    while (k < longest && !used[mark[p].cls]) {
        used[taken[k++] = mark[p].cls] = true;
        int h = holes+6-k;
        if (T*h <= H*r && h+fewest[T-r] <= H) {
            ++prefixes;
            lengths[r] = k;
            for (int j = 0; j < 5; ++j) {
                int q = mark[p].join[j];
                joins[r] = j;
                if (r < T) {
                    if (!used[mark[q].cls]) extend(q, r+1, h, j == sameClass ? 1 : 6);
                } else if (q == 0 && h == H) {
                    ++found;
                    for (int i = 1; i <= T; ++i) cout << lengths[i];
                    for (int i = 1; i <= T; ++i) cout << (i == 1 ? ' ' : ',') << CODES[joins[i]];
                    cout << '\n';
                }
            }
        }
        p = mark[p].next;
    }
    while (k) used[taken[--k]] = false;
}
} // namespace rings

// ---- main paths beside a fixed companion ---------------------------------
namespace mains {
struct Target { int rows, holes, loops, floor; };
vector<Target> targets;
Classes C;                          // the companion
vector<Classes> full, loop;         // supports meeting it at most once
vector<int> eligible[200], witness; // indices into full
int lengths[200], joins[200];
bool sets = false;
uint64_t prefixes, leads, steps;

// Merge a support into the current trees. False if it would close a cycle.
bool attach(vector<Classes>& trees, Classes s) {
    vector<Classes> rest;
    for (const Classes& t : trees) {
        int n = common(t, s);
        if (n > 1) return false;
        if (!n) rest.push_back(t);
    }
    for (const Classes& t : trees) if (common(t, s)) join(s, t);
    rest.push_back(s);
    trees = rest;
    return true;
}
bool choose(const vector<Classes>& trees, const vector<int>& pool, size_t missing, vector<int>& chosen) {
    if (!missing) return true;
    if (++steps > 20000) return true;  // give up and keep the branch
    for (size_t i = 0; i+missing <= pool.size(); ++i) {
        vector<Classes> next = trees;
        if (!attach(next, full[pool[i]])) continue;
        vector<int> rest;
        for (size_t j = i+1; j < pool.size(); ++j)
            if (common(full[pool[i]], full[pool[j]]) <= 1) rest.push_back(pool[j]);
        chosen.push_back(pool[i]);
        if (choose(next, rest, missing-1, chosen)) return true;
        chosen.pop_back();
    }
    return false;
}
// Can seven complete supports, the companion and the main prefix form a forest?
bool sevenFit(const Classes& u, bool touching, const vector<int>& pool) {
    vector<Classes> start = {C};
    if (touching) join(start[0], u); else start.push_back(u);
    if (witness.size() == 7) {
        vector<Classes> trees = start;
        if (all_of(witness.begin(), witness.end(), [&](int i) { return attach(trees, full[i]); })) return true;
    }
    vector<int> chosen;
    steps = 0;
    if (!choose(start, pool, 7, chosen)) return false;
    if (chosen.size() == 7) witness = chosen;
    return true;
}

void extend(Classes u, int p, int r, int holes, int hits, int longest, unsigned alive) {
    for (int k = 1; k <= longest && !has(u, mark[p].cls); ++k, p = mark[p].next) {
        put(u, mark[p].cls);
        if (has(C, mark[p].cls) && ++hits > 1) return;
        int h = holes+6-k, score = 5*r-8*h, marksLeft = 0, loops = 0;
        unsigned live = 0;
        for (size_t i = 0; i < targets.size(); ++i) {
            const Target& t = targets[i];
            if (!(alive >> i & 1) || r > t.rows || h+fewest[t.rows-r] > t.holes) continue;
            if ((2*r <= t.rows && score < t.floor) || (r == t.rows && h != t.holes)) continue;
            live |= 1u << i;
            marksLeft = max(marksLeft, 6*(t.rows-r)-(t.holes-h));
            loops = max(loops, t.loops);
        }
        if (!live) continue;
        auto& pool = eligible[r];
        pool.clear();
        Classes supply{};
        for (int i : eligible[r-1]) if (common(full[i], u) <= 1) {
            pool.push_back(i);
            join(supply, full[i]);
        }
        // Seven complete pieces have 203 children, at most one on the companion.
        if (outside(supply, u, C) < 202) continue;
        if (!sets) {
            auto uncovered = [&] {
                Classes all = supply;
                join(all, u);
                join(all, C);
                return 720-common(all, all);
            };
            if (uncovered() > marksLeft && loops)
                for (const Classes& s : loop) if (common(s, u) <= 1) join(supply, s);
            if (uncovered() > marksLeft) continue;
        }
        if (!sevenFit(u, hits, pool)) continue;
        ++prefixes;
        lengths[r] = k;
        bool longer = false;
        for (size_t i = 0; i < targets.size(); ++i) if (live >> i & 1) {
            if (targets[i].rows > r) { longer = true; continue; }
            ++leads;
            if (sets) {
                for (int c = 0; c < 720; ++c) if (has(u, c)) cout << c << ' ';
            } else {
                cout << "lead loops " << targets[i].loops << ' ';
                for (int j = 1; j <= r; ++j) cout << (j > 1 ? "["+CODES[joins[j]]+"]" : "") << lengths[j];
            }
            cout << endl;
        }
        if (longer) for (int j = 0; j < 5; ++j) {
            int q = mark[p].join[j];
            if (has(u, mark[q].cls)) continue;
            joins[r+1] = j;
            extend(u, q, r+1, h, hits, j == sameClass ? 1 : 6, live);
        }
    }
}

void run(int T, int H, const string& rows, int part, int parts, int mainHoles) {
    check(1 <= parts && parts <= 5040 && 0 <= part && part < parts, "PART must be in 0..PARTS-1 and PARTS in 1..5040");
    sets = mainHoles >= 0;
    istringstream in(rows);
    for (int r; in >> r; ) {
        int B = 97-T-r, G = 99-T-(2*T-3*H)-r, h = (2*r-G)/3;
        if (sets) { targets.push_back({r, mainHoles, 0, -9999}); continue; }
        check(B >= 0 && 2*r-G == 3*h && 6*r-h+6*T-H+210+6*B == 728+B, "not a mixed option");
        // An ordinary run has 5k-8h <= 43 (check.py derives it from the table).
        // So one direction has its first half at (score-43)/2 or above.
        int S = 5*r-8*h-43;
        targets.push_back({r, h, B, S >= 0 ? (S+1)/2 : -(-S/2)});
    }
    check(targets.size() <= 32, "too many targets");
    string word, codes;
    while (cin >> word >> codes) {
        C = {};
        int p = 0;
        check(int(word.size()) == T, "wrong companion length");
        for (int r = 0; r < T; ++r) {
            int last = p;
            for (int k = word[r]-'0'; k; --k) {
                check(!has(C, mark[p].cls), "repeated class");
                put(C, mark[p].cls);
                last = p;
                p = mark[p].next;
            }
            p = mark[last].join[find(CODES.begin(), CODES.end(), codes.substr(4*r,3))-CODES.begin()];
        }
        check(p == 0 && common(C, C) == 6*T-H, "not a closed companion");
        full.clear(); loop.clear(); eligible[0].clear(); witness.clear();
        for (const Classes& s : complete) if (common(s, C) <= 1) full.push_back(s);
        for (const Classes& s : pure) if (common(s, C) <= 1) loop.push_back(s);
        for (size_t i = 0; i < full.size(); ++i) eligible[0].push_back(i);
        prefixes = leads = 0;
        for (int q = part; q < 5040; q += parts) extend(Classes{}, q, 1, 0, 0, 6, ~0u);
        if (!sets) cout << word << ' ' << codes << " part " << part << '/' << parts
                        << " prefixes " << prefixes << " leads " << leads << endl;
    }
}
} // namespace mains

int main(int argc, char** argv) {
    if (argc == 5 && string(argv[2]) == "rings") {
        initialise(argv[1]);
        rings::T = stoi(argv[3]);
        rings::H = stoi(argv[4]);
        check(rings::T > 0 && rings::T < 100, "bad length");
        rings::extend(0, 1, 0, 6);
        cerr << "companions " << rings::found << " prefixes " << rings::prefixes << '\n';
    } else if ((argc == 8 || (argc == 10 && string(argv[8]) == "--sets")) && string(argv[2]) == "mains") {
        initialise(argv[1]);
        mains::run(stoi(argv[3]), stoi(argv[4]), argv[5], stoi(argv[6]), stoi(argv[7]), argc == 10 ? stoi(argv[9]) : -1);
    } else {
        cerr << "usage: fixed_companion TABLE rings T H\n"
                "       fixed_companion TABLE mains T H \"r1 r2 ...\" PART PARTS [--sets HOLES] < rings\n";
        return 1;
    }
}
