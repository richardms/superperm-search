// Single-threaded C++17 replay of one all-complete group (independent of CUDA).
// replay --frontier checks both schedules independently of score assumptions.
// replay L X first_B last_B [--raw] [--list] [--capacity published_capacity.csv] [--shift] [--cover] [--part I N]
// Keep the original group boundaries when comparing retained ending counts.
// --raw removes the orientation cuts and G cap. Both modes assume the J
// envelope and shifts <= 5. --list prints every ending before the union test.
// --capacity adds the published row limits (published_tables.md). It keeps
// every ending and visits fewer prefixes. --shift keeps one spelling when the
// next row starts in the class that would have continued the current row.
// Endings then stand for class sets, so ending counts and checksums can change.
// --cover applies the union test to every prefix (see prefix_space.md).
// --part I N keeps every Nth start of the twelfth row (eleven rows and the
// join into row twelve), beginning with number I. All lengths of that row
// stay in one part.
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

constexpr int N = 100, INF = 3000;
struct Mark { int cls, next, join[147]; } mark[5040];
vector<string> codes;
vector<vector<int>> complete, pure;
string canon(string s) {
    rotate(s.begin(), min_element(s.begin(), s.end()), s.end());
    return s;
}
void initialise() {
    const string id = "1234567";
    string p = id;
    map<string,int> rank;
    int i = 0;
    do { rank[p] = i++; } while (next_permutation(p.begin(), p.end()));
    for (int w = 3; w <= 5; ++w) {
        string code = id.substr(0, w);
        while (next_permutation(code.begin(), code.end())) codes.push_back(code);
    }
    map<string,vector<int>> supports;
    for (const auto& [word, index] : rank) {
        auto& m = mark[index];
        m.cls = rank.at(canon(word));
        m.next = rank.at(word.substr(0,1) + word.substr(2) + word[1]);
        int j = 0;
        for (const string& code : codes) {
            string q = word.substr(code.size());
            for (char d : code) q += word[d-'1'];
            for (size_t b = 1; b < code.size(); ++b)
                if (word.substr(b) == q.substr(0,7-b)) throw logic_error("shorter shift");
            m.join[j++] = rank.at(q.substr(6) + q.substr(0,6));
        }
        if (index >= 720) continue;  // one word per class, starting with 1
        for (int a = 0; a < 7; ++a) {
            string s = word;
            s.erase(a,1);
            supports[canon(s)].push_back(index);
            for (int b = a; b < 6; ++b) {
                string t = s;
                t.erase(b,1);
                supports[canon(t)].push_back(index);
            }
        }
    }
    for (const auto& [key, members] : supports) {
        if (members.size() == 30) complete.push_back(members);
        if (members.size() == 6) pure.push_back(members);
    }
    if (codes.size() != 147 || complete.size() != 504 || pure.size() != 840)
        throw logic_error("bad transition or support table");
}

