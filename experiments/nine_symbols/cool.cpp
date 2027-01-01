// Annealing over plans with the quick guess alone, with or without a symmetry group.
//
//   cool OUT [--plans FILE] [--line 0] [--lines 1] [--fill 0] [--freeze 0] [--group WORDS] [--cycles 1] [--seconds 20]
//        [--steps 0] [--hot 2.1] [--cold .5] [--below 1000] [--seed 1]
//
// Every cycle starts from a random plan, or from a plan of FILE, and cools for --seconds, or for a number of --steps.
// OUT gets a line for its best plan if the guess is below --below: guess, Q, pieces of walks, rings, where it started,
// plan.
//   --group   keeps the plans the same under a group of renamings of the letters. It is given by generators: words of K
//             digits, separated by commas. An r behind a word: the string is also read backwards. The temperatures
//             are for one loop and are multiplied by the size of the group
//   --freeze  keeps the closed walks of so many rows
//   --fill 1  keeps the rows of the plan in FILE and starts from random rows for its rings
#include "exchange.hpp"

int main(int argc, char **argv) {
  setvbuf(stdout, nullptr, _IOLBF, 1 << 14);
  Options option(argc, argv, 1,
                 "cool OUT [--plans FILE] [--group WORDS] [--cycles N] [--seconds S] [--hot T] [--cold T] ...");
  std::ofstream out(option.plain[0], std::ios::app);
  std::vector<Plan> plans;
  if (const std::string file = option.text("plans", ""); !file.empty()) plans = readPlans(file);
  const Orbits map(option.text("group", ""));
  Exchanger x(map);
  Random rnd;
  rnd.seed(uint64_t(option.number("seed", 1)));
  const long limit = long(option.number("steps", 0));
  const double length = option.number("seconds", 20), below = option.number("below", 1000);
  const double hot = option.number("hot", 2.1) * map.size(), cold = option.number("cold", .5) * map.size();
  const int first = int(option.number("line", 0)), lines = int(option.number("lines", 1));
  const int cycles = int(option.number("cycles", 1)), freeze = int(option.number("freeze", 0));
  const bool fill = option.number("fill", 0) > 0;
  for (int i = 0; i < cycles * lines; i++) {
    const int line = first + i / cycles;
    if (plans.empty())
      x.scramble(rnd);
    else if (line >= int(plans.size()))
      break;
    else if (!x.set(plans[line])) {
      printf("line %d is not the same under the group\n", line);
      continue;
    }
    if (freeze || fill) x.freeze(freeze);
    if (fill) x.scramble(rnd);
    x.shake(rnd, 8192);
    const double start = x.guess, begin = seconds();
    double temperature = hot, best = 1e9;
    Plan found;
    long steps = 0, idle = 0;
    for (;; steps++) {
      if (!(steps & 63)) {
        const double part = limit ? double(steps) / double(limit) : (seconds() - begin) / length;
        if (part >= 1) break;
        temperature = hot * std::pow(cold / hot, std::min(1., part * 1.05));
        x.shake(rnd, 64);
      }
      if (!x.propose(rnd)) {
        if (++idle > 60 * map.count + 500) break; // nothing moves any more
        continue;
      }
      idle = 0;
      if (const int i = x.choose(rnd, temperature); i >= 0) x.apply(x.candidates[i]);
      if (x.guess > best - 1e-6) continue;
      best = x.guess;
      found = x.plan();
    }
    x.set(found);
    printf("%.1f from %.1f: Q %d, %d pieces of walks, %d rings; %ld steps\n", x.guess, start, x.Q, x.trail, x.rings,
           steps);
    if (x.guess >= below) continue;
    char head[120];
    snprintf(head, sizeof head, "%.1f %d %d %d ", x.guess, x.Q, x.trail, x.rings);
    out << head << (plans.empty() ? "nothing" : std::to_string(line)) << " " << found.text() << std::endl;
  }
}
