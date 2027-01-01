// Plans of Pantone's construction for N symbols.
//
// Two symbols are special, S and Z; the other K = N - 2 are the letters. A loop is a cyclic order of the letters, so
// there are (K-1)! loops. Door d of a loop leads to the loop in which the two letters just before the door, numbers
// d-1 and d-2, have changed places. A row enters a loop at one door and leaves it at another. Its cost is
// (in + 1 - out) mod K, and it covers K - cost of the loop's two-cycles in which S stands still.
// A plan gives every loop one row or none, so that the rows form closed walks. A loop without a row is a ring.
//
// Length of the finished string = N! + (N-1)! + (N-2)! + N - 3 + Q + J, where Q is the cost of all rows and J the
// number of letters that join the closed pieces into which the plan falls.
#pragma once
#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <map>
#include <numeric>
#include <sstream>
#include <string>
#include <unordered_map>
#include <unordered_set>
#include <utility>
#include <vector>

#ifndef SYMBOLS
#define SYMBOLS 9
#endif

constexpr int N = SYMBOLS, K = N - 2, S = K, Z = K + 1; // letters 0 .. K-1, then the two special symbols
constexpr int factorial(int n) { return n < 2 ? 1 : n * factorial(n - 1); }
constexpr int power(int base, int n) { return n ? base * power(base, n - 1) : 1; }
constexpr int LOOPS = factorial(K - 1);
constexpr long BASE = long(factorial(N)) + factorial(N - 1) + factorial(N - 2) + N - 3; // length for Q + J = 0
static_assert(N >= 7 && N <= 9, "the tables are made for 7, 8 and 9 symbols");

struct Random {
  uint64_t state = 88172645463325252ull;
  void seed(uint64_t s) {
    state = (s + 1) * 0x9E3779B97F4A7C15ull | 1;
    for (int i = 0; i < 20; i++) next();
  }
  uint64_t next() {
    state ^= state << 13;
    state ^= state >> 7;
    state ^= state << 17;
    return state * 0x2545F4914F6CDD1Dull;
  }
  int below(int n) { return int((next() >> 32) * uint64_t(n) >> 32); }
  double unit() { return double(next() >> 11) * 0x1p-53; }
};

inline double seconds() {
  return std::chrono::duration<double>(std::chrono::steady_clock::now().time_since_epoch()).count();
}

using Letters = std::array<int8_t, K>;

// The loops, their doors and their neighbours.
// writes order number rank of the n letters 0, 1, .. to x; orders are numbered as in a dictionary
template <class T> void unrank(int rank, int n, T *x) {
  unsigned used = 0;
  for (int i = 0; i < n; i++) {
    const int step = factorial(n - 1 - i);
    int skip = rank / step, c = 0;
    rank %= step;
    while ((used >> c & 1) || skip-- > 0) c++;
    used |= 1u << c;
    x[i] = T(c);
  }
}

struct LoopTable {
  std::array<Letters, LOOPS> order; // letters of a loop, read from door 0 on
  int next[LOOPS][K];               // loop behind a door
  int8_t back[LOOPS][K];            // the door of that loop that leads back
  std::vector<int> loopOf;          // by rank of K letters
  std::vector<int8_t> doorOf;

  static int rank(const Letters &x) {
    int r = 0;
    for (int i = 0; i < K; i++) {
      int smaller = 0;
      for (int j = i + 1; j < K; j++) smaller += x[j] < x[i];
      r = r * (K - i) + smaller;
    }
    return r;
  }
  Letters from(int loop, int door) const {
    Letters x;
    for (int i = 0; i < K; i++) x[i] = order[loop][(door + i) % K];
    return x;
  }
  // loop and door from which these letters are read
  std::pair<int, int> find(const Letters &x) const {
    int r = rank(x);
    return {loopOf[r], doorOf[r]};
  }
  LoopTable() : loopOf(factorial(K)), doorOf(factorial(K)) {
    for (int l = 0; l < LOOPS; l++) {
      unrank(l, K, order[l].data());
      for (int d = 0; d < K; d++) {
        int r = rank(from(l, d));
        loopOf[r] = l;
        doorOf[r] = int8_t(d);
      }
    }
    for (int l = 0; l < LOOPS; l++)
      for (int d = 0; d < K; d++) {
        Letters y = from(l, d);
        std::swap(y[K - 1], y[K - 2]);
        auto [m, e] = find(y);
        next[l][d] = m;
        back[l][d] = int8_t(e);
      }
  }
};
inline const LoopTable &loops() {
  static const LoopTable table;
  return table;
}

// Cost of a row.
inline int turn(int in, int out) {
  int c = (in + 1 - out) % K;
  return c < 0 ? c + K : c;
}