int bound(int k) {
    return k < 6 ? 5*k : k < 9 ? 25 : k < 13 ? 29 : k < 20 ? 33 :
           k < 24 ? 36 : k < 31 ? 40 : 43;
}
int X, u, base, target[N], lowerJ[N][7], before[N][7][3], disable[N];
int minF = INF, minJ = INF;
bool raw = false, listWords = false, capped = false, shifted = false;
int fewest[7][N];   // fewest holes of k rows with at most z units of excess
int sameClass[2] = {-1,-1};  // joins of shift 3 and 4 into the class of mark.next
void loadCapacity(const string& name) {
    ifstream file(name);
    string line, cell;
    if (!getline(file,line)) throw runtime_error("cannot read the capacity table");
    vector<vector<int>> rows;
    while (getline(file,line)) {
        rows.emplace_back();
        for (istringstream in(line); getline(in,cell,','); ) rows.back().push_back(stoi(cell));
    }
    if (rows.size() != 97 || rows[0].size() != 14) throw runtime_error("bad capacity table");
    for (int z = 0; z < 7; ++z) for (int k = 1; k < N; ++k) {
        int h = 0;
        while (h < 97 && rows[h][z+1] < k) ++h;
        // The published rows cover joins of shift 3 and 4. Split at a five.
        for (int a = 0; a+2 <= z; ++a)
            for (int i = 1; i < k; ++i) h = min(h, fewest[a][i] + fewest[z-2-a][k-i]);
        if (z) h = min(h, fewest[z-1][k]);
        fewest[z][k] = h;
    }
    capped = true;
}
void findSameClass() {
    for (int j = 0; j < 28; ++j) {
        int hits = 0;
        for (const Mark& m : mark) hits += mark[m.join[j]].cls == mark[m.next].cls;
        if (hits == 5040) sameClass[j >= 5] = j;
        else if (hits) throw logic_error("join rule depends on the mark");
    }
    if (sameClass[0] < 0 || sameClass[1] < 0) throw logic_error("missing join");
}
void plan(int d, int lo, int hi) {
    u = 8-d;
    base = 92+5*d-X;
    int V[N][7], E[N][7];
    for (int k = 0; k < N; ++k) {
        disable[k] = INF;
        target[k] = -INF;
        for (int z = 0; z <= X; ++z) {
            lowerJ[k][z] = before[k][z][1] = before[k][z][2] = INF;
            // V is standalone. Split at the first charged join.
            int v = z ? -INF : bound(k);
            for (int a = 1; a <= min(2,z); ++a)
                for (int i = 1; i < k; ++i)
                    v = max(v, V[i][0] + V[k-i][z-a] - 33*a);
            v = min(v, bound(k));
            if (capped) v = min(v, 5*k-8*fewest[z][k]-33*z);
            if (!raw && X) {
                v = min(v, (160-k+21*z)/3);  // G <= 20, only for positive total X
                v -= ((v-5*k+33*z)%8+8)%8;
            }
            V[k][z] = v;
            // E allows a charge on entry to a nonempty suffix.
            if (k) for (int a = 1; a <= min(2,z); ++a)
                v = max(v, V[k][z-a] - 33*a);
            E[k][z] = v;
        }
    }
    for (int b = lo; b <= hi; ++b) {
        int r = base-b, s = -52+17*d+10*X+3*b;
        if (s > V[r][X]) continue;
        target[r] = s;
        int F = (s-43)/2;  // ceil, since s <= 43
        minF = min(minF, F);
        minJ = min(minJ, s);
        for (int i = 0; i <= r; ++i) {
            int k = r-i;
            if (2*i >= r) disable[i] = min(disable[i], s-F+1);
            for (int x = 0; x <= X; ++x) {
                int cut = s-E[k][X-x];
                if (!raw && 2*i <= r) cut = max(cut, F);
                lowerJ[i][x] = min(lowerJ[i][x], cut);
                if (k) for (int a = 1; a <= min(2,X-x); ++a)
                    before[i][x][a] = min(before[i][x][a], s+33*a-V[k][X-x-a]);
            }
        }
    }
}

bool used[720];
int lengths[N], incoming[N], best;
// Prefix test. hits[s] counts the classes of complete support s on the path,
// suppliers[c] the supports through c with at most one such class, and
// outside the classes off the path that still have a supplier.
bool cover = false;
vector<int> through[720];
int hits[504], suppliers[720], outside = 720, partI = 0, partN = 1;
uint64_t cuts, twelve;
void enter(int c) {
    used[c] = true;
    if (!cover) return;
    if (suppliers[c]) --outside;
    for (int s : through[c]) if (++hits[s] == 2)
        for (int e : complete[s]) if (--suppliers[e] == 0 && !used[e]) --outside;
}
void leave(int c) {
    used[c] = false;
    if (!cover) return;
    used[c] = true;
    for (int s : through[c]) if (hits[s]-- == 2)
        for (int e : complete[s]) if (suppliers[e]++ == 0 && !used[e]) ++outside;
    used[c] = false;
    if (suppliers[c]) ++outside;
}
uint64_t prefixes, endings, byB[N], passes, leads, checksum;
int includeEligible(const vector<vector<int>>& supports, array<bool,720>& covered) {
    int added = 0;
    for (const auto& support : supports) {
        int hits = 0;
        for (int c : support) if (used[c] && ++hits == 2) break;
        if (hits > 1) continue;
        for (int c : support) if (!used[c] && !covered[c]) {
            covered[c] = true;
            ++added;
        }
    }
    return added;
}

