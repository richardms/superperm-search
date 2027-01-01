// Joins the closed pieces of a plan into one string with few extra letters.
//
// Every row stands for K slices, runs of one-cycles of a two-cycle. A slice is a piece of string from one word of K-1
// letters to another, and slices that share such a word can follow each other. So the slices of a plan fall into closed
// strings, its pieces. They are joined by letter strings: closed rounds and one open string. Every letter of a round,
// and every letter of the open string after its first K-1, costs one letter of the result.
//
// Two strings that have the same letters at some place can be crossed over there. Nothing is lost if the place is
//   a word: K-1 letters with which a slice starts or ends,
//   a seam: K letters between two one-cycles of a slice, or
//   K+1 letters in the cyclic order of a one-cycle that the slice walks.
// A closed walk of rows, and a ring, can also be read with S and Z exchanged.
//
// The rounds (K-1, K or K+1 letters) are found by annealing. The open string then ties the parts that they leave. All
// strings are tried that hold a word of one of these parts and tie at most one new part with every letter. This misses
// the shortest string now and then (check.cpp counts how often).
#pragma once
#include "plan.hpp"

using Word = std::vector<uint8_t>;

inline int exchanged(int letter) { return letter == S ? Z : letter == Z ? S : letter; }

struct Joining {
  static constexpr int NONE = 1 << 20;
  int letters = NONE;                   // J
  std::vector<Word> strings;            // the open string, then the rounds
  std::array<uint8_t, LOOPS> swapped{}; // loops that are read with S and Z exchanged
  std::string text() const {
    std::string s = "open ";
    for (size_t i = 0; i < strings.size(); i++) {
      if (i) s += i == 1 ? " rounds " : " ";
      for (int x : strings[i]) s += "0123456SZ"[x < K ? x : x - K + 7];
    }
    return s;
  }
};

// A slice: its two-cycle is given by K+1 letters that turn round and a letter that stands still.
struct Slice {
  std::array<uint8_t, K + 1> turning;
  uint8_t still;
  int8_t length; // one-cycles
  Word text() const {
    Word s;
    auto turned = [&](int t) {
      for (int i = 0; i <= K; i++) s.push_back(turning[(t + i) % (K + 1)]);
    };
    turned(0);
    for (int t = 0; t < length; t++) {
      if (t) s.push_back(turning[t - 1]);
      s.push_back(still);
      turned(t);
    }
    return s;
  }
};
template <class Use> void slicesOf(const Plan &plan, int loop, Use use) {
  const bool ring = plan.ring(loop);
  const Letters x = loops().from(loop, ring ? 0 : plan.in[loop]);
  const int v = ring ? 0 : K - turn(plan.in[loop], plan.out[loop]);
  Slice s;
  if (v) {
    s.still = S;
    for (int j = 0; j < K; j++) { // Z stands before letter j
      for (int i = 0, k = 0; i <= K; i++) s.turning[i] = uint8_t(i == j ? Z : x[k++]);
      s.length = int8_t(v + (j < v));
      use(s);
    }
  }
  s.still = Z;
  for (int j = v; j < K; j++) { // whole two-cycles
    for (int i = 0; i < K; i++) s.turning[i] = uint8_t(x[(i + j) % K]);
    s.turning[K] = S;
    s.length = K + 1;
    use(s);
  }
}

// Numbers all permutations of N letters that a string contains.
inline int permutationsIn(const std::string &s) {
  static constexpr int FACT = factorial(N);
  std::vector<char> seen(FACT, 0);
  int found = 0;
  for (size_t i = 0; i + N <= s.size(); i++) {
    unsigned used = 0;
    int rank = 0;
    for (int k = 0; k < N; k++) {
      const int x = s[i + k] - '0';
      if (x < 0 || x >= N || (used >> x & 1)) {
        rank = -1;
        break;
      }
      rank = rank * (N - k) + x - __builtin_popcount(used & ((1u << x) - 1));
      used |= 1u << x;
    }
    if (rank >= 0 && !seen[rank]) {
      seen[rank] = 1;
      found++;
    }
  }
  return found;
}

