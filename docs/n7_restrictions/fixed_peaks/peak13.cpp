
// Stage 7, G=4, exact larger peak 13. Based on peaks.cpp at
// dea91519b2b375da8c0ae2a2221ce43a3e04158b. Rebuild all search data.
// Distinct from the earlier exclusion of peaks >=14. Run --self-test first.
#ifdef _WIN32
#ifndef NOMINMAX
#define NOMINMAX
#endif
#include <windows.h>
#endif
#include <algorithm>
#include <array>
#include <atomic>
#include <cstdint>
#include <iostream>
#include <map>
#include <stdexcept>
#include <string>
#include <thread>
#include <vector>

#include "weights.hpp"
using namespace std;
using U = uint64_t;
inline void need(bool ok, const char* msg = "invalid peak search state") {
  if (!ok) throw logic_error(msg);
}
string canonical(string p) {
  auto i = min_element(p.begin(), p.end());
  rotate(p.begin(), i, p.end());
  return p;
}
struct Node {
  int cls, next, jump[28];
};
Node v[5040];

vector<string> names;
map<string, int> ids;
// Lexicographic ranks 0..719 are the representatives beginning with 1.
// Number joins by the positions reappended, independent of relabelling.
void graph() {
  string p = "1234567";
  do {
    ids.emplace(p, int(names.size()));
    names.push_back(p);
  } while (next_permutation(p.begin(), p.end()));
  for (auto& [z, i] : ids) {
    auto& a = v[i];
    a.cls = ids.at(canonical(z));
    a.next = ids.at(z.substr(0, 1) + z.substr(2) + z[1]);
    int k = 0;
    for (int w = 3; w <= 4; w++) {
      string order = string("0123").substr(0, w);
      do {
        string s;
        for (char c : order) s += z[c - '0'];
        if (s == z.substr(0, w)) continue;
        string t = z.substr(w) + s;
        for (int b = 1; b < w; b++) need(z.substr(b) != t.substr(0, 7 - b));
        a.jump[k++] = ids.at(t.substr(6) + t.substr(0, 6));
      } while (next_permutation(order.begin(), order.end()));
      need(k == (w == 3 ? 5 : 28));
    }
  }
  for (int i = 0; i < 5040; i++) {
    for (int j = 0; j < 28; j++) {
      auto perm = names[v[0].jump[j]];
      for (char& c : perm) c = names[i][c - '1'];
      need(ids.at(perm) == v[i].jump[j]);
    }
  }
}
int mirror(int i) {
  string p = names[i];
  reverse(p.begin() + 1, p.end());
  return ids.at(p);
}

constexpr int M = 6 * mixed_price_detail::unit;
struct ItemX {
  int child, sibling;
  unsigned char token, g;
  unsigned int goals;
};
vector<ItemX> tree;
// Store each sibling group contiguously, in decreasing maximum score.
struct Link {
  int index;
  unsigned int goals;
  unsigned char g, jump, k;
};
vector<Link> flat;
vector<int> first;
void layout() {
  first.resize(tree.size());
  for (size_t n = 0; n < tree.size(); n++) {
    int b = int(flat.size());
    first[n] = b;
    for (int p = tree[n].child; p; p = tree[p].sibling) {
      auto q = tree[p];
      flat.push_back({p, q.goals, q.g, (unsigned char)(q.token / 6),
                      (unsigned char)(q.token % 6 + 1)});
    }
    stable_sort(flat.begin() + b, flat.end(),
                [](Link a, Link b) { return a.g > b.g; });
    flat.push_back({0, 0, 0, 0, 0});
  }
}
constexpr int peak = 13, target = 19, stop = 95;
constexpr int targets[] = {74, 83, 95};
// A price is never used until weights.hpp has checked every insertion circle.
// The search uses at most 131 row units, even with an unknown companion.

int rowId[100];