void endpoint(int r, int s, int last, int peak) {
    int b = base-r;
    ++endings;
    ++byB[b];
    if (listWords) {
        cout << "B=" << b << " ";
        for (int i = 1; i <= r; ++i) {
            if (i > 1 && codes[incoming[i]] != "321") cout << "[" << codes[incoming[i]] << "]";
            cout << lengths[i];
        }
        cout << '\n';
    }
    // Match the unsigned little-endian worker receipt, irrespective of DFS order.
    uint64_t h = 14695981039346656037ULL;
    auto add = [&](int octet) { h = (h ^ octet)*1099511628211ULL; };
    for (int i = 0; i < 720; i += 8) {
        int octet = 0;
        for (int j = 0; j < 8; ++j) octet |= used[i+j] << j;
        add(octet);
    }
    add(last%256); add(last/256); add(r); add(s+128); add(peak); add(X);
    checksum += h;
    array<bool,720> covered{};
    int n = includeEligible(complete, covered);
    best = max(best,n);
    if (n < 29*u) return;
    ++passes;
    if (b) n += includeEligible(pure, covered);
    if (n + (s+43*r+33*X)/8 == 720) ++leads;
}

void extend(int start, int r, int previous, int x, int peak, int longest = 6) {
    if (r == 12 && twelve++ % partN != (uint64_t)partI) return;
    int cut = lowerJ[r][x];
    if (!raw) cut = max(cut, min(minF, minJ-peak));
    if (previous+5 < cut) return;
    int p = start, count = 0;
    while (count < longest && !used[mark[p].cls]) {
        enter(mark[p].cls);
        int s = previous+8*(++count)-43;
        // Fewer than 29u classes left for the complete pieces: no completion.
        if (cover && outside < 29*u) { ++cuts; break; }
        if (s >= cut) {
            ++prefixes;
            lengths[r] = count;
            int h = s >= disable[r] ? 127 : max(peak,s);
            if (x == X && s == target[r]) endpoint(r,s,p,h);
            int stop = s >= before[r][x][2] ? 147 : s >= before[r][x][1] ? 28 : 5;
            for (int j = 0; j < stop; ++j) {
                int a = (j >= 5) + (j >= 28);
                int next = mark[p].join[j];
                if (x+a > X || used[mark[next].cls] || s+5-33*a < lowerJ[r+1][x+a]) continue;
                incoming[r+1] = j;
                extend(next,r+1,s-33*a,x+a,h,
                       shifted && (j == sameClass[0] || j == sameClass[1]) ? 1 : 6);
            }
        }
        p = mark[p].next;
    }
    int left[6];
    for (int i = 0; i < count; ++i) {
        left[i] = mark[start].cls;
        start = mark[start].next;
    }
    while (count) leave(left[--count]);
}