// The string of a joining. It lacks some permutations if two places lie so close together that not both can be used,
// which is rare.
inline std::string build(const Plan &plan, const Joining &joining) {
  Word letter;             // all letters,
  std::vector<int> next;   // linked into closed strings and the open one
  std::vector<int> owner;  // string that a letter came with
  std::vector<int> parent; // strings that have been crossed over
  std::vector<int> before; // the links backwards
  auto root = [&](int s) {
    while (parent[s] != s) s = parent[s] = parent[parent[s]];
    return s;
  };
  // permutations that run over the link after letter i, with this many letters or more before it
  auto over = [&](int i, int least, std::vector<uint32_t> &found) {
    int x[2 * N - 2], from = N - 1, to = N - 1;
    for (int k = i; k >= 0 && from > 0; k = before[k]) x[--from] = letter[k];
    for (int k = next[i]; k >= 0 && to < 2 * N - 2; k = next[k]) x[to++] = letter[k];
    for (int k = from; k + N <= to && k <= N - 1 - least; k++) {
      unsigned used = 0;
      uint32_t code = 0;
      for (int j = k; j < k + N; j++) {
        used |= 1u << x[j];
        code = code * N + uint32_t(x[j]);
      }
      if (used == (1u << N) - 1) found.push_back(code);
    }
  };
  auto swapLinks = [&](int a, int b) {
    std::swap(next[a], next[b]);
    for (int i : {a, b})
      if (next[i] >= 0) before[next[i]] = i;
  };
  // crosses two strings over after these letters, unless a permutation would be lost that is nowhere else
  std::unordered_map<uint32_t, int> spare; // how often a permutation is there more than once
  auto cross = [&](int a, int b) {
    const int p = root(owner[a]), q = root(owner[b]);
    if (p == q) return;
    std::vector<uint32_t> old, now, lost, gained;
    over(a, 1, old);
    over(b, 1, old);
    swapLinks(a, b);
    over(a, 1, now);
    over(b, 1, now);
    std::sort(old.begin(), old.end());
    std::sort(now.begin(), now.end());
    std::set_difference(old.begin(), old.end(), now.begin(), now.end(), std::back_inserter(lost));
    std::set_difference(now.begin(), now.end(), old.begin(), old.end(), std::back_inserter(gained));
    bool good = true;
    for (uint32_t x : lost) good = --spare[x] >= 0 && good;
    if (!good) {
      for (uint32_t x : lost) spare[x]++;
      swapLinks(a, b);
      return;
    }
    for (uint32_t x : gained) spare[x]++;
    parent[p] = q;
  };
  // Letters are read as digits. A place is known by its last K-1, K or K+1 letters.
  static constexpr uint32_t SIZE[3] = {power(N, K - 1), power(N, K), power(N, K + 1)};
  using Places = std::unordered_map<uint32_t, std::vector<int>>; // last letters of a place, by its code
  Places ours[3];                                                // of the letter strings
  int begin = -1;
  for (size_t k = 0; k < joining.strings.size(); k++) {
    const Word &s = joining.strings[k];
    const int n = int(s.size()), shift = int(letter.size());
    if (!k) begin = shift;
    for (int i = 0; i < n; i++) {
      letter.push_back(s[i]);
      next.push_back(i + 1 < n ? shift + i + 1 : k ? shift : -1);
      owner.push_back(int(k));
      for (int kind = 0; kind < 3; kind++) {
        const int size = K - 1 + kind;
        if (size > n || (!k && i < size - 1)) continue;
        uint32_t code = 0;
        for (int j = i - size + 1; j <= i; j++) code = code * N + s[(j + n) % n];
        ours[kind][code].push_back(shift + i);
      }
    }
    parent.push_back(int(k));
  }
  Places starts, ends;                      // words with which slices start and end
  std::vector<std::pair<int, int>> both[3]; // last letters of the same place in a slice and in a letter string
  for (int loop = 0; loop < LOOPS; loop++)
    slicesOf(plan, loop, [&](const Slice &slice) {
      Word s = slice.text();
      if (joining.swapped[loop])
        for (auto &x : s) x = uint8_t(exchanged(x));
      const int shift = int(letter.size()) - (K - 1); // the first word belongs to the slice before
      auto meet = [&](int kind, uint32_t code, int i) {
        auto it = ours[kind].find(code);
        if (it != ours[kind].end())
          for (int own : it->second) both[kind].push_back({shift + i, own});
      };
      uint32_t code = 0;
      for (int i = 0; i < int(s.size()); i++) {
        code = code % (SIZE[2] / N) * N + s[i];
        if (i == K - 2) starts[code].push_back(shift + K - 1);
        if (i < K - 1) continue;
        letter.push_back(s[i]);
        next.push_back(shift + i + 1);
        owner.push_back(int(parent.size()));
        if (i >= K) meet(2, code, i);
        if (i > N && i % (N + 1) == K - 1 && i < slice.length * (N + 1)) meet(1, code % SIZE[1], i);
      }
      ends[code % SIZE[0]].push_back(int(letter.size()) - 1);
      meet(0, code % SIZE[0], int(s.size()) - 1);
      parent.push_back(int(parent.size()));
    });
  for (auto &[word, last] : ends) {
    const std::vector<int> &first = starts[word];
    if (first.size() != last.size()) return "";
    for (size_t i = 0; i < last.size(); i++) {
      next[last[i]] = first[i];
      parent[root(owner[last[i]])] = root(owner[first[i]]);
    }
  }
  before.assign(letter.size(), -1);
  for (size_t i = 0; i < next.size(); i++)
    if (next[i] >= 0) before[next[i]] = int(i);
  for (auto &[word, last] : ends)
    for (int i : last) { // between two slices a permutation can come up that belongs to another one
      std::vector<uint32_t> found;
      over(i, K, found);
      for (uint32_t x : found) spare[x]++;
    }
  for (auto &[word, last] : ends)
    for (size_t i = 1; i < last.size(); i++) cross(last[0], last[i]);
  for (int again = 0; again < 3; again++) { // a place that was blocked may be free later
    for (const auto &list : both)
      for (const auto &[a, b] : list) cross(a, b);
    for (auto &[word, last] : ours[0])
      for (size_t i = 1; i < last.size(); i++) cross(last[0], last[i]);
  }
  std::string s;
  for (int i = begin; i >= 0 && s.size() <= letter.size(); i = next[i]) s += char('0' + letter[i]);
  return s;
}

class Joiner {
public:
  static constexpr int MOST = 64; // pieces
  static constexpr int MOST_ROUNDS = 36;
  struct State {
    int rounds[MOST_ROUNDS];
    int count = 0;        // rounds
    int letters = 0;      // in the rounds
    int parts = 0;        // that the rounds leave
    uint64_t swapped = 0; // pieces that are read with S and Z exchanged
    uint64_t loose = 0;   // pieces in no round
    double price = 1e9;   // letters + guess for the open string
  };
  struct Memory { // a state in terms that hold for other plans too
    std::vector<int> rounds;
    std::array<uint8_t, LOOPS> swapped{};
    double price = 1e9;
  };
  int pieces = 0, walks = 0; // walks: closed walks of rows, then rings
  // Guess for the open string by the number of parts it must touch.
  std::array<double, MOST + 1> open{};
  // A round is used if it ties this many pieces (rounds of K-1, K and K+1 letters); a piece with fewer than `few` such
  // rounds also gets weaker ones.
  std::array<int, 3> useful{3, K - 2, K};
  int few = 40;
  long tests = 0; // open strings that were worked out

