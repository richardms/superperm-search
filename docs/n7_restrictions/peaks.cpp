
// Replay the large-peak search for Stage 7, G = 4. No saved catalogue required.
#ifdef _WIN32
#ifndef NOMINMAX
#define NOMINMAX
#endif
#include <windows.h>
#endif
#include <algorithm>
#include <array>
#include <atomic>
#include <chrono>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <map>
#include <mutex>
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
using Clock = chrono::steady_clock;
// If a control file is supplied, workers yield slots cooperatively, including
// inside long jobs. Parking by worker id could strand an unfinished last job.
class WorkerLimit {
  mutex mu;
  int active = 0, limit = 2, maximum = 2;
  string path;
  Clock::time_point deadline{};
  void refresh() {
    if (Clock::now() < deadline) return;
    deadline = Clock::now() + chrono::seconds(1);
    int n;
    string extra;
    ifstream file(path);
    if (file >> n && !(file >> extra) && n >= 1 && n <= maximum && n != limit) {
      limit = n;
      cerr << "Active worker limit " << limit << endl;
    }
  }

 public:
  void configure(int threads, string file) {
    maximum = limit = threads;
    path = file;
  }
  void check(bool entering = false) {
    if (path.empty()) return;
    unique_lock<mutex> guard(mu);
    if (!entering) --active;
    for (;;) {
      refresh();
      if (active < limit) {
        ++active;
        return;
      }
      guard.unlock();
      this_thread::sleep_for(chrono::milliseconds(250));
      guard.lock();
    }
  }
  void leave() {
    if (path.empty()) return;
    lock_guard<mutex> guard(mu);
    --active;
  }
} workers;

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
constexpr int target = 19, stop = 95;
const int targets[] = {65, 68, 71, 74, 83, 95};
bool historical = false;
// A price is never used until weights.hpp has checked every insertion circle.
// The search uses at most 131 row units, even with an unknown companion.

int bound[100];
int rowId[100];

int leftHigh[100];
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

vector<Seed> seeds;
namespace catalogue {
int reverseStep[5040][5];  // inverse orientation
unsigned char used[720]{}, step[100], len[100];
U nodes = 0, over20 = 0;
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
void gen(int start, int n, int before) {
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
          if (score >= 15) {
            Seed seed{p, n, score, {}, {}};
            copy_n(used, 720, seed.used);
            copy_n(w, 720, seed.w);
            seeds.push_back(seed);
          }
          store(n, score);
          high[n] = max(high[n], score);
        }
      }
      if (keep && n < 95)
        for (int j = 0; j < 5; j++) {
          step[n] = reverseStep[p][j];
          gen(v[p].jump[j], n + 1, score);
        }
    }
    p = v[p].next;
  }
  while (l--) {
    used[v[start].cls] = 0;
    start = v[start].next;
  }
}
void generate() {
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
  gen(0, 1, 0);
  layout();
  high[1] = 2;
  for (int k = 1; k <= 95; k++) atMost[k] = max(atMost[k - 1], high[k]);
  need(seeds.size() == 3954 && tree.size() == 512191 && nodes == 60413767,
       "changed positive-prefix catalogue");
  // The short score-16 example in issue #5 is a real chain, visited by
  // the search. Check its terminal mark and occupied set after all-321 joins.
  unsigned char witness[720]{};
  int mark = 0, tail = -1;
  for (char c : string("66664666466646646666")) {
    int k = c - '0';
    for (int i = 0; i < k; ++i) {
      int cls = rows[mark][i];
      need(!witness[cls], "issue witness repeats a class");
      witness[cls] = 1;
    }
    tail = last[mark][k - 1];
    mark = jumps[tail][4];
  }
  auto& example = seeds.back();
  need(example.t == 20 && example.a == 16 && example.p == tail &&
           equal(witness, witness + 720, example.used),
       "missing issue #5 witness");
  cout << "seeds " << seeds.size() << " nodes " << nodes << " over20 " << over20
       << " trie " << tree.size() << endl;
}
}  // namespace catalogue

