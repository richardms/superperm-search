// Joins plans into strings.
//
//   join PLANS [--moves 300000] [--times 3] [--seed 1] [--part 0] [--of 1] [--save 0] [--strings PREFIX]
//
// Prints for every plan: Q + J, Q, J, number of pieces, line of the plan. A plan that is not joined has - for Q + J and
// for J. Every string is built and checked. Strings with Q + J up to --save are written to PREFIX<line>.txt. --part i
// --of n takes every n-th plan only. With eight symbols or less the open string is grown by a beam search (--width
// 50000, --hung 0, --most 40), which suits plans with few pieces.
#include "joiner.hpp"

int main(int argc, char **argv) {
  setvbuf(stdout, nullptr, _IOLBF, 1 << 14);
  Options option(argc, argv, 1, "join PLANS [--moves N] [--times N] [--seed N] [--save TOTAL] [--strings PREFIX]");
  const std::vector<Plan> plans = readPlans(option.plain[0]);
  const int times = int(option.number("times", 3)), part = int(option.number("part", 0)),
            of = int(option.number("of", 1));
  const int width = int(option.number("width", K < 7 ? 50000 : 0)), hung = int(option.number("hung", 0));
  Random rnd;
  rnd.seed(uint64_t(option.number("seed", 1)));
  Joiner joiner;
  for (int i = part; i < int(plans.size()); i += of) {
    const Plan &p = plans[i];
    if (!joiner.load(p)) {
      printf("- %d - >%d %d\n", p.cost(), Joiner::MOST, i);
      continue;
    }
    Joining best;
    if (width)
      for (int t = 0; t < times; t++)
        joiner.grow(rnd, width, hung, 1.5, std::min(int(option.number("most", 40)), best.letters - 1), best);
    else
      joiner.join(rnd, long(option.number("moves", 300000)), times, best);
    if (best.letters == Joining::NONE) {
      printf("- %d - %d %d\n", p.cost(), joiner.pieces, i);
      continue;
    }
    const int total = p.cost() + best.letters;
    const std::string s = build(p, best);
    const bool whole = long(s.size()) == BASE + total && permutationsIn(s) == factorial(N);
    printf("%d %d %d %d %d%s\n", total, p.cost(), best.letters, joiner.pieces, i, whole ? "" : " cannot be built");
    if (!whole) continue;
    if (total <= option.number("save", 0))
      Results(option.text("strings", "joined_") + std::to_string(i) + ".txt", std::ios::trunc).line(s);
  }
}