  Joiner() {
    setOpen({0, 3, 7, 11, 15, 19}, 4);
    makePlaces();
    makeRounds();
    makeWords();
    at.assign(places + 1, 0);
  }
  void setOpen(const std::vector<double> &first, double more) {
    for (int c = 1; c <= MOST; c++) open[c] = c <= int(first.size()) ? first[c - 1] : open[c - 1] + more;
  }
  int roundCount() const { return int(rounds.size()); }

  // Takes a plan. False if it has more than 64 pieces.
  bool load(const Plan &p) {
    plan = p;
    std::fill(at.begin(), at.end(), 0);
    for (int w : touched) parent[w] = -1;
    touched.clear();
    parts.clear();
    for (int l = 0; l < LOOPS; l++) {
      const bool ring = p.ring(l);
      const int v = ring ? 0 : K - turn(p.in[l], p.out[l]);
      const int r = LoopTable::rank(loops().from(l, ring ? 0 : p.in[l]));
      if (v)
        for (int j = 0; j < K; j++) parts.push_back({r * (K + 1) + j, v + (j < v), l});
      for (int j = v; j < K; j++) {
        const int q = LoopTable::rank(loops().from(l, ((ring ? 0 : p.in[l]) + j) % K));
        parts.push_back({q * (K + 1) + K, K + 1, l});
      }
    }
    auto root = [&](int w) {
      while (parent[w] != w) w = parent[w] = parent[parent[w]];
      return w;
    };
    for (const Part &s : parts) {
      const int a = slices[s.slice].first, b = slices[s.slice].last[s.length - 1];
      for (int w : {a, b})
        if (parent[w] < 0) {
          parent[w] = w;
          touched.push_back(w);
        }
      parent[root(a)] = root(b);
    }
    pieces = 0;
    for (int w : touched)
      if (parent[w] == w) {
        if (pieces == MOST) return false;
        at[w] = 1ull << pieces++;
      }
    for (int w : touched) at[w] = at[root(w)];
    all = pieces == MOST ? ~0ull : (1ull << pieces) - 1;
    for (const Part &s : parts) {
      const SlicePlaces &q = slices[s.slice];
      const uint64_t piece = at[q.first];
      for (int t = 1; t < s.length; t++) at[q.seam[t]] |= piece;
      for (int t = 0; t < s.length; t++) at[q.cycle[t]] |= piece;
    }
    // the walks and their pieces
    walkOf.assign(LOOPS, -1);
    walks = 0;
    for (int rings = 0; rings < 2; rings++)
      for (int l = 0; l < LOOPS; l++) {
        if (walkOf[l] >= 0 || p.ring(l) != (rings == 1)) continue;
        for (int m = l; walkOf[m] < 0; m = rings ? m : loops().next[m][p.out[m]]) walkOf[m] = walks;
        walks++;
      }
    ofWalk.assign(walks, 0);
    for (const Part &s : parts) ofWalk[walkOf[s.loop]] |= at[slices[s.slice].first];
    for (int w = 0; w < walks; w++)
      for (uint64_t x = ofWalk[w]; x; x &= x - 1) walkOfPiece[__builtin_ctzll(x)] = w;
    chooseRounds();
    wordsListed = false;
    return true;
  }

  // Annealing over sets of rounds with the guess for the open string. Starts from a state of another plan if given.
  Memory estimate(Random &rnd, long moves, double hot, double cold, const Memory *from) {
    State best;
    State now = from ? recall(*from) : fresh(rnd);
    anneal(rnd, now, moves, hot, cold, [&](State &s) {
      if (s.price < best.price) best = s;
    });
    return remember(best);
  }

  // Improves a joining by several runs. Every third one has a steeper guess for the open string, which helps when the
  // usual one leaves too many parts.
  void join(Random &rnd, long moves, int times, Joining &best) {
    const auto before = open;
    for (int i = 0; i < times; i++) {
      const bool steep = i % 3 == 1;
      if (steep)
        setOpen({0, 5, 10, 15, 20, 25}, 5);
      else
        setOpen({0, 3, 7, 11, 15, 19}, 4);
      join(rnd, moves, steep ? 2.5 : 2, steep ? .5 : .3, best);
    }
    open = before;
  }

  // Annealing with real open strings: a state that looks as good as any before gets the shortest one. If that fails for
  // many states with the same number of parts, the guess for this number was too low and goes up.
  void join(Random &rnd, long moves, double hot, double cold, Joining &best) {
    const auto before = open;
    double lowest = 1e9;
    std::unordered_set<uint64_t> tried;
    std::array<int, MOST_PARTS + 1> failed{};
    anneal(rnd, fresh(rnd), moves, hot, cold, [&](State &s) {
      lowest = std::min(lowest, s.price);
      const int room = best.letters - 1 - s.letters;
      if (s.price > lowest || s.parts - 1 > room || s.parts > MOST_PARTS) return;
      uint64_t name = s.swapped * 0x9E3779B97F4A7C15ull;
      for (int i = 0; i < s.count; i++) {
        uint64_t x = uint64_t(s.rounds[i] + 1) * 0xC2B2AE3D27D4EB4Full;
        name += x ^ (x >> 29);
      }
      if (!tried.insert(name).second) return;
      Word string;
      const int waste = s.parts < 3 ? 3 : s.parts < 5 ? 2 : 1; // letters that touch no new part
      const int letters = openString(s, std::min(room, s.parts - 1 + waste), string);
      if (letters > open[s.parts] && ++failed[s.parts] == PATIENCE) {
        failed[s.parts] = 0;
        for (int c = s.parts; c <= MOST && (c == s.parts || open[c] <= open[c - 1]); c++) open[c] += 1;
        measure(s);
        lowest = s.price;
      }
      if (letters > room) return;
      best.letters = s.letters + letters;
      best.strings.assign(1, string);
      for (int i = 0; i < s.count; i++) best.strings.push_back(rounds[s.rounds[i]].letters);
      for (int l = 0; l < LOOPS; l++) best.swapped[l] = (s.swapped & ofWalk[walkOf[l]]) != 0;
    });
    open = before;
  }