struct Result {
  U nodes = 0, extended = 0;
  U raw[6]{}, covered[6]{}, passed[6]{};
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
  int pricedAt = 0;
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
    ++stats.passed[e];
    return true;
  }
  // dir=0 before first crossing, dir=1 beyond crossing, dir=2 restore left.
  template <int dir>
  void visit(int mark, int n, int g, int room, int limit, int len) {
    // In default mode this ceiling (40) follows from the two ordinary sides.
    if (g > bound[n]) return;

    if constexpr (dir == 0) {
      if (g >= target) {
        arrive(mark, n, g, len);
        return;
      }
    } else {
      if ((++stats.extended & 4095) == 0) workers.check();
      if (g == target && (!historical || len == 6) && rowId[n] >= 0 && !end(n))
        return;
    }
    if (n == stop) return;
    if constexpr (dir != 0) {
      if (g >= target && (historical ? (n == 52 && pricedAt < 34)
                                     : (n >= 36 && n >= pricedAt + 10))) {
        reprice<dir>(mark, n, g, room, limit, len);
        return;
      }
    }
    extend<dir>(mark, n, g, room, limit, len);
  }
  template <int dir>
  void reprice(int mark, int n, int g, int room, int limit, int len) {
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
    extend<dir>(mark, n, g, room, limit, len);
    cost = old;
    pricedAt = oldAt;
  }
  template <int dir>
  void extend(int mark, int n, int g, int room, int limit, int len) {
    if constexpr (dir == 1) {
      // Fix the far end, then extend outwards from the original first mark.
      // Any positive net gain there would contradict the choice of peak.
      if (g >= target && (!historical || len == 6))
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
    int floor = target - (dir == 2 ? leftHigh[n] : atMost[stop - n]);
    while (k < 6) {
      int c = rows[m][k];
      if constexpr (dir == 2) c = rev[c];
      if (used[c]) break;
      used[c] = 1;
      ++k;
      b += w[c];
      int ng = g + 3 * k - 16;
      if (ng > limit) break;
      if (b >= 0 && ng >= floor) visit<dir>(last[m][k - 1], n, ng, b, limit, k);
    }
    while (k--) {
      int c = rows[m][k];
      used[dir == 2 ? rev[c] : c] = 0;
    }
  }
  template <int dir>
  void trie(int m, int n, int g, int room, int limit, int node, int depth,
            int goal) {
    if ((++stats.nodes & 65535) == 0) workers.check();
    if (!node && used[dir == 2 ? rev[rows[m][0]] : rows[m][0]]) return;
    const int* w = dir == 0 ? seed.w : cost;
    int floor = target - (dir == 2 ? leftHigh[n] : atMost[stop - n]);
    for (int j = first[node];; j++) {
      auto it = flat[j];
      if (it.g < goal) break;
      if (!(it.goals & (1u << goal))) continue;
      int y = node ? jumps[m][it.jump] : m, k = it.k;
      int ng = g + 3 * k - 16, b = room - M;
      if (ng > limit || ng < floor || ng > bound[n]) continue;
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
        visit<dir>(tail, n, ng, b, limit, k);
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
  void arrive(int mark, int n, int g, int len) {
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
    visit<1>(mark, n, g, b, 2 * seed.a, len);
  }
  void run(int begin, int finish) {
    int b = (131 - seed.t) * M;
    for (int i : seed.w) b -= i;
    need(b >= 0 && seed.a >= 15 && seed.a <= 20);
    if (!eligible(used)) return;
    if (!historical) {
      b -= reserveCost(seed.w, used);
      if (b < 0) return;
    }
    int t = seed.t + 1;
    for (int j = begin; j < finish; j++) {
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

// Historical mode reproduces the original pruning and six endpoint counts.
// Only that mode assumes the earlier one-four ceilings and full physical
// end rows. The default tests all end lengths and uses no such bounds.
void setupBounds() {
  fill_n(bound, 100, 40);
  if (historical) {
    for (int n : {61, 64, 67, 70, 73, 79, 82, 91}) bound[n] = 20;
    for (int n : {62, 65, 68, 71, 74, 80, 83, 92}) bound[n] = 19;
    for (int n : {63, 66, 69, 72, 81, 93}) bound[n] = 18;
    for (int n : {64, 67, 70, 73, 82, 94}) bound[n] = 17;
    for (int k = 1; k <= stop; k++) {
      int u = k < 6    ? 5 * k
              : k < 9  ? 25
              : k < 13 ? 29
              : k < 20 ? 33
              : k < 24 ? 36
              : k < 31 ? 40
                       : 43;
      int j = u - ((u + 43 * k) % 8);
      int g = min(k >= 48 ? 15 : 20, (3 * j + k) / 8);
      high[k] = g - (g + k) % 3;
      atMost[k] = max(atMost[k - 1], high[k]);
    }
  }
  fill_n(rowId, 100, -1);
  for (int i = historical ? 0 : 3; i < 6; i++) rowId[targets[i]] = i;
  for (int n = 1; n <= stop; n++) {
    leftHigh[n] = -1000;
    for (int r : targets)
      if (r >= n)
        leftHigh[n] =
            max(leftHigh[n], historical ? high[r - n] : atMost[r - n]);
  }
}
int main(int argc, char** argv) try {
#ifdef _WIN32
  SetPriorityClass(GetCurrentProcess(), IDLE_PRIORITY_CLASS);
#endif
  int threads = 2;
  bool sample = false;
  string limits;
  for (int i = 1; i < argc; i++) {
    string arg = argv[i];
    if (arg == "--threads" && i + 1 < argc) {
      string s = argv[++i];
      size_t used;
      threads = stoi(s, &used);
      need(used == s.size() && threads >= 1 && threads <= 256,
           "expected --threads 1..256");
    } else if (arg == "--workers-file" && i + 1 < argc)
      limits = argv[++i];
    else if (arg == "--historical")
      historical = true;
    else if (arg == "--sample")
      sample = true;
    else
      throw invalid_argument(
          "usage: peaks [--threads N] [--workers-file PATH] [--sample] "
          "[--historical]");
  }
  workers.configure(threads, limits);
  prepare();
  reflected = mirror(0);
  catalogue::generate();
  setupBounds();
  vector<array<int, 3>> jobs;
  for (int i = int(seeds.size()) - 1; i >= 0; i--) {
    if (seeds[i].t <= 24 || seeds[i].a >= 17) {
      for (int j = 5; j < 28; j++) jobs.push_back({i, j, j + 1});
    } else
      jobs.push_back({i, 5, 28});
  }
  // Group the expensive starts by join and start the largest jobs first.
  stable_sort(jobs.begin(), jobs.end(), [](auto x, auto y) {
    auto key = [](auto z) {
      return 1400 * (3 * seeds[z[0]].t - 2 * seeds[z[0]].a) - z[1];
    };
    return key(x) < key(y);
  });
  need(jobs.size() == 19068, "unexpected number of jobs");
  // Verify disjoint, exhaustive coverage of all 23 four-joins for every seed.
  vector<unsigned> coveredJoins(seeds.size());
  for (auto [idx, a, b] : jobs) {
    need(a >= 5 && a < b && b <= 28);
    for (int j = a; j < b; j++) {
      unsigned bit = 1u << (j - 5);
      need(!(coveredJoins[idx] & bit), "overlapping jobs");
      coveredJoins[idx] |= bit;
    }
  }
  for (unsigned mask : coveredJoins)
    need(mask == (1u << 23) - 1, "missing four-join");
  // Two jobs start with the issue's 20-row witness. The other three
  // exercise different scores and both grouped and ungrouped four-joins.
  if (sample) jobs = {jobs[12], jobs[54], jobs[1937], jobs[3874], jobs[4801]};
  results.resize(jobs.size());
  atomic<size_t> next{0}, done{0};
  vector<thread> pool;
  cout << (historical ? "historical" : "independent") << " jobs " << jobs.size()
       << " workers " << threads << endl;
  for (int t = 0; t < threads; t++)
    pool.emplace_back([&]() {
      workers.check(true);
      while (true) {
        size_t i = next++;
        if (i >= jobs.size()) break;
        auto [k, a, b] = jobs[i];
        Worker w(k, i);
        w.run(a, b);
        if (++done % 500 == 0)
          cerr << "Finished jobs " << done.load() << "/" << jobs.size() << endl;
        workers.check();
      }
      workers.leave();
    });
  for (auto& t : pool) t.join();
  need(done == jobs.size(), "incomplete job queue");
  U visits = 0, raw = 0, covered = 0, passed = 0;
  const int expected[] = {1410261, 983491, 638660, 362442, 27840, 0};
  const int expectedEligible[] = {1134986, 589027, 234632, 61174, 151, 0};
  for (auto& s : results) visits += s.nodes;
  cout << "rows endpoints eligible survivors" << endl;
  for (int j = historical ? 0 : 3; j < 6; j++) {
    U a = 0, b = 0, c = 0;
    for (auto& s : results) {
      a += s.raw[j];
      b += s.covered[j];
      c += s.passed[j];
    }
    cout << targets[j] << " " << a << " " << b << " " << c << endl;
    if (historical && !sample)
      need(a == U(expected[j]) && b == U(expectedEligible[j]),
           "historical endpoint mismatch");
    raw += a;
    covered += b;
    passed += c;
  }
  if (sample) {
    if (historical)
      need(visits == 53199000 && raw == 1482 && covered == 693,
           "historical sample mismatch");
    else
      need(visits == 46237997 && raw == 155 && covered == 10,
           "independent sample mismatch");
  } else if (historical)
    need(visits == 38472975505ULL, "historical visit mismatch");
  cout << "visits " << visits << " endpoints " << raw << " eligible " << covered
       << " survivors " << passed << endl;
  need(!passed, "surviving endpoints require investigation");
  cout << (sample ? "SAMPLE ONLY: five jobs checked" : "All peak jobs checked")
       << endl;
  return 0;
} catch (const exception& e) {
  cerr << e.what() << endl;
  return 1;
}