int rows[5040][6], last[5040][6], jumps[5040][28], high[100], atMost[100],
    rev[720];
int hitCache[504][30];
void prepare() {
  graph();
  for (int i = 0; i < 5040; i++) {
    int q = i;
    for (int k = 0; k < 6; k++) {
      rows[i][k] = v[q].cls;
      last[i][k] = q;
      q = v[q].next;
    }
    for (int j = 0; j < 28; j++) jumps[i][j] = v[i].jump[j];
  }
  map<string, vector<int>> supports;
  for (int i = 0; i < 720; i++) {
    for (int a = 0; a < 7; a++)
      for (int b = 0; b < a; b++) {
        string s = names[i];
        s.erase(a, 1);
        s.erase(b, 1);
        supports[canonical(s)].push_back(i);
      }
    rev[i] = v[mirror(i)].cls;
  }
  need(supports.size() == 504);
  int n = 0;
  for (auto& s : supports) {
    need(s.second.size() == 30);
    copy_n(s.second.begin(), 30, hitCache[n++]);
  }
}
struct Seed {
  int p, t, a;
  unsigned char used[720];
  int w[720];
};

// A 20-row peak-13 start from the earlier, independent reverse catalogue.
Seed knownStart() {
  Seed x{};
  int mark=0;
  for (char c : string("66664666466646646665")) {
    int k=c-'0';
    ++x.t;
    for (int i=0; i<k; ++i) {
      int cls=rows[mark][i];
      need(!x.used[cls], "known start repeats a class");
      x.used[cls]=1;
    }
    x.a += 3*k-16;
    need(x.a>0, "nonpositive prefix");
    x.p = last[mark][k-1];
    mark = jumps[x.p][4];
  }
  need(x.t==20 && x.a==peak && count(x.used,x.used+720,1)==111);
  need(names[x.p]=="1465732", "unexpected terminal mark");
  need(mixed_price_detail::required(x.used,131-x.t,x.w)<=131-x.t);
  return x;
}
vector<Seed> seeds;
namespace catalogue {
int reverseStep[5040][5];  // inverse orientation
unsigned char used[720]{}, step[100], len[100];
U nodes = 0, over20 = 0, above13 = 0;
void store(int n, int g) {
  int index = 0, q = 0;
  // A crossing can meet its deficit exactly or overshoot by one.
  // Overshoots require all nonempty reversed prefixes to be >= 2.
  unsigned int goals = (1u << g);
  for (int j = 1; j <= n; j++) {
    q += 3 * len[j] - 16;
    if (q < 2) break;
  }
  if (q >= 2) goals |= (1u << (g - 1));
  for (int i = n; i > 0; i--) {
    unsigned char token = (i == n ? 0 : step[i] * 6) + len[i] - 1;
    int j = tree[index].child;
    while (j && tree[j].token != token) j = tree[j].sibling;
    if (!j) {
      j = int(tree.size());
      tree.push_back({0, tree[index].child, token, 0, 0});
      tree[index].child = j;
    }
    index = j;
    tree[index].goals |= goals;
    tree[j].g = max(int(tree[j].g), g);
    // Truncate only where the walker restarts with the residual deficit.
    if ((g < 6 && n - i >= 5) || (g < 12 && n - i >= 9)) break;
  }
}
// A block scoring over 20 has a suffix after a last minimum whose
// nonempty prefixes are positive. Do not impose a ceiling: test every
// first crossing of 20 by price and abort if any survives. A shortest
// outward segment attaining a peak also reads positively in reverse.
void gen(int start, int n, int before, int depthLimit) {
  int p = start, l = 0;
  while (l < 6 && !used[v[p].cls]) {
    used[v[p].cls] = 1;
    ++l;
    len[n] = l;
    int score = before + 3 * l - 16;
    if (score > 0) {
      nodes++;
      bool keep = true;
      if (score >= 3) {
        if (score > 20) ++over20;
        int w[720]{};
        if (score >= 12 &&
            mixed_price_detail::required(used, 131 - n, w) > 131 - n)
          keep = false;
        if (keep) {
          need(score <= 20, "unexcluded ordinary score above 20");
          if (score > peak) ++above13;
          if (score == peak) {
            Seed seed{p, n, score, {}, {}};
            copy_n(used, 720, seed.used);
            copy_n(w, 720, seed.w);
            seeds.push_back(seed);
          }
          store(n, score);
          high[n] = max(high[n], score);
        }
      }
      if (keep && n < depthLimit)
        for (int j = 0; j < 5; j++) {
          step[n] = reverseStep[p][j];
          gen(v[p].jump[j], n + 1, score, depthLimit);
        }
    }
    p = v[p].next;
  }
  while (l--) {
    used[v[start].cls] = 0;
    start = v[start].next;
  }
}
void generate(int depthLimit) {
  tree.reserve(600000);
  tree.push_back({});
  for (int p = 0; p < 5040; p++)
    for (int j = 0; j < 5; j++) {
      int n = mirror(v[p].jump[j]), k = 0;
      while (k < 5 && v[n].jump[k] != mirror(p)) ++k;
      need(k < 5);
      reverseStep[p][j] = k;
    }

  cout << "Generating positive-prefix catalogue on one worker" << endl;
  gen(0, 1, 0, depthLimit);
  layout();
  high[1] = 2;
  for (int k = 1; k <= 95; k++) atMost[k] = max(atMost[k - 1], high[k]);
  if (depthLimit != stop) return;
  need(seeds.size() == 11069 && above13 == 9035 && tree.size() == 512191 &&
       nodes == 60413767 && over20 == 0,
       "changed positive-prefix catalogue");
  auto known=knownStart();
  need(any_of(seeds.begin(),seeds.end(),[&](const Seed& z){
    return z.t==known.t && z.p==known.p && equal(known.used,known.used+720,z.used);
  }), "missing known 20-row start");
  int histogram[96]{};
  for (auto& seed : seeds) {
    need(seed.a == peak && seed.t >= 20 && seed.t <= 47 && (seed.t-20)%3 == 0);
    ++histogram[seed.t];
  }
  constexpr int expected[] = {9,27,104,245,481,892,1993,3771,3401,146};
  for (int i=0;i<10;++i)
    need(histogram[20+3*i] == expected[i], "unexpected peak-13 length count");
  cout << "seeds " << seeds.size() << " nodes " << nodes << " over20 " << over20
       << " trie " << tree.size() << endl;
}
}  // namespace catalogue

