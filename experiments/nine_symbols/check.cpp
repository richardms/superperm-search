// Checks the two libraries against each other on plans that random exchanges lead to.
//
//   check [--plans FILE] [--group WORDS] [--steps 20000] [--every 200] [--hot 6] [--joins 0] [--seed 1]
//
// Starts from every plan of FILE, or from a random plan. After every so many exchanges the plan must be closed and the
// same under the group, the sums that were kept up to date must agree with a new count, and the number of pieces must
// be the one that the slices themselves give (exchange.hpp counts them with a table of orders, joiner.hpp by following
// the words). At the end --joins joinings of the last plan are built, and every string must hold all permutations. At
// seven symbols their open strings are compared with the shortest ones, which are found by trying all letters.
#include "exchange.hpp"
#include "joiner.hpp"

// The letters of the shortest open string beside the rounds of a joining, or `most` if there is none with fewer. Takes
// the pieces and their places from the texts of the slices, not from the joiner's tables.
int shortest(const Plan &plan, const Joining &joining, int most) {
  static constexpr int BLANK = N, B = N + 1; // windows of K+1 letters, blank before the string begins
  static constexpr uint32_t ALL = power(B, K + 1);
  std::map<std::string, int> places; // words, seams and one-cycles, by their letters
  std::vector<int> parent;
  auto root = [&](int i) {
    while (parent[i] != i) i = parent[i];
    return i;
  };
  auto place = [&](const std::string &letters) {
    auto [it, fresh] = places.emplace(letters, int(parent.size()));
    if (fresh) parent.push_back(it->second);
    return it->second;
  };
  std::vector<std::array<int, 2>> passed; // a place and a word of the piece that passes it
  for (int loop = 0; loop < LOOPS; loop++)
    slicesOf(plan, loop, [&](const Slice &slice) {
      std::string text;
      for (int x : slice.text()) text += char(joining.swapped[loop] ? exchanged(x) : x);
      const int word = place(text.substr(0, K - 1));
      parent[root(place(text.substr(text.size() - (K - 1))))] = root(word);
      for (int t = 0; t < slice.length; t++) {
        std::string turn = text.substr(t * (N + 1), N); // K+1 letters and the one that stands still
        if (t) passed.push_back({place(turn.substr(0, K)), word});
        for (int i = 0; i < N; i++) {
          passed.push_back({place(turn.substr(0, K + 1)), word});
          std::rotate(turn.begin(), turn.begin() + 1, turn.end());
        }
      }
    });
  std::vector<std::vector<int>> through(parent.size()); // words of the pieces that pass a place
  for (auto [at, word] : passed) through[at].push_back(word);
  for (auto &[letters, i] : places)
    if (letters.size() == K - 1) through[i].push_back(i);
  auto passing = [&](const std::string &letters) {
    auto it = places.find(letters);
    return it == places.end() ? std::vector<int>() : through[it->second];
  };
  for (size_t r = 1; r < joining.strings.size(); r++) {
    const Word &w = joining.strings[r];
    std::vector<int> all;
    for (size_t size = K - 1; size <= w.size() && size <= K + 1; size++)
      for (size_t i = 0; i < w.size(); i++) {
        std::string letters;
        for (size_t k = 0; k < size; k++) letters += char(w[(i + k) % w.size()]);
        for (int x : passing(letters)) all.push_back(x);
      }
    for (int x : all) parent[root(x)] = root(all[0]);
  }
  std::map<int, int> part;
  for (auto &[letters, i] : places)
    if (letters.size() == K - 1) part.emplace(root(i), int(part.size()));
  std::vector<uint8_t> ties(ALL, 0); // parts at the end of a window
  for (uint32_t c = 0; c < ALL; c++) {
    std::string w(K + 1, 0);
    for (uint32_t i = K + 1, x = c; i--; x /= B) w[i] = char(x % B);
    for (int i = 0; i < 3; i++)
      for (int x : passing(w.substr(i))) ties[c] |= uint8_t(1 << part[root(x)]);
  }
  const unsigned full = (1u << part.size()) - 1;
  if (part.size() > 8) return -1;
  std::vector<char> seen(size_t(ALL) << part.size(), 0);
  std::vector<std::pair<uint32_t, unsigned>> now, next;
  const uint32_t blank = (BLANK * B + BLANK) * power(B, K - 1);
  for (uint32_t c = 0; c < power(B, K - 1); c++) next.push_back({blank + c, ties[blank + c]});
  for (int letters = 0; letters < most; letters++) {
    now.clear();
    for (const auto &[c, have] : next) {
      if (have == full) return letters;
      if (char &k = seen[size_t(c) << part.size() | have]; !k) {
        k = 1;
        now.push_back({c, have});
      }
    }
    next.clear();
    for (const auto &[c, have] : now)
      for (uint32_t x = 0; x < N; x++) {
        const uint32_t to = c % (ALL / B) * B + x;
        next.push_back({to, have | ties[to]});
      }
  }
  return most;
}