  // Beam search for plans with few pieces: the open string grows letter by letter, and rounds are hung on when they
  // touch a piece that is tied already. Keeps `width` states for every number of letters; each tries `hung` rounds.
  void grow(Random &rnd, int width, int hung, double noise, int most, Joining &best) {
    std::vector<std::vector<Growth>> level(size_t(most) + 1);
    auto add = [&](Growth g, int letters, uint64_t a, uint64_t b) {
      tie(rnd, g, a, b);
      g.score = float(__builtin_popcountll(g.tied) + noise * rnd.unit());
      level[letters].push_back(g);
    };
    for (size_t w = 0; w < graph.size(); w++) {
      const int *p = graph[w].place;
      if (!p[0] && !p[1]) continue;
      Growth g;
      g.last = code(wordLetters[w].data(), K - 1);
      add(g, 0, at[p[0]], at[p[1]]);
    }
    std::vector<std::pair<float, int>> value;
    for (int letters = 0; letters <= most; letters++) {
      std::vector<Growth> &now = level[letters];
      std::sort(now.begin(), now.end(), [](const Growth &a, const Growth &b) { return a.score > b.score; });
      std::unordered_set<uint64_t> known;
      size_t kept = 0;
      for (size_t i = 0; i < now.size() && int(kept) < width; i++) {
        uint64_t name = now[i].last * 0x9E3779B97F4A7C15ull ^ now[i].tied * 0xC2B2AE3D27D4EB4Full;
        name ^= (now[i].swapped & now[i].read) * 0x165667B19E3779F9ull;
        if (known.insert(name).second) now[kept++] = now[i];
      }
      now.resize(kept);
      for (size_t i = 0; i < kept; i++)
        if (now[i].tied == all) {
          finish(level, letters, int(i), best);
          return;
        }
      for (size_t i = 0; i < kept; i++) {
        Growth g = now[i];
        g.before = int(i);
        for (int x = 0; x < N && letters < most; x++) {
          if (int(g.last % N) == x) continue;
          Growth h = g;
          h.last = g.last % (WORDS * N) * N + x;
          h.size = std::min(g.size + 1, K + 1);
          h.act = x;
          uint64_t a = 0, b = 0;
          passes(h.last, h.size, a, b);
          add(h, letters + 1, a, b);
        }
        if (!hung) continue;
        value.clear();
        for (int r = 0; r < int(rounds.size()); r++) {
          const int size = int(rounds[r].letters.size());
          if (letters + size > most) continue;
          const uint64_t x = (plain[r] & ~(g.read & g.swapped)) | (other[r] & ~(g.read & ~g.swapped));
          const int gain = __builtin_popcountll(x & ~g.tied);
          if (gain >= size - 4 && (tied(g.swapped, r) & g.tied))
            value.push_back({gain - size + .9f * float(rnd.unit()), r});
        }
        const size_t n = std::min(value.size(), size_t(hung));
        std::partial_sort(value.begin(), value.begin() + n, value.end(), std::greater<>());
        for (size_t k = 0; k < n; k++) {
          const int r = value[k].second;
          g.act = -1 - r;
          add(g, letters + int(rounds[r].letters.size()), plain[r], other[r]);
        }
      }
    }
  }

private:
  static constexpr int MOST_PARTS = 7; // for an exact open string
  static constexpr int PATIENCE = 20;
  Plan plan;

  // ---- places: numbers for words, seams and one-cycles, as they are read in a slice
  struct SlicePlaces {
    int first;                   // word
    std::array<int, K + 1> last; // word after so many one-cycles more than one
    std::array<int, K + 1> seam; // before one-cycle t
    std::array<int, K + 1> cycle;
  };
  std::unordered_map<uint32_t, int> numbers[3];
  int places = 0;
  std::vector<SlicePlaces> slices; // by rank of the row's letters and place of the letter Z (K: whole two-cycle)
  static uint32_t code(const uint8_t *x, int size) {
    uint32_t c = 0;
    for (int i = 0; i < size; i++) c = c * N + x[i];
    return c;
  }
  // K+1 different letters in a row belong to one one-cycle: with the missing letter at the end they go round
  static uint32_t cycleCode(const uint8_t *x) {
    std::array<uint8_t, N> y;
    int sum = N * (N - 1) / 2, z = N - 1;
    for (int i = 0; i < N - 1; i++) {
      y[i] = x[i];
      sum -= x[i];
      if (x[i] == Z) z = i;
    }
    y[N - 1] = uint8_t(sum);
    std::rotate(y.begin(), y.begin() + z, y.end());
    return code(y.data() + 1, N - 1);
  }
  static bool different(const uint8_t *x, int size) {
    unsigned used = 0;
    for (int i = 0; i < size; i++) used |= 1u << x[i];
    return __builtin_popcount(used) == size;
  }
  int place(int kind, uint32_t c) {
    auto [it, fresh] = numbers[kind].emplace(c, places + 1);
    if (fresh) places++;
    return it->second;
  }
  // number of the place where these letters end, 0 if it is in no slice; kind 0, 1, 2: K-1, K, K+1 letters
  int find(int kind, const uint8_t *x) const {
    const int size = K - 1 + kind;
    if (!different(x, size)) return 0;
    auto it = numbers[kind].find(kind == 2 ? cycleCode(x) : code(x, size));
    return it == numbers[kind].end() ? 0 : it->second;
  }
  void makePlaces() {
    for (auto &n : numbers) n.reserve(1 << 17);
    slices.resize(size_t(factorial(K)) * (K + 1));
    for (int r = 0; r < factorial(K); r++) {
      Letters x;
      unrank(r, K, x.data());
      for (int j = 0; j <= K; j++) {
        uint8_t b[2 * K + 2];
        for (int i = 0, k = 0; i <= K; i++) b[i] = b[i + K + 1] = uint8_t(i == j ? (j < K ? Z : S) : x[k++]);
        SlicePlaces &q = slices[size_t(r) * (K + 1) + j];
        q.first = place(0, code(b, K - 1));
        for (int t = 0; t <= K; t++) {
          q.last[t] = place(0, code(b + t + 2, K - 1)); // the last K-1 of the K+1 letters from t on
          q.seam[t] = place(1, code(b + t, K));
          q.cycle[t] = place(2, cycleCode(b + t));
        }
      }
    }
    parent.assign(places + 1, -1);
  }