struct Result {
  U nodes = 0, extended = 0;
  U raw[3]{}, covered[3]{}, passed[3]{};
  string witness[3];
};
vector<Result> results;
int reflected;
bool eligible(const unsigned char* used) {
  int n = 0;
  for (auto& q : hitCache) {
    int c = 0;
    for (int y : q)
      if ((c += used[y]) > 1) break;
    if (c < 2 && ++n == 7) return true;
  }
  return false;
}
// Reserve a lower bound for the loss incurred by seven complete closures.
int reserveCost(const int* price, const unsigned char* used) {
  int d[7];
  fill_n(d, 7, 5 * M + 1);
  for (auto& q : hitCache) {
    int c = 0, h = 0, t = M;
    for (int y : q) {
      if ((c += used[y]) > 1) break;
      h += price[y];
      t = min(t, price[y]);
    }
    if (c > 1) continue;
    int k = 5 * M - (h - t);
    need(k >= 0);
    if (k < d[6]) {
      int l = 6;
      while (l > 0 && k < d[l - 1]) {
        d[l] = d[l - 1];
        --l;
      }
      d[l] = k;
    }
  }
  need(d[6] <= 5 * M);
  int s = 0;
  for (int x : d) s += x;
  return s;
}
struct Worker {
  Result& stats;
  const Seed& seed;
  unsigned char used[720];
  int basecost[720];
  int* cost = basecost;
  int pricedAt = 0, join = -1;
  Worker(size_t idx, size_t job) : stats(results[job]), seed(seeds[idx]) {
    copy_n(seed.used, 720, used);
  }

