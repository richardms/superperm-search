// Checks the two libraries against each other on plans that random exchanges lead to.
//
//   check [--plans FILE] [--group WORDS] [--steps 20000] [--every 200] [--hot 6] [--joins 0] [--seed 1]
//
// Starts from every plan of FILE, or from a random plan. After every so many exchanges the plan must be closed and the
// same under the group, the sums that were kept up to date must agree with a new count, and the number of pieces must
// be the one that the slices themselves give (exchange.hpp counts them with a table of orders, joiner.hpp by following
// the words). At the end --joins joinings of the last plan are built, and every string must hold all permutations.
#include "exchange.hpp"
#include "joiner.hpp"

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
  long changed = 0, compared = 0, counted = 0, built = 0, refused = 0;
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
      joiner.join(rnd, 100000, 2, .3, j);
      if (j.letters == Joining::NONE) continue;
      const std::string s = build(p, j);
      if (long(s.size()) != BASE + p.cost() + j.letters)
        refused++;
      else if (permutationsIn(s) != factorial(N))
        stop("a string lacks a permutation");
      else
        built++;
    }
  }
  printf("%ld exchanges, %ld plans compared, %ld of them in pieces; %ld strings built, %ld refused\n", changed,
         compared, counted, built, refused);
}