  // ---- rounds
  struct Round {
    Word letters;
    int begin, end; // its places
    int partner;    // the round with S and Z exchanged
  };
  std::vector<Round> rounds;
  std::vector<int> roundPlaces;
  void addRound(const Word &letters) {
    Round r{letters, int(roundPlaces.size()), 0, 0};
    const int n = int(letters.size());
    for (int kind = 0; kind < 3 && K - 1 + kind <= n; kind++)
      for (int t = 0; t < n; t++) {
        uint8_t x[K + 1];
        for (int i = 0; i < K - 1 + kind; i++) x[i] = letters[(t + i) % n];
        if (int p = find(kind, x)) roundPlaces.push_back(p);
      }
    r.end = int(roundPlaces.size());
    rounds.push_back(r);
  }
  void makeRounds() {
    std::vector<Word> sets;
    Word whole(K);
    std::iota(whole.begin(), whole.end(), uint8_t(0));
    sets.push_back(whole);
    for (int out = 0; out < K; out++) {
      Word w = whole;
      w.erase(w.begin() + out);
      sets.push_back(w); // K-1 letters
      for (int special : {S, Z}) {
        sets.push_back(w);
        sets.back().push_back(uint8_t(special));
      }
      w.push_back(S);
      w.push_back(Z);
      sets.push_back(w);
    }
    for (Word &w : sets) do
        addRound(w);
      while (std::next_permutation(w.begin() + 1, w.end()));
    std::map<Word, int> number;
    for (size_t i = 0; i < rounds.size(); i++) number[rounds[i].letters] = int(i);
    for (Round &r : rounds) {
      Word w = r.letters;
      for (auto &x : w) x = uint8_t(exchanged(x));
      std::rotate(w.begin(), std::min_element(w.begin(), w.end()), w.end()); // the smallest letter is the first one
      r.partner = number.at(w);
    }
  }

  // ---- words and steps between them, for the open string
  struct WordInfo {
    int place[2];
    std::array<int8_t, N> missing; // number of a letter among the three that are not in the word, -1 if it is in it
    std::array<int, N> next;       // word after one more letter, -1: a letter would be there twice
    std::array<int, N> previous;   // word before, with this letter in front
    std::array<std::array<int, 2>, N> seam;
    std::array<std::array<int, 2>, 6> cycle; // places after two more letters that are not in the word
  };
  std::vector<WordInfo> graph;
  std::vector<Word> wordLetters;
  static constexpr uint32_t WORDS = power(N, K - 1);
  std::vector<int> wordOf; // number of a word by its code, -1 if a letter is there twice
  void makeWords() {
    wordOf.assign(WORDS, -1);
    Word w(K - 1);
    auto fill = [&](auto &&self, int i) -> void {
      if (i == K - 1) {
        wordOf[code(w.data(), K - 1)] = int(wordLetters.size());
        wordLetters.push_back(w);
        return;
      }
      for (int x = 0; x < N; x++)
        if (std::find(w.begin(), w.begin() + i, x) == w.begin() + i) {
          w[i] = uint8_t(x);
          self(self, i + 1);
        }
    };
    fill(fill, 0);
    graph.resize(wordLetters.size());
    auto both = [&](int kind, const uint8_t *x, std::array<int, 2> &out) {
      uint8_t y[K + 1];
      for (int i = 0; i < K - 1 + kind; i++) y[i] = uint8_t(exchanged(x[i]));
      out = {find(kind, x), find(kind, y)};
    };
    for (size_t k = 0; k < graph.size(); k++) {
      WordInfo &g = graph[k];
      uint8_t x[K + 1] = {};
      std::copy(wordLetters[k].begin(), wordLetters[k].end(), x);
      std::array<int, 2> p;
      both(0, x, p);
      g.place[0] = p[0];
      g.place[1] = p[1];
      int letters[3], n = 0;
      for (int y = 0; y < N; y++) {
        const bool in = std::find(x, x + K - 1, y) != x + K - 1;
        g.missing[y] = int8_t(in ? -1 : n);
        if (!in) letters[n++] = y;
        x[K - 1] = uint8_t(y);
        g.next[y] = wordOf[code(x + 1, K - 1)];
        uint8_t z[K - 1];
        z[0] = uint8_t(y);
        std::copy(x, x + K - 2, z + 1);
        g.previous[y] = wordOf[code(z, K - 1)];
        g.seam[y] = {0, 0};
        if (!in) both(1, x, g.seam[y]);
      }
      for (int a = 0; a < 3; a++)
        for (int b = 0; b < 3; b++) {
          if (a == b) continue;
          x[K - 1] = uint8_t(letters[a]);
          x[K] = uint8_t(letters[b]);
          both(2, x, g.cycle[a * 2 + (b > a ? b - 1 : b)]);
        }
    }
  }