namespace frontier {
int need[11][98]; // Minimum holes bound for z+1 ordinary runs in r rows
int paths;

void check(bool ok) {
    if (!ok) throw runtime_error("frontier verification failed");
}

void finish() {
    ++paths;
    array<bool,720> covered{};
    best = max(best, includeEligible(complete, covered));
}

// Start a row at p. Spend exactly h holes and z fours in r rows.
// Only ordinary capacity probes may return after the first witness.
bool walk(int p, int r, int z, int h, bool probe) {
    int saved[6], k = 0;
    bool found = false;
    while (k < 6 && !used[mark[p].cls]) {
        saved[k++] = mark[p].cls;
        used[mark[p].cls] = true;
        int left = h - (6-k);
        if (r == 1) {
            if (z == 0 && left == 0) {
                found = true;
                if (!probe) finish();
            }
        } else {
            int begin = left >= need[z][r-1] ? 0 : 5;
            int end = z && left >= need[z-1][r-1] ? 28 : 5;
            for (int j = begin; j < end; ++j) {
                if (walk(mark[p].join[j], r-1, z-(j>=5), left, probe)) {
                    found = true;
                    if (probe) break;
                }
            }
        }
        if (probe && found) break;
        p = mark[p].next;
    }
    while (k) used[saved[--k]] = false;
    return found;
}

void bounds() {
    // Dropping the last row cannot increase holes. Every suffix is itself
    // a reading, relabellable to start at mark 0. Only shorter bounds are
    // used to test each ordinary length. 39 means at least 39 throughout.
    for (int r = 1; r <= 97; ++r) {
        int h = need[0][r-1];
        while (h < 39 && !walk(0, r, 0, h, true)) ++h;
        need[0][r] = h;
    }
    // Split off the first nonempty ordinary run and ignore collisions
    // between runs. This can only underestimate the necessary holes.
    for (int z = 1; z <= 10; ++z) for (int r = 1; r <= 97; ++r) {
        need[z][r] = 39;
        for (int i = 1; i < r; ++i)
            need[z][r] = min(need[z][r], need[0][i] + need[z-1][r-i]);
    }
}

void run() {
    bounds();
    // First unscheduled B by d and X. Omitted entries are zero.
    int first[2][11] = {{32,28,24,18,12,6}, {27,21,20,17,13,9,3}};
    cout << "length X B paths max_union\n";
    for (int d : {1,0}) {
        int cases = 0;
        long long total = 0;
        // Nonnegative holes imply X <= 10 and B <= 64+d-6X.
        for (int x = 0; x <= 10; ++x) for (int b = first[d][x]; b <= 64+d-6*x; ++b) {
            int r = 92+5*d-x-b, h = 64+d-6*x-b;
            check(h < 39);
            // A shift >= 5 would give fewer than x exceptional joins.
            for (int z = 0; z < x; ++z) check(h < need[z][r]);
            if (h < need[x][r]) continue;
            paths = best = 0;
            walk(0, r, x, h, false);
            check(none_of(used, used+720, [](bool b) { return b; }));
            if (paths) {
                cout << 5904-d << ' ' << x << ' ' << b << ' ' << paths << ' ' << best << '\n';
                check(best < 29*(8-d));
                ++cases;
                total += paths;
            }
        }
        check(cases == (d ? 0 : 7) && total == (d ? 0 : 48));
    }
    cout << "Both schedule boundaries verified.\n";
}
} // namespace frontier

int main(int argc, char** argv) {
    if (argc == 2 && string(argv[1]) == "--frontier") {
        initialise();
        frontier::run();
        return 0;
    }
    if (argc < 5) {
        cerr << "usage: replay --frontier or replay 5903|5904 X first_B last_B [--raw] [--list] [--capacity FILE] [--shift] [--cover] [--part I N]\n";
        return 1;
    }
    int L = stoi(argv[1]), lo = stoi(argv[3]), hi = stoi(argv[4]);
    X = stoi(argv[2]);
    if ((L != 5903 && L != 5904) || X < 0 || X > 6 || lo < 0 || lo > hi || hi > 31)
        return 1;
    for (int j = 5; j < argc; ++j) {
        if (string(argv[j]) == "--raw") raw = true;
        else if (string(argv[j]) == "--list") listWords = true;
        else if (string(argv[j]) == "--shift") shifted = true;
        else if (string(argv[j]) == "--capacity" && j+1 < argc) loadCapacity(argv[++j]);
        else if (string(argv[j]) == "--cover") cover = true;
        else if (string(argv[j]) == "--part" && j+2 < argc) {
            partI = stoi(argv[++j]);
            partN = stoi(argv[++j]);
            if (partI < 0 || partN < 1 || partI >= partN) return 1;
        }
        else return 1;
    }
    initialise();
    findSameClass();
    plan(5904-L,lo,hi);
    for (int s = 0; s < 504; ++s) for (int c : complete[s]) {
        through[c].push_back(s);
        ++suppliers[c];
    }
    extend(0,1,0,0,0);
    for (int b = lo; b <= hi; ++b)
        cout << "B=" << b << " endings " << byB[b] << '\n';
    cout << (raw ? "raw" : "retained") << " prefixes " << prefixes << " endings " << endings
         << " max_union " << best << " union_passes " << passes << " leads " << leads
         << " checksum " << checksum;
    if (cover) cout << " prefix_cuts " << cuts;
    cout << '\n';
}