struct Plan {
  std::array<int8_t, LOOPS> in, out; // doors of every loop's row, -1: no row
  Plan() {
    in.fill(-1);
    out.fill(-1);
  }
  bool ring(int l) const { return in[l] < 0; }
  // two characters for every loop: way in and way out, "--" for a ring
  std::string text() const {
    std::string s;
    for (int l = 0; l < LOOPS; l++)
      s += ring(l) ? std::string("--") : std::string{char('0' + in[l]), char('0' + out[l])};
    return s;
  }
  // reads the last word of a line and checks that the rows close up
  bool read(const std::string &line) {
    size_t end = line.find_last_not_of(" \r\n"), at = line.find_last_of(' ', end);
    std::string s = line.substr(at == std::string::npos ? 0 : at + 1);
    while (!s.empty() && (s.back() == '\r' || s.back() == '\n' || s.back() == ' ')) s.pop_back();
    if (s.size() != size_t(2 * LOOPS)) return false;
    for (int l = 0; l < LOOPS; l++) {
      in[l] = s[2 * l] == '-' ? -1 : int8_t(s[2 * l] - '0');
      out[l] = s[2 * l + 1] == '-' ? -1 : int8_t(s[2 * l + 1] - '0');
    }
    return closed();
  }
  bool closed() const {
    for (int l = 0; l < LOOPS; l++) {
      if (in[l] < -1 || in[l] >= K || out[l] < -1 || out[l] >= K || (in[l] < 0) != (out[l] < 0)) return false;
      if (ring(l)) continue;
      if (in[l] == out[l]) return false;
      int m = loops().next[l][out[l]];
      if (in[m] != loops().back[l][out[l]]) return false;
    }
    return true;
  }
  int cost() const {
    int q = 0;
    for (int l = 0; l < LOOPS; l++)
      if (!ring(l)) q += turn(in[l], out[l]);
    return q;
  }
};

// Options of a program: --name value ..., after the plain arguments.
class Options {
public:
  std::vector<std::string> plain;
  Options(int argc, char **argv, size_t wanted, const char *usage) {
    for (int i = 1; i < argc; i++) {
      std::string word = argv[i];
      if (word.rfind("--", 0) == 0 && i + 1 < argc)
        given[word.substr(2)] = argv[++i];
      else
        plain.push_back(word);
    }
    if (plain.size() != wanted) {
      fprintf(stderr, "usage: %s\n", usage);
      exit(2);
    }
  }
  std::string text(const std::string &name, const std::string &otherwise) const {
    auto it = given.find(name);
    return it == given.end() ? otherwise : it->second;
  }
  double number(const std::string &name, double otherwise) const {
    auto it = given.find(name);
    return it == given.end() ? otherwise : std::stod(it->second);
  }

private:
  std::map<std::string, std::string> given;
};

// The plans of a file: the last word of every line that is a plan.
inline std::vector<Plan> readPlans(const std::string &file) {
  std::ifstream in(file);
  if (!in) {
    fprintf(stderr, "cannot read %s\n", file.c_str());
    exit(2);
  }
  std::vector<Plan> plans;
  Plan p;
  for (std::string line; std::getline(in, line);)
    if (p.read(line)) plans.push_back(p);
  return plans;
}

// A file that gets results line by line. The program stops if it cannot be written, so that nothing is lost unseen.
class Results {
public:
  explicit Results(const std::string &file, std::ios::openmode mode = std::ios::app) : name(file), out(file, mode) {
    check();
  }
  void line(const std::string &text) {
    out << text << std::endl;
    check();
  }

private:
  std::string name;
  std::ofstream out;
  void check() const {
    if (out) return;
    fprintf(stderr, "cannot write %s\n", name.c_str());
    exit(2);
  }
};

// The same for plans whose closed walks have the same costs in the same order, forwards or backwards. Plans that differ
// by a renaming of the letters are the same in this sense.
inline uint64_t likeness(const Plan &p) {
  std::vector<std::string> ahead, back;
  std::vector<char> seen(LOOPS, 0);
  auto least = [](const std::string &w) { // the rotation that comes first in the alphabet
    std::string best = w;
    for (size_t i = 1; i < w.size(); i++) {
      if (w[i] > best[0]) continue;
      std::string r = w.substr(i) + w.substr(0, i);
      if (r < best) best = r;
    }
    return best;
  };
  for (int l = 0; l < LOOPS; l++) {
    if (p.ring(l) || seen[l]) continue;
    std::string w;
    for (int m = l; !seen[m]; m = loops().next[m][p.out[m]]) {
      seen[m] = 1;
      w += char('0' + turn(p.in[m], p.out[m]));
    }
    ahead.push_back(least(w));
    std::reverse(w.begin(), w.end());
    back.push_back(least(w));
  }
  auto hash = [](std::vector<std::string> &v) {
    std::sort(v.begin(), v.end());
    uint64_t h = 14695981039346656037ull;
    for (const std::string &s : v) {
      for (char c : s) h = (h ^ uint64_t(c)) * 1099511628211ull;
      h = (h ^ 99) * 1099511628211ull;
    }
    return h;
  };
  return std::min(hash(ahead), hash(back));
}