  int price[720]{};
  bool end(int n) {
    int e = rowId[n];
    need(e >= 0 && targets[e] == n);
    stats.raw[e]++;
    need(3 * count(used, used + 720, 1) - 16 * n == target,
         "wrong endpoint score");
    if (!eligible(used)) return false;
    ++stats.covered[e];
    int cap = (131 - n) * M;
    // Reuse the previous valid vector with the currently occupied entries
    // set to zero. This can only reduce the sum on each insertion circle.
    int sum = 0;
    for (int i = 0; i < 720; i++) sum += used[i] ? 0 : price[i];
    if (sum > cap) return false;
    fill_n(price, 720, 0);
    if (mixed_price_detail::required(used, 131 - n, price) > 131 - n)
      return false;
    sum = 0;
    for (int z : price) sum += z;
    if (sum + reserveCost(price, used) > cap) return false;
    // Retain the first surviving mask in each job for further analysis.
    if (!stats.passed[e]) {
      string mask;
      for (int i = 716; i >= 0; i -= 4)
        mask += "0123456789abcdef"[used[i]+2*used[i+1]+4*used[i+2]+8*used[i+3]];
      stats.witness[e] = "join " + to_string(join) + " mask " + mask;
    }
    ++stats.passed[e];
    return true;
  }
  // dir=0 before first crossing, dir=1 beyond crossing, dir=2 restore left.
  template <int dir>
  void visit(int mark, int n, int g, int room, int limit) {
    // Both running scores are at most 13 in the case under test.
    need(g <= 2 * peak);

    if constexpr (dir == 0) {
      if (g >= target) {
        arrive(mark, n, g);
        return;
      }
    } else {
      ++stats.extended;
      if (g == target && rowId[n] >= 0 && !end(n))
        return;
    }
    if (n == stop) return;
    if constexpr (dir != 0) {
      if (g >= target && n >= 36 && n >= pricedAt + 10) {
        reprice<dir>(mark, n, g, room, limit);
        return;
      }
    }
    extend<dir>(mark, n, g, room, limit);
  }
  template <int dir>
  void reprice(int mark, int n, int g, int room, int limit) {
    if (!eligible(used)) return;
    int w[720]{};
    if (mixed_price_detail::required(used, 131 - n, w, 1) > 131 - n) return;
    int b = (131 - n) * M;
    for (int z : w) b -= z;
    b -= reserveCost(w, used);
    if (b < 0) return;
    int* old = cost;
    int oldAt = pricedAt;
    pricedAt = n;
    if (b < room) {
      room = b;
      cost = w;
    }
    extend<dir>(mark, n, g, room, limit);
    cost = old;
    pricedAt = oldAt;
  }
  template <int dir>
  void extend(int mark, int n, int g, int room, int limit) {
    if constexpr (dir == 1) {
      // Fix the far end, then extend outwards from the original first mark.
      // Any positive net gain there would contradict the choice of peak.
      if (g >= target)
        follow<2>(reflected, n, g, room, g);
    }
    follow<dir>(mark, n, g, room, limit);
  }
  // A completion must regain the deficit in this direction. On the
  // opposite side one may switch to restoration only at score >= 19.
  // A crossing gains d or d+1. Its reversed prefixes score >=1 or >=2,
  // respectively. The catalogue is therefore exhaustive for d >= 3.
  template <int dir>
  void follow(int mark, int n, int g, int room, int limit) {
    if (g + 2 < target) {
      for (int j = 0; j < 5; j++)
        trie<dir>(jumps[mark][j], n + 1, g, room, limit, 0, 0, target - g);
    } else
      for (int j = 0; j < 5; j++)
        freeRow<dir>(jumps[mark][j], n + 1, g, room, limit);
  }
  template <int dir>
  void freeRow(int m, int n, int g, int room, int limit) {
    int k = 0, b = room - M;
    const int* w = dir == 0 ? seed.w : cost;
    int floor = target - atMost[stop - n];
    while (k < 6) {
      int c = rows[m][k];
      if constexpr (dir == 2) c = rev[c];
      if (used[c]) break;
      used[c] = 1;
      ++k;
      b += w[c];
      int ng = g + 3 * k - 16;
      if (ng > limit) break;
      if (b >= 0 && ng >= floor) visit<dir>(last[m][k - 1], n, ng, b, limit);
    }
    while (k--) {
      int c = rows[m][k];
      used[dir == 2 ? rev[c] : c] = 0;
    }
  }
  template <int dir>
  void trie(int m, int n, int g, int room, int limit, int node, int depth,
            int goal) {
    ++stats.nodes;
    if (!node && used[dir == 2 ? rev[rows[m][0]] : rows[m][0]]) return;
    const int* w = dir == 0 ? seed.w : cost;
    int floor = target - atMost[stop - n];
    for (int j = first[node];; j++) {
      auto it = flat[j];
      if (it.g < goal) break;
      if (!(it.goals & (1u << goal))) continue;
      int y = node ? jumps[m][it.jump] : m, k = it.k;
      int ng = g + 3 * k - 16, b = room - M;
      if (ng > limit || ng < floor) continue;
      int r = 0;
      while (r < k) {
        int c = rows[y][r];
        if constexpr (dir == 2) c = rev[c];
        if (used[c]) break;
        b += w[c];
        ++r;
      }
      if (r < k || b < 0) continue;
      for (int u = 0; u < k; u++) {
        int c = rows[y][u];
        used[dir == 2 ? rev[c] : c] = 1;
      }
      int tail = last[y][k - 1];
      if (ng >= target)
        visit<dir>(tail, n, ng, b, limit);
      else if (n < stop) {
        if ((goal < 6 && depth + 1 >= 6) || (goal < 12 && depth + 1 >= 10))
          follow<dir>(tail, n, ng, b, limit);
        else if (tree[it.index].child)
          trie<dir>(tail, n + 1, ng, b, limit, it.index, depth + 1, goal);
      }
      for (int u = 0; u < k; u++) {
        int c = rows[y][u];
        used[dir == 2 ? rev[c] : c] = 0;
      }
    }
  }
  void arrive(int mark, int n, int g) {
    if (!eligible(used)) return;

    fill_n(cost, 720, 0);
    if (mixed_price_detail::required(used, 131 - n, cost, n < 42 ? 1 : 2) >
        131 - n)
      return;

    int b = (131 - n) * M;
    need(cost == basecost);
    for (int z : basecost) b -= z;
    need(b >= 0);
    b -= reserveCost(cost, used);
    if (b < 0) return;

    pricedAt = n;
    visit<1>(mark, n, g, b, 2 * seed.a);
  }
  void run(int begin, int finish) {
    int b = (131 - seed.t) * M;
    for (int i : seed.w) b -= i;
    need(b >= 0 && seed.a == peak);
    if (!eligible(used)) return;
    b -= reserveCost(seed.w, used);
    if (b < 0) return;
    int t = seed.t + 1;
    for (int j = begin; j < finish; j++) {
      join = j;
      int x = jumps[seed.p][j];
      if (used[rows[x][0]]) continue;
      if (target - seed.a < 3)
        freeRow<0>(x, t, seed.a, b, 2 * seed.a);
      else
        trie<0>(x, t, seed.a, b, 2 * seed.a, 0, 0, target - seed.a);
    }
    need(equal(used, used + 720, seed.used));
  }
};