int main(int argc, char **argv) {
  Options option(argc, argv, 0, "check [--plans FILE] [--group WORDS] [--steps N] [--every N] [--joins N] [--seed N]");
  Random rnd;
  rnd.seed(uint64_t(option.number("seed", 1)));
  const Orbits map(option.text("group", "")), single;
  Exchanger x(map), again(map), whole(single);
  Joiner joiner;
  std::vector<Plan> plans;
  if (const std::string file = option.text("plans", ""); !file.empty()) plans = readPlans(file);
  const long steps = long(option.number("steps", 20000)), every = long(option.number("every", 200));
  const double hot = option.number("hot", 6) * map.size();
  const int joins = int(option.number("joins", 0));
  const long moves = long(option.number("moves", 100000));
  long changed = 0, compared = 0, counted = 0, built = 0, refused = 0, longer = 0;
  auto stop = [](const char *why) {
    printf("WRONG: %s\n", why);
    exit(1);
  };
  for (size_t k = 0; k < std::max<size_t>(1, plans.size()); k++) {
    if (plans.empty())
      x.scramble(rnd);
    else if (!x.set(plans[k]))
      stop("a plan is not the same under the group");
    x.shake(rnd, 8192);
    for (long i = 1; i <= steps; i++) {
      changed += x.step(rnd, hot);
      if (i % every) continue;
      const Plan p = x.plan();
      if (!p.closed()) stop("the rows do not close");
      if (!again.set(p)) stop("the plan is not the same under the group");
      whole.set(p);
      for (const Exchanger *y : std::array<const Exchanger *, 2>{&again, &whole})
        if (y->Q != x.Q || y->trail != x.trail || y->rings != x.rings || std::abs(y->guess - x.guess) > 1e-3)
          stop("the sums differ from a new count");
      if (p.cost() != x.Q) stop("the cost is not the sum of the rows");
      compared++;
      if (!joiner.load(p)) continue;
      if (joiner.pieces != x.trail + x.rings) stop("the two counts of the pieces differ");
      counted++;
    }
    const Plan p = x.plan();
    for (int i = 0; i < joins; i++) {
      Joining j;
      if (!joiner.load(p)) break;
      joiner.join(rnd, moves, 2, .3, j);
      if (j.letters == Joining::NONE) continue;
      if (N == 7) {
        const int open = int(j.strings[0].size()) - (K - 1), least = shortest(p, j, open + 1);
        if (least < 0 || least > open) stop("an open string does not tie all parts");
        longer += least < open;
      }
      const std::string s = build(p, j);
      if (long(s.size()) != BASE + p.cost() + j.letters)
        refused++;
      else if (permutationsIn(s) != factorial(N))
        stop("a string lacks a permutation");
      else
        built++;
    }
  }
  printf("%ld exchanges, %ld plans compared, %ld of them in pieces; %ld strings built, %ld refused, %ld longer\n",
         changed, compared, counted, built, refused, longer);
}