  // ---- the plan at hand
  struct Part {
    int slice, length, loop;
  };
  std::vector<Part> parts;
  std::vector<uint64_t> at; // pieces that pass a place
  std::vector<int> parent, touched, walkOf;
  std::vector<uint64_t> ofWalk; // pieces of a walk
  std::array<int, MOST> walkOfPiece{};
  uint64_t all = 0;
  std::vector<uint64_t> plain, other; // pieces that a round ties if their walks are read as they are / exchanged
  std::array<std::vector<int>, MOST> roundsThrough; // useful rounds by piece

  void chooseRounds() {
    const int n = int(rounds.size());
    plain.resize(n);
    other.resize(n);
    for (int i = 0; i < n; i++) {
      uint64_t x = 0;
      for (int k = rounds[i].begin; k < rounds[i].end; k++) x |= at[roundPlaces[k]];
      plain[i] = x;
    }
    for (int i = 0; i < n; i++) other[i] = plain[rounds[i].partner];
    for (auto &v : roundsThrough) v.clear();
    std::vector<char> used(n, 0);
    auto use = [&](int i) {
      used[i] = 1;
      for (uint64_t x = plain[i] | other[i]; x; x &= x - 1) roundsThrough[__builtin_ctzll(x)].push_back(i);
    };
    auto ties = [&](int i) { return __builtin_popcountll(plain[i] | other[i]); };
    for (int i = 0; i < n; i++) {
      // pieces of one walk on both sides cannot all be tied; one piece less is taken as a fair count
      int most = std::max({__builtin_popcountll(plain[i]), __builtin_popcountll(other[i]), ties(i) - 1});
      if (ties(i) > 1 && most >= useful[rounds[i].letters.size() - (K - 1)]) use(i);
    }
    for (int weaker = K; weaker > 1; weaker--) {
      uint64_t poor = 0;
      for (int p = 0; p < pieces; p++)
        if (int(roundsThrough[p].size()) < few) poor |= 1ull << p;
      if (!poor) break;
      for (int i = 0; i < n; i++)
        if (!used[i] && ((plain[i] | other[i]) & poor) && ties(i) >= weaker) use(i);
    }
  }

  // ---- beam search
  struct Growth {
    uint32_t last = 0;    // last K+1 letters of the open string
    int size = K - 1;     // letters known in `last`
    uint64_t tied = 0;    // pieces
    uint64_t read = 0;    // pieces whose walk has a reading,
    uint64_t swapped = 0; // and those with S and Z exchanged
    int before = -1;      // state that it came from
    int act = 0;          // letter added, or -1 - round
    float score = 0;
  };
  void tie(Random &rnd, Growth &g, uint64_t a, uint64_t b) const {
    g.tied |= ((a & ~g.swapped) | (b & g.swapped)) & g.read;
    for (uint64_t x = (a | b) & ~g.read; x; x &= ~g.read) {
      const uint64_t walk = ofWalk[walkOfPiece[__builtin_ctzll(x)]];
      const int one = __builtin_popcountll(a & walk), two = __builtin_popcountll(b & walk);
      const bool swap = two > one || (two == one && rnd.below(2));
      g.read |= walk;
      if (swap) g.swapped |= walk;
      g.tied |= (swap ? b : a) & walk;
    }
  }
  // pieces that the last letters of an open string pass, in both readings
  void passes(uint32_t last, int size, uint64_t &a, uint64_t &b) const {
    auto add = [&](const int *place) {
      a |= at[place[0]];
      b |= at[place[1]];
    };
    const int word = wordOf[last % WORDS], x = int(last % N), y = int(last / N % N);
    if (word < 0) return;
    add(graph[word].place);
    if (size < K || wordOf[last / N % WORDS] < 0) return;
    add(graph[wordOf[last / N % WORDS]].seam[x].data());
    if (size < K + 1 || wordOf[last / (N * N)] < 0) return;
    const WordInfo &g = graph[wordOf[last / (N * N)]];
    const int p = g.missing[y], q = g.missing[x];
    if (p >= 0 && q >= 0 && p != q) add(g.cycle[p * 2 + (q > p ? q - 1 : q)].data());
  }
  void finish(const std::vector<std::vector<Growth>> &level, int letters, int i, Joining &best) const {
    const Growth &end = level[letters][i];
    if (letters >= best.letters) return;
    best.letters = letters;
    best.strings.assign(1, Word());
    for (int l = 0; l < LOOPS; l++) best.swapped[l] = (end.swapped & ofWalk[walkOf[l]]) != 0;
    Word open;
    for (const Growth *g = &end;; g = &level[letters][i]) {
      if (g->before < 0) {
        for (uint32_t k = 0, x = g->last; k < K - 1; k++, x /= N) open.push_back(uint8_t(x % N));
        break;
      }
      if (g->act >= 0) {
        open.push_back(uint8_t(g->act));
        letters--;
      } else {
        best.strings.push_back(rounds[-1 - g->act].letters);
        letters -= int(best.strings.back().size());
      }
      i = g->before;
    }
    best.strings[0].assign(open.rbegin(), open.rend());
  }