// Compare every short free first crossing against the reverse catalogue.
// The direct recursion enumerates all row lengths, even at the ends.

void direct(int mark, int jump, int depth, int score, int goal, int node,
            unsigned char* used, U& exact, U& over) {
  int k = 0;
  while (k < 6 && !used[rows[mark][k]]) {
    used[rows[mark][k++]] = 1;
    int g = score + 3*k - 16;
    if (g + 2*(6-depth) < goal) continue;
    int next = node;
    if (node >= 0) {
      next = -1;
      for (int j = first[node]; flat[j].index; ++j) {
        auto item = flat[j];
        if ((item.goals & (1u << goal)) && item.k == k && item.jump == jump) {
          next = item.index;
          break;
        }
      }
    }
    if (g >= goal) {
      need(next > 0 && g <= goal+1, "missing short first crossing");
      ++(g == goal ? exact : over);
    } else if (depth < 6)
      for (int j=0;j<5;++j)
        direct(jumps[last[mark][k-1]][j], j, depth+1, g, goal, next,
               used, exact, over);
  }
  while (k) used[rows[mark][--k]] = 0;
}

void selfTest() {
  catalogue::generate(6);
  U exact=0, over=0;
  unsigned char used[720]{};
  for (int goal=3;goal<=8;++goal)
    direct(0, 0, 1, 0, goal, 0, used, exact, over);
  need(exact==20 && over==11 && count(used, used+720, 1)==0);
  for (int p = 0; p < 5040; ++p) {
    need(mirror(mirror(p)) == p && rev[v[p].cls] == v[mirror(p)].cls);
    need(v[mirror(v[p].next)].next == mirror(p), "bad reflected row");
    for (int j=5;j<28;++j)
      need(count(jumps[mirror(jumps[p][j])]+5, jumps[mirror(jumps[p][j])]+28,
                 mirror(p))==1, "bad reflected four");
  }
  knownStart();
  // Keep the known 13-row score-14 example as a regression check.
  int tail = 0, score = 0;
  for (char c : string("6666466646666")) {
    int k = c-'0';
    for (int i=0; i<k; ++i) {
      int cls=rows[tail][i];
      need(!used[cls]);
      used[cls]=1;
    }
    score += 3*k-16;
    need(score > 0);
    tail = jumps[last[tail][k-1]][4];
  }
  int w[720]{};
  need(score==14 && mixed_price_detail::required(used,131-13,w)<=131-13);
  cout << "exact " << exact << " overshoots " << over << endl;
  cout << "PEAK13 SELF-TEST PASS" << endl;
}