  // ---- annealing
  uint64_t tied(uint64_t swapped, int round) const { return (plain[round] & ~swapped) | (other[round] & swapped); }
  uint64_t tied(const State &s, int round) const { return tied(s.swapped, round); }
  void measure(State &s) const {
    uint64_t part[MOST_ROUNDS], any = 0;
    int n = 0, useless = 0;
    for (int i = 0; i < s.count; i++) {
      uint64_t x = tied(s, s.rounds[i]);
      if (!x) {
        useless++;
        continue;
      }
      any |= x;
      for (int j = 0; j < n;)
        if (part[j] & x) {
          x |= part[j];
          part[j] = part[--n];
        } else
          j++;
      part[n++] = x;
    }
    s.loose = all & ~any;
    s.parts = n + useless + __builtin_popcountll(s.loose);
    s.price = s.parts > MOST ? 1e9 : s.letters + open[s.parts];
  }
  State fresh(Random &rnd) const {
    State s;
    for (int w = 0; w < walks; w++)
      if (rnd.below(2)) s.swapped |= ofWalk[w];
    measure(s);
    return s;
  }
  State recall(const Memory &m) const {
    State s;
    std::vector<int> votes(walks, 0);
    for (int l = 0; l < LOOPS; l++) votes[walkOf[l]] += m.swapped[l] ? 1 : -1;
    for (int w = 0; w < walks; w++)
      if (votes[w] > 0) s.swapped |= ofWalk[w];
    for (int r : m.rounds)
      if (__builtin_popcountll(plain[r] | other[r]) > 1) {
        s.rounds[s.count++] = r;
        s.letters += int(rounds[r].letters.size());
      }
    measure(s);
    return s;
  }
  Memory remember(const State &s) const {
    Memory m;
    m.rounds.assign(s.rounds, s.rounds + s.count);
    for (int l = 0; l < LOOPS; l++) m.swapped[l] = (s.swapped & ofWalk[walkOf[l]]) != 0;
    m.price = s.price;
    return m;
  }
  // a neighbour of a state; false if there is none of the chosen kind
  bool change(Random &rnd, State &s) const {
    const int kind = rnd.below(100);
    if (kind < 14) { // read one walk the other way
      s.swapped ^= ofWalk[rnd.below(walks)];
      measure(s);
      return true;
    }
    const bool add = kind < 86, drop = kind >= 26 && (s.count > 1 || !add);
    if (drop) {
      if (!s.count) return false;
      const int i = rnd.below(s.count);
      s.letters -= int(rounds[s.rounds[i]].letters.size());
      s.rounds[i] = s.rounds[--s.count];
      measure(s);
    }
    if (!add) return true;
    if (s.count == MOST_ROUNDS) return false;
    int piece = rnd.below(pieces);
    if (s.loose && rnd.below(8)) {
      uint64_t x = s.loose;
      for (int k = rnd.below(__builtin_popcountll(x)); k; k--) x &= x - 1;
      piece = __builtin_ctzll(x);
    }
    const std::vector<int> &list = roundsThrough[piece];
    if (list.empty()) return false;
    uint64_t free = 0; // pieces of walks that no round has tied: they can still be read either way
    if (rnd.below(2))
      for (uint64_t x = s.loose; x; x &= x - 1) {
        const uint64_t walk = ofWalk[walkOfPiece[__builtin_ctzll(x)]];
        if (!(walk & ~s.loose)) free |= x & -x;
      }
    int pick = -1, score = -1;
    for (int tries = 1 + rnd.below(7); tries; tries--) {
      const int r = list[rnd.below(int(list.size()))];
      const uint64_t x = tied(s, r) | ((plain[r] | other[r]) & free);
      const int value =
          __builtin_popcountll(x & s.loose) * 4 + __builtin_popcountll(x) + (rounds[r].letters.size() < K);
      if (value > score) {
        score = value;
        pick = r;
      }
    }
    for (uint64_t x = (plain[pick] ^ other[pick]) & free; x; x &= x - 1) {
      const uint64_t one = x & -x;
      if (bool(s.swapped & one) != bool(other[pick] & one)) s.swapped ^= ofWalk[walkOfPiece[__builtin_ctzll(x)]];
    }
    s.rounds[s.count++] = pick;
    s.letters += int(rounds[pick].letters.size());
    measure(s);
    return true;
  }
  template <class Look> void anneal(Random &rnd, State now, long moves, double hot, double cold, Look look) {
    look(now);
    const double cooler = std::pow(cold / hot, 64. / double(moves));
    double temperature = hot;
    for (long i = 0; i < moves; i++) {
      if (!(i & 63)) temperature *= cooler;
      State next = now;
      if (!change(rnd, next)) continue;
      if (next.price > now.price && rnd.unit() >= std::exp((now.price - next.price) / temperature)) continue;
      now = next;
      look(now);
    }
  }

  // ---- the shortest open string
  struct Node {    // a string that has grown from a word to one side
    uint32_t last; // K-1 letters at its end
    int word;      // the same as a word, -1 if a letter is there twice
    int before;    // node with one letter less
    uint8_t letter;
    uint8_t touched; // parts
    int8_t first;    // letter next to the first word, -1: none
  };
  struct Side {
    std::vector<Node> nodes;
    std::vector<int> level;               // first node with so many letters
    std::vector<std::array<int, 2>> ends; // letters and node, for every set of parts and first letter
  };
  Side ahead, behind;
  std::vector<uint64_t> part; // the parts at hand, as pieces
  bool wordsListed = false;
  std::array<std::vector<int>, MOST> wordsThrough; // words by piece
  void listWords() {
    for (auto &v : wordsThrough) v.clear();
    for (size_t w = 0; w < graph.size(); w++)
      for (uint64_t x = at[graph[w].place[0]] | at[graph[w].place[1]]; x; x &= x - 1)
        wordsThrough[__builtin_ctzll(x)].push_back(int(w));
    wordsListed = true;
  }
  unsigned touches(const State &s, const int *place) const {
    const uint64_t x = (at[place[0]] & ~s.swapped) | (at[place[1]] & s.swapped);
    unsigned r = 0;
    if (x)
      for (size_t i = 0; i < part.size(); i++) r |= unsigned((x & part[i]) != 0) << i;
    return r;
  }
  // K+1 letters: a word and two more
  unsigned touchesCycle(const State &s, int word, int a, int b) const {
    const WordInfo &g = graph[word];
    const int p = g.missing[a], q = g.missing[b];
    return p < 0 || q < 0 || p == q ? 0 : touches(s, g.cycle[p * 2 + (q > p ? q - 1 : q)].data());
  }
  void growSide(const State &s, int word, unsigned touched, bool forward, int most, Side &side) {
    std::vector<Node> &v = side.nodes;
    const int n = int(part.size());
    v.assign(1, {code(wordLetters[word].data(), K - 1), word, -1, 0, uint8_t(touched), -1});
    side.level.assign({0, 1});
    for (int letters = 1; letters <= most; letters++) {
      for (int i = side.level[letters - 1]; i < side.level[letters]; i++)
        for (int x = 0; x < N; x++) {
          const Node here = v[i];
          const int end = int(here.last % N);
          if (x == (forward ? end : int(here.last / (WORDS / N)))) continue;
          const uint32_t last = forward ? here.last % (WORDS / N) * N + x : x * (WORDS / N) + here.last / N;
          const int to = wordOf[last];
          unsigned have = here.touched;
          if (to >= 0) have |= touches(s, graph[to].place);
          if (const int from = forward ? here.word : to; from >= 0)
            have |= touches(s, graph[from].seam[forward ? x : end].data());
          if (here.before >= 0) {
            const Node &two = v[here.before];
            if (const int from = forward ? two.word : to; from >= 0)
              have |= forward ? touchesCycle(s, from, here.letter, x) : touchesCycle(s, from, end, int(two.last % N));
          }
          if (n - __builtin_popcount(have) > most - letters) continue;
          v.push_back({last, to, i, uint8_t(x), uint8_t(have), int8_t(here.first < 0 ? x : here.first)});
        }
      side.level.push_back(int(v.size()));
    }
    side.ends.clear();
    std::array<char, (N + 1) << MOST_PARTS> known{};
    for (int letters = 0; letters <= most; letters++)
      for (int i = side.level[letters]; i < side.level[letters + 1]; i++)
        if (char &k = known[size_t((v[i].first + 1) << MOST_PARTS | v[i].touched)]; !k) {
          k = 1;
          side.ends.push_back({letters, i});
        }
  }
  // Returns the letters after the first word, NONE if more than `most` are needed. The string grows to both sides from
  // the words of the part that has the fewest. A letter may come back before K-1 others; such places tie nothing.
  int openString(const State &s, int most, Word &string) {
    tests++;
    if (!wordsListed) listWords();
    part.clear();
    for (int i = 0; i < s.count; i++) {
      uint64_t x = tied(s, s.rounds[i]);
      if (!x) return Joining::NONE;
      for (size_t j = 0; j < part.size();)
        if (part[j] & x) {
          x |= part[j];
          part[j] = part.back();
          part.pop_back();
        } else
          j++;
      part.push_back(x);
    }
    for (uint64_t x = s.loose; x; x &= x - 1) part.push_back(x & -x);
    if (part.size() > MOST_PARTS) return Joining::NONE;
    size_t pivot = 0, fewest = ~size_t(0);
    for (size_t i = 0; i < part.size(); i++) {
      size_t words = 0;
      for (uint64_t x = part[i]; x; x &= x - 1) words += wordsThrough[__builtin_ctzll(x)].size();
      if (words < fewest) {
        fewest = words;
        pivot = i;
      }
    }
    const unsigned full = (1u << part.size()) - 1;
    int found = Joining::NONE;
    for (uint64_t x = part[pivot]; x; x &= x - 1)
      for (int w : wordsThrough[__builtin_ctzll(x)]) {
        const unsigned touched = touches(s, graph[w].place);
        if (!(touched >> pivot & 1)) continue;
        const int room = std::min(most, found - 1);
        growSide(s, w, touched, true, room, ahead);
        growSide(s, w, touched, false, room, behind);
        for (const auto &[a, i] : ahead.ends)
          for (const auto &[b, j] : behind.ends) {
            if (a + b > most || a + b >= found) break;
            const Node &p = ahead.nodes[i], &q = behind.nodes[j];
            unsigned have = p.touched | q.touched;
            if (const int from = a && b ? graph[w].previous[q.first] : -1; from >= 0) // K+1 letters on both sides
              have |= touchesCycle(s, from, wordLetters[w][K - 2], p.first);
            if (have != full) continue;
            found = a + b;
            string.clear();
            for (int k = i; ahead.nodes[k].before >= 0; k = ahead.nodes[k].before)
              string.push_back(ahead.nodes[k].letter);
            string.insert(string.end(), wordLetters[w].rbegin(), wordLetters[w].rend());
            std::reverse(string.begin(), string.end());
            Word front;
            for (int k = j; behind.nodes[k].before >= 0; k = behind.nodes[k].before)
              front.push_back(behind.nodes[k].letter);
            string.insert(string.begin(), front.begin(), front.end());
          }
      }
    return found;
  }
};