int number(const string& s, int hi) {
  need(!s.empty() && s.find_first_not_of("0123456789")==string::npos,
       "expected unsigned decimal integer");
  int a=stoi(s);
  need(a>=0 && a<=hi, "integer out of range");
  return a;
}

int main(int argc, char** argv) try {
#ifdef _WIN32
  SetPriorityClass(GetCurrentProcess(), IDLE_PRIORITY_CLASS);
#endif
  constexpr int jobsExpected=11861;
  bool planOnly=false, test=false, shard=false;
  int threads=2, part=0, parts=1;
  for (int i=1;i<argc;++i) {
    string opt=argv[i];
    if (opt=="--self-test") test=true;
    else if (opt=="--plan") planOnly=true;
    else if (opt=="--threads" && i+1<argc) {
      threads=number(argv[++i],256);
      need(threads>0, "expected at least one thread");
    } else if (opt=="--shard" && !shard && i+2<argc) {
      shard=true;
      part=number(argv[++i],jobsExpected-1);
      parts=number(argv[++i],jobsExpected);
      need(part<parts,"shards use zero-based indices 0..N-1");
    } else throw invalid_argument("usage: peak13 [--self-test | --plan | "
                                  "[--threads T] [--shard I N]]");
  }
  need(!test || argc==2, "self-test must run alone");
  need(!planOnly || argc==2, "plan must run alone");
  prepare();
  if (test) { selfTest(); return 0; }
  reflected = mirror(0);
  catalogue::generate(stop);
  fill_n(rowId,100,-1);
  for (int i=0;i<3;++i) rowId[targets[i]]=i;
  vector<array<int,3>> jobs;
  for (int i=int(seeds.size())-1;i>=0;--i) {
    if (seeds[i].t<=24)
      for(int j=5;j<28;++j) jobs.push_back({i,j,j+1});
    else jobs.push_back({i,5,28});
  }
  stable_sort(jobs.begin(),jobs.end(),[](auto a,auto b){
    if (seeds[a[0]].t!=seeds[b[0]].t) return seeds[a[0]].t<seeds[b[0]].t;
    return a[1]>b[1];
  });
  need(jobs.size()==jobsExpected,"unexpected job count");
  vector<unsigned> seen(seeds.size());
  int pairs=0;
  for(auto [i,a,b]:jobs) {
    need(5<=a && a<b && b<=28);
    for (int j=a;j<b;++j) {
      unsigned bit=1u<<(j-5);
      need(!(seen[i]&bit),"overlapping jobs");
      seen[i]|=bit;
      ++pairs;
    }
  }
  for(auto mask:seen) need(mask==(1u<<23)-1,"missing four-join");
  need(pairs==254587);
  cout<<"peak13 jobs "<<jobs.size()<<" pairs "<<pairs<<endl;
  if (planOnly) { cout<<"PEAK13 PLAN ONLY"<<endl; return 0; }

  vector<int> selected;
  int groupPairs=0;
  for (int i=part;i<jobsExpected;i+=parts) {
    selected.push_back(i);
    groupPairs+=jobs[i][2]-jobs[i][1];
  }
  cout<<"selected jobs "<<selected.size()<<" pairs "<<groupPairs
      <<" workers "<<threads<<endl;
  results.resize(selected.size());
  atomic<size_t> next{0},done{0};
  vector<thread> pool;
  for (int t=0;t<threads;++t) pool.emplace_back([&](){
    for (;;) {
      size_t loc=next++;
      if(loc>=selected.size()) break;
      auto [i,a,b]=jobs[selected[loc]];
      Worker w(i,loc);
      w.run(a,b);
      auto n=++done;
      if(n%100==0) cerr<<"Finished jobs "<<n<<"/"<<selected.size()<<endl;
    }
  });
  for(auto& th:pool) th.join();
  need(done==selected.size(),"incomplete job queue");
  U visits=0,raw=0,covered=0,passed=0;
  for(auto& s:results) visits+=s.nodes;
  cout<<"rows endpoints eligible survivors"<<endl;
  for(int j=0;j<3;++j) {
    U a=0,b=0,c=0;
    for(auto& s:results) {
      a+=s.raw[j];
      b+=s.covered[j];
      c+=s.passed[j];
    }
    cout<<targets[j]<<" "<<a<<" "<<b<<" "<<c<<endl;
    raw+=a; covered+=b; passed+=c;
    if (c)
      for(size_t i=0;i<results.size();++i) if (results[i].passed[j]) {
        cout<<"candidate rows "<<targets[j]<<" job "<<selected[i]<<" seed "
            <<jobs[selected[i]][0]<<" "<<results[i].witness[j]<<endl;
        break;
      }
  }
  cout<<"visits "<<visits<<" endpoints "<<raw<<" eligible "<<covered
      <<" survivors "<<passed<<endl;
  if (shard) cout<<"PEAK13 SHARD "<<part<<"/"<<parts;
  else cout<<"PEAK13 COMPLETE";
  cout<<(passed?" WITH SURVIVORS":" ZERO SURVIVORS")<<endl;
  return passed?3:0;
} catch(const exception& e) {
  cerr<<"ERROR "<<e.what()<<endl;
  return 1;
}
